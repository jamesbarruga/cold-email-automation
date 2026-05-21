import json, pathlib, random, re, signal, sqlite3, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
from scripts.lib.location import pick_location
from scripts.lib.email_finder import find_email

ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")
CFG = json.loads((ROOT / "config" / "pilot.json").read_text())
POOL = json.loads((ROOT / "config" / "locations.json").read_text())

PW_PROFILE = ROOT / "data" / "pw_profile"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

def _rand_wait(lo=1500, hi=4000):
    """Randomised human-paced wait in ms."""
    time.sleep(random.uniform(lo / 1000, hi / 1000))


def choose_city():
    con = sqlite3.connect(DB)
    cov = {c: t for c, t in con.execute(
        "SELECT location,last_harvested_at FROM coverage")}
    con.close()
    loc = pick_location(POOL, CFG["scope_countries"], cov,
                        CFG["location_cooldown_days"])
    if not loc:
        raise SystemExit("no eligible location (all on cooldown); skip run")
    return loc["city"]


def _handle_consent(pg):
    """Dismiss Google consent / cookie wall if present (AU/NZ first-visit)."""
    for label in ("Reject all", "Accept all", "I agree", "Alle ablehnen"):
        try:
            btn = pg.get_by_role("button", name=re.compile(label, re.IGNORECASE))
            if btn.count():
                btn.first.click()
                pg.wait_for_timeout(1500)
                return
        except Exception:
            pass


def _make_context(p):
    """
    Persistent-profile non-headless Chromium context.
    Tries real Chrome channel first; falls back to bundled chromium.
    """
    PW_PROFILE.mkdir(parents=True, exist_ok=True)
    kwargs = dict(
        user_data_dir=str(PW_PROFILE),
        headless=False,
        viewport={"width": 1280, "height": 800},
        user_agent=UA,
        locale="en-AU",
        timezone_id="Australia/Sydney",
        args=["--disable-blink-features=AutomationControlled"],
    )
    try:
        ctx = p.chromium.launch_persistent_context(channel="chrome", **kwargs)
    except Exception:
        ctx = p.chromium.launch_persistent_context(**kwargs)

    # Remove navigator.webdriver fingerprint
    ctx.add_init_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return ctx


def harvest(city, max_leads=None):
    niche = CFG["target_niche"]
    cap = max_leads if max_leads is not None else CFG["harvest_cap"]
    query = f"{niche} in {city}".replace(" ", "+")
    leads = []

    with sync_playwright() as p:
        ctx = _make_context(p)
        pg = ctx.new_page()

        # Navigate to Google Maps search
        pg.goto(
            f"https://www.google.com/maps/search/{query}",
            timeout=60000,
            wait_until="domcontentloaded",
        )
        _rand_wait(2000, 4000)
        _handle_consent(pg)
        _rand_wait(1500, 3000)

        # Scroll results feed in steps to load more listings
        feed = pg.locator('div[role="feed"]')
        try:
            feed.wait_for(timeout=15000)
        except Exception:
            print("[harvest] WARNING: results feed not found — possible bot block or empty results", file=sys.stderr)
            ctx.close()
            return leads

        for step in range(8):
            try:
                feed.hover()
                pg.mouse.wheel(0, 2500)
                _rand_wait(1500, 3500)
            except Exception:
                break

        # Collect ALL place URLs up front, in one call, while the feed is
        # loaded. Google Maps is an SPA — navigating to a place then going
        # back does NOT reliably restore the JS-rendered feed, so per-card
        # re-querying stalls on the default 30s timeout. Snapshotting the
        # hrefs as plain strings sidesteps that entirely.
        _rand_wait(1000, 2000)
        try:
            hrefs = pg.eval_on_selector_all(
                'div[role="feed"] a[href*="/maps/place/"]',
                "els => els.map(e => e.href)",
            )
        except Exception:
            hrefs = []
        # de-dupe, preserve order, cap
        seen, urls = set(), []
        for h in hrefs:
            if h and h not in seen:
                seen.add(h)
                urls.append(h)
        urls = urls[:cap]
        print(f"[harvest] {len(hrefs)} card links, {len(urls)} unique to process")

        if not urls:
            print("[harvest] WARNING: no place links — empty results or "
                  "layout change", file=sys.stderr)
            ctx.close()
            return leads

        # Fast-fail: a missing element should cost ~4s, never 30s.
        pg.set_default_timeout(8000)

        for i, href in enumerate(urls):
            try:
                pg.goto(href, timeout=45000, wait_until="domcontentloaded")
                _rand_wait(2000, 4000)

                try:
                    pg.locator("h1").first.wait_for(timeout=10000)
                except Exception:
                    pass

                name = ""
                try:
                    h1s = pg.locator("h1")
                    for j in range(min(h1s.count(), 5)):
                        txt = h1s.nth(j).inner_text(timeout=4000).strip()
                        if txt and txt.lower() not in ("results", ""):
                            name = txt
                            break
                except Exception:
                    pass

                site = ""
                try:
                    sl = pg.locator('a[data-item-id="authority"]')
                    if sl.count():
                        site = sl.first.get_attribute(
                            "href", timeout=4000) or ""
                except Exception:
                    pass

                ph = ""
                try:
                    pl = pg.locator('button[data-item-id^="phone:"]')
                    if not pl.count():
                        pl = pg.locator('button[data-item-id^="phone"]')
                    if pl.count():
                        ph = pl.first.inner_text(timeout=4000)
                    else:
                        tel = pg.locator('a[href^="tel:"]')
                        if tel.count():
                            ph = tel.first.inner_text(timeout=4000)
                except Exception:
                    pass

                if name:
                    leads.append({
                        "business": name.strip(),
                        "website": site,
                        "phone": ph.strip(),
                        "suburb": city,
                        "niche": niche,
                    })
                    print(f"[harvest] {i+1}/{len(urls)}: {name.strip()}")
                else:
                    print(f"[harvest] {i+1}/{len(urls)}: no name (skipped)",
                          file=sys.stderr)

                _rand_wait(1500, 3000)

            except Exception as exc:
                msg = str(exc).splitlines()[0][:120]
                print(f"[harvest] card {i+1} skipped: {msg}", file=sys.stderr)
                _rand_wait(800, 1500)
                continue

        ctx.close()

    return leads


