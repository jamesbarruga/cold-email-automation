from scripts.lib.location import pick_location

POOL = [
    {"city": "Sydney", "country": "AU", "weight": 3},
    {"city": "Auckland", "country": "NZ", "weight": 3},
    {"city": "Nelson", "country": "NZ", "weight": 1},
]

def test_respects_scope_countries():
    picks = {pick_location(POOL, scope=["AU"], coverage={}, cooldown_days=14)["city"]
             for _ in range(20)}
    assert picks == {"Sydney"}

def test_cooldown_excludes_recent():
    cov = {"Sydney": "now"}
    assert pick_location(POOL, scope=["AU"], coverage=cov, cooldown_days=14) is None

def test_rotation_not_single_spot():
    seen = {pick_location(POOL, scope=["AU", "NZ"], coverage={}, cooldown_days=14)["city"]
            for _ in range(100)}
    assert len(seen) >= 2

def test_returns_none_when_pool_empty():
    assert pick_location([], scope=["AU"], coverage={}, cooldown_days=14) is None
