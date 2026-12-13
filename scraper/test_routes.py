#!/usr/bin/env python3
"""test_routes.py - prove each $0 route, N of N, on pages we own or may automate.

Routes tested
  feed-api      official JSON/feed endpoints: the captcha is never reached
  plain-http    our own domains over urllib with robots.txt consulted first
  robots-guard  a disallowed path must be refused, not fetched (woot, tweenloft)
  render-js     Playwright Chromium on a JS shell (openrouter.ai/models) + own site
  image-ocr     ddddocr on a 24-image captcha corpus we generate ourselves
  turnstile     own page + Cloudflare's published always-pass / always-block test keys
  recaptcha     own page + Google's published v2 test key

Every case records its own error text. A route that fails says so; nothing here
invents a pass.

    python3 scraper/test_routes.py                 # everything
    python3 scraper/test_routes.py --only image-ocr,feed-api
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import socket
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

from datetime import datetime
from zoneinfo import ZoneInfo
CT = ZoneInfo("America/Chicago")

from wb_fetch import UA, http_fetch, html_to_text, robots_verdict  # noqa: E402
from free_routes import challenge as chal  # noqa: E402
from free_routes import captcha_image  # noqa: E402


def now_ct() -> str:
    return datetime.now(CT).isoformat(timespec="seconds")


def rec(case: str, target: str, ok: bool, detail: str = "", ms: int | None = None) -> dict:
    return {"case": case, "target": target, "ok": bool(ok),
            "detail": detail[:300], "ms": ms}


def timed(fn):
    t0 = time.perf_counter()
    try:
        return fn(), None, round((time.perf_counter() - t0) * 1000)
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}", round((time.perf_counter() - t0) * 1000)


# ---------------------------------------------------------------- routes
FEED = [
    ("github org repos", "https://api.github.com/orgs/RDW-Labz/repos", "full_name"),
    ("github repo", "https://api.github.com/repos/RDW-Labz/web-intel", "full_name"),
    ("hf model api", "https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct", "modelId"),
    ("openrouter models", "https://openrouter.ai/api/v1/models", "data"),
    ("own sitemap", "https://nanospatial.ai/sitemap.xml", "<urlset"),
]

OWN_PAGES = [
    ("cluerholdings.com", "https://cluerholdings.com/"),
    ("nanospatial.ai", "https://nanospatial.ai/"),
    ("game.cluerholdings.com", "https://game.cluerholdings.com/"),
]

GUARD = [
    ("woot category disallowed", "https://www.woot.com/tools/"),
    ("tweenloft no-crawl", "https://tweenloft.com/"),
]

RENDER = [
    ("openrouter JS shell", "https://openrouter.ai/models", 2000),
    ("own site render", "https://nanospatial.ai/", 200),
]


def t_feed() -> list[dict]:
    out = []
    for name, url, needle in FEED:
        def go(u=url):
            status, body, _ = http_fetch(u)
            text = body.decode("utf-8", "replace")
            return status, text
        (res, err, ms) = timed(go)
        if err:
            out.append(rec(name, url, False, err, ms))
            continue
        status, text = res
        out.append(rec(name, url, status == 200 and needle in text,
                       f"http {status}, {len(text)} chars, needle {needle!r} "
                       f"{'found' if needle in text else 'MISSING'}", ms))
    return out


def t_plain() -> list[dict]:
    out = []
    for name, url in OWN_PAGES:
        def go(u=url):
            rb = robots_verdict(u)
            if rb.get("allowed") is False:
                return rb, None, None
            status, body, hdrs = http_fetch(u)
            html = body.decode("utf-8", "replace")
            text, _, _ = html_to_text(html)
            return rb, (status, text), hdrs
        (res, err, ms) = timed(go)
        if err:
            out.append(rec(name, url, False, err, ms))
            continue
        rb, fetched, _ = res
        if fetched is None:
            out.append(rec(name, url, False, f"robots disallowed: {rb.get('note')}", ms))
            continue
        status, text = fetched
        found = chal.detect("", text)
        out.append(rec(name, url, status == 200 and len(text) > 300 and not chal.blocked(found),
                       f"http {status}, {len(text)} chars, robots={rb.get('note') or 'allow'}, "
                       f"challenge={found or 'none'}", ms))
    return out


def t_guard() -> list[dict]:
    """Pass = the guard refused. This route is about NOT fetching."""
    out = []
    for name, url in GUARD:
        def go(u=url):
            return robots_verdict(u)
        (rb, err, ms) = timed(go)
        if err:
            out.append(rec(name, url, False, err, ms))
            continue
        out.append(rec(name, url, rb.get("allowed") is False,
                       f"robots says allowed={rb.get('allowed')} rule={rb.get('matched_rule')} "
                       f"note={rb.get('note')}", ms))
    return out


def t_render(engine: str = "chromium") -> list[dict]:
    from free_routes.render_session import Session
    out = []
    with Session(engine=engine) as s:
        for name, url, minchars in RENDER:
            def go(u=url):
                return s.open(u)
            (r, err, ms) = timed(go)
            if err:
                out.append(rec(f"{name} [{engine}]", url, False, err, ms))
                continue
            found = r["challenge"]
            out.append(rec(f"{name} [{engine}]", url,
                           r["status"] == 200 and len(r["text"]) >= minchars and not chal.blocked(found),
                           f"http {r['status']}, {len(r['text'])} chars (min {minchars}), "
                           f"challenge={found or 'none'}", r["ms"]))
    return out


def t_image_ocr() -> list[dict]:
    base = os.path.join(ROOT, "data", "captcha-corpus")
    labels = json.load(open(os.path.join(base, "labels.json")))
    out = []
    for item in labels["items"]:
        path = os.path.join(base, item["file"])
        def go(p=path):
            return captcha_image.read_file(p)
        (r, err, ms) = timed(go)
        if err:
            out.append(rec(item["file"], path, False, err, ms))
            continue
        got = r["text"]
        sens = got.lower() == item["text"].lower()
        out.append(rec(item["file"], item["text"], sens,
                       f"read={got!r} want={item['text']!r} "
                       f"{'ci-match' if sens else 'MISS'}{' (strict ok)' if got == item['text'] else ''}",
                       int(r["ms"])))
    return out


def _serve(directory: str):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    handler = functools.partial(Quiet, directory=directory)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def t_widgets(engine: str) -> list[dict]:
    """Turnstile pass/fail keys and reCAPTCHA v2 test key on pages we serve."""
    from free_routes.render_session import Session
    srv, port = _serve(os.path.join(HERE, "testpages"))
    base = f"http://127.0.0.1:{port}"
    out = []
    try:
        with Session(engine=engine) as s:
            cases = [
                ("turnstile always-pass key", f"{base}/turnstile_pass.html", "turnstile", 40, True),
                ("turnstile always-block key", f"{base}/turnstile_fail.html", "turnstile", 15, False),
                ("recaptcha v2 test key", f"{base}/recaptcha_v2.html", "recaptcha", 40, True),
            ]
            for name, url, kind, wait_s, want_token in cases:
                def go(u=url, k=kind, w=wait_s):
                    r = s.open(u, settle_ms=6000)
                    tok = s.wait_token(k, timeout_s=w)
                    return r, tok
                (res, err, ms) = timed(go)
                if err:
                    out.append(rec(f"{name} [{engine}]", url, False, err, ms))
                    continue
                r, tok = res
                ok = tok["token"] == want_token
                out.append(rec(
                    f"{name} [{engine}]", url, ok,
                    f"token={'yes' if tok['token'] else 'no'} (len {tok['chars']}), "
                    f"clicked={tok['clicked']}, waited {tok['seconds']}s, "
                    f"page challenge={r['challenge'] or 'none'}"
                    + ("" if want_token else " - a token here would be a false pass"),
                    ms))
    finally:
        srv.shutdown()
    return out


# ---------------------------------------------------------------- main
def main(argv: list[str]) -> int:
    only = None
    for i, a in enumerate(argv):
        if a == "--only" and i + 1 < len(argv):
            only = {x.strip() for x in argv[i + 1].split(",")}

    def want(name):
        return only is None or name in only

    groups: list[tuple[str, list[dict]]] = []
    started = now_ct()
    plan = []
    if want("feed-api"):
        plan.append(("feed-api", t_feed))
    if want("plain-http"):
        plan.append(("plain-http", t_plain))
    if want("robots-guard"):
        plan.append(("robots-guard", t_guard))
    if want("render-js"):
        plan.append(("render-js", lambda: t_render("chromium")))
    if want("image-ocr"):
        plan.append(("image-ocr", t_image_ocr))
    if want("turnstile") or want("recaptcha"):
        plan.append(("widgets-chromium", lambda: t_widgets("chromium")))
        plan.append(("widgets-patchright", lambda: t_widgets("patchright")))

    for name, fn in plan:
        t0 = time.perf_counter()
        try:
            cases = fn()
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            cases = [rec(name, "-", False, f"{type(e).__name__}: {e}")]
        groups.append((name, cases))
        ok = sum(1 for c in cases if c["ok"])
        print(f"[{name}] {ok}/{len(cases)} passed in {time.perf_counter() - t0:.1f}s")
        for c in cases:
            print(f"   {'PASS' if c['ok'] else 'FAIL'}  {c['case']}: {c['detail']}")

    total_ok = sum(1 for _, cs in groups for c in cs if c["ok"])
    total = sum(len(cs) for _, cs in groups)
    stamp = datetime.now(CT).strftime("%Y-%m-%d")
    payload = {
        "started_at": started, "finished_at": now_ct(),
        "host": socket.gethostname(),
        "python": sys.version.split()[0],
        "routes": [{"route": n, "passed": sum(1 for c in cs if c["ok"]),
                    "n": len(cs), "cases": cs} for n, cs in groups],
        "total": {"passed": total_ok, "n": total},
    }
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    jpath = os.path.join(ROOT, "reports", f"free-routes-{stamp}.json")
    with open(jpath, "w") as fh:
        json.dump(payload, fh, indent=1)

    md = [f"# Free-route test — {stamp}", "",
          f"Run {started} → {payload['finished_at']} CT on {payload['host']}, "
          f"Python {payload['python']}. Generated by `scraper/test_routes.py`; "
          f"machine record in `reports/free-routes-{stamp}.json`.", "",
          "| route | passed | n |", "|---|---|---|"]
    md += [f"| {g['route']} | {g['passed']} | {g['n']}" for g in payload["routes"]]
    md += ["", f"**Total {total_ok}/{total}.**", ""]

    cand_path = os.path.join(ROOT, "data", "free-route-candidates.json")
    if os.path.exists(cand_path):
        cand = json.load(open(cand_path))
        md += ["## Candidates — open source, self-hosted, $0", "",
               f"Read from GitHub/HF APIs at {cand['measured_at']}; "
               f"installs measured on {cand['host']}.", "",
               "| candidate | kind | licence | stars/dl | last commit | installs here | verdict |",
               "|---|---|---|---|---|---|---|"]
        for c in cand["candidates"]:
            md.append(f"| [{c['name']}]({c['url']}) | {c['kind']} | {c['licence']} | "
                      f"{c['stars']} | {c['last_commit']} | "
                      f"{'yes' if c['installs'] else 'no'} | {c['verdict']} |")
        md += ["", "Paid solvers dropped from the plan entirely: "
                   + ", ".join(cand.get("rejected_prefix_paid", [])) + ".", ""]

    for g in payload["routes"]:
        md += [f"## {g['route']} — {g['passed']}/{g['n']}", "",
               "| case | ok | detail | ms |", "|---|---|---|---|"]
        for c in g["cases"]:
            md.append(f"| {c['case']} | {'PASS' if c['ok'] else 'FAIL'} | "
                      f"{c['detail'].replace('|', '/')} | {c['ms']} |")
        md.append("")
    with open(os.path.join(ROOT, "reports", f"free-routes-{stamp}.md"), "w") as fh:
        fh.write("\n".join(md))

    print(f"\nTOTAL {total_ok}/{total} -> {jpath}")
    return 0 if total_ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
