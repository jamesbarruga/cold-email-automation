SALES_HINTS = ("lead", "sales", "prospect", "agent", "broker", "real estate", "dealership")
OPS_HINTS = ("dispatch", "coordinat", "logistics", "fleet", "schedul", "operations", "drivers")

def match_offer(niche: str, hook: str) -> str:
    """Map a business to exactly one jonex.site offer. Receptionist is the
    proven default (the thing that demonstrably works)."""
    hay = f"{niche} {hook}".lower()
    if any(h in hay for h in SALES_HINTS):
        return "AI Sales Representative"
    if any(h in hay for h in OPS_HINTS):
        return "Agentic AI"
    return "AI Receptionist"
