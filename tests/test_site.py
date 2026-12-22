"""Automatic checks for the Summit Dental site.

Set up once:   pip install playwright
               playwright install chromium
Run:           python tests/test_site.py

The script starts its own local server, opens the page in a hidden browser,
and prints PASS or FAIL for each check. It never contacts a real business.
"""
import functools
import http.server
import pathlib
import re
import threading

from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parent.parent
WIDTHS = [320, 360, 390, 768, 1024, 1440, 1920, 2560]
results = []


def check(name, passed, detail=""):
    results.append(bool(passed))
    print(("PASS  " if passed else "FAIL  ") + name + (f"  ({detail})" if detail else ""))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(SITE)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/"


def open_page(browser, width=1440, height=900, script=None, **options):
    """Open the site. Pass script= to test with different CLINIC settings."""
    page = browser.new_context(viewport={"width": width, "height": height}, **options).new_page()
    page.problems, page.requests = [], []
    page.on("console", lambda m: page.problems.append(m.text) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: page.problems.append(str(e)))
    page.on("response", lambda r: page.problems.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    page.on("request", lambda r: page.requests.append(r.url))
    if script:
        page.route("**/script.js", lambda route: route.fulfill(body=script, content_type="text/javascript"))
    page.goto(URL)
    page.wait_for_load_state("networkidle")
    return page


def live_script(kind="", value="", address="", map_url=""):
    """Copy script.js, but with live mode and test values filled in."""
    code = (SITE / "script.js").read_text(encoding="utf-8")
    for old, new in [('mode: "demo"', 'mode: "live"'), ('type: ""', f'type: "{kind}"'), ('value: ""', f'value: "{value}"'),
                     ('address: ""', f'address: "{address}"'), ('mapUrl: ""', f'mapUrl: "{map_url}"')]:
        assert old in code, f"script.js no longer contains {old}"
        code = code.replace(old, new, 1)
    return code


CONTRAST_JS = """() => {
  const rgb = c => c.match(/[\\d.]+/g).map(Number);
  const lum = c => { const [r,g,b] = c.map(v => (v/=255) <= .03928 ? v/12.92 : ((v+.055)/1.055)**2.4); return .2126*r+.7152*g+.0722*b; };
  let low = {ratio: 99};
  for (const el of document.querySelectorAll('body *')) {
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!own || !el.checkVisibility() || el.closest('svg,script')) continue;
    let bg = [255,255,255];
    for (let p = el; p; p = p.parentElement) { const c = rgb(getComputedStyle(p).backgroundColor); if (c.length < 4 || c[3] === 1) { bg = c.slice(0,3); break; } }
    const a = lum(rgb(getComputedStyle(el).color).slice(0,3)), b = lum(bg);
    const ratio = (Math.max(a,b)+.05) / (Math.min(a,b)+.05);
    if (ratio < low.ratio) low = {ratio, text: el.textContent.trim().slice(0,40)};
  }
  return low;
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()

    print("\nLayout")
    for width in WIDTHS:
        page = open_page(browser, width)
        extra = page.evaluate("document.documentElement.scrollWidth - innerWidth")
        check(f"No sideways scrolling at {width} px", extra <= 0)
        page.context.close()
    for width, height in [(390, 844), (1366, 650)]:
        page = open_page(browser, width, height)
        box = page.locator(".hero .button").bounding_box()
        check(f"Main button shows without scrolling at {width} x {height}", box["y"] + box["height"] <= height)
        page.context.close()

    print("\nLinks and loading")
    page = open_page(browser)
    page.evaluate("document.querySelectorAll('img').forEach(i => i.loading = 'eager')")
    page.wait_for_function("[...document.images].every(i => i.complete)")
    broken = page.evaluate("[...document.images].filter(i => !i.naturalWidth).map(i => i.src)")
    check("Every image loads", not broken, str(broken) if broken else "")
    check("Every image has an alt attribute", page.locator("img:not([alt])").count() == 0)
    dead = page.evaluate("[...document.querySelectorAll('a[href^=\"#\"]')].map(a => a.hash.slice(1)).filter(id => !document.getElementById(id))")
    check("Every in-page link has a target", not dead, str(dead) if dead else "")
    goals = page.eval_on_selector_all("a.button", "links => links.map(a => a.textContent.trim() + ' ' + a.getAttribute('href'))")
    check("Every appointment button leads to #request", len(goals) >= 4 and set(goals) == {"Request an appointment #request"}, f"{len(goals)} buttons")
    check("No console errors or failed files", not page.problems, "; ".join(page.problems))
    check("Nothing loads from another website", all(u.startswith(URL) for u in page.requests), f"{len(page.requests)} requests, all local")

    print("\nReading and tapping")
    for width in (390, 1440):
        view = open_page(browser, width)
        view.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        low = view.evaluate(CONTRAST_JS)
        check(f"Text contrast is at least 4.5:1 at {width} px", low["ratio"] >= 4.5, f"lowest {low['ratio']:.2f}:1, \"{low['text']}\"")
        small = view.evaluate("[...document.querySelectorAll('.button, nav a, summary, .chips label, .text-link')].filter(e => e.checkVisibility() && e.getBoundingClientRect().height < 44).map(e => e.textContent.trim())")
        check(f"Main controls are at least 44 px tall at {width} px", not small, str(small) if small else "")
        view.context.close()

    print("\nKeyboard")
    page = open_page(browser)
    reached, invisible = set(), []
    for _ in range(60):
        page.keyboard.press("Tab")
        info = page.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return null;
            const ringOn = e.matches('.chips input') ? e.nextElementSibling : e;
            window.n = window.n || new Map(); if (!n.has(e)) n.set(e, n.size);
            return {id: n.get(e), text: (e.textContent || e.value || e.name).trim().slice(0, 30), ring: getComputedStyle(ringOn).outlineStyle !== 'none'}; }""")
        if info is None:
            break
        reached.add(info["id"])
        if not info["ring"]:
            invisible.append(info["text"])
    # A group of radio buttons counts as one Tab stop. The arrow keys move inside it.
    expected = page.evaluate("[...document.querySelectorAll('a[href], button, summary')].filter(e => e.checkVisibility()).length") + 2
    check("Tab reaches every control", len(reached) == expected, f"{len(reached)} of {expected}")
    check("Focus is visible on every control", not invisible, str(invisible) if invisible else "")
    page.locator("input[name=day]").first.focus()
    page.keyboard.press("ArrowRight")
    check("Arrow keys change the day", "on a Monday" in page.inner_text("#message"))

    print("\nAppointment request, demo mode")
    page = open_page(browser, permissions=["clipboard-read", "clipboard-write"])
    check("Both questions start with an answer selected", page.locator("#picker input:checked").count() == 2)
    open_days = page.eval_on_selector_all("#hours tr:not([data-closed])", "rows => rows.map(r => r.dataset.day)")
    offered = page.eval_on_selector_all("input[name=day]", "inputs => inputs.map(i => i.value).filter(Boolean)")
    check("Offered days match the hours table", offered == open_days, ", ".join(offered))
    before = len(page.requests)
    page.get_by_label("Friday").check()
    page.get_by_label("Morning").check()
    check("The message follows the choices", "on a Friday in the morning" in page.inner_text("#message"))
    page.click("#copy")
    page.wait_for_function("document.getElementById('copy-status').textContent")
    check("Copy puts the same message on the clipboard", page.evaluate("navigator.clipboard.readText()") == page.inner_text("#message"))
    check("Copy says nothing was sent", "Nothing has been sent" in page.inner_text("#copy-status"))
    page.get_by_label("Afternoon").check()
    check("Changing an answer clears the old Copied note", page.inner_text("#copy-status") == "")
    check("Demo mode says it is a preview and has no contact button", "demo preview" in page.inner_text("#channel") and page.locator("#channel a").count() == 0)
    # Pictures further down the page load as you scroll to them, so those are allowed.
    sent = [u for u in page.requests[before:] if not re.fullmatch(re.escape(URL) + r"assets/[\w-]+\.svg", u)]
    check("Using the picker sends nothing", not sent, str(sent) if sent else f"only page pictures loaded: {len(page.requests) - before}")
    check("Choices never enter the page address", page.url == URL)
    stored = page.evaluate("localStorage.length + sessionStorage.length + document.cookie.length")
    check("Nothing is stored in the browser", stored == 0)
    typed = page.locator("textarea, select, input:not([type=radio])").count()
    check("There are no fields to type personal details into", typed == 0)
    page = open_page(browser)
    page.evaluate("() => { navigator.clipboard.writeText = () => Promise.reject(); }")
    page.click("#copy")
    page.wait_for_function("document.getElementById('copy-status').textContent")
    check("If copying is blocked, the message is selected instead", page.evaluate("getSelection().toString()").startswith("Hello Summit Dental"))

    print("\nLive mode, with made-up test values")
    page = open_page(browser, script=live_script("phone", "(000) 000-0000", "1 Test Street", "https://example.com/map"))
    check("A phone number becomes a call button", page.locator("#channel a").get_attribute("href") == "tel:0000000000")
    check("The address and map link show", "1 Test Street" in page.inner_text("#address") and page.locator("#directions a").is_visible())
    page = open_page(browser, script=live_script("link", "https://example.com/book"))
    check("A booking page becomes a link", page.locator("#channel a").get_attribute("href") == "https://example.com/book")
    check("A missing address is admitted, with no map link", "hasn't confirmed" in page.inner_text("#address") and not page.locator("#directions").is_visible())
    for name, kind, value in [("Empty contact", "", ""), ("Phone with letters", "phone", "call us"), ("http link", "link", "http://example.com"), ("Script link", "link", "javascript:alert(1)")]:
        page = open_page(browser, script=live_script(kind, value))
        check(f"{name}: no button, clear message", page.locator("#channel a").count() == 0 and "aren't available yet" in page.inner_text("#channel"))

    print("\nWithout JavaScript, and labels")
    page = open_page(browser, java_script_enabled=False)
    text = page.inner_text("body")
    services = ["Dental consultation", "Cleaning", "Fillings", "Extractions", "Orthodontic consultation", "Dentures"]
    check("All six services are readable", all(s in text for s in services))
    check("Hours and the sample message are readable", "9:00 AM to 5:00 PM" in text and "Hello Summit Dental" in text)
    check("Controls that need JavaScript are hidden", not page.locator("#picker").is_visible() and not page.locator("#copy").is_visible())
    check("The fictional concept label is visible", page.locator(".demo-bar").is_visible())
    html = (SITE / "index.html").read_text(encoding="utf-8")
    check("Search engines are asked to skip the demo", 'name="robots" content="noindex"' in html)
    check("The hours are written only in the hours table", len(re.findall(r"9:00 AM", html)) == html.count("9:00 AM to 5:00 PM</td>"))
    browser.close()

server.shutdown()
print(f"\n{sum(results)} of {len(results)} checks passed")
raise SystemExit(0 if all(results) else 1)
