"""
scripts/smoke.py — repeatable end-to-end dry-run of the whole pipeline.

Run it as many times as you want while iterating. Each run:
  - copies the real DB to a throwaway scratch DB (prod is NEVER touched)
  - seeds 3 known synthetic leads that exercise every qualify gate
  - runs the REAL scripts (qualify -> draft export -> import -> approve ->
    send -> sheet push) against the scratch DB, in dry-run, no network,
    no real emails, no live Google Sheet writes
  - asserts the handoff at every stage and prints PASS/FAIL per stage
  - restores any in-flight draft handoff files it touched
  - exits 0 only if the FULL cycle is clean

Usage:  python3 scripts/smoke.py            (one full cycle)
        python3 scripts/smoke.py -n 3       (run the cycle 3 times)

Hard safety: refuses to run if config/pilot.json has dry_run=false, so a
smoke run can never send a real email even by mistake.
"""
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROD_DB = ROOT / "data" / "outreach.db"
SCRATCH = ROOT / "data" / ".smoke.db"
QUEUE = ROOT / "data" / "draft_queue.json"
DRAFTS = ROOT / "data" / "draft_drafts.json"
CFG = json.loads((ROOT / "config" / "pilot.json").read_text())

PASS, FAIL = "[PASS]", "[FAIL]"
_results = []


def step(name, ok, detail=""):
    tag = PASS if ok else FAIL
    print(f"  {tag} {name:<34} {detail}")
    _results.append(ok)
    return ok


def _run(script, *args):
    """Run a real pipeline script against the scratch DB, smoke-guarded."""
    env = dict(os.environ)
    env["OUTREACH_DB"] = str(SCRATCH)
    env["JONEX_SMOKE"] = "1"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                        capture_output=True, text=True, timeout=120,
                        cwd=str(ROOT), env=env)
    return r.returncode, (r.stdout + r.stderr).strip()


def _q(sql, args=()):
    con = sqlite3.connect(SCRATCH)
    con.row_factory = sqlite3.Row
    rows = con.execute(sql, args).fetchall()
    con.close()
    return rows


SEED = [
    # business, website, email, suburb, niche, hook, expect_status
    ("Smoke Clean Plumbing", "https://smokeclean.example", "ops@smokeclean.example",
     "Sydney", "plumber", "24/7 emergency blocked drains", "qualified"),
    ("Smoke Wellness Day Spa", "https://smokespa.example", "hi@smokespa.example",
     "Sydney", "plumber", "holistic health & wellness detox sauna", "blocked_compliance"),
    ("Smoke NoEmail Plumbing", "https://smokenoemail.example", "",
     "Auckland", "plumber", "same day service", "no_email"),
]


def seed():
    con = sqlite3.connect(SCRATCH)
    con.execute("DELETE FROM leads WHERE business LIKE 'Smoke %'")
    # Clear today's real sends in the SCRATCH copy so the daily-cap quota is
    # full every run -> the send stage is deterministic (prod untouched).
    con.execute("DELETE FROM sends WHERE date(sent_at)=date('now')")
    # Demote any pre-existing approved drafts in the SCRATCH copy so the ONLY
    # approved draft is smoke's own synthetic lead. Without this, real
    # approved drafts the scratch inherited from prod eat send.py's daily-cap
    # quota before the synthetic lead -> false "no send row" (test isolation,
    # prod is never touched).
    con.execute("UPDATE drafts SET status='pending_approval' "
                "WHERE status='approved'")
    for b, w, e, su, n, h, _ in SEED:
        con.execute(
            "INSERT INTO leads(business,website,email,phone,suburb,niche,"
            "hook,offer,status,reason,created_at) VALUES(?,?,?,?,?,?,?,?,"
            "'new','',datetime('now'))", (b, w, e, "", su, n, h, ""))
    con.commit()
    con.close()


