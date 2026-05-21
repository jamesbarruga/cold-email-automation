"""
scripts/draft.py — export/import handoff for an in-session copywriting step.

No outbound API calls.

Usage:
  python3 scripts/draft.py export
      Reads qualified leads, writes data/draft_queue.json, sets status=awaiting_draft.

  python3 scripts/draft.py import
      Reads data/draft_drafts.json (written by the operator's drafting step),
      finalises each body, inserts into drafts, sets leads status=drafted.

Handoff pattern:
  1. python3 scripts/draft.py export
  2. Open data/draft_queue.json — write data/draft_drafts.json as a list of
     {lead_id, subject, body} using whatever drafting workflow you prefer.
  3. python3 scripts/draft.py import
  4. Review drafts in the Telegram approve gate (WF3) as usual.
"""

import json, os, pathlib, sqlite3, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.lib.emailtext import build_prompt, finalize

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Honour OUTREACH_DB env var for tests; else use default path.
_db_env = os.environ.get("OUTREACH_DB", "")
DB = pathlib.Path(_db_env) if _db_env else ROOT / "data" / "outreach.db"
CFG = json.loads((ROOT / "config" / "pilot.json").read_text())

QUEUE_FILE = ROOT / "data" / "draft_queue.json"
DRAFTS_FILE = ROOT / "data" / "draft_drafts.json"


def cmd_export():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    # 'qualified'      = freshly qualified, never exported.
    # 'awaiting_draft' = exported by a PRIOR run whose draft session died
    #                    before import (import promotes drafted leads to
    #                    'drafted', so this status only ever means stranded).
    # Re-picking awaiting_draft is idempotent and self-heals that gap so a
    # crashed/cleared draft session never strands leads forever.
    rows = con.execute(
        "SELECT * FROM leads WHERE status IN ('qualified','awaiting_draft')"
    ).fetchall()
    queue = []
    for r in rows:
        prompt = build_prompt(
            r["business"], r["niche"],
            r["suburb"] or "", r["hook"] or "", r["offer"]
        )
        queue.append({
            "lead_id": r["id"],
            "business": r["business"],
            "niche": r["niche"],
            "suburb": r["suburb"] or "",
            "offer": r["offer"],
            "hook": r["hook"] or "",
            "prompt": prompt,
        })
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE_FILE.write_text(json.dumps(queue, indent=2))
    ids = [r["id"] for r in rows]
    if ids:
        con.execute(
            f"UPDATE leads SET status='awaiting_draft' WHERE id IN ({','.join('?' * len(ids))})",
            ids
        )
    con.commit()
    con.close()
    n = len(queue)
    print(
        f"export: {n} leads -> data/draft_queue.json (now awaiting_draft). "
        f"Write data/draft_drafts.json next, then run import."
    )


def cmd_import():
    if not DRAFTS_FILE.exists():
        print(f"import: data/draft_drafts.json not found — nothing to import.", file=sys.stderr)
        sys.exit(1)

    drafts = json.loads(DRAFTS_FILE.read_text())
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row

    # Build map of lead_id -> draft entry.
    draft_map = {int(d["lead_id"]): d for d in drafts}

    # Find leads still awaiting_draft so we can warn on misses.
    awaiting = {
        r["id"]
        for r in con.execute(
            "SELECT id FROM leads WHERE status='awaiting_draft'"
        ).fetchall()
    }

    made = 0
    for lead_id, d in draft_map.items():
        body2 = finalize(d["body"], CFG["booking_link"], CFG["sender_name"])
        con.execute(
            "INSERT INTO drafts(lead_id, subject, body, status) VALUES(?, ?, ?, 'pending_approval')",
            (lead_id, d["subject"], body2),
        )
        con.execute(
            "UPDATE leads SET status='drafted' WHERE id=?",
            (lead_id,),
        )
        awaiting.discard(lead_id)
        made += 1

    con.commit()
    con.close()

    still_waiting = len(awaiting)
    print(
        f"import: {made} drafts created (pending_approval), "
        f"{still_waiting} still awaiting (no draft written)"
    )
    if still_waiting:
        print(
            f"  WARNING: {still_waiting} lead(s) still in awaiting_draft — "
            f"write their drafts and re-run import.",
            file=sys.stderr,
        )


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("export", "import"):
        print(
            "Usage:\n"
            "  python3 scripts/draft.py export   # queue qualified leads for drafting\n"
            "  python3 scripts/draft.py import   # load operator-written drafts into DB",
            file=sys.stderr,
        )
        sys.exit(2)

    if sys.argv[1] == "export":
        cmd_export()
    else:
        cmd_import()


if __name__ == "__main__":
    sys.exit(main())
