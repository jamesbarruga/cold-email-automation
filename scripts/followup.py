import json, pathlib, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")
CFG = json.loads((ROOT / "config" / "pilot.json").read_text())

def main():
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    max_followups = len(CFG["followup_days"])
    made = 0
    for d in CFG["followup_days"]:
        rows = con.execute("""SELECT l.id lid,l.business FROM leads l
          WHERE l.status='contacted'
          AND (SELECT count(*) FROM replies r WHERE r.lead_id=l.id)=0
          AND (SELECT count(*) FROM sends s WHERE s.lead_id=l.id)>=1
          AND (SELECT max(date(sent_at)) FROM sends s WHERE s.lead_id=l.id)
              <= date('now', ?)""", (f'-{d} day',)).fetchall()
        for r in rows:
            # hard cap: never queue more than len(followup_days) follow-up drafts per lead
            existing = con.execute(
                "SELECT count(*) FROM drafts WHERE lead_id=? AND subject='following up'",
                (r["lid"],)).fetchone()[0]
            if existing >= max_followups:
                continue
            body = (f"Hi - just floating this back up in case it got buried. "
                    f"Same offer for {r['business']}, no pressure: {CFG['booking_link']}\n\n"
                    f'Reply "stop" to end here.\n\n{CFG["sender_name"]}')
            con.execute("INSERT INTO drafts(lead_id,subject,body,status) "
                        "VALUES(?,?,?, 'approved')",
                        (r["lid"], "following up", body))
            # NOTE: do NOT insert into sends here — send.py is the single writer for sends.
            # The approved draft above will be picked up by send.py, which records the
            # sends row (kind='initial'). This prevents double-counting the daily quota.
            made += 1
    con.commit(); con.close()
    print(f"followup: {made} bumps queued (max {max_followups}/lead, auto-skip on reply)")

if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="followup.py", retries=2, backoff=15)
