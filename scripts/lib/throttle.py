import random


def remaining_quota(sent_today: int, daily_cap: int) -> int:
    return max(0, daily_cap - sent_today)


def next_gap_seconds() -> int:
    """Randomised 4-12 min gap so sending looks human, never machine-cadenced."""
    return random.randint(240, 720)


def within_hours(hour: int, start: int, end: int) -> bool:
    return start <= hour < end
