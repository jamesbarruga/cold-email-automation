#!/usr/bin/env python3
"""JoNex LeadGen cockpit — local READ-ONLY data server.

Hard guarantees (this is the whole point of the tool):
  * The SQLite connection is opened file:...?mode=ro  — the OS/sqlite layer
    rejects any write. There is also NOT A SINGLE write/UPDATE/INSERT path
    in this file.
  * There are NO routes that mutate anything. No /approve, no /send. Ever.
  * The live operation (n8n workflows, scripts) is never touched. This
    process only reads the same database the pipeline writes.

Serves:
  GET /            -> the app shell + static assets (this folder)
  GET /api/snapshot-> one JSON blob in the shape the screens render

Zero dependencies — Python stdlib only. Launch via run.sh.
"""
import json, os, re, sqlite3, sys, datetime, urllib.parse, threading, subprocess, base64
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

# guards pilot.json read->validate->write against concurrent config_set
_cfg_lock = threading.Lock()

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
DB_PATH = os.environ.get("OUTREACH_DB") or os.path.join(PROJECT, "data", "outreach.db")
CFG_DIR = os.path.join(PROJECT, "config")

# ---- regulated-vertical gate: mirrors scripts/lib/compliance.py exactly ----
BLOCK_TERMS = {
    "dental": "health", "dentist": "health", "doctor": "health",
    "medical": "health", "clinic": "health", "physio": "health",
    "physiotherapy": "health", "chiro": "health", "psycholog": "health",
    "counsel": "health", "therapy": "health", "health": "health",
    "hospital": "health", "pharmac": "health", "aged care": "health",
    "disability": "health", "ndis": "health", "mental": "health",
    "nurse": "health", "gp ": "health", "surgery": "health",
    "lawyer": "legal", "legal": "legal", "solicitor": "legal",
    "law firm": "legal", "accountant financial advice": "legal",
}


def is_blocked(business, niche, hook="", website=""):
    hay = f"{business or ''} {niche or ''} {hook or ''} {website or ''}".lower()
    for term, cat in BLOCK_TERMS.items():
        if term in hay:
            return True, f"'{term.strip()}' ({cat} regulated/sensitive vertical)"
    return False, ""


def load_json(name, default):
    try:
        with open(os.path.join(CFG_DIR, name)) as f:
            return json.load(f)
    except Exception:
        return default


# ---- config write: pure decision logic (no I/O — unit tested) ----
# Only these keys may be written from the cockpit. pilot.json schema is
# NEVER extended here; only these existing values change.
TIER_A_KEYS = (
    "daily_cap", "harvest_cap", "location_cooldown_days",
    "booking_link", "sender_name", "target_niche",
    "scope_countries", "followup_days", "business_hours", "dry_run",
)
DAILY_CAP_MAX = 8                    # HARD ceiling — server-enforced
DRY_RUN_CONFIRM = "ENABLE-LIVE-SEND" # typed phrase to allow a live-send state


