# Gmail via authenticated gws CLI (no App Password, no IMAP).
# Read-only reply detection. Never forwards or replies.
# If gws 401s, the operator runs `gws auth login` to refresh.
import json, pathlib, sqlite3, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")

def main():
    con = sqlite3.connect(DB)
    addrs = {e for (e,) in con.execute(
        "SELECT email FROM leads WHERE status='contacted' AND email!=''")}
    if not addrs:
        print("no contacted leads to scan"); return
    found = 0
    for a in addrs:
        try:
            result = subprocess.run(
                ["gws", "gmail", "+triage",
                 "--query", f"from:{a}",
                 "--max", "1",
                 "--format", "json"],
                capture_output=True, text=True, timeout=60
            )
            if result.returncode != 0:
                print(f"[reply_scan] gws error for {a}: {result.stderr.strip()}", file=sys.stderr)
                continue
            data = json.loads(result.stdout) if result.stdout.strip() else []
            if data:
                row = con.execute("SELECT id FROM leads WHERE email=?", (a,)).fetchone()
                if row:
                    con.execute("INSERT INTO replies(lead_id) VALUES(?)", (row[0],))
                    # Honour opt-out immediately. The email tells them to
                    # reply "stop"; if they did, suppress the address so the
                    # worker never contacts it again. Conservative match.
                    txt = json.dumps(data).lower()
                    OPTOUT = ('unsubscribe', 'remove me', 'opt out', 'opt-out',
                              'do not contact', "don't contact", 'no thanks',
                              'take me off', 'stop contacting')
                    stop_word = (data and isinstance(data, list)
                                 and str(data[0].get("subject", "")).strip().lower() == "stop")
                    opted_out = stop_word or any(k in txt for k in OPTOUT)
                    if opted_out:
                        con.execute(
                            "INSERT INTO suppression(email,reason) VALUES(?,?)",
                            (a, "opt-out reply (auto-suppressed by reply_scan)"))
                        con.execute(
                            "UPDATE leads SET status='suppressed' WHERE id=?",
                            (row[0],))
                        print(f"[reply_scan] OPT-OUT honoured -> suppressed {a}")
                    else:
                        con.execute(
                            "UPDATE leads SET status='replied' WHERE id=?",
                            (row[0],))
                    found += 1
        except Exception as exc:
            print(f"[reply_scan] skipping {a}: {exc}", file=sys.stderr)
    con.commit(); con.close()
    print(f"reply scan: {found} replies flagged (James-only, not forwarded)")

if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="reply_scan.py", retries=2, backoff=30)
