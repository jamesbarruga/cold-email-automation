import json, pathlib, sqlite3, sys, urllib.request, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")

def env(k):
    for l in (ROOT / ".env").read_text().splitlines():
        if l.startswith(k + "="):
            return l.split("=", 1)[1].strip()
    return ""

def main():
    con = sqlite3.connect(DB)
    g = lambda q: con.execute(q).fetchone()[0]
    sent = g("SELECT count(*) FROM sends WHERE date(sent_at)=date('now')")
    repl = g("SELECT count(*) FROM replies WHERE date(detected_at)=date('now')")
    blk  = g("SELECT count(*) FROM leads WHERE status='blocked_compliance'")
    pend = g("SELECT count(*) FROM drafts WHERE status='pending_approval'")
    con.close()
    txt = (f"JoNeX pilot - {sent} sent today, {repl} replies (in your inbox), "
           f"{pend} awaiting approval, {blk} compliance-blocked total.")
    tok, chat = env("TELEGRAM_BOT_TOKEN"), env("TELEGRAM_CHAT_ID")
    blocked = env("TELEGRAM_BLOCKED_CHAT_ID")
    # HARD GUARD: outreach must only ever reach James's PRIVATE chat.
    # Private chat ids are positive; every group/supergroup/channel id is
    # negative. Refuse the blocked group, any negative id, non-numeric, or empty.
    if (not chat or chat == blocked or chat.startswith("-")
            or not chat.lstrip("-").isdigit()):
        raise SystemExit(f"BLOCKED telegram target {chat!r}: refusing to send "
                         f"(must be the private @JamesB_Dev chat, never a group)")
    urllib.request.urlopen(urllib.request.Request(
        f"https://api.telegram.org/bot{tok}/sendMessage",
        data=urllib.parse.urlencode({"chat_id": chat, "text": txt}).encode()))
    print("report sent to private chat")

if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="report.py", retries=2, backoff=20)
