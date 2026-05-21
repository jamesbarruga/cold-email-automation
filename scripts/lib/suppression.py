def is_suppressed(email: str, domain: str, suppression: list[dict]) -> bool:
    """True if this lead must not be contacted: explicit email opt-out or
    a domain already touched/blocked."""
    e = (email or "").lower().strip()
    d = (domain or "").lower().strip()
    for row in suppression:
        re_ = (row.get("email") or "").lower().strip()
        rd_ = (row.get("domain") or "").lower().strip()
        if e and re_ and e == re_:
            return True
        if d and rd_ and d == rd_:
            return True
    return False
