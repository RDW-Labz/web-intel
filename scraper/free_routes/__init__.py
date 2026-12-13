"""Free routes - the $0 replacement for paid captcha solvers.

Every engine here is self-hosted and licence-clean:

  captcha_image   ddddocr (MIT), an ONNX OCR model, runs on CPU - no GPU lane
                  is touched, so it can run while strata holds the 5090.
  render_session  Playwright (Apache-2.0) or patchright (Apache-2.0) with a
                  persistent profile: a real browser clears Turnstile and
                  reCAPTCHA by itself, so no solver vendor is called.
  challenge       says out loud that a page is a challenge page instead of
                  pretending the fetch worked.

Rules kept in code, not in prose:
  * robots.txt is consulted before any fetch (scraper/wb_fetch.robots_verdict);
    a disallowed path is never rendered, challenge or not.
  * no third-party solver endpoint, no API key, no subscription.
  * a route that fails reports its exception; nothing here invents a pass.
"""

VERSION = "1.0"