def cycle(idx):
    print(f"\n=== smoke cycle {idx} ===")

    # Hard safety gate.
    if CFG.get("dry_run") is not True:
        step("dry_run guard", False,
             "pilot.json dry_run is NOT true — refusing to run (could send real)")
        return False
    step("dry_run guard", True, "dry_run=true, no real sends possible")

    # Fresh isolated scratch DB every run -> fully repeatable.
    shutil.copy2(PROD_DB, SCRATCH)
    seed()
    step("scratch DB + seed", True, f"{len(SEED)} synthetic leads seeded")

    # 1. qualify — all three gates.
    rc, out = _run("qualify.py")
    by = {r["business"]: r["status"] for r in
          _q("SELECT business,status FROM leads WHERE business LIKE 'Smoke %'")}
    ok = (rc == 0
          and by.get("Smoke Clean Plumbing") == "qualified"
          and by.get("Smoke Wellness Day Spa") == "blocked_compliance"
          and by.get("Smoke NoEmail Plumbing") == "no_email")
    step("qualify (3 gates)", ok,
         f"clean={by.get('Smoke Clean Plumbing')} "
         f"trap={by.get('Smoke Wellness Day Spa')} "
         f"noemail={by.get('Smoke NoEmail Plumbing')}")

    # 2. draft export — clean lead must enter the queue.
    rc, out = _run("draft.py", "export")
    qj = json.loads(QUEUE.read_text()) if QUEUE.exists() else []
    sid = next((x["lead_id"] for x in qj
                if x["business"] == "Smoke Clean Plumbing"), None)
    step("draft export", rc == 0 and sid is not None,
         f"queued={len(qj)} clean_lead_id={sid}")

    # 3. synthesize operator-written drafts + import.
    if sid is not None:
        DRAFTS.write_text(json.dumps([{
            "lead_id": sid, "subject": "smoke test subject",
            "body": "Hi, this is a smoke-test body. {{booking_link}}"}]))
        rc, out = _run("draft.py", "import")
        d = _q("SELECT status FROM drafts WHERE lead_id=?", (sid,))
        step("draft import", rc == 0 and bool(d)
             and d[0]["status"] == "pending_approval",
             f"draft status={d[0]['status'] if d else 'NONE'}")
    else:
        step("draft import", False, "no clean lead id from export")

    # 4. approve (simulates the in-session gate) — scoped to the smoke lead.
    if sid is not None:
        con = sqlite3.connect(SCRATCH)
        con.execute("UPDATE drafts SET status='approved' WHERE lead_id=? "
                    "AND status='pending_approval'", (sid,))
        con.commit()
        con.close()
        a = _q("SELECT status FROM drafts WHERE lead_id=?", (sid,))
        step("approve gate", bool(a) and a[0]["status"] == "approved",
             f"draft status={a[0]['status'] if a else 'NONE'}")

    # 5. send — dry-run; must mark sent/contacted, send ZERO real email.
    rc, out = _run("send.py")
    snd = _q("SELECT s.dry_run, l.status lst, d.status dst "
             "FROM sends s JOIN leads l ON l.id=s.lead_id "
             "JOIN drafts d ON d.id=s.draft_id WHERE s.lead_id=?", (sid,)) \
        if sid is not None else []
    ok = (rc == 0 and bool(snd) and snd[0]["dry_run"] == 1
          and snd[0]["lst"] == "contacted" and snd[0]["dst"] == "sent")
    step("send (dry-run)", ok,
         (f"dry={snd[0]['dry_run']} lead={snd[0]['lst']} "
          f"draft={snd[0]['dst']}") if snd else "no send row")

    # 6. sheet push — must build rows from scratch DB, ZERO network.
    rc, out = _run("sheet_sync.py", "push")
    step("sheet push (smoke)", rc == 0 and "[SMOKE]" in out
         and "no live sheet write" in out, out.splitlines()[-1] if out else "")

    # 7. never-lose-a-lead: a fresh qualified lead must be re-exportable
    #    (proves a missed/again run picks it up, nothing stranded).
    con = sqlite3.connect(SCRATCH)
    con.execute("INSERT INTO leads(business,website,email,phone,suburb,"
                "niche,hook,offer,status,reason,created_at) VALUES("
                "'Smoke Reexport','https://x.example','a@x.example','','Sydney',"
                "'plumber','hook','AI Receptionist','qualified','',"
                "datetime('now'))")
    con.commit()
    con.close()
    rc, out = _run("draft.py", "export")
    qj = json.loads(QUEUE.read_text()) if QUEUE.exists() else []
    step("never-lose-a-lead", rc == 0 and any(
        x["business"] == "Smoke Reexport" for x in qj),
        "stray qualified lead re-queued, not stranded")

    return all(_results[-8:])


def main():
    n = 1
    if "-n" in sys.argv:
        n = int(sys.argv[sys.argv.index("-n") + 1])

    # Preserve any real in-flight draft handoff files.
    bk = {}
    for f in (QUEUE, DRAFTS):
        if f.exists():
            bk[f] = f.read_text()

    all_ok = True
    try:
        for i in range(1, n + 1):
            _results.clear()
            all_ok = cycle(i) and all_ok
    finally:
        SCRATCH.unlink(missing_ok=True)
        # Restore (or clear) the handoff files we may have overwritten.
        for f in (QUEUE, DRAFTS):
            if f in bk:
                f.write_text(bk[f])
            else:
                f.unlink(missing_ok=True)

    print(f"\n{'='*52}")
    print("  SMOKE: ALL GREEN — full cycle clean" if all_ok
          else "  SMOKE: FAILURES ABOVE — iterate before scheduling")
    print(f"{'='*52}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
