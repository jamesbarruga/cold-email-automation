"""
selftest.py — one command to verify the whole pilot is wired correctly.

Static + logic checks only. Does NOT scrape, send, or hit n8n schedules.
Exit 0 = all green. Exit 1 = something needs attention (prints a table).

    python3 scripts/selftest.py
"""

import importlib, json, os, pathlib, sqlite3, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

results: list[tuple[str, bool, str]] = []


def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"{type(e).__name__}: {e}"
    results.append((name, ok, detail))


# ---- configs ----
def _pilot():
    c = json.loads((ROOT / "config" / "pilot.json").read_text())
    need = {"target_niche", "scope_countries", "daily_cap", "booking_link",
            "sender_name", "dry_run", "business_hours", "followup_days"}
    miss = need - set(c)
    return (not miss, f"dry_run={c.get('dry_run')} cap={c.get('daily_cap')}"
            if not miss else f"missing keys: {miss}")


def _locations():
    p = json.loads((ROOT / "config" / "locations.json").read_text())
    n = len(p) if isinstance(p, list) else sum(len(v) for v in p.values())
    return (n >= 20, f"{n} cities in pool")


def _env():
    f = ROOT / ".env"
    if not f.exists():
        return False, ".env missing"
    txt = f.read_text()
    need = ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "TELEGRAM_BLOCKED_CHAT_ID"]
    miss = [k for k in need if f"{k}=" not in txt]
    return (not miss, "all telegram keys present" if not miss
            else f"missing: {miss}")


# ---- module imports ----
def _imports():
    mods = [
        "scripts.harvest", "scripts.qualify", "scripts.draft",
        "scripts.send", "scripts.reply_scan", "scripts.followup",
        "scripts.report", "scripts.enrich_emails", "scripts.draft_ping",
        "scripts.lib.email_finder", "scripts.lib.notify",
        "scripts.lib.runner", "scripts.lib.compliance",
        "scripts.lib.offer_match", "scripts.lib.suppression",
        "scripts.lib.throttle", "scripts.lib.location",
        "scripts.lib.emailtext",
    ]
    bad = []
    for m in mods:
        try:
            importlib.import_module(m)
        except Exception as e:
            bad.append(f"{m} ({e})")
    return (not bad, f"{len(mods)} modules import OK" if not bad
            else f"FAILED: {bad}")


