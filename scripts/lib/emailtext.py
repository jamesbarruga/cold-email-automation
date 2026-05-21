import json
import pathlib

UNSUB = 'Not relevant? Reply "stop" and you won\'t hear from me again.'

_COUNTRY_NAMES = {"AU": "Australia", "NZ": "New Zealand"}
# Safe generic for an AU/NZ-only pilot if a city isn't in the config — never
# asserts the wrong country (the old hardcoded "Australia" mislabelled every
# NZ lead).
_FALLBACK_COUNTRY = "Australia or New Zealand"
_LOCATIONS = pathlib.Path(__file__).resolve().parents[2] / "config" / "locations.json"


def country_for_city(city: str) -> str:
    """Resolve a city/suburb to its country name via config/locations.json.

    Returns the safe AU/NZ-generic fallback for anything unmatched so copy is
    never wrong about which country the business is in.
    """
    try:
        rows = json.loads(_LOCATIONS.read_text())
    except Exception:
        return _FALLBACK_COUNTRY
    target = (city or "").strip().lower()
    for r in rows:
        if r.get("city", "").strip().lower() == target:
            return _COUNTRY_NAMES.get(r.get("country", ""), _FALLBACK_COUNTRY)
    return _FALLBACK_COUNTRY


def country_code_for_city(city: str) -> str:
    """Compact AU/NZ code for a city (for the tracker sheet). '' if unknown."""
    try:
        rows = json.loads(_LOCATIONS.read_text())
    except Exception:
        return ""
    target = (city or "").strip().lower()
    for r in rows:
        if r.get("city", "").strip().lower() == target:
            return r.get("country", "")
    return ""


def build_prompt(business: str, niche: str, suburb: str, hook: str, offer: str) -> str:
    country = country_for_city(suburb)
    return f"""Write a cold email to a {niche} business called "{business}" in {suburb}, {country}.
The ONE thing we offer them: {offer} (from jonex.site).
Their site hook we noticed: "{hook}".

Hard rules:
- Plain text, no markdown, no images, exactly one link placeholder {{{{booking_link}}}}
- Under 120 words
- Written for a {niche} specifically: name the trade and the exact money-losing
  pain that trade has, in their language. Not generic.
- Value-led, soft. End with a low-pressure CTA to a free 15-min walkthrough.
- Do NOT include a signature or unsubscribe line (added later).
- Output: first line "Subject: ..." then a blank line then the body."""

def finalize(body: str, booking_link: str, sender_name: str) -> str:
    body = body.replace("{{booking_link}}", booking_link)
    if booking_link not in body:
        body = body.rstrip() + f"\n\nWorth a look: {booking_link}"
    return f"{body.rstrip()}\n\n{UNSUB}\n\n{sender_name}"