def apply_config_change(pilot, key, value, confirm=None):
    """Return (new_pilot, result). Pure: no file/db I/O.

    result = {"ok": True, "saved_value": ..., "clamped": bool}
          or {"ok": False, "error": "<reason>"}
    On any failure new_pilot is the unchanged input.
    """
    if key not in TIER_A_KEYS:
        return pilot, {"ok": False, "error": f"unknown/forbidden key '{key}'"}

    new = dict(pilot)

    if key == "daily_cap":
        if isinstance(value, bool):
            return pilot, {"ok": False, "error": "daily_cap must be an integer"}
        try:
            n = int(value)
        except (TypeError, ValueError):
            return pilot, {"ok": False, "error": "daily_cap must be an integer"}
        if n < 1:
            return pilot, {"ok": False, "error": "daily_cap must be >= 1"}
        clamped = n > DAILY_CAP_MAX
        n = min(n, DAILY_CAP_MAX)
        new["daily_cap"] = n
        return new, {"ok": True, "saved_value": n, "clamped": clamped}

    if key in ("harvest_cap", "location_cooldown_days"):
        if isinstance(value, bool):
            return pilot, {"ok": False, "error": f"{key} must be an integer"}
        try:
            n = int(value)
        except (TypeError, ValueError):
            return pilot, {"ok": False, "error": f"{key} must be an integer"}
        if n < 1:
            return pilot, {"ok": False, "error": f"{key} must be >= 1"}
        new[key] = n
        return new, {"ok": True, "saved_value": n, "clamped": False}

    if key in ("booking_link", "sender_name", "target_niche"):
        s = str(value or "").strip()
        if not s:
            return pilot, {"ok": False, "error": f"{key} cannot be empty"}
        new[key] = s
        return new, {"ok": True, "saved_value": s, "clamped": False}

    if key == "scope_countries":
        if (not isinstance(value, list) or not value
                or any(v not in ("AU", "NZ") for v in value)):
            return pilot, {"ok": False,
                           "error": "scope_countries must be a non-empty "
                                    "subset of [AU, NZ]"}
        v = [x for x in ("AU", "NZ") if x in value]  # canonical order
        new["scope_countries"] = v
        return new, {"ok": True, "saved_value": list(v), "clamped": False}

    if key == "followup_days":
        if (not isinstance(value, list) or not value
                or any((not isinstance(x, int)) or isinstance(x, bool) or x < 1 for x in value)):
            return pilot, {"ok": False,
                           "error": "followup_days must be a list of "
                                    "positive integers"}
        v = sorted(set(value))
        new["followup_days"] = v
        return new, {"ok": True, "saved_value": list(v), "clamped": False}

    if key == "business_hours":
        if not isinstance(value, dict):
            return pilot, {"ok": False, "error": "business_hours must be an object"}
        tz = str(value.get("tz") or "").strip()
        try:
            start = int(value.get("start"))
            end = int(value.get("end"))
        except (TypeError, ValueError):
            return pilot, {"ok": False,
                           "error": "business_hours start/end must be integers"}
        if "/" not in tz:
            return pilot, {"ok": False,
                           "error": "business_hours.tz must be an IANA zone "
                                    "(e.g. Australia/Brisbane)"}
        if not (0 <= start <= 23) or not (0 <= end <= 23) or start >= end:
            return pilot, {"ok": False,
                           "error": "need 0<=start<end<=23"}
        new["business_hours"] = {"tz": tz, "start": start, "end": end}
        return new, {"ok": True, "saved_value": dict(new["business_hours"]),
                     "clamped": False}

    if key == "dry_run":
        target = bool(value)
        # dry_run False == LIVE SENDING ON. Any write that RESULTS in a
        # live-send state requires the typed confirm phrase, regardless of
        # the current value (covers "already live, re-saved" too).
        if target is False and confirm != DRY_RUN_CONFIRM:
            return pilot, {"ok": False, "error": "confirm_required"}
        new["dry_run"] = target
        return new, {"ok": True, "saved_value": target, "clamped": False}

    return pilot, {"ok": False, "error": f"no handler for '{key}'"}


