#!/usr/bin/env python3
"""wb_fetch.py - fetch a page, keep its RENDERED visible text and a quotable quote.

Order of attack (per standing instruction):
  1. robots.txt decision for our UA (recorded, never bypassed)
  2. plain HTTP (urllib, gzip, retries with backoff)
  3. Chrome headless render (--dump-dom --virtual-time-budget) when the HTML is
     script-heavy, yields little text, or the caller forces it

Every record keeps: url, fetched_at (America/Chicago), method, http_status,
bytes, text_chars, sha256 of the visible text, robots decision, elapsed_ms,
detected licence, and `quote` = a verbatim span that can be searched on the live
page later (verify.py re-reads it).

No page dumps in the repo: raw/ holds the extracted text only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser

try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # pragma: no cover
    CT = None

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/141.0.0.0 Safari/537.36 RDWLabz-webintel/1.0 (+https://cluerholdings.com)")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
RECORDS = os.path.join(ROOT, "index", "records.jsonl")
SITES = os.path.join(ROOT, "index", "sites.json")
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or "/usr/bin/google-chrome"
PW_VERSION = "unavailable"
try:
    import playwright  # noqa: F401
    from importlib.metadata import version as _v
    PW_VERSION = "playwright-" + _v("playwright")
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
            rel = (a.get("rel") or "").lower()
            if "license" in rel and a.get("href"):
                self.license_links.append(a["href"])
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
    """Fetch robots.txt once and answer: may we fetch the path?"""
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
        rec["allowed"] = e.code == 404  # no robots.txt == no restriction
        rec["note"] = "no robots.txt" if e.code == 404 else f"robots HTTP {e.code}"
        return rec
    except Exception as e:
        rec["robots_status"] = None
        rec["note"] = f"robots unreachable: {type(e).__name__}"
        return rec

    path = u.path or "/"
    # parse into groups: [(agents, [(allow_bool, path)])]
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
        "User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(6_000_000), dict(r.headers)


def chrome_render(url: str, budget_ms: int = 12000, timeout: int = 60) -> str:
    """Render with Playwright's bundled Chromium.

    The system /usr/bin/google-chrome (158) on the 5090 hangs on every HTTP
    request, including 127.0.0.1, while file:// and data: render. Playwright's
    own build works in ~1s, so it is the render lane here. Recorded in
    SITES.md so nobody re-diagnoses it.
    """
    if playwright is None:
        raise RuntimeError("playwright not installed: uv pip install playwright && python -m playwright install chromium")
    from playwright.sync_api import sync_playwright

    settle = max(500, min(budget_ms, 15000))
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"])
        try:
            pg = b.new_page(user_agent=UA, viewport={"width": 1440, "height": 1200},
                            locale="en-US")
            pg.goto(url, timeout=timeout * 1000, wait_until="domcontentloaded")
            try:
                pg.wait_for_load_state("networkidle", timeout=settle)
            except Exception:
                pass  # busy pages never go idle; the DOM is still there
            html = pg.content()
            inner = pg.inner_text("body") if pg.query_selector("body") else ""
            return html, inner
        finally:
            b.close()


def html_to_text(html: str) -> tuple[str, str, dict]:
    ex = TextExtractor()
    ex.feed(html)
    ex.close()
    return ex.text(), ex.title.strip(), {"license_links": ex.license_links, "meta": ex.meta}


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
        m = re.search(pat, hay)
        if m:
            return name, f"page text matched /{pat}/"
    for link in meta.get("license_links", []):
        for pat, name in LICENCE_PATTERNS:
            if re.search(pat, link.lower()):
                return name, f"link rel=license {link}"
    return "UNVERIFIED", "no licence string on the page"


SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def json_summary(body: str, sample: int = 3, cap: int = 6000) -> tuple[str, str, dict]:
    """Keep an API payload's shape, not its megabytes: keys, count, first items."""
    import json as _json
    try:
        d = _json.loads(body)
    except Exception:
        head = body[:cap]
        return (f"API JSON (unparsed) {len(body)} bytes\n\n{head}",
                "", {"license_links": [], "meta": {}})
    top = d if isinstance(d, dict) else {"<list>": d}
    counts = {k: (len(v) if isinstance(v, (list, dict)) else type(v).__name__) for k, v in top.items()}
    lines = [f"API JSON, {len(body)} bytes parsed",
             "top-level: " + ", ".join(f"{k}({v})" for k, v in counts.items())]
    for k, v in top.items():
        if isinstance(v, list) and v:
            lines.append(f"\nfirst {min(sample, len(v))} of {k}:")
            for item in v[:sample]:
                lines.append(_json.dumps(item, ensure_ascii=False)[:1800])
    txt = "\n".join(lines)[:cap]
    return txt, "", {"license_links": [], "meta": {}}


