from scripts.lib.compliance import is_blocked

def test_medical_blocked():
    ok, reason = is_blocked("Brisbane Family Dental Clinic", "dentist")
    assert ok is True and "health" in reason

def test_physio_blocked():
    ok, _ = is_blocked("Northside Physiotherapy", "physiotherapy")
    assert ok is True

def test_plumber_allowed():
    ok, reason = is_blocked("Joe's Emergency Plumbing", "plumber")
    assert ok is False and reason == ""

def test_law_firm_blocked():
    ok, _ = is_blocked("Smith & Co Lawyers", "legal")
    assert ok is True

def test_health_hidden_in_hook_blocked():
    # generic name, plumber niche, but the scraped hook reveals it's health
    ok, reason = is_blocked(
        "Body D-Tox", "plumber",
        hook="A Complete Health & Wellness Sanctuary"
    )
    assert ok is True and "health" in reason

def test_health_hidden_in_domain_blocked():
    ok, _ = is_blocked(
        "Northside Group", "plumber",
        website="https://www.northsidephysio.com.au"
    )
    assert ok is True

def test_clean_plumber_with_hook_allowed():
    ok, reason = is_blocked(
        "Joe's Plumbing", "plumber",
        hook="24/7 emergency blocked drains", website="https://joesplumbing.com.au"
    )
    assert ok is False and reason == ""
