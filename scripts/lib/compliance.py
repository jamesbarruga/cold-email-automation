# term -> category. Reason carries the category word so callers can tell
# WHY a vertical is blocked. Conservative gate. NOT legal advice.
# AU Privacy Act 1988 + APPs + My Health Records; NZ Privacy Act 2020 +
# Health Information Privacy Code. JoNeX holds none of these obligations,
# so health/medical/allied-health and legal-sensitive verticals are skipped.
BLOCK_TERMS = {
    "dental": "health", "dentist": "health", "doctor": "health",
    "medical": "health", "clinic": "health", "physio": "health",
    "physiotherapy": "health", "chiro": "health", "psycholog": "health",
    "counsel": "health", "therapy": "health", "health": "health",
    "hospital": "health", "pharmac": "health", "aged care": "health",
    "disability": "health", "ndis": "health", "mental": "health",
    "nurse": "health", "gp ": "health", "surgery": "health",
    "lawyer": "legal", "legal": "legal", "solicitor": "legal",
    "law firm": "legal", "accountant financial advice": "legal",
}

def is_blocked(business: str, niche: str,
               hook: str = "", website: str = "") -> tuple[bool, str]:
    """Conservative regulated-vertical gate.

    Checks the business name, niche, the scraped site hook, AND the website
    domain — a generic-named business often only reveals it's health/legal in
    its tagline or domain (e.g. 'Body D-Tox' / 'A Complete Health & Wellness
    Sanctuary'). Missing the hook is how a health lead slipped through before.
    """
    hay = f"{business} {niche} {hook} {website}".lower()
    for term, category in BLOCK_TERMS.items():
        if term in hay:
            return True, (f"blocked_compliance: '{term.strip()}' "
                          f"({category} regulated/sensitive vertical)")
    return False, ""
