"""Open the page on a phone and a desk screen with every outside request refused.

python tests/browser_smoke.py docs/site
"""

import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def exercise(page, base, width):
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    page.set_default_timeout(20000)
    page.goto(base + "/", wait_until="networkidle")
    assert page.inner_text("#f-national") == "1,718"
    assert page.locator("#map path").count() == 27
    assert page.locator("#map circle").count() == 27
    assert page.inner_text("#c-kwh") == "1,822"
    page.locator('#map path[data-iso="EG-WAD"]').click()
    assert page.inner_text("#c-kwh") == "1,857" and "Wadi" in page.inner_text("#c-name")
    page.select_option("#gov", "EG-ALX")
    assert "الإسكندرية" in page.inner_text("#c-name")
    assert page.locator("#c-months rect").count() == 12
    assert page.locator("#scatter circle").count() == 27
    first = page.inner_text("#r-out")
    assert "the best this roof can do" in first
    page.select_option("#r-face", "west")
    assert "less than facing south" in page.inner_text("#r-out")
    page.select_option("#r-tilt", "0")
    assert "laid flat" in page.inner_text("#r-out")
    assert page.locator("#session li").count() == 6
    assert page.locator("#session li.err").count() == 2
    page.locator(".hero-photo img").evaluate("image => image.decode()")
    assert page.evaluate("document.fonts.check('400 40px Rakkas')")
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert not errors, errors


if __name__ == "__main__":
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/site").resolve()
    handler = partial(Quiet, directory=str(site))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{http.server_port}"
        with sync_playwright() as p:
            browser = p.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
            for width, height in [(390, 844), (1280, 900)]:
                tab = browser.new_page(viewport={"width": width, "height": height})
                exercise(tab, base, width)
                print("Passed", width)
                if os.getenv("SHOTS"):
                    tab.screenshot(path=f"{os.getenv('SHOTS')}/full-{width}.png", full_page=True)
                tab.close()
            browser.close()
        http.shutdown()