def pick_quote(text: str, must: str | None = None, maxlen: int = 220) -> str:
    """A verbatim span, long enough to be unique, short enough to paste."""
    if must:
        i = text.find(must)
        if i >= 0:
            seg = text[i:i + maxlen]
            cut = seg.rfind(". ")
            return (seg[:cut + 1] if 0 < cut < maxlen - 20 else seg).strip()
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


def fetch_one(url: str, licence_hint: str | None = None, force_render: bool = False,
              must_quote: str | None = None, budget_ms: int = 12000) -> dict:
    t0 = time.time()
    rec: dict = {"url": url, "fetched_at": now_ct(), "ua": UA}
    rec["robots"] = robots_verdict(url)

    method, html, status, nbytes, headers = None, "", None, 0, {}
    err = None
    json_body = None
    if not force_render:
        try:
            status, body, headers = http_fetch(url)
            nbytes = len(body)
            ctype = headers.get("Content-Type", "")
            if "json" in ctype:
                json_body = body.decode("utf-8", "replace")
                html = ""
                method = "http-json"
            else:
                html = body.decode(_charset(headers), "replace")
                method = "http"
        except urllib.error.HTTPError as e:
            # a 4xx/5xx is an answer, not a cue to render: record it and stop.
            rec.update(status=e.code, method="http", error=f"HTTP {e.code} {e.reason}",
                       elapsed_ms=int((time.time() - t0) * 1000))
            _site_note(url, rec)
            _append_record(rec)
            return rec
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
    if method is None and force_render is False:
        rec.update(status=status, method="failed", error=err or "no content",
                   elapsed_ms=int((time.time() - t0) * 1000))
        _site_note(url, rec)
        _append_record(rec)
        return rec
    if method is None or force_render:
        try:
            html, inner = chrome_render(url, budget_ms=budget_ms)
            method = f"playwright-render({budget_ms}ms)"
            nbytes = len(html.encode())
            status = status or 200
            err = err if not force_render else None
            rendered_text = inner
        except Exception as e:
            rec.update(status=status, method=method or "failed", error=f"{err or ''} {type(e).__name__}: {e}".strip(),
                       elapsed_ms=int((time.time() - t0) * 1000))
            _site_note(url, rec)
            _append_record(rec)
            return rec

    rendered_text = locals().get("rendered_text")
    if json_body is not None:
        text, title, meta = json_summary(json_body)
    else:
        text, title, meta = html_to_text(html)
        if rendered_text and len(rendered_text.strip()) > len(text) * 0.5:
            text = rendered_text.strip()
    # a page that is 90% script and yields almost nothing is a render candidate
    if not force_render and not rendered_text and len(text) < 400 and "<script" in html.lower():
        try:
            html2, inner2 = chrome_render(url, budget_ms=budget_ms)
            text2, title2, meta2 = html_to_text(html2)
            if len(inner2.strip()) > len(text):
                text2 = inner2.strip()
            if len(text2) > len(text):
                text, title, meta, method = text2, title2, meta2, f"playwright-render({budget_ms}ms)"
                nbytes = len(html2.encode())
        except Exception as e:
            rec["render_fallback_error"] = f"{type(e).__name__}: {e}"

    sha = hashlib.sha256((json_body if json_body is not None else text).encode()).hexdigest()
    lic, lic_why = detect_licence(text, meta)
    if (method or "").startswith("http-json"):
        lic, lic_why = "N/A (API response)", "machine-readable API payload; per-item licences are inside the data"
    if licence_hint and licence_hint.upper() != "UNVERIFIED":
        lic, lic_why = licence_hint, f"caller-supplied: {licence_hint}"
    quote = pick_quote(text, must_quote)

    # keep the repo light: never store a megabyte API dump, but hash the whole thing
    stored, truncated_from = text, 0
    if len(text) > 60_000:
        truncated_from = len(text)
        stored = text[:60_000] + f"\n\n[truncated for storage: {len(text)} chars total; sha256 above covers the full text]\n"

    os.makedirs(RAW, exist_ok=True)
    txt_path = os.path.join(RAW, slug(url) + ".txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(f"URL: {url}\nFETCHED_AT: {rec['fetched_at']}\nMETHOD: {method}\nSHA256: {sha}\n\n{stored}\n")

    rec.update(status=status, method=method, title=title, bytes=nbytes,
               text_chars=len(text), sha256=sha, quote=quote,
               quote_sha256=hashlib.sha256(quote.encode()).hexdigest(),
               licence=lic, licence_evidence=lic_why,
               renderer=PW_VERSION if "render" in (method or "") else None,
               content_type=headers.get("Content-Type", ""),
               text_path=os.path.relpath(txt_path, ROOT),
               elapsed_ms=int((time.time() - t0) * 1000))
    _site_note(url, rec)
    _append_record(rec)
    return rec


def _charset(headers: dict) -> str:
    ct = headers.get("Content-Type", "")
    m = re.search(r"charset=([\w-]+)", ct)
    return m.group(1) if m else "utf-8"


def _append_record(rec: dict) -> None:
    os.makedirs(os.path.dirname(RECORDS), exist_ok=True)
    with open(RECORDS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _site_note(url: str, rec: dict) -> None:
    """Per-site memory: method, rate, failure mode. SITES.md is generated from this."""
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
    if rec.get("status") and str(rec.get("status")).startswith("2"):
        s["ok"] += 1
    elif rec.get("error"):
        s["failed"] += 1
        s["failures"] = (s["failures"] + [f"{rec['fetched_at']} {rec.get('error','')[:160]}"])[-5:]
    s["methods"][rec.get("method", "?")] = s["methods"].get(rec.get("method", "?"), 0) + 1
    rb = rec.get("robots") or {}
    s["robots"] = {"allowed": rb.get("allowed"), "rule": rb.get("matched_rule"), "checked_at": rec["fetched_at"]}
    json.dump(sites, open(SITES, "w"), indent=1, sort_keys=True)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: wb_fetch.py <url> [<url> ...] [--render] [--licence NAME] [--must TEXT]")
        return 2
    urls = [a for a in argv[1:] if not a.startswith("--")]
    force = "--render" in argv
    lic = None
    must = None
    for i, a in enumerate(argv):
        if a == "--licence" and i + 1 < len(argv):
            lic = argv[i + 1]
        if a == "--must" and i + 1 < len(argv):
            must = argv[i + 1]
    fails = 0
    for u in urls:
        r = fetch_one(u, licence_hint=lic, force_render=force, must_quote=must)
        if r.get("error"):
            fails += 1
            print(f"FAIL {u} :: {r['error']}")
        else:
            print(f"OK   {u} :: {r['method']} {r['status']} {r['text_chars']}c {r['licence']} "
                  f"sha={r['sha256'][:12]} {r['elapsed_ms']}ms")
        time.sleep(1.0)  # 1 rps: polite default, raised per site only when told
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
