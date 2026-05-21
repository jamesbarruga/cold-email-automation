"""
enrich_emails.py — backfill missing emails on existing leads.

Re-runnable. Deep-crawls each website (email_finder) for any lead that has a
website but no email and isn't already contacted/blocked. Updates email +
reason in place. Safe to run any time; n8n can call it after harvest too.

    python3 scripts/enrich_emails.py            # all eligible no-email leads
    python3 scripts/enrich_emails.py --max 10   # cap for a quick run
"""

import pathlib, sqlite3, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.lib.email_finder import find_email

ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")

# never re-touch leads that already moved past the top of the funnel
SKIP_STATUS = ("contacted", "blocked_compliance", "suppressed")


def main():
    cap = None
    if "--max" in sys.argv:
        try:
            cap = int(sys.argv[sys.argv.index("--max") + 1])
        except (IndexError, ValueError):
            print("usage: enrich_emails.py [--max N]", file=sys.stderr)
            sys.exit(1)

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    q = (
        "SELECT id, business, website FROM leads "
        "WHERE (email IS NULL OR email='') "
        "AND website IS NOT NULL AND website!='' "
        f"AND status NOT IN ({','.join('?' * len(SKIP_STATUS))}) "
        "ORDER BY id"
    )
    rows = con.execute(q, SKIP_STATUS).fetchall()
    if cap:
        rows = rows[:cap]

    found = forms = nothing = 0
    for r in rows:
        res = find_email(r["website"])
        if res["email"]:
            con.execute(
                "UPDATE leads SET email=?, reason='' WHERE id=?",
                (res["email"], r["id"]),
            )
            found += 1
            print(f"  + {r['business']}: {res['email']} ({res['source']})")
        elif res["contact_form_only"]:
            con.execute(
                "UPDATE leads SET reason='contact_form_only' WHERE id=?",
                (r["id"],),
            )
            forms += 1
            print(f"  ~ {r['business']}: contact form only (no email)")
        else:
            con.execute(
                "UPDATE leads SET reason='no_email_found' WHERE id=?",
                (r["id"],),
            )
            nothing += 1
            print(f"  - {r['business']}: nothing found")
        con.commit()

    con.close()
    print(
        f"enrich done: {len(rows)} scanned -> {found} emails found, "
        f"{forms} contact-form-only, {nothing} dry"
    )


if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="enrich_emails.py", retries=1, backoff=30)