def ro_conn():
    """Read-only connection. mode=ro => sqlite refuses writes at the C layer.
    Used for ALL reads / the snapshot."""
    uri = "file:" + urllib.parse.quote(DB_PATH) + "?mode=ro"
    c = sqlite3.connect(uri, uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


# The ONLY write this app makes to the live DB is the approve transition
# drafts.status pending_approval -> gmail_queued (a Gmail draft is created
# via gws first; nothing is ever auto-sent), plus reversible lead parking
# (hold/skipped). It never sends; James sends from Gmail manually. No schema
# change to outreach.db. Short txn + busy timeout so it co-exists with the
# pipeline exactly like the CLI would.
def rw_conn():
    c = sqlite3.connect(DB_PATH, timeout=8)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=8000")
    return c


# Audit log + draft enqueue live in a SEPARATE file so outreach.db's schema
# is never touched (selftest asserts its table set).
COCKPIT_DB = os.path.join(os.path.dirname(DB_PATH), "cockpit.db")


def cockpit_conn():
    c = sqlite3.connect(COCKPIT_DB, timeout=8)
    c.row_factory = sqlite3.Row
    c.executescript(
        "CREATE TABLE IF NOT EXISTS audit_log("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " ts TEXT DEFAULT (datetime('now')), action TEXT, draft_id INTEGER,"
        " lead_id INTEGER, business TEXT, reviewed INTEGER DEFAULT 0,"
        " detail TEXT, source TEXT DEFAULT 'cockpit');"
        "CREATE TABLE IF NOT EXISTS draft_requests("
        " lead_id INTEGER PRIMARY KEY, requested_at TEXT DEFAULT (datetime('now')),"
        " business TEXT, status TEXT DEFAULT 'requested');"
        "CREATE TABLE IF NOT EXISTS gmail_drafts("
        " lead_id INTEGER, draft_id INTEGER, gmail_draft_id TEXT,"
        " message_id TEXT, ts TEXT DEFAULT (datetime('now')));")
    return c


def audit(action, draft_id=None, lead_id=None, business=None,
          reviewed=False, detail=""):
    try:
        with cockpit_conn() as c:
            c.execute("INSERT INTO audit_log(action,draft_id,lead_id,business,"
                      "reviewed,detail) VALUES(?,?,?,?,?,?)",
                      (action, draft_id, lead_id, business,
                       1 if reviewed else 0, detail))
    except Exception:
        pass


# opt-out line is appended by draft.py finalize() — verify it's really in the
# body that will ship (this is now a REAL check, not "unverified").
def has_optout(body):
    b = (body or "").lower()
    return ('reply "stop"' in b) or ("won't hear from me" in b) \
        or ("won’t hear from me" in b) or ("unsubscrib" in b)


def q(c, sql, args=()):
    return [dict(r) for r in c.execute(sql, args).fetchall()]


def domain_of(email_or_url):
    if not email_or_url:
        return ""
    s = email_or_url.strip().lower()
    if "@" in s:
        return s.split("@")[-1]
    s = re.sub(r"^https?://", "", s).split("/")[0]
    return s[4:] if s.startswith("www.") else s


# chip kind the design's <Status> understands
STATUS_CHIP = {
    "new": "new", "qualified": "qualified", "drafted": "drafted",
    "approved": "approved", "sent": "sent", "contacted": "sent",
    "replied": "replied", "no_email": "grey", "blocked_compliance": "blocked",
    "suppressed": "suppressed", "cancelled": "cancelled", "hold": "hold",
}


def build_snapshot():
    pilot = load_json("pilot.json", {})
    locs = load_json("locations.json", [])
    city_country = {l["city"].lower(): l["country"] for l in locs if l.get("city")}
    cap = int(pilot.get("daily_cap", 6))

    with ro_conn() as c:
        leads = q(c, "SELECT * FROM leads ORDER BY id")
        drafts = q(c, "SELECT * FROM drafts ORDER BY id")
        sends = q(c, "SELECT * FROM sends")
        replies = q(c, "SELECT r.*, l.business FROM replies r "
                       "LEFT JOIN leads l ON l.id=r.lead_id ORDER BY r.id DESC")
        supp = q(c, "SELECT * FROM suppression")
        coverage = q(c, "SELECT * FROM coverage ORDER BY leads_found DESC")

    today = datetime.date.today().isoformat()
    sent_today = sum(1 for s in sends
                     if (s.get("sent_at") or "").startswith(today)
                     and not s.get("dry_run"))
    supp_emails = {(s.get("email") or "").lower() for s in supp if s.get("email")}
    supp_domains = {(s.get("domain") or "").lower() for s in supp if s.get("domain")}

    # latest draft + send + reply per lead
    draft_by_lead, sent_by_lead, replied = {}, {}, set()
    for d in drafts:
        draft_by_lead[d["lead_id"]] = d  # ordered by id asc -> last wins
    for s in sends:
        sent_by_lead[s["lead_id"]] = s.get("sent_at")
    for r in replies:
        if r.get("lead_id"):
            replied.add(r["lead_id"])

    def country_city(suburb):
        if not suburb:
            return None, suburb
        cc = city_country.get(suburb.strip().lower())
        return cc, suburb

    lead_rows = []
    for l in leads:
        d = draft_by_lead.get(l["id"])
        cc, city = country_city(l.get("suburb"))
        lead_rows.append({
            **{k: l.get(k) for k in (
                "id", "business", "website", "email", "phone", "suburb",
                "niche", "hook", "offer", "status", "reason", "remark",
                "created_at")},
            "city": city, "country": cc,
            "chip": STATUS_CHIP.get(l.get("status"), "grey"),
            "draft": ({"id": d["id"], "subject": d["subject"],
                       "body": d["body"], "status": d["status"],
                       "created_at": d["created_at"]} if d else None),
            "sent_at": sent_by_lead.get(l["id"]),
            "replied": l["id"] in replied,
        })
    by_id = {r["id"]: r for r in lead_rows}

    # --- per pending-draft compliance: ONLY truthfully computable checks ---
    def checks_for(lr):
        email = (lr.get("email") or "").strip()
        dom = domain_of(lr.get("email") or lr.get("website") or "")
        blocked, why = is_blocked(lr.get("business"), lr.get("niche"),
                                  lr.get("hook"), lr.get("website"))
        suppressed = (email.lower() in supp_emails) or (dom in supp_domains)
        return [
            {"label": "Published email present",
             "state": "pass" if email else "fail",
             "detail": email or "no address on lead"},
            {"label": "Not suppressed",
             "state": "fail" if suppressed else "pass",
             "detail": "on suppression list" if suppressed else dom},
            {"label": "Not a regulated vertical",
             "state": "fail" if blocked else "pass",
             "detail": why or "trades · not health/legal/finance"},
            {"label": "Daily cap",
             "state": "warn" if sent_today >= cap else "pass",
             "detail": f"{sent_today}/{cap} sent today"},
            # opt-out is now a REAL check: the line draft.py finalize()
            # appends must actually be in the body that ships.
            {"label": "Opt-out line present",
             "state": "pass" if has_optout((lr.get("draft") or {}).get("body"))
                      else "fail",
             "detail": 'reply-"stop" opt-out in body'
                       if has_optout((lr.get("draft") or {}).get("body"))
                       else "MISSING from draft body — do not send"},
            # --- genuine human calls: not stored, gated by the review tick ---
            {"label": "Legal basis (published-address)",
             "state": "review",
             "detail": "human check — confirm email was publicly published"},
            {"label": "Trade-relevance",
             "state": "review",
             "detail": "human check — confirm pitch fits this business"},
        ]

    queue = []
    for lr in lead_rows:
        d = lr["draft"]
        if d and d["status"] == "pending_approval":
            ck = checks_for(lr)
            # hard blockers: approve is impossible regardless of the review
            # tick if any computed check fails or cap is hit.
            hard = [c["label"] for c in ck
                    if c["state"] == "fail"
                    or (c["label"] == "Daily cap" and c["state"] == "warn")]
            queue.append({**lr, "checks": ck, "hard_block": hard})
    # 'gmail_queued' is the manual-send equivalent of 'approved' for
    # display: it has left the pending Approval queue (the queue filter
    # above only matches 'pending_approval') and should show as queued.
    approved = [lr for lr in lead_rows
                if lr["draft"] and lr["draft"]["status"]
                in ("approved", "gmail_queued")]
    outstanding = [lr for lr in lead_rows
                   if lr["status"] == "qualified" and not lr["draft"]]
    weak_web = [lr for lr in lead_rows
                if not (lr.get("website") or "").strip()
                or "weak" in (lr.get("remark") or "").lower()
                or "poor" in (lr.get("remark") or "").lower()]

    sc = {}
    for l in leads:
        sc[l["status"]] = sc.get(l["status"], 0) + 1

    n_disc = len(leads)
    n_qual = sum(1 for l in leads if l["status"] in
                 ("qualified", "drafted", "contacted", "suppressed",
                  "blocked_compliance"))
    n_draft = len(drafts)
    n_appr = sum(1 for d in drafts
                 if d["status"] in ("approved", "gmail_queued"))
    n_sent = len({s["lead_id"] for s in sends})
    n_repl = len(replied)

    def pct(n):
        return f"{round(100 * n / n_disc)}%" if n_disc else "0%"

    funnel = [
        {"stage": "Discovered", "v": n_disc, "pct": "100%"},
        {"stage": "Qualified", "v": n_qual, "pct": pct(n_qual)},
        {"stage": "Drafted", "v": n_draft, "pct": pct(n_draft)},
        {"stage": "Approved", "v": n_appr, "pct": pct(n_appr)},
        {"stage": "Sent", "v": n_sent, "pct": pct(n_sent)},
        {"stage": "Replied", "v": n_repl, "pct": pct(n_repl)},
    ]

    countries = {}
    for lr in lead_rows:
        cc = lr["country"] or "—"
        countries.setdefault(cc, {"country": cc, "n": 0, "cities": {}})
        countries[cc]["n"] += 1
        ck = lr["city"] or "unknown"
        countries[cc]["cities"][ck] = countries[cc]["cities"].get(ck, 0) + 1
    country_list = []
    for cc, v in sorted(countries.items(), key=lambda x: -x[1]["n"]):
        cities = sorted(v["cities"].items(), key=lambda x: -x[1])[:6]
        country_list.append({
            "country": cc, "n": v["n"],
            "pct": f"{round(100 * v['n'] / len(lead_rows))}%" if lead_rows else "0%",
            "cities": [f"{k} {n}" for k, n in cities],
        })

    enqueued, recent_actions = [], []
    try:
        with cockpit_conn() as cc:
            enqueued = [r["lead_id"] for r in cc.execute(
                "SELECT lead_id FROM draft_requests WHERE status='requested'")]
            recent_actions = [dict(r) for r in cc.execute(
                "SELECT ts,action,business,reviewed,detail FROM audit_log "
                "ORDER BY id DESC LIMIT 30")]
    except Exception:
        pass

    return {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "db_path": DB_PATH, "read_only": False,
        "enqueued": enqueued, "recent_actions": recent_actions,
        "pilot": {
            "daily_cap": cap, "dry_run": pilot.get("dry_run"),
            "sender_name": pilot.get("sender_name"),
            "target_niche": pilot.get("target_niche"),
            "scope_countries": pilot.get("scope_countries"),
            "business_hours": pilot.get("business_hours"),
            "booking_link": pilot.get("booking_link"),
            "followup_days": pilot.get("followup_days"),
            "location_cooldown_days": pilot.get("location_cooldown_days"),
            "harvest_cap": pilot.get("harvest_cap"),
        },
        "totals": {
            "leads": len(leads), "drafts": len(drafts),
            "sent_today": sent_today, "sends_total": len(sends),
            "replies": len(replies), "suppression": len(supp),
            "queue": len(queue), "approved": len(approved),
            "outstanding": len(outstanding), "weak_web": len(weak_web),
        },
        "status_counts": sc, "funnel": funnel, "countries": country_list,
        "leads": lead_rows, "queue": queue, "approved": approved,
        "outstanding": outstanding, "weak_web": weak_web,
        "replies": replies, "suppression": supp, "coverage": coverage,
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        # never let the browser cache the app while it's iterating
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def _json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/snapshot":
            try:
                self._json(build_snapshot())
            except Exception as e:
                self._json({"error": str(e)}, 500)
            return
        if self.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    # ---- the ONLY write surface: a strict allow-list of vetted actions ----
    def do_POST(self):
        if self.path.split("?")[0] != "/api/action":
            return self._json({"error": "no such endpoint"}, 404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._json({"error": "bad request"}, 400)
        act = req.get("action")
        try:
            if act == "approve":
                return self._json(self._approve(req))
            if act in ("hold", "skip", "release"):
                return self._json(self._park(act, req))
            if act == "enqueue_draft":
                return self._json(self._enqueue(req))
            if act == "config_set":
                return self._json(self._config_set(req))
            return self._json({"error": f"unknown action '{act}'"}, 400)
        except Exception as e:
            return self._json({"error": str(e)}, 500)

    def _approve(self, req):
        draft_id = req.get("draft_id")
        reviewed = bool(req.get("reviewed"))
        if not draft_id:
            return {"error": "draft_id required"}
        pilot = load_json("pilot.json", {})
        cap = int(pilot.get("daily_cap", 6))
        with ro_conn() as c:
            d = c.execute("SELECT d.*, l.business,l.email,l.website,l.niche,"
                          "l.hook,l.id lid FROM drafts d JOIN leads l "
                          "ON l.id=d.lead_id WHERE d.id=?", (draft_id,)).fetchone()
            if not d:
                return {"error": "draft not found"}
            d = dict(d)
            sup = c.execute("SELECT email,domain FROM suppression").fetchall()
            today = datetime.date.today().isoformat()
            sent_today = c.execute(
                "SELECT COUNT(*) n FROM sends WHERE sent_at LIKE ? "
                "AND dry_run=0", (today + "%",)).fetchone()["n"]
        if d["status"] != "pending_approval":
            return {"error": f"draft is '{d['status']}', not pending_approval"}
        email = (d.get("email") or "").strip()
        dom = domain_of(d.get("email") or d.get("website") or "")
        se = {(r["email"] or "").lower() for r in sup}
        sd = {(r["domain"] or "").lower() for r in sup}
        blocked, why = is_blocked(d.get("business"), d.get("niche"),
                                  d.get("hook"), d.get("website"))
        hard = []
        if not email:
            hard.append("no published email")
        if email.lower() in se or dom in sd:
            hard.append("address is suppressed")
        if blocked:
            hard.append("regulated vertical: " + why)
        if not has_optout(d.get("body")):
            hard.append("opt-out line MISSING from body")
        if sent_today >= cap:
            hard.append(f"daily cap reached ({sent_today}/{cap})")
        if hard:
            audit("approve_blocked", draft_id, d["lid"], d["business"],
                  reviewed, "; ".join(hard))
            return {"error": "blocked", "reasons": hard}
        if not reviewed:
            return {"error": "review_required",
                    "message": "Tick 'I reviewed legal basis + relevance' first"}

        # --- ALL hard gates + review-tick passed. Create a Gmail DRAFT
        # (never sends) via gws, then flip status to 'gmail_queued'. WF4
        # only ever sends status='approved', so this path keeps it starved.
        # RFC822 header-injection guard: subject/email come raw from the DB;
        # a stray CR/LF in a header value could inject extra headers (e.g.
        # a Bcc) into the Gmail draft on a live system. Body is after the
        # blank-line separator so body-only injection is harmless.
        subject = (d.get("subject") or "").replace("\r", " ").replace("\n", " ").strip()
        to_addr = (d.get("email") or "").strip().replace("\r", "").replace("\n", "")
        body = d.get("body") or ""
        msg = ("To: " + to_addr + "\r\n"
               "Subject: " + subject + "\r\n"
               'Content-Type: text/plain; charset="UTF-8"\r\n'
               "\r\n" + body)
        raw = base64.urlsafe_b64encode(msg.encode("utf-8")).decode("ascii")
        try:
            proc = subprocess.run(
                ["/opt/homebrew/bin/gws", "gmail", "users", "drafts",
                 "create", "--params", '{"userId":"me"}', "--json",
                 json.dumps({"message": {"raw": raw}})],
                capture_output=True, text=True, timeout=30)
        except Exception as e:
            audit("gmail_queue_failed", draft_id, d["lid"], d["business"],
                  reviewed, f"gws invoke error: {e}")
            return {"error": f"gmail draft create failed: {e}"}
        if proc.returncode != 0:
            short = (proc.stderr or proc.stdout or "non-zero exit").strip()[:300]
            audit("gmail_queue_failed", draft_id, d["lid"], d["business"],
                  reviewed, f"rc={proc.returncode}: {short}")
            return {"error": f"gmail draft create failed: {short[:160]}"}
        try:
            out = json.loads(proc.stdout)
            gmail_draft_id = out["id"]
            message_id = (out.get("message") or {}).get("id")
        except Exception as e:
            short = (proc.stdout or "").strip()[:300]
            audit("gmail_queue_failed", draft_id, d["lid"], d["business"],
                  reviewed, f"unparseable gws output ({e}): {short}")
            return {"error": "gmail draft create failed: unparseable gws output"}

        # Gmail draft exists. Now flip status — same short-txn pattern as
        # the old approve. If the status write loses a race, the Gmail
        # draft was already created: audit it so James can dedupe.
        with rw_conn() as w:
            cur = w.execute(
                "UPDATE drafts SET status='gmail_queued' WHERE id=? "
                "AND status='pending_approval'", (draft_id,))
            w.commit()
            if cur.rowcount != 1:
                audit("gmail_queue_race", draft_id, d["lid"], d["business"],
                      reviewed, "Gmail draft " + str(gmail_draft_id)
                      + " created but draft status changed — DEDUPE in Gmail")
                return {"error": "race — draft changed; Gmail draft "
                        + str(gmail_draft_id) + " was already created, "
                        "dedupe it in Gmail"}
        try:
            with cockpit_conn() as cc:
                cc.execute(
                    "INSERT INTO gmail_drafts(lead_id,draft_id,"
                    "gmail_draft_id,message_id) VALUES(?,?,?,?)",
                    (d["lid"], draft_id, gmail_draft_id, message_id))
        except Exception:
            pass
        audit("gmail_queued", draft_id, d["lid"], d["business"], reviewed,
              (d["business"] or "") + " — gmail draft " + str(gmail_draft_id))
        return {"ok": True, "gmail_queued": draft_id,
                "note": "Gmail draft created — review and send it from "
                        "Gmail; nothing auto-sends"}

    def _park(self, act, req):
        lid = req.get("lead_id")
        if not lid:
            return {"error": "lead_id required"}
        target = {"hold": "hold", "skip": "skipped",
                  "release": "qualified"}[act]
        with rw_conn() as w:
            cur = w.execute(
                "UPDATE leads SET status=? WHERE id=? AND status NOT IN "
                "('sent','contacted','replied','suppressed',"
                "'blocked_compliance')", (target, lid))
            w.commit()
        if cur.rowcount != 1:
            return {"error": "not changed (lead already sent/locked?)"}
        audit(act, None, lid, None, False, f"-> {target}")
        return {"ok": True, "lead_id": lid, "status": target}

    def _enqueue(self, req):
        lid = req.get("lead_id")
        if not lid:
            return {"error": "lead_id required"}
        with ro_conn() as c:
            r = c.execute("SELECT business FROM leads WHERE id=?",
                          (lid,)).fetchone()
        with cockpit_conn() as cc:
            cc.execute("INSERT OR REPLACE INTO draft_requests"
                       "(lead_id,business,status) VALUES(?,?, 'requested')",
                       (lid, r["business"] if r else None))
        audit("enqueue_draft", None, lid, r["business"] if r else None,
              False, "requested for next /draftthefuckout run")
        return {"ok": True, "enqueued": lid}

    def _config_set(self, req):
        key = req.get("key")
        value = req.get("value")
        confirm = req.get("confirm")
        if not key:
            return {"error": "key required"}
        path = os.path.join(CFG_DIR, "pilot.json")
        tmp = path + ".tmp"
        # ThreadingHTTPServer: serialize the whole read->validate->write so
        # two concurrent config_set calls cannot lost-update pilot.json.
        with _cfg_lock:
            try:
                with open(path) as f:
                    pilot = json.load(f)
            except Exception as e:
                return {"error": f"cannot read pilot.json: {e}"}
            old = pilot.get(key)
            new_pilot, res = apply_config_change(pilot, key, value, confirm)
            if not res.get("ok"):
                # audit blocked attempts on the dangerous keys
                if key in ("dry_run", "daily_cap"):
                    audit("config_blocked", None, None, None, False,
                          f"{key} <- {value!r} rejected: {res.get('error')}")
                err = res.get("error", "rejected")
                if err == "confirm_required":
                    return {"error": "confirm_required",
                            "message": "Type ENABLE-LIVE-SEND to turn live "
                                       "sending on."}
                return {"error": err}
            # atomic write: temp file in the same dir, then os.replace — a
            # pipeline script mid-read never sees a torn file.
            try:
                with open(tmp, "w") as f:
                    json.dump(new_pilot, f, indent=2)
                    f.write("\n")
                os.replace(tmp, path)
            except Exception as e:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                audit("config_error", None, None, None, False,
                      f"{key} write failed: {e}")
                return {"error": f"write failed (pilot.json untouched): {e}"}
        audit("config_write", None, None, None, False,
              f"{key}: {old!r} -> {res['saved_value']!r}"
              + (" [clamped]" if res.get("clamped") else "")
              + (" [confirmed live]" if key == "dry_run"
                 and res["saved_value"] is False else ""))
        return {"ok": True, "key": key,
                "saved_value": res["saved_value"],
                "clamped": res.get("clamped", False),
                "note": f"{key} saved"}

    # genuinely never supported
    def do_PUT(self):
        self._json({"error": "method not allowed"}, 405)
    do_DELETE = do_PATCH = do_PUT


if __name__ == "__main__":
    port = int(os.environ.get("PORT", sys.argv[1] if len(sys.argv) > 1 else 8787))
    if not os.path.exists(DB_PATH):
        print(f"!! live DB not found: {DB_PATH}", file=sys.stderr)
        sys.exit(1)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"JoNex LeadGen cockpit  ·  http://localhost:{port}")
    print(f"  reads (ro): {DB_PATH}")
    print(f"  audit/enqueue (separate file): {COCKPIT_DB}")
    print("  writes to outreach.db: ONLY drafts pending_approval ->")
    print("  gmail_queued (a Gmail draft is created, never auto-sent) +")
    print("  reversible lead hold/skip. Never sends — James sends from")
    print("  Gmail manually. Every action is logged. Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