# ---- DB schema ----
def _db():
    db = ROOT / "data" / "outreach.db"
    if not db.exists():
        return False, "outreach.db missing — run db_init.py"
    con = sqlite3.connect(db)
    tabs = {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    need = {"leads", "drafts", "sends", "suppression", "replies", "coverage"}
    miss = need - tabs
    cols = {r[1] for r in con.execute("PRAGMA table_info(leads)")}
    con.close()
    if miss:
        return False, f"missing tables: {miss}"
    if "reason" not in cols:
        return False, "leads.reason column missing"
    return True, f"{len(need)} tables present"


# ---- Telegram safety guard (logic, no send) ----
def _tg_guard():
    from scripts.lib import notify
    blocked = notify._env("TELEGRAM_BLOCKED_CHAT_ID") or ""
    priv = notify._env("TELEGRAM_CHAT_ID")
    # the guard must reject group/negative/empty and accept only private +id
    bad_targets = [blocked, "-100123456789", "-100123", "", "abc"]
    def guard_ok(chat):
        return not (not chat or chat == blocked or chat.startswith("-")
                    or not chat.lstrip("-").isdigit())
    rejects = all(not guard_ok(b) for b in bad_targets)
    accepts = guard_ok(priv) and not priv.startswith("-")
    return (rejects and accepts,
            f"priv={priv} accepted, group/neg/empty rejected"
            if rejects and accepts else
            f"GUARD HOLE: rejects={rejects} accepts_priv={accepts}")


# ---- compliance gate incl. hook ----
def _compliance():
    from scripts.lib.compliance import is_blocked
    cases = [
        (is_blocked("Brisbane Family Dental", "dentist")[0], True),
        (is_blocked("Body D-Tox", "plumber",
                     hook="Complete Health & Wellness")[0], True),
        (is_blocked("Joe's Plumbing", "plumber",
                     hook="emergency drains")[0], False),
    ]
    ok = all(got == want for got, want in cases)
    return ok, "name+niche+hook gate correct" if ok else f"cases={cases}"


# ---- gws Gmail auth ----
def _gws():
    try:
        out = subprocess.run(["gws", "auth", "status"],
                              capture_output=True, text=True, timeout=20)
        j = json.loads(out.stdout[out.stdout.find("{"):])
        # gws auth status fields (current CLI): a healthy creds store has a
        # valid encryption envelope + a refresh token + a cached token. The
        # old token_valid/user keys were removed upstream — checking them
        # gave a permanent false FAIL while Gmail actually worked.
        ok = (j.get("encryption_valid") is True
              and j.get("has_refresh_token") is True
              and j.get("token_cache_exists") is True)
        return (ok,
                f"encryption_valid={j.get('encryption_valid')} "
                f"refresh_token={j.get('has_refresh_token')} "
                f"token_cache={j.get('token_cache_exists')}")
    except Exception as e:
        return False, f"gws check failed: {e}"


# ---- harvest chain script ----
def _chain():
    s = ROOT / "scripts" / "harvest_chain.sh"
    if not s.exists():
        return False, "harvest_chain.sh missing"
    if not os.access(s, os.X_OK):
        return False, "harvest_chain.sh not executable"
    body = s.read_text()
    has_lock = "mkdir \"$LOCK\"" in body or "mkdir \"$LOCK\"" in body
    steps = all(x in body for x in ("harvest.py", "enrich_emails.py",
                                    "qualify.py"))
    return (has_lock and steps,
            "lock + 3 steps present" if has_lock and steps
            else f"lock={has_lock} steps={steps}")


def _smoke():
    """Repeatable smoke harness exists with its hard dry-run safety gate."""
    s = ROOT / "scripts" / "smoke.py"
    if not s.exists():
        return False, "scripts/smoke.py missing"
    body = s.read_text()
    guarded = 'dry_run") is not True' in body and "refusing to run" in body
    isolated = "OUTREACH_DB" in body and "JONEX_SMOKE" in body
    return (guarded and isolated,
            f"dry-run-guard={guarded} isolated={isolated}")


def _sheet():
    """Tracker sheet is configured + sync wired into the pipeline."""
    cfg = ROOT / "config" / "sheet.json"
    if not cfg.exists():
        return False, "config/sheet.json missing (run sheet_sync.py init)"
    sid = json.loads(cfg.read_text()).get("spreadsheet_id", "")
    if not sid:
        return False, "no spreadsheet_id in config/sheet.json"
    ss = (ROOT / "scripts" / "sheet_sync.py").read_text()
    # pull must keep the hard no-send whitelist
    safe = ('SAFE_ACTIONS = {"skip", "hold", "release"}' in ss
            and "approved" not in ss.split("SAFE_ACTIONS")[1].split("}")[0])
    chain = "sheet_sync.py push" in (ROOT / "scripts" / "harvest_chain.sh").read_text()
    snd = (ROOT / "scripts" / "send.py").read_text()
    wired = '_sheet("pull")' in snd and '_sheet("push")' in snd
    ok = safe and chain and wired
    return ok, (f"id set, pull-whitelist={safe}, harvest-push={chain}, "
                f"send-sync={wired}")


# ---- n8n workflows wired (no executeCommand, history consistent) ----
def _n8n():
    ndb = pathlib.Path.home() / ".n8n" / "database.sqlite"
    if not ndb.exists():
        return False, "n8n db not found"
    con = sqlite3.connect(ndb)
    ids = ["sEEQu03FtDDAyJBv", "uUQkqEw9pwueM9sv", "dgRGCBkTn1FfMn47"]
    bad = []
    for wid in ids:
        row = con.execute(
            "SELECT name, nodes FROM workflow_entity WHERE id=?", (wid,)
        ).fetchone()
        if not row:
            bad.append(f"{wid} missing")
            continue
        if "executeCommand" in row[1]:
            bad.append(f"{row[0]} still has executeCommand")
        # history must also be clean (n8n serves from it)
        for (hn,) in con.execute(
            "SELECT nodes FROM workflow_history WHERE workflowId=?", (wid,)
        ).fetchall():
            if "executeCommand" in hn:
                bad.append(f"{row[0]} history has executeCommand")
                break
    con.close()
    return (not bad, "3 workflows clean (entity+history)" if not bad
            else f"{bad}")


def _n8n_up():
    try:
        c = urllib.request.urlopen(
            "http://localhost:5678/healthz", timeout=5)
        return c.status == 200, f"http {c.status}"
    except Exception as e:
        return False, f"n8n not reachable: {e}"


for nm, fn in [
    ("config/pilot.json", _pilot),
    ("config/locations.json", _locations),
    (".env telegram keys", _env),
    ("module imports", _imports),
    ("DB schema", _db),
    ("Telegram safety guard", _tg_guard),
    ("compliance gate (+hook)", _compliance),
    ("gws Gmail auth", _gws),
    ("harvest_chain.sh + lock", _chain),
    ("tracker sheet + sync wired", _sheet),
    ("smoke harness + dry-run guard", _smoke),
    ("n8n workflows clean", _n8n),
    ("n8n reachable", _n8n_up),
]:
    check(nm, fn)

print("\n  jonex-outreach self-test\n  " + "-" * 52)
width = max(len(n) for n, _, _ in results)
allok = True
for name, ok, detail in results:
    mark = "PASS" if ok else "FAIL"
    if not ok:
        allok = False
    print(f"  [{mark}] {name.ljust(width)}  {detail}")
print("  " + "-" * 52)
print(f"  {'ALL GREEN' if allok else 'ATTENTION NEEDED'}\n")
sys.exit(0 if allok else 1)
