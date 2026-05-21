import importlib.util, os, copy

SPEC = os.path.join(os.path.dirname(__file__), "..", "webapp", "app", "server.py")
_s = importlib.util.spec_from_file_location("cockpit_server", SPEC)
srv = importlib.util.module_from_spec(_s)
_s.loader.exec_module(srv)

BASE = {
    "target_niche": "plumber", "scope_countries": ["AU", "NZ"],
    "location_cooldown_days": 14, "daily_cap": 6, "harvest_cap": 30,
    "booking_link": "https://jonex.site/#book", "sender_name": "James",
    "dry_run": False,
    "business_hours": {"tz": "Australia/Brisbane", "start": 9, "end": 16},
    "followup_days": [3, 7],
}


def apply(key, value, confirm=None):
    return srv.apply_config_change(copy.deepcopy(BASE), key, value, confirm)


def test_simple_string_write():
    new, res = apply("sender_name", "Jamie")
    assert res["ok"] is True
    assert new["sender_name"] == "Jamie"
    assert res["saved_value"] == "Jamie"


def test_daily_cap_clamped_to_8():
    new, res = apply("daily_cap", 40)
    assert res["ok"] is True
    assert new["daily_cap"] == 8
    assert res["clamped"] is True
    assert res["saved_value"] == 8


def test_daily_cap_under_8_not_clamped():
    new, res = apply("daily_cap", 5)
    assert new["daily_cap"] == 5
    assert res.get("clamped", False) is False


def test_daily_cap_rejects_non_int():
    new, res = apply("daily_cap", "lots")
    assert res["ok"] is False
    assert new == BASE


def test_unknown_key_rejected():
    new, res = apply("delete_everything", True)
    assert res["ok"] is False
    assert "key" in res["error"].lower()
    assert new == BASE


def test_dry_run_to_live_needs_confirm():
    # dry_run False -> ... already False; going to live means setting False,
    # but the dangerous move is False (live) when currently True OR keeping
    # live. The gate: any write that RESULTS in dry_run False requires the
    # confirm phrase.
    new, res = apply("dry_run", False)
    assert res["ok"] is False
    assert res["error"] == "confirm_required"
    assert new["dry_run"] is False  # unchanged


def test_dry_run_to_live_with_confirm():
    new, res = apply("dry_run", False, confirm="ENABLE-LIVE-SEND")
    assert res["ok"] is True
    assert new["dry_run"] is False


def test_dry_run_to_safe_no_confirm():
    new, res = apply("dry_run", True)  # -> dry/safe
    assert res["ok"] is True
    assert new["dry_run"] is True


def test_scope_countries_subset_only():
    new, res = apply("scope_countries", ["AU", "US"])
    assert res["ok"] is False
    new2, res2 = apply("scope_countries", ["AU"])
    assert res2["ok"] is True
    assert new2["scope_countries"] == ["AU"]


def test_followup_days_positive_ints():
    new, res = apply("followup_days", [3, 7, 14])
    assert res["ok"] is True
    assert new["followup_days"] == [3, 7, 14]
    bad, rb = apply("followup_days", [0, -2])
    assert rb["ok"] is False


def test_business_hours_object_validated():
    new, res = apply("business_hours",
                      {"tz": "Australia/Brisbane", "start": 8, "end": 17})
    assert res["ok"] is True
    assert new["business_hours"]["start"] == 8
    bad, rb = apply("business_hours", {"tz": "X", "start": 30, "end": 9})
    assert rb["ok"] is False


def test_daily_cap_rejects_bool():
    new, res = apply("daily_cap", True)
    assert res["ok"] is False
    assert new == BASE


def test_followup_days_rejects_bool():
    new, res = apply("followup_days", [True, 7])
    assert res["ok"] is False


def test_harvest_cap_rejects_bool():
    new, res = apply("harvest_cap", True)
    assert res["ok"] is False
    assert new == BASE
