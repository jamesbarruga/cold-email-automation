#!/usr/bin/env python3
"""Daily Telegram nudge — one line so James knows to open the cockpit.

Errors are already alerted via runner.guarded()/notify on any failure
("grab laptop"). This is the SECOND, friendly daily ping he asked for:
"N drafts waiting". Run once each morning (the scheduled drafting routine
calls this at the end, or cron).
"""
import os, pathlib, sqlite3, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DB = pathlib.Path(os.environ.get("OUTREACH_DB") or ROOT / "data" / "outreach.db")
COCKPIT = DB.parent / "cockpit.db"


def main():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    pend = c.execute("SELECT COUNT(*) FROM drafts WHERE status='pending_approval'").fetchone()[0]
    appr = c.execute("SELECT COUNT(*) FROM drafts WHERE status='approved'").fetchone()[0]
    qual_nodraft = c.execute(
        "SELECT COUNT(*) FROM leads l WHERE l.status='qualified' "
        "AND NOT EXISTS (SELECT 1 FROM drafts d WHERE d.lead_id=l.id)"
    ).fetchone()[0]
    c.close()

    enq = 0
    if COCKPIT.exists():
        cc = sqlite3.connect(f"file:{COCKPIT}?mode=ro", uri=True)
        try:
            enq = cc.execute(
                "SELECT COUNT(*) FROM draft_requests WHERE status='requested'"
            ).fetchone()[0]
        except Exception:
            pass
        cc.close()

    if pend == 0 and enq == 0 and qual_nodraft == 0:
        msg = ("JoNeX cockpit · nothing waiting. Queue clear, "
               f"{appr} approved drafts in the drip. Nothing to do.")
    else:
        msg = ("JoNeX cockpit · good morning.\n"
               f"• {pend} draft(s) waiting to approve\n"
               f"• {appr} approved & queued for today\n"
               f"• {qual_nodraft} qualified leads with no draft"
               + (f" ({enq} you flagged for drafting)" if enq else "")
               + "\nOpen the cockpit when you can.")

    from scripts.lib.notify import alert
    ok = alert(msg)
    print("nudge sent" if ok else "nudge NOT sent", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
