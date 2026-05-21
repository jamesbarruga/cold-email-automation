import random
from datetime import datetime, timedelta

def _is_recent(ts: str, cooldown_days: int) -> bool:
    """ts is an ISO string or the literal 'now' (used in tests)."""
    if not ts:
        return False
    if ts == "now":
        return True
    try:
        dt = datetime.fromisoformat(ts.replace("Z", ""))
    except ValueError:
        return False
    return dt > datetime.now() - timedelta(days=cooldown_days)

def pick_location(pool: list[dict], scope: list[str], coverage: dict,
                  cooldown_days: int):
    """Pick one location by score = weight * recency * jitter.
    - scope: allowed country codes
    - coverage: {city: last_harvested_at_iso}
    - hard cooldown: a city harvested within cooldown_days is excluded
    Returns the chosen pool entry, or None if nothing eligible."""
    eligible = []
    for loc in pool:
        if loc["country"] not in scope:
            continue
        last = coverage.get(loc["city"])
        if _is_recent(last, cooldown_days):
            continue
        if not last:
            recency = 3.0
        else:
            try:
                age_days = (datetime.now()
                            - datetime.fromisoformat(last.replace("Z", ""))).days
            except ValueError:
                age_days = 999
            recency = min(3.0, 1.0 + age_days / cooldown_days)
        if recency <= 0:
            continue
        jitter = random.uniform(0.85, 1.15)
        score = loc["weight"] * recency * jitter
        eligible.append((score, loc))
    if not eligible:
        return None
    eligible.sort(key=lambda x: x[0], reverse=True)
    top = eligible[:3]
    return random.choices([l for _, l in top],
                          weights=[s for s, _ in top])[0]
