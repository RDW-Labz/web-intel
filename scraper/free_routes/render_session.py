"""render_session.py - a real browser session, for challenges that need one.

Two engines, both Apache-2.0 and both ours to run:
  chromium    Playwright's bundled Chromium (used by scraper/wb_fetch.py)
  patchright  patchright's patched Chromium - same API, fewer automation leaks

A persistent profile is the point: the clearance cookie (cf_clearance for
Turnstile, the reCAPTCHA session) lives in the profile, so the second visit to a
site we are allowed to automate costs one page load and no challenge at all.
Nothing here solves a captcha out of band; the browser simply is a browser.

    python3 -m free_routes.render_session URL [--engine patchright] [--profile DIR]
"""
from __future__ import annotations

import os
import sys
import time

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/158.0.0.0 Safari/537.36 RDWLabz-webintel/1.0 (+https://cluerholdings.com)")

DEFAULT_PROFILE = os.path.expanduser("~/.local/share/rdw-webintel/profiles/default")
LAUNCH_ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-blink-features=AutomationControlled"]

TOKEN_SELECTORS = {
    "turnstile": "input[name=cf-turnstile-response]",
    "recaptcha": "textarea[name=g-recaptcha-response], #g-recaptcha-response",
    "hcaptcha": "textarea[name=h-captcha-response]",
}


def _api(engine: str):
    if engine == "patchright":
        from patchright.sync_api import sync_playwright
    elif engine == "chromium":
        from playwright.sync_api import sync_playwright
    else:
        raise ValueError(f"unknown engine {engine!r} (chromium|patchright)")
    return sync_playwright


class Session:
    """Persistent-profile browser context. Use as a context manager."""

    def __init__(self, engine: str = "chromium", profile_dir: str | None = None,
                 headless: bool = True):
        self.engine = engine
        self.profile_dir = profile_dir or DEFAULT_PROFILE
        self.headless = headless
        self._pw = None
        self._ctx = None

    def __enter__(self) -> "Session":
        os.makedirs(self.profile_dir, exist_ok=True)
        self._pw = _api(self.engine)().start()
        kw = dict(
            user_data_dir=self.profile_dir,
            headless=self.headless,
            args=LAUNCH_ARGS,
            locale="en-US",
            viewport={"width": 1440, "height": 1000},
            user_agent=UA,
        )
        if self.engine == "patchright":
            # patchright launches its own patched build; the system Chrome on this
            # box cannot reach the network at all, so never pass channel="chrome".
            self._ctx = self._pw.chromium.launch_persistent_context(**kw)
        else:
            self._ctx = self._pw.chromium.launch_persistent_context(**kw)
        return self

    def __exit__(self, *exc):
        try:
            if self._ctx:
                self._ctx.close()
        finally:
            if self._pw:
                self._pw.stop()

    def page(self):
        pages = self._ctx.pages
        return pages[0] if pages else self._ctx.new_page()

    # -- one fetch -------------------------------------------------------
    def open(self, url: str, settle_ms: int = 8000, timeout: int = 45,
             wait_text: str | None = None) -> dict:
        """Load a URL, settle, return {status, url, text, html, challenge, ms}."""
        from . import challenge as chal

        pg = self.page()
        t0 = time.perf_counter()
        resp = pg.goto(url, timeout=timeout * 1000, wait_until="domcontentloaded")
        try:
            pg.wait_for_load_state("networkidle", timeout=settle_ms)
        except Exception:
            pass  # busy pages never go idle; the DOM is there anyway
        if wait_text:
            try:
                pg.wait_for_selector(f"text={wait_text}", timeout=settle_ms)
            except Exception:
                pass
        text = pg.inner_text("body") if pg.query_selector("body") else ""
        html = pg.content()
        return {
            "status": resp.status if resp else None,
            "url": pg.url,
            "text": text,
            "html": html,
            "challenge": chal.detect(html, text),
            "ms": round((time.perf_counter() - t0) * 1000),
        }

    # -- widget token ----------------------------------------------------
    def wait_token(self, kind: str = "turnstile", timeout_s: int = 40,
                   click: bool = True) -> dict:
        """Wait for the widget to put a token in the DOM. Clicking the checkbox is
        what a person does; it is not a bypass."""
        sel = TOKEN_SELECTORS[kind]
        pg = self.page()
        deadline = time.time() + timeout_s
        clicked = False
        while time.time() < deadline:
            el = pg.query_selector(sel)
            val = (el.input_value() or "") if el else ""
            if val:
                return {"token": True, "chars": len(val), "clicked": clicked,
                        "seconds": round(timeout_s - (deadline - time.time()), 1)}
            if click and not clicked:
                # the widget lives in an iframe; try each frame for the checkbox
                for fr in pg.frames:
                    try:
                        box = fr.query_selector("input[type=checkbox], #challenge-stage, body")
                        if box and fr != pg.main_frame:
                            box.click(timeout=2000, force=True)
                            clicked = True
                            break
                    except Exception:
                        continue
            time.sleep(0.5)
        el = pg.query_selector(sel)
        val = (el.input_value() or "") if el else ""
        return {"token": bool(val), "chars": len(val), "clicked": clicked,
                "seconds": timeout_s, "timeout": True}

    def cookies_for(self, host: str) -> list[dict]:
        return [{"name": c["name"], "domain": c.get("domain"),
                 "expires": c.get("expires")}
                for c in self._ctx.cookies() if host in (c.get("domain") or "")]


def main(argv: list[str]) -> int:
    engine = "chromium"
    profile = None
    args = []
    it = iter(argv)
    for a in it:
        if a == "--engine":
            engine = next(it)
        elif a == "--profile":
            profile = next(it)
        elif a == "--visible":
            profile = profile
        else:
            args.append(a)
    if not args:
        print(__doc__)
        return 2
    with Session(engine=engine, profile_dir=profile) as s:
        r = s.open(args[0])
        print(f"engine={engine} status={r['status']} ms={r['ms']} "
              f"chars={len(r['text'])} challenge={r['challenge'] or 'none'}")
        print(r["text"][:800])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
