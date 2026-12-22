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


def open_chat(page):
    page.click("#chat-open")
    return lambda: page.locator("#chat-log .bot").last.inner_text()


def ask(page, text):
    page.fill("#chat-input", text)
    page.press("#chat-input", "Enter")
    return page.locator("#chat-log .bot").last.inner_text()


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
    if (!own || !el.checkVisibility({visibilityProperty: true}) || el.closest('svg,script')) continue;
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
        cut = page.evaluate("[...document.querySelectorAll('main *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && e.checkVisibility() && !e.closest('svg')).filter(e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().right > innerWidth + 1; }).map(e => e.textContent.trim().slice(0, 30))")
        check(f"No text is cut off at {width} px", not cut, str(cut) if cut else "")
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
    goals = page.eval_on_selector_all("a.button, a.band", "links => links.map(a => (a.querySelector('strong') || a).textContent.trim() + ' ' + a.getAttribute('href'))")
    check("Every appointment button leads to #request", len(goals) >= 6 and set(goals) == {"Request an appointment #request"}, f"{len(goals)} buttons")
    check("No console errors or failed files", not page.problems, "; ".join(page.problems))
    check("Nothing loads from another website", all(u.startswith(URL) for u in page.requests), f"{len(page.requests)} requests, all local")

    print("\nReading and tapping")
    for width in (390, 1440):
        view = open_page(browser, width)
        view.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
        if width == 390:
            view.click("#chat-open")
        low = view.evaluate(CONTRAST_JS)
        check(f"Text contrast is at least 4.5:1 at {width} px", low["ratio"] >= 4.5, f"lowest {low['ratio']:.2f}:1, \"{low['text']}\"")
        small = view.evaluate("[...document.querySelectorAll('.button, nav a, summary, .chips label, .text-link, .facts a, .replies *, .chat header button, .chat input, .plain, .chat-open')].filter(e => e.checkVisibility() && Math.max(e.getBoundingClientRect().height, e.closest('li')?.matches('.facts li') ? e.closest('li').getBoundingClientRect().height : 0) < 44).map(e => e.textContent.trim())")
        check(f"Main controls are at least 44 px tall at {width} px", not small, str(small) if small else "")
        view.context.close()

    print("\nKeyboard")
    page = open_page(browser)
    reached, invisible = set(), []
    for _ in range(80):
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
    expected = page.evaluate("[...document.querySelectorAll('a[href], button, summary')].filter(e => e.checkVisibility({visibilityProperty: true})).length") + 2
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
    check("Copy says nothing was sent", "nothing was sent" in page.inner_text("#copy-status"))
    page.get_by_label("Afternoon").check()
    check("Changing an answer clears the old Copied note", page.inner_text("#copy-status") == "")
    check("Demo mode has no contact button to mislead anyone", page.locator("#channel a").count() == 0)
    # Pictures further down the page load as you scroll to them, so those are allowed.
    sent = [u for u in page.requests[before:] if not re.fullmatch(re.escape(URL) + r"assets/[\w-]+\.svg", u)]
    check("Using the picker sends nothing", not sent, str(sent) if sent else f"only page pictures loaded: {len(page.requests) - before}")
    check("Choices never enter the page address", page.url == URL)
    stored = page.evaluate("localStorage.length + sessionStorage.length + document.cookie.length")
    check("Nothing is stored in the browser", stored == 0)
    typed = page.eval_on_selector_all("textarea, select, input:not([type=radio])", "fields => fields.map(f => f.id)")
    check("The only typing box is the chat, which sends nothing", typed == ["chat-input"])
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

    print("\nChat")
    page = open_page(browser, permissions=["clipboard-read", "clipboard-write"])
    last = open_chat(page)
    hello = last()
    check("The first message says it is automatic and private", "automatic helper" in hello and "sent or saved" in hello)
    before = len(page.requests)
    tests = [
        ("magkano po ang linis?", "It depends on what the dentist finds"),
        ("bukas ba kayo ng linggo", "Sunday, closed"),
        ("saan po kayo", "Session Road"),
        ("do you accept maxicare", "which plan you have"),
        ("what is a denture", "Removable replacements"),
        ("magpa bunot", "Which day"),
        ("masakit ngipin ko, magkano?", "can't advise on symptoms"),
        ("anong gamot sa maga", "can't advise on symptoms"),
        ("sino ang dentist", "Dr. Mara Villanueva"),
        ("do you sell shoes", "don't have an answer"),
    ]
    for question, expected_words in tests:
        reply = ask(page, question)
        check(f"\"{question}\"", expected_words in reply, "" if expected_words in reply else reply)
    ask(page, "<img src=x onerror=alert(1)>")
    check("Typed code stays plain text", page.locator("#chat-log img").count() == 0)
    check("Hours in the chat match the table", "Monday to Saturday, 9:00 AM to 5:00 PM" in ask(page, "what time are you open"))
    page.get_by_role("dialog").get_by_role("button", name="Request an appointment").click()
    page.get_by_role("dialog").get_by_role("button", name="Tuesday").click()
    page.get_by_role("dialog").get_by_role("button", name="Afternoon").click()
    check("The chat writes the request", "on a Tuesday in the afternoon" in page.inner_text("#chat-log") and "on a Tuesday in the afternoon" in page.inner_text("#message"))
    page.get_by_role("dialog").get_by_role("button", name="Copy message").click()
    page.wait_for_function("document.querySelector('#chat-log').textContent.includes('Copied')")
    check("The chat copies the request", "on a Tuesday in the afternoon" in page.evaluate("navigator.clipboard.readText()"))
    check("The chat sends nothing", len(page.requests) == before)
    page.keyboard.press("Escape")
    check("Escape closes the chat and returns to its button", not page.locator("#chat").is_visible() and page.evaluate("document.activeElement.id") == "chat-open")
    # Every button in the chat must lead to an answer.
    page = open_page(browser)
    open_chat(page)
    silent = []
    for name in page.locator("#chat-replies button").all_inner_texts():
        count = page.locator("#chat-log .bot").count()
        page.evaluate("offer(mainButtons())")
        page.locator("#chat-replies").get_by_role("button", name=name, exact=True).click()
        if page.locator("#chat-log .bot").count() == count:
            silent.append(name)
    check("Every chat button gives an answer", not silent, str(silent) if silent else "")

    print("\nBack to top, open status and motion")
    for width, height in [(390, 844), (1440, 900)]:
        page = open_page(browser, width, height)
        hidden_first = not page.locator(".up").is_visible()
        page.evaluate("scrollTo({top: 3000, behavior: 'instant'})")
        page.wait_for_function("scrollY > 2000 && document.querySelector('#dock').classList.contains('scrolled')")
        page.locator(".up").click()
        page.wait_for_function("scrollY === 0")
        check(f"Back to top appears after scrolling and works at {width} px", hidden_first)
    times = [("2026-12-23T10:00+08:00", "Open now until 5:00 PM"), ("2026-12-23T07:00+08:00", "Opens today at 9:00 AM"), ("2026-12-23T17:00+08:00", "Opens tomorrow at 9:00 AM"), ("2026-12-26T18:00+08:00", "Opens Monday at 9:00 AM")]
    wrong = [t for t, words in times if page.evaluate("t => openStatus(new Date(t)).text", t) != words]
    check("Open status is right before, during and after hours, and on weekends", not wrong, str(wrong) if wrong else "")

    def is_moving(page):
        page.wait_for_timeout(300)
        first = page.screenshot()
        page.wait_for_timeout(900)
        return first != page.screenshot()

    page = open_page(browser)
    check("The hero moves", is_moving(page))
    page.evaluate("document.getElementById('motion').click()")
    page.wait_for_load_state("networkidle")
    check("Pause animations stops everything", not is_moving(page))
    page = open_page(browser, reduced_motion="reduce")
    check("Nothing moves when the visitor's device asks for less motion", not is_moving(page))
    coral = page.evaluate("""() => { const p = document.createElement('i'); p.style.color = 'var(--coral)'; document.body.append(p); const c = getComputedStyle(p).color;
        return [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).backgroundColor === c && !e.matches('a, button')).length; }""")
    check("The coral accent is only on things you can click", coral == 0)

    print("\nWithout JavaScript, and labels")
    page = open_page(browser, java_script_enabled=False)
    text = page.inner_text("body")
    services = ["Dental consultation", "Cleaning", "Fillings", "Extractions", "Orthodontic consultation", "Dentures"]
    check("All six services are readable", all(s in text for s in services))
    check("Hours and the sample message are readable", "9:00 AM to 5:00 PM" in text and "Hello Summit Dental" in text)
    check("Controls that need JavaScript are hidden", not page.locator("#picker").is_visible() and not page.locator("#copy").is_visible() and not page.locator("#dock").is_visible())
    check("The dentist is marked as a sample", "Sample profile" in page.inner_text(".name"))
    check("The footer says this is a demo website", "Demo website by" in page.inner_text(".maker"))
    html = (SITE / "index.html").read_text(encoding="utf-8")
    check("Search engines are asked to skip the demo", 'name="robots" content="noindex"' in html)
    check("The hours are written only in the hours table", len(re.findall(r"9:00 AM", html)) == html.count("9:00 AM to 5:00 PM</td>"))
    browser.close()

server.shutdown()
print(f"\n{sum(results)} of {len(results)} checks passed")
raise SystemExit(0 if all(results) else 1)
