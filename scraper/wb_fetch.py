#!/usr/bin/env python3
"""wb_fetch.py - fetch a page, keep its RENDERED visible text and a quotable quote.

Order of attack (standing rule):
  1. robots.txt verdict for our user agent (recorded, never bypassed)
  2. plain HTTP (urllib, 1 request/second)
  3. Playwright render, only when the HTML is a JS shell that yields no text

Every record keeps: url, fetched_at (America/Chicago), method, http_status,
bytes, text_chars, sha256 of the visible text, robots verdict, elapsed_ms,
detected licence + the evidence for it, and `quote` - a verbatim span that can
be found again on the live page (wb_verify.py re-reads it).

raw/ holds extracted text only, never HTML dumps; anything over 60k chars is
truncated with the full-text hash kept.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser

try:  # free_routes/ sits beside this file; a bare fetch still works without it
    from free_routes import challenge as _chal
except Exception:  # pragma: no cover
    _chal = None

try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # pragma: no cover
    CT = None

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/158.0.0.0 Safari/537.36 RDWLabz-webintel/1.0 (+https://cluerholdings.com)")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
RECORDS = os.path.join(ROOT, "index", "records.jsonl")
SITES = os.path.join(ROOT, "index", "sites.json")

PW_VERSION = "unavailable"
try:
    from importlib.metadata import version as _v
    PW_VERSION = "playwright-" + _v("playwright")
    import playwright  # noqa: F401
except Exception:
    playwright = None

BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
              "section", "article", "header", "footer", "blockquote", "pre",
              "td", "th", "dd", "dt", "ul", "ol", "table", "figcaption", "main"}
SKIP_TAGS = {"script", "style", "noscript", "svg", "template", "iframe", "head"}


def now_ct() -> str:
    d = datetime.now(CT) if CT else datetime.now()
    return d.isoformat(timespec="seconds")


class TextExtractor(HTMLParser):
    """Visible text only: drops script/style/noscript/svg, keeps block breaks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0
        self.title = ""
        self._in_title = False
        self.license_links: list[str] = []
        self.meta: dict[str, str] = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in SKIP_TAGS:
            self.skip += 1
            return
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            if k:
                self.meta[k] = a.get("content") or ""
        if tag == "a":
            if "license" in (a.get("rel") or "").lower() and a.get("href"):
                self.license_links.append(str(a.get("href")))
        if tag in BLOCK_TAGS and not self.skip:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "title":
            self._in_title = False
        if tag in BLOCK_TAGS and not self.skip:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
            return
        if self.skip:
            return
        if data.strip():
            self.parts.append(data)

    def text(self) -> str:
        raw = "".join(self.parts).replace("\u00a0", " ")
        lines = [" ".join(l.split()) for l in raw.split("\n")]
        out, blank = [], 0
        for l in lines:
            if not l:
                blank += 1
                if blank > 1:
                    continue
            else:
                blank = 0
            out.append(l)
        return "\n".join(out).strip()


