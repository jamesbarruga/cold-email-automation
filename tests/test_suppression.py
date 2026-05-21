from scripts.lib.suppression import is_suppressed

def test_unsubscribed_email_suppressed():
    supp = [{"email": "a@x.com", "domain": None}]
    assert is_suppressed("a@x.com", "x.com", supp) is True

def test_seen_domain_suppressed():
    supp = [{"email": None, "domain": "x.com"}]
    assert is_suppressed("new@x.com", "x.com", supp) is True

def test_fresh_lead_not_suppressed():
    assert is_suppressed("fresh@y.com", "y.com", []) is False
