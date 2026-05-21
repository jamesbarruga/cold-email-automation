"""
scripts/draft_ping.py — morning Telegram ping after draft.py export.

Tells the operator the queue is ready and to run the draft step.
No inbound callback — the approve gate lives in the operator's session, and
WF4 only ever sends status='approved'. Zero cost, Bot API via notify.py.
"""

import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scripts.lib.notify import alert

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUEUE = ROOT / "data" / "draft_queue.json"


def main():
    n = 0
    if QUEUE.exists():
        try:
            n = len(json.loads(QUEUE.read_text()))
        except Exception:
            n = 0

    if n == 0:
        alert("Morning check: no new leads queued today. Nothing to draft.")
        print("draft_ping: 0 queued, sent ping")
        return

    alert(
        f"{n} lead(s) queued for today.\n\n"
        f"Run the draft step to write + approve. Nothing sends until you approve."
    )
    print(f"draft_ping: {n} queued, sent ping")


if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="draft_ping.py", retries=2, backoff=20)