def site_hook(url: str) -> str:
    """Return a one-line personalization hook from the homepage. Best-effort."""
    if not url:
        return ""
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            pg = b.new_page()
            pg.goto(url, timeout=30000)
            pg.wait_for_timeout(2000)
            txt = pg.locator("body").inner_text()[:4000]
            b.close()
        return next((l.strip() for l in txt.splitlines()
                     if 30 < len(l.strip()) < 160), "")
    except Exception:
        return ""


class _LeadTimeout(Exception):
    pass


# Be patient with their site — a slow/broken site is itself useful signal:
# that business likely needs help and is a future offer target. Cap is
# generous so genuinely slow-but-real sites still resolve, but bounded so
# ONE bad site can never dead-run the scheduled harvest (the bug we caught:
# harvest hung forever on lead 27/27).
PER_LEAD_CAP_S = 100


def _enrich_one(website):
    """site_hook + find_email under a hard per-lead wall-clock cap.

    Returns (hook, ef_dict, timed_out). Never hangs the run.
    """
    def _alarm(_sig, _frm):
        raise _LeadTimeout()

    old = signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(PER_LEAD_CAP_S)
    try:
        hook = site_hook(website)
        ef = find_email(website)
        return hook, ef, False
    except _LeadTimeout:
        return "", {"email": "", "contact_form_only": False}, True
    except Exception:
        return "", {"email": "", "contact_form_only": False}, False
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def _web_remark(website, ef, timed_out):
    """A human, sales-useful note on the prospect's web presence.

    This is future revenue data: a weak/slow/absent site = a business we
    can later offer a website / receptionist upgrade to.
    """
    if not website:
        return "no website found — prime web-build + receptionist prospect"
    if timed_out:
        return ("site slow/unreachable within ~%ds — strong web + "
                "receptionist fit" % PER_LEAD_CAP_S)
    if ef.get("email"):
        return "website reachable, email found — standard outreach"
    if ef.get("contact_form_only"):
        return "no public email, contact form only — web-contact upgrade fit"
    return "no email anywhere on site — weak web presence, upsell candidate"


def main():
    # Optional --max N arg for quick test runs
    max_leads = None
    if "--max" in sys.argv:
        idx = sys.argv.index("--max")
        try:
            max_leads = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            print("usage: harvest.py [--max N]", file=sys.stderr)
            sys.exit(1)

    city = choose_city()
    print(f"[harvest] city: {city}, max: {max_leads or CFG['harvest_cap']}")

    con = sqlite3.connect(DB)
    added = 0
    raw_leads = harvest(city, max_leads=max_leads)

    for n, ld in enumerate(raw_leads, 1):
        hook, ef, timed_out = _enrich_one(ld["website"])
        email = ef.get("email", "")
        reason = "" if email else (
            "contact_form_only" if ef.get("contact_form_only")
            else "no_email_found"
        )
        remark = _web_remark(ld["website"], ef, timed_out)
        print(f"[harvest] enriched {n}/{len(raw_leads)}: {ld['business']}"
              f" -> {'email' if email else reason}"
              f"{' [SLOW/CAPPED]' if timed_out else ''}")
        try:
            before = con.total_changes
            con.execute(
                "INSERT OR IGNORE INTO leads"
                "(business,website,email,phone,suburb,niche,hook,reason,remark) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (ld["business"], ld["website"], email, ld["phone"],
                 ld["suburb"], ld["niche"], hook, reason, remark),
            )
            if con.total_changes > before:
                added += 1
        except sqlite3.Error as exc:
            print(f"[harvest] db error for {ld['business']}: {exc}", file=sys.stderr)

    con.execute(
        """INSERT INTO coverage(location,last_harvested_at,leads_found)
        VALUES(?, datetime('now'), ?)
        ON CONFLICT(location) DO UPDATE SET
          last_harvested_at=datetime('now'),
          leads_found=leads_found+excluded.leads_found""",
        (city, added),
    )
    con.commit()
    con.close()
    print(f"harvest done: {city} -> {added} new leads")


if __name__ == "__main__":
    from scripts.lib.runner import guarded
    guarded(main, label="harvest.py", retries=2, backoff=60)
