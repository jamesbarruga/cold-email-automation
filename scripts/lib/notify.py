import json, pathlib, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _env(k: str) -> str:
    env_file = ROOT / ".env"
    if not env_file.exists():
        return ""
    for line in env_file.read_text().splitlines():
        if line.startswith(k + "="):
            return line.split("=", 1)[1].strip()
    return ""


def alert(msg: str) -> bool:
    """Send a Telegram alert to the configured private chat. Same safety guard as report.py."""
    token = _env("TELEGRAM_BOT_TOKEN")
    chat = _env("TELEGRAM_CHAT_ID")
    blocked = _env("TELEGRAM_BLOCKED_CHAT_ID") or ""

    if not token or not chat:
        print("[notify] missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID", file=sys.stderr)
        return False

    if (not chat or chat == blocked or chat.startswith("-")
            or not chat.lstrip("-").isdigit()):
        print(f"[notify] BLOCKED telegram target {chat!r}: refusing alert", file=sys.stderr)
        return False

    text = f"JoNeX Outreach\n\n{msg}"
    payload = json.dumps({"chat_id": chat, "text": text}).encode()
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        req = urllib.request.Request(
            url, data=payload,
            headers={"Content-Type": "application/json"}
        )
        urllib.request.urlopen(req, timeout=10)
        return True
    except Exception as e:
        print(f"[notify] Telegram send failed: {e}", file=sys.stderr)
        return False