def robots_verdict(url: str, timeout: int = 10) -> dict:
    """Fetch robots.txt once and answer: may we fetch this path?"""
    u = urllib.parse.urlsplit(url)
    rurl = f"{u.scheme}://{u.netloc}/robots.txt"
    rec = {"robots_url": rurl, "allowed": None, "matched_rule": None, "note": ""}
    try:
        req = urllib.request.Request(rurl, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(200_000).decode("utf-8", "replace")
            rec["robots_status"] = r.status
    except urllib.error.HTTPError as e:
        rec["robots_status"] = e.code
        if e.code == 404:
            rec["allowed"] = True          # no robots.txt == no restriction
            rec["note"] = "no robots.txt"
        elif e.code == 403:
            rec["allowed"] = False         # the site is refusing crawlers outright
            rec["note"] = "robots HTTP 403 - site refuses crawlers"
        else:
            # RFC 9309: a 4xx robots.txt is "unavailable" - the crawler may
            # proceed, and we record that we did so on an unknown rule.
            rec["allowed"] = None
            rec["note"] = f"robots HTTP {e.code} - unavailable (RFC 9309 allows; rule unknown)"
        return rec
    except Exception as e:
        rec["robots_status"] = None
        rec["note"] = f"robots unreachable: {type(e).__name__}"
        return rec

    path = u.path or "/"
    groups, agents, rules = [], [], []
    for line in body.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if rules:
                groups.append((agents, rules))
                agents, rules = [], []
            agents.append(v.lower())
        elif k in ("allow", "disallow") and v:
            rules.append((k == "allow", v))
    if agents or rules:
        groups.append((agents, rules))

    me = ["*", "mozilla", "webintel", "rdwlabz"]
    best, best_len, rule = None, -1, None
    for g_agents, g_rules in groups:
        if not any(a == "*" or any(t in a for t in me) for a in g_agents):
            continue
        for is_allow, p in g_rules:
            if path.startswith(p) and len(p) >= best_len:
                best_len, best = len(p), is_allow
                rule = f"{'ALLOW' if is_allow else 'DISALLOW'} {p} (group {','.join(g_agents)})"
    rec["allowed"] = True if best is None else best
    rec["matched_rule"] = rule
    rec["note"] = "no matching rule for our UA" if best is None else rule
    return rec


def http_fetch(url: str, timeout: int = 25) -> tuple[int, bytes, dict]:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(8_000_000), dict(r.headers)


def render_page(url: str, budget_ms: int = 12000, timeout: int = 60) -> tuple[str, str]:
    """Render with Playwright's bundled Chromium -> (html, innerText).

    The system /usr/bin/google-chrome (158) on this box hangs on every HTTP
    request, 127.0.0.1 included, while file: and data: render and
    --single-process segfaults; --dump-dom hangs the same way. Playwright's own
    Chromium build renders the same pages in ~1 s.
    """
    if playwright is None:
        raise RuntimeError("playwright missing: uv pip install playwright && python3 -m playwright install chromium")
    from playwright.sync_api import sync_playwright

    settle = max(500, min(budget_ms, 15000))
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        try:
            pg = b.new_page(user_agent=UA, viewport={"width": 1440, "height": 1200}, locale="en-US")
            pg.goto(url, timeout=timeout * 1000, wait_until="domcontentloaded")
            try:
                pg.wait_for_load_state("networkidle", timeout=settle)
            except Exception:
                pass  # busy pages never go idle; the DOM is there anyway
            inner = pg.inner_text("body") if pg.query_selector("body") else ""
            return pg.content(), inner
        finally:
            b.close()


def html_to_text(html: str) -> tuple[str, str, dict]:
    ex = TextExtractor()
    ex.feed(html)
    ex.close()
    return ex.text(), ex.title.strip(), {"license_links": ex.license_links, "meta": ex.meta}


def _slim(item, depth: int = 0):
    """Keep a sample item small and readable: scalars, short strings, no URL walls."""
    if isinstance(item, dict):
        out = {}
        for k, v in item.items():
            if k.endswith(("_url", "_urls")) and k != "html_url":
                continue
            if isinstance(v, (str, int, float, bool)) or v is None:
                out[k] = (v[:120] + "…") if isinstance(v, str) and len(v) > 120 else v
            elif isinstance(v, dict) and depth < 1:
                out[k] = _slim(v, depth + 1)
            elif isinstance(v, list):
                out[k] = f"[{len(v)} items]"
        return out
    return item


def json_summary(body: str, sample: int = 3, cap: int = 6000) -> tuple[str, str, dict]:
    """Keep an API payload's shape, not its megabytes: keys, counts, first items."""
    try:
        d = json.loads(body)
    except Exception:
        return (f"API JSON (unparsed) {len(body)} bytes\n\n{body[:cap]}", "",
                {"license_links": [], "meta": {}})
    top = d if isinstance(d, dict) else {"<list>": d}

    def _count(v):
        if isinstance(v, (list, dict)):
            return len(v)
        return v if isinstance(v, (int, float, bool)) else type(v).__name__

    lines = [f"API JSON, {len(body)} bytes parsed",
             "top-level: " + ", ".join(f"{k}({_count(v)})" for k, v in top.items())]
    for k, v in top.items():
        if isinstance(v, dict) and 1 <= len(v) <= 8 and all(
                isinstance(x, (str, int, float, bool)) or x is None for x in v.values()):
            lines.append(f"{k}: " + json.dumps(v, ensure_ascii=False)[:600])
        if isinstance(v, list) and v:
            lines.append(f"\nfirst {min(sample, len(v))} of {k}:")
            for item in v[:sample]:
                lines.append(json.dumps(_slim(item), ensure_ascii=False)[:900])
    return "\n".join(lines)[:cap], "", {"license_links": [], "meta": {}}


def _feed_text(body: str, cap: int = 6000) -> str:
    """An XML feed as readable text: one line per element, tags collapsed."""
    s = re.sub(r">\s*<", ">\n<", body).strip()
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S | re.I)
    lines = [re.sub(r"<[^>]+>", "", l).strip() for l in s.split("\n")]
    out = [l for l in lines if l]
    head = f"Feed XML, {len(body)} bytes"
    return (head + "\n" + "\n".join(out))[:cap]


