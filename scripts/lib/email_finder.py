"""
email_finder.py — free local equivalent of Firecrawl's email step.

Google Maps never gives the email. It's on the business website, and rarely
on the homepage — usually a /contact page, a mailto: link, JSON-LD, or
obfuscated. This deep-crawls a site (homepage + contact-ish pages), pulls the
email from every place it can hide, and falls back to "contact form only".

Pure Playwright, headless, $0, no SaaS. Importable + runnable.

    from scripts.lib.email_finder import find_email
    result = find_email("https://example.com.au")
    # {"email": "...", "source": "...", "page": "...",
    #  "contact_form_only": bool, "pages_checked": [...]}
"""

import re, sys
from urllib.parse import urljoin, urlparse

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")

# Local parts / domains that are never a real business contact
JUNK_SUBSTR = (
    "sentry", "wixpress", "wix.com", "example.com", "example.org",
    "yourdomain", "your-email", "youremail", "email@", "@email",
    "domain.com", "schema.org", "w3.org", "godaddy", "squarespace",
    "sentry.io", "@2x", "@3x", "core-js", "polyfill", "googleapis",
    "no-reply", "noreply", "donotreply", "postmaster", "abuse@",
    "@sentry", "placeholder", "test@test", "user@", "name@",
)
JUNK_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css",
            ".js", ".ico", ".woff", ".ttf")

# Role inboxes — strong signal it's the business contact
PREFERRED_LOCAL = (
    "info", "contact", "office", "admin", "hello", "enquiries",
    "enquiry", "sales", "accounts", "reception", "bookings", "booking",
    "mail", "team", "hi", "service", "support",
)

CONTACT_HINTS = ("contact", "about", "team", "connect", "enquir", "quote",
                 "get-in-touch", "getintouch", "reach", "book", "appointment")
COMMON_SLUGS = ("/contact", "/contact-us", "/contactus", "/about",
                "/about-us", "/get-a-quote", "/quote", "/book")

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _cf_decode(cfhex: str) -> str:
    """Decode a Cloudflare-obfuscated email (data-cfemail attribute)."""
    try:
        r = int(cfhex[:2], 16)
        return "".join(
            chr(int(cfhex[i:i + 2], 16) ^ r)
            for i in range(2, len(cfhex), 2)
        )
    except Exception:
        return ""


def _deobfuscate(text: str) -> list[str]:
    """Catch 'name [at] domain [dot] com' style obfuscation."""
    t = text
    for a in (" at ", "[at]", "(at)", " AT ", "&#64;", " @ "):
        t = t.replace(a, "@")
    for d in (" dot ", "[dot]", "(dot)", " DOT ", " . "):
        t = t.replace(d, ".")
    return EMAIL_RE.findall(t)


def _clean(cands: set[str]) -> list[str]:
    out = []
    for e in cands:
        e = e.strip().strip(".").lower()
        low = e.lower()
        if not EMAIL_RE.fullmatch(e):
            continue
        if any(j in low for j in JUNK_SUBSTR):
            continue
        if any(low.endswith(x) for x in JUNK_EXT):
            continue
        if low.split("@")[0].isdigit():        # phone-as-email noise
            continue
        if len(e) > 80:
            continue
        out.append(e)
    return out


_FREEMAIL = ("gmail", "outlook", "hotmail", "yahoo", "bigpond",
             "icloud", "live.com", "me.com", "aol.")
_TRUSTED_SRC = ("mailto", "jsonld", "cfemail")


def _root(host: str) -> str:
    """Registrable root label, e.g. www.apexplumbing.com.au -> apexplumbing."""
    host = (host or "").lower().lstrip("www.")
    parts = [p for p in host.split(".")
             if p not in ("com", "co", "net", "org", "gov", "edu",
                          "au", "nz", "uk", "us", "www")]
    return parts[0] if parts else ""


def _score(email: str, site_host: str) -> int:
    local, _, dom = email.partition("@")
    s = 0
    if any(local == p or local.startswith(p) for p in PREFERRED_LOCAL):
        s += 10
    # email domain matching the website domain = almost certainly theirs
    base = ".".join(site_host.split(".")[-3:]) if site_host else ""
    if base and base.split(".")[0] in dom:
        s += 8
    if dom.endswith((".au", ".nz", ".com", ".co")):
        s += 2
    if any(g in dom for g in ("gmail", "outlook", "hotmail", "yahoo", "bigpond")):
        s -= 1  # personal free inbox — still valid, just lower priority
    if any(w in local for w in ("webform", "webforms", "lead", "leads",
                                "marketing", "newsletter")):
        s -= 6  # form-relay / list address — last resort only
    return s


