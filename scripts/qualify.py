import pathlib, sqlite3, sys
from urllib.parse import urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.lib.compliance import is_blocked
from scripts.lib.offer_match import match_offer
from scripts.lib.suppression import is_suppressed

import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB")
      else pathlib.Path(__file__).resolve().parents[1] / "data" / "outreach.db")

def main():
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    supp = [dict(r) for r in con.execute("SELECT email,domain FROM suppression")]
    rows = con.execute("SELECT * FROM leads WHERE status='new'").fetchall()
    q = b = s = ne = 0
    for r in rows:
        domain = urlparse(r["website"]).netloc if r["website"] else ""
        if is_suppressed(r["email"], domain, supp):
            con.execute("UPDATE leads SET status='suppressed' WHERE id=?", (r["id"],)); s += 1; continue
        blocked, reason = is_blocked(
            r["business"], r["niche"], r["hook"] or "", r["website"] or ""
        )
        if blocked:
            con.execute("UPDATE leads SET status='blocked_compliance', reason=? WHERE id=?",
                        (reason, r["id"])); b += 1; continue
        if not (r["email"] or "").strip():
            # passed compliance+suppression but unreachable by email — park it,
            # don't waste a draft. enrich_emails already ran in the chain.
            con.execute(
                "UPDATE leads SET status='no_email' WHERE id=?", (r["id"],)
            ); ne += 1; continue
        offer = match_offer(r["niche"], r["hook"] or "")
        con.execute("UPDATE leads SET status='qualified', offer=? WHERE id=?",
                    (offer, r["id"])); q += 1
    con.commit(); con.close()
    print(f"qualify done: {q} qualified, {b} blocked_compliance, "
          f"{s} suppressed, {ne} no_email")

if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="qualify.py", retries=2, backoff=15)