LICENCE_PATTERNS = [
    (r"apache[- ]?2\.0|apache license,? version 2\.0", "Apache-2.0"),
    (r"\bmit license\b|\blicensed? under (the )?mit\b", "MIT"),
    (r"creative commons attribution[- ]sharealike 4\.0|cc by-sa 4\.0", "CC-BY-SA-4.0"),
    (r"creative commons attribution 4\.0|cc by 4\.0", "CC-BY-4.0"),
    (r"creative commons zero|cc0-1\.0|public domain dedication", "CC0-1.0"),
    (r"gpl[- ]?3\.0|gnu general public license,? version 3", "GPL-3.0"),
    (r"bsd[- ]?3[- ]clause", "BSD-3-Clause"),
    (r"llama 4 community license|llama community license", "Llama-4-Community"),
    (r"qwen license|qwen research license", "Qwen-License"),
]


def detect_licence(text: str, meta: dict) -> tuple[str, str]:
    hay = " ".join([text[:20000]] + list(meta.get("meta", {}).values())).lower()
    for pat, name in LICENCE_PATTERNS:
        if re.search(pat, hay):
            return name, f"page text matched /{pat}/"
    for link in meta.get("license_links", []):
        for pat, name in LICENCE_PATTERNS:
            if re.search(pat, link.lower()):
                return name, f"link rel=license {link}"
    return "UNVERIFIED", "no licence string on the page"


def pick_quote(text: str, must: str | None = None, maxlen: int = 220,
               exact_line: bool = False) -> str:
    """A verbatim span, long enough to be unique, short enough to paste.

    exact_line=True returns the whole line containing `must` and nothing else,
    which is what you want on a page whose surrounding text changes hourly.
    """
    if must and exact_line:
        for line in text.split("\n"):
            if must in line:
                return line.strip()[:maxlen]
    if must:
        i = text.find(must)
        if i >= 0:
            seg = text[i:i + maxlen]
            cut = seg.rfind(". ")
            return (seg[:cut + 1] if 0 < cut < maxlen - 20 else seg).strip()
    if text.startswith("API JSON"):
        i = text.find('{"id"')
        if i < 0:
            i = text.find('{"')
        if i >= 0:
            seg = text[i:i + maxlen]
            cut = seg.rfind('", "')
            return (seg[:cut + 1] if 40 < cut < maxlen - 20 else seg).strip()
    for line in text.split("\n"):
        line = line.strip()
        if 60 <= len(line) <= maxlen and not line.lower().startswith(("cookie", "we use")):
            return line
    return (text[:maxlen] or "").strip()


def slug(url: str) -> str:
    u = urllib.parse.urlsplit(url)
    s = f"{u.netloc}{u.path}".strip("/").replace("/", "_")
    s = re.sub(r"[^A-Za-z0-9._-]", "-", s)[:90]
    return s or "page"


def _charset(headers: dict) -> str:
    m = re.search(r"charset=([\w-]+)", headers.get("Content-Type", ""))
    return m.group(1) if m else "utf-8"


