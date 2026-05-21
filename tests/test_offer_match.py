from scripts.lib.offer_match import match_offer

def test_misses_calls_gets_receptionist():
    assert match_offer("plumber", "24/7 emergency call-outs") == "AI Receptionist"

def test_sales_driven_gets_sales_rep():
    assert match_offer("real estate agency", "we chase leads daily") == "AI Sales Representative"

def test_ops_heavy_gets_agentic():
    assert match_offer("logistics company", "coordinating drivers and dispatch") == "Agentic AI"

def test_unknown_defaults_receptionist():
    assert match_offer("cafe", "") == "AI Receptionist"
