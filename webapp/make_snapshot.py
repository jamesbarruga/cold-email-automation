"""
webapp/make_snapshot.py — READ-ONLY export of the live data for UI design.

Run:  python3 webapp/make_snapshot.py
Writes webapp/snapshot.json: every lead with its latest draft + send +
reply state, exactly the shape the web app should render. This file is
SAFE to prototype against (static, no DB connection from the UI needed)
and this script never writes to the database.
"""
import json
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "outreach.db"
OUT = pathlib.Path(__file__).resolve().parent / "snapshot.json"


def main():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)  # read-only handle
    con.row_factory = sqlite3.Row
    leads = []
    for l in con.execute("SELECT * FROM leads ORDER BY id"):
        d = con.execute(
            "SELECT subject,body,status FROM drafts WHERE lead_id=? "
            "ORDER BY id DESC LIMIT 1", (l["id"],)).fetchone()
        s = con.execute(
            "SELECT sent_at FROM sends WHERE lead_id=? AND dry_run=0 "
            "ORDER BY sent_at DESC LIMIT 1", (l["id"],)).fetchone()
        leads.append({
            "id": l["id"],
            "business": l["business"],
            "city": l["suburb"],
            "niche": l["niche"],
            "website": l["website"],
            "phone": l["phone"],
            "email": l["email"],
            "status": l["status"],
            "reason": l["reason"],
            "remark": l["remark"] if "remark" in l.keys() else "",
            "hook": l["hook"],
            "harvested": (l["created_at"] or "")[:16],
            "draft_subject": d["subject"] if d else "",
            "draft_body": d["body"] if d else "",
            "draft_status": d["status"] if d else "",
            "sent_at": s["sent_at"] if s else "",
        })
    con.close()
    counts = {}
    for x in leads:
        counts[x["status"]] = counts.get(x["status"], 0) + 1
    OUT.write_text(json.dumps(
        {"generated_from": "live db (read-only)",
         "lead_count": len(leads),
         "status_counts": counts,
         "leads": leads}, indent=2))
    print(f"snapshot: {len(leads)} leads -> {OUT}  counts={counts}")


if __name__ == "__main__":
    main()