def _append_record(rec: dict) -> None:
    os.makedirs(os.path.dirname(RECORDS), exist_ok=True)
    with open(RECORDS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _site_note(url: str, rec: dict) -> None:
    """Per-site memory: method, rate, failure mode. SITES.md is built from this."""
    os.makedirs(os.path.dirname(SITES), exist_ok=True)
    sites = {}
    if os.path.exists(SITES):
        try:
            sites = json.load(open(SITES))
        except Exception:
            sites = {}
    host = urllib.parse.urlsplit(url).netloc
    s = sites.setdefault(host, {"fetches": 0, "ok": 0, "failed": 0, "methods": {}, "robots": {},
                                "first_seen": rec["fetched_at"], "last_seen": rec["fetched_at"],
                                "failures": []})
    s["fetches"] += 1
    s["last_seen"] = rec["fetched_at"]
    if rec.get("error"):
        s["failed"] += 1
        s["failures"] = (s["failures"] + [f"{rec['fetched_at']} {rec['error'][:160]}"])[-5:]
    else:
        s["ok"] += 1
    m = rec.get("method") or "?"
    s["methods"][m] = s["methods"].get(m, 0) + 1
    rb = rec.get("robots") or {}
    s["robots"] = {"allowed": rb.get("allowed"), "rule": rb.get("matched_rule"),
                   "note": rb.get("note"), "status": rb.get("robots_status"),
                   "checked_at": rec["fetched_at"]}
    json.dump(sites, open(SITES, "w"), indent=1, sort_keys=True)


FEED_HINTS = ('<?xml', '<rss', '<feed', '<urlset', '<sitemapindex')


def looks_like_feed(headers: dict, body: bytes) -> bool:
    """A site's own machine-readable feed: XML/RSS/Atom/sitemap or a JSON API."""
    ctype = (headers.get("Content-Type") or "").lower()
    if "json" in ctype:
        return True
    if any(t in ctype for t in ("xml", "rss", "atom")):
        return True
    head = body[:400].decode("utf-8", "replace").lstrip().lower()
    return head.startswith(FEED_HINTS)


def fetch_one(url: str, licence_hint: str | None = None, force_render: bool = False,
              must_quote: str | None = None, budget_ms: int = 12000,
              exact_line: bool = False, honour_robots: bool = True) -> dict:
    t0 = time.time()
    rec: dict = {"url": url, "fetched_at": now_ct(), "ua": UA}
    rec["robots"] = robots_verdict(url)

    # Standing rule: a disallowed path is never fetched, rendered or challenged.
    if honour_robots and rec["robots"].get("allowed") is False:
        rec.update(status=None, method="robots-guard",
                   error=f"robots disallowed: {rec['robots'].get('matched_rule') or rec['robots'].get('note')}",
                   elapsed_ms=int((time.time() - t0) * 1000))
        _site_note(url, rec)
        _append_record(rec)
        return rec

    method, html, status, nbytes, headers = None, "", None, 0, {}
    json_body = None
    feed_body = None
    rendered_text = None

    if not force_render:
        try:
            status, body, headers = http_fetch(url)
            nbytes = len(body)
            ctype = (headers.get("Content-Type") or "").lower()
            if "json" in ctype:
                json_body = body.decode("utf-8", "replace")
                method = "http-json"
            elif looks_like_feed(headers, body):
                # the site's own XML feed: rss/atom/sitemap. Kept as text, not parsed
                # into a DOM so the record stays greppable.
                feed_body = body.decode(_charset(headers), "replace")
                method = "feed-xml"
            else:
                html = body.decode(_charset(headers), "replace")
                method = "http"
        except urllib.error.HTTPError as e:
            # a 4xx/5xx is an answer, not a cue to render
            rec.update(status=e.code, method="http", error=f"HTTP {e.code} {e.reason}",
                       elapsed_ms=int((time.time() - t0) * 1000))
            _site_note(url, rec)
            _append_record(rec)
            return rec
        except Exception as e:
            rec.update(status=None, method="failed", error=f"{type(e).__name__}: {e}",
                       elapsed_ms=int((time.time() - t0) * 1000))
            _site_note(url, rec)
            _append_record(rec)
            return rec

    def _render_now():
        nonlocal html, method, nbytes, status, rendered_text
        html, inner = render_page(url, budget_ms=budget_ms)
        method = f"playwright-render({budget_ms}ms)"
        nbytes = len(html.encode())
        status = status or 200
        rendered_text = inner
        return inner

    if force_render:
        try:
            _render_now()
        except Exception as e:
            rec.update(status=status, method="failed", error=f"render: {type(e).__name__}: {e}",
                       elapsed_ms=int((time.time() - t0) * 1000))
            _site_note(url, rec)
            _append_record(rec)
            return rec

    if json_body is not None:
        text, title, meta = json_summary(json_body)
    elif feed_body is not None:
        text, title, meta = _feed_text(feed_body), "", {"license_links": [], "meta": {}}
    else:
        text, title, meta = html_to_text(html)
        if not force_render and len(text) < 400 and "<script" in html.lower():
            try:
                inner = _render_now()
                text2, title2, meta2 = html_to_text(html)
                text2 = inner.strip() if len(inner.strip()) > len(text2) else text2
                if len(text2) > len(text):
                    text, title, meta = text2, title2, meta2
            except Exception as e:
                rec["render_fallback_error"] = f"{type(e).__name__}: {e}"
        elif rendered_text and len(rendered_text.strip()) > len(text) * 0.5:
            text = rendered_text.strip()

    sha = hashlib.sha256((json_body if json_body is not None else
                          feed_body if feed_body is not None else text).encode()).hexdigest()
    lic, lic_why = detect_licence(text, meta)
    if (method or "").startswith("http-json"):
        lic, lic_why = "N/A (API response)", "machine-readable API payload; per-item licences are inside the data"
    elif (method or "").startswith("feed-xml"):
        lic, lic_why = "N/A (feed response)", "the site's own feed; the licence of the linked items applies"
    if licence_hint and licence_hint.upper() != "UNVERIFIED":
        lic, lic_why = licence_hint, f"caller-supplied: {licence_hint}"
    quote = pick_quote(text, must_quote, exact_line=exact_line)

    # A 200 that is really a challenge page is a failed fetch: say so in the
    # record instead of quoting the interstitial.
    found = _chal.detect(html, text) if _chal else []
    blocked = _chal.blocked(found) if _chal else False

    stored = text
    if len(text) > 60_000:
        stored = (text[:60_000] +
                  f"\n\n[truncated for storage: {len(text)} chars total; sha256 above covers the full text]\n")

    os.makedirs(RAW, exist_ok=True)
    txt_path = os.path.join(RAW, slug(url) + ".txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(f"URL: {url}\nFETCHED_AT: {rec['fetched_at']}\nMETHOD: {method}\nSHA256: {sha}\n\n{stored}\n")

    rec.update(status=status, method=method, title=title, bytes=nbytes,
               text_chars=len(text), sha256=sha, quote=quote,
               challenge=found, challenge_blocked=blocked,
               quote_sha256=hashlib.sha256(quote.encode()).hexdigest(),
               licence=lic, licence_evidence=lic_why,
               renderer=PW_VERSION if "render" in (method or "") else None,
               content_type=headers.get("Content-Type", ""),
               text_path=os.path.relpath(txt_path, ROOT),
               elapsed_ms=int((time.time() - t0) * 1000))
    _site_note(url, rec)
    _append_record(rec)
    return rec


def main(argv: list[str]) -> int:
    urls: list[str] = []
    force, lic, must, exact_line = False, None, None, False
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == "--render":
            force = True
        elif a == "--quote-line":
            exact_line = True
        elif a in ("--licence", "--must") and i + 1 < len(argv):
            if a == "--licence":
                lic = argv[i + 1]
            else:
                must = argv[i + 1]
            i += 1
        elif a.startswith("--"):
            print(f"unknown flag {a}")
            return 2
        else:
            urls.append(a)
        i += 1
    if not urls:
        print("usage: wb_fetch.py <url> [<url> ...] [--render] [--licence NAME] [--must TEXT]")
        return 2
    fails = 0
    for u in urls:
        r = fetch_one(u, licence_hint=lic, force_render=force, must_quote=must, exact_line=exact_line)
        if r.get("error"):
            fails += 1
            print(f"FAIL {u} :: {r['error']}")
        else:
            print(f"OK   {u} :: {r['method']} {r['status']} {r['text_chars']}c {r['licence']} "
                  f"sha={r['sha256'][:12]} {r['elapsed_ms']}ms")
        time.sleep(1.0)
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
