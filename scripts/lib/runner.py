import sys, time
from scripts.lib.notify import alert


def guarded(fn, label: str, retries: int = 2, backoff: int = 30):
    """
    Run fn() with automatic retry. If all attempts fail, alert James via Telegram.

    - SystemExit is never retried (intentional exits like "cooldown skip").
    - retries=0 means one attempt only, alert on failure.
    - backoff is seconds between attempts.
    """
    last_exc = None
    attempts = retries + 1

    for attempt in range(attempts):
        try:
            fn()
            return
        except SystemExit:
            raise
        except Exception as exc:
            last_exc = exc
            remaining = attempts - attempt - 1
            if remaining > 0:
                print(
                    f"[{label}] error (attempt {attempt + 1}/{attempts}): {exc} "
                    f"— retrying in {backoff}s",
                    file=sys.stderr,
                )
                time.sleep(backoff)
            else:
                print(
                    f"[{label}] failed after {attempts} attempt(s): {exc}",
                    file=sys.stderr,
                )

    alert(
        f"ERROR: {label} failed after {attempts} attempt(s).\n\n"
        f"{type(last_exc).__name__}: {last_exc}\n\n"
        f"Fix required — automation paused until resolved."
    )
    sys.exit(1)
