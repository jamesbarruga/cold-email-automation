from scripts.lib.emailtext import build_prompt, finalize

def test_prompt_includes_business_and_offer():
    p = build_prompt(business="Joe Plumbing", niche="plumber", suburb="Bulimba",
                      hook="24/7 emergency", offer="AI Receptionist")
    assert "Joe Plumbing" in p and "AI Receptionist" in p and "plumber" in p
    assert "120 words" in p and "one link" in p.lower()

def test_finalize_injects_link_and_unsub():
    body = finalize("Hi there.\n\n{{booking_link}}", "https://jonex.site/#book", "James")
    assert "https://jonex.site/#book" in body
    assert "stop" in body.lower()
    assert "{{" not in body
    assert "James" in body
