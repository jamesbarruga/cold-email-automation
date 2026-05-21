from scripts.lib.throttle import remaining_quota, next_gap_seconds, within_hours


def test_quota_caps_at_daily_cap():
    assert remaining_quota(sent_today=0, daily_cap=6) == 6
    assert remaining_quota(sent_today=6, daily_cap=6) == 0
    assert remaining_quota(sent_today=9, daily_cap=6) == 0


def test_gap_is_human_range():
    for _ in range(50):
        g = next_gap_seconds()
        assert 240 <= g <= 720


def test_within_hours():
    assert within_hours(10, 9, 16) is True
    assert within_hours(8, 9, 16) is False
    assert within_hours(16, 9, 16) is False
