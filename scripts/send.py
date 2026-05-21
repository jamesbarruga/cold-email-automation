# Gmail via authenticated gws CLI (no App Password).
# If a live send fails with an auth error, the operator runs `gws auth login`
# Do NOT attempt interactive auth from this script.
import json, pathlib, sqlite3, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.lib.throttle import remaining_quota, next_gap_seconds, within_hours
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")
CFG = json.loads((ROOT / "config" / "pilot.json").read_text())


def _sheet(cmd):
    """Best-effort sheet sync. NEVER raises — the sheet is the dashboard, the
    send is the engine; a Sheets/network hiccup must not stop or fail a send."""
    try:
        subprocess.run(["python3", str(ROOT / "scripts" / "sheet_sync.py"), cmd],
                        capture_output=True, text=True, timeout=90, cwd=str(ROOT))
    except Exception as e:
        print(f"[sheet] {cmd} skipped (non-fatal): {e}")


def main():
    bh = CFG["business_hours"]
    hour = datetime.now(ZoneInfo(bh["tz"])).hour
    smoke = bool(_os.environ.get("JONEX_SMOKE"))
    if not smoke and not within_hours(hour, bh["start"], bh["end"]):
        print(f"outside business hours ({hour}h {bh['tz']}); skip"); return
    # smoke runs are dry + scratch-DB, so the hours gate is bypassed only to
    # exercise the send mechanics deterministically — never a real send.
    # Honor any skip/hold/release you typed in the sheet BEFORE selecting what
    # to send. pull is hard-whitelisted (can only stop/park, never send).
    _sheet("pull")
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    sent_today = con.execute(
        "SELECT count(*) c FROM sends WHERE date(sent_at)=date('now')").fetchone()["c"]
    quota = remaining_quota(sent_today, CFG["daily_cap"])
    rows = con.execute("""SELECT d.id did,d.subject,d.body,l.id lid,l.email
        FROM drafts d JOIN leads l ON l.id=d.lead_id
        WHERE d.status='approved' AND l.email!='' LIMIT ?""", (quota,)).fetchall()
    dry = bool(CFG["dry_run"])
    for r in rows:
        if dry:
            print(f"[DRY] would send to {r['email']}: {r['subject']}")
        else:
            result = subprocess.run(
                ["gws", "gmail", "+send",
                 "--to", r["email"],
                 "--subject", r["subject"],
                 "--body", r["body"],
                 "--format", "json"],
                capture_output=True, text=True, timeout=60
            )
            if result.returncode != 0:
                err = result.stderr.strip() or result.stdout.strip()
                raise RuntimeError(f"gws send failed for {r['email']}: {err}")
        con.execute("INSERT INTO sends(lead_id,draft_id,kind,dry_run) VALUES(?,?, 'initial',?)",
                    (r["lid"], r["did"], 1 if dry else 0))
        con.execute("UPDATE drafts SET status='sent' WHERE id=?", (r["did"],))
        con.execute("UPDATE leads SET status='contacted' WHERE id=?", (r["lid"],))
        con.commit()
        if not dry and r != rows[-1]:
            time.sleep(next_gap_seconds())
    con.close()
    # Reflect new SentAt / status back to the sheet so it stays truthful.
    _sheet("push")
    print(f"send done: {len(rows)} ({'DRY' if dry else 'LIVE'}), quota was {quota}")

if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="send.py", retries=0)