def _extract(pg, site_host: str) -> tuple[str, str]:
    """Return (best_email, source) from an already-loaded page."""
    cands: dict[str, str] = {}

    # 1. mailto: hrefs — most reliable
    try:
        hrefs = pg.eval_on_selector_all(
            "a[href^='mailto:'], a[href^='MAILTO:']",
            "els => els.map(e => e.getAttribute('href'))"
        )
        for h in hrefs or []:
            addr = (h or "").split(":", 1)[-1].split("?")[0].strip()
            if addr:
                cands.setdefault(addr, "mailto")
    except Exception:
        pass

    # 2. Cloudflare email-protection
    try:
        cfs = pg.eval_on_selector_all(
            "[data-cfemail]",
            "els => els.map(e => e.getAttribute('data-cfemail'))"
        )
        for cf in cfs or []:
            dec = _cf_decode(cf or "")
            if dec:
                cands.setdefault(dec, "cfemail")
    except Exception:
        pass

    # 3. JSON-LD / schema.org structured data
    try:
        import json as _j
        blocks = pg.eval_on_selector_all(
            "script[type='application/ld+json']",
            "els => els.map(e => e.textContent)"
        )
        for b in blocks or []:
            for m in EMAIL_RE.findall(b or ""):
                cands.setdefault(m, "jsonld")
            try:
                obj = _j.loads(b)
                stack = [obj]
                while stack:
                    o = stack.pop()
                    if isinstance(o, dict):
                        if o.get("email"):
                            cands.setdefault(
                                str(o["email"]).replace("mailto:", ""),
                                "jsonld")
                        stack += list(o.values())
                    elif isinstance(o, list):
                        stack += o
            except Exception:
                pass
    except Exception:
        pass

    # 4. raw HTML regex (catches attrs/JS not in visible text)
    try:
        html = pg.content()
        for m in EMAIL_RE.findall(html):
            cands.setdefault(m, "html")
    except Exception:
        pass

    # 5. visible text + 6. deobfuscation
    try:
        txt = pg.locator("body").inner_text()[:8000]
        for m in EMAIL_RE.findall(txt):
            cands.setdefault(m, "text")
        for m in _deobfuscate(txt):
            cands.setdefault(m, "deobfuscated")
    except Exception:
        pass

    clean = _clean(set(cands))
    if not clean:
        return "", ""

    # HARD domain-match gate. Emailing the wrong company is the worst
    # failure mode (e.g. a stray "info@condo.com" widget on the page).
    # Accept ONLY: (a) on-domain emails, or (b) a freemail that appeared in
    # a trusted source (mailto/JSON-LD/cfemail) — small traders really do
    # use a gmail as their contact. Everything else is third-party noise:
    # return nothing, the lead gets parked as no_email (never mispitched).
    root = _root(site_host)
    on_dom, freemail_trusted = [], []
    for e in clean:
        dom = e.split("@", 1)[1]
        src = cands.get(e, "text")
        if root and root in dom:
            on_dom.append(e)
        elif any(f in dom for f in _FREEMAIL) and src in _TRUSTED_SRC:
            freemail_trusted.append(e)

    pool = on_dom or freemail_trusted
    if not pool:
        return "", ""
    best = max(pool, key=lambda e: _score(e, site_host))
    return best, cands.get(best, "text")


def _has_contact_form(pg) -> bool:
    try:
        if pg.locator("form input[type='email']").count() > 0:
            return True
        forms = pg.locator("form").count()
        if forms and pg.locator(
            "textarea, input[name*='message' i], input[name*='enquir' i]"
        ).count() > 0:
            return True
    except Exception:
        pass
    return False


def find_email(url: str, max_pages: int = 6, time_budget_s: int = 45) -> dict:
    """Deep-crawl a business site for its contact email. Best-effort, $0."""
    blank = {"email": "", "source": "", "page": "",
             "contact_form_only": False, "pages_checked": []}
    if not url:
        return blank
    if not url.startswith("http"):
        url = "https://" + url

    host = urlparse(url).netloc
    checked: list[str] = []
    form_seen = False

    try:
        from playwright.sync_api import sync_playwright
        import time as _t
        deadline = _t.time() + time_budget_s

        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            ctx = b.new_context(user_agent=UA,
                                 viewport={"width": 1280, "height": 900})
            pg = ctx.new_page()
            pg.set_default_timeout(15000)

            def visit(target: str):
                nonlocal form_seen
                if target in checked or len(checked) >= max_pages:
                    return None
                if _t.time() > deadline:
                    return None
                try:
                    pg.goto(target, timeout=15000, wait_until="domcontentloaded")
                    pg.wait_for_timeout(800)
                except Exception:
                    return None
                checked.append(target)
                email, src = _extract(pg, host)
                if not form_seen and _has_contact_form(pg):
                    form_seen = True
                if email:
                    return (email, src, target)
                return None

            # homepage
            hit = visit(url)
            if hit:
                b.close()
                return {"email": hit[0], "source": hit[1], "page": hit[2],
                        "contact_form_only": False, "pages_checked": checked}

            # gather same-domain contact-ish links from homepage
            links = []
            try:
                anchors = pg.eval_on_selector_all(
                    "a[href]",
                    "els => els.map(e => [e.getAttribute('href'),"
                    " (e.textContent||'').trim().toLowerCase()])"
                )
                for href, txt in anchors or []:
                    if not href:
                        continue
                    full = urljoin(url, href)
                    if urlparse(full).netloc != host:
                        continue
                    blob = (href + " " + txt).lower()
                    if any(h in blob for h in CONTACT_HINTS):
                        links.append(full.split("#")[0])
            except Exception:
                pass

            # de-dupe, prioritise, then common slugs as backstop
            seen = set()
            ordered = []
            for L in links + [urljoin(url, s) for s in COMMON_SLUGS]:
                if L not in seen and L != url:
                    seen.add(L)
                    ordered.append(L)

            for L in ordered:
                hit = visit(L)
                if hit:
                    b.close()
                    return {"email": hit[0], "source": hit[1],
                            "page": hit[2], "contact_form_only": False,
                            "pages_checked": checked}

            b.close()
    except Exception as e:
        print(f"[email_finder] {url}: {e}", file=sys.stderr)

    return {"email": "", "source": "", "page": "",
            "contact_form_only": form_seen, "pages_checked": checked}


if __name__ == "__main__":
    import json
    for u in sys.argv[1:]:
        print(u, "->", json.dumps(find_email(u)))
