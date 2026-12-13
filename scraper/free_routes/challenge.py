"""challenge.py - recognise a challenge page from its HTML and visible text.

A fetch that returns 200 with a Cloudflare interstitial, a reCAPTCHA iframe or a
Turnstile widget is a FAILED fetch. Call this on every response so the record
says "challenge: cloudflare-interstitial" instead of quoting the challenge page.
"""
from __future__ import annotations

MARKERS = [
    ("cloudflare-interstitial", ["just a moment", "checking your browser",
                                 "_cf_chl_opt", "cf-browser-verification",
                                 "challenge-platform/h/b/"]),
    ("turnstile", ["cf-turnstile", "challenges.cloudflare.com/turnstile"]),
    ("recaptcha", ["g-recaptcha-response", "recaptcha/api.js",
                   "www.google.com/recaptcha"]),
    ("hcaptcha", ["h-captcha-response", "hcaptcha.com/1/api.js"]),
    ("datadome", ["captcha-delivery.com", "datadome"]),
    ("access-login", ["sign-in required"]),
    ("akamai", ["_abck", "ak_bmsc"]),
]

# A page can carry the widget script without being blocked; these are the
# markers that mean "you did not get the content".
BLOCKING = {"cloudflare-interstitial", "access-login", "datadome", "akamai"}


def detect(html: str, text: str = "") -> list[str]:
    """Return the challenge families visible in this response (empty = clean)."""
    blob = ((html or "") + "\n" + (text or "")).lower()
    return [name for name, needles in MARKERS if any(n in blob for n in needles)]


def blocked(found: list[str]) -> bool:
    return any(f in BLOCKING for f in found)
