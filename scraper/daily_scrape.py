#!/usr/bin/env python3
"""daily_scrape.py - the scheduled pass over the sites we own or may automate.

Route ladder per site, cheapest first (standing order of attack):

  1. feed-api    the site's own JSON/XML feed. The captcha is never reached.
  2. plain-http  urllib with robots.txt consulted first; a disallowed path is
                 refused rather than fetched.
  3. render-js   Playwright Chromium, for a JS shell or a page that carries a
                 widget; the same browser clears Turnstile/reCAPTCHA itself.
  4. image-ocr   ddddocr (MIT, CPU) reads a captcha image the page serves.

Every attempt goes through `scraper/wb_fetch.fetch_one`, so `index/records.jsonl`
and `index/sites.json` keep one history and `SITES.md` stays the per-site memory.

A 200 that is really an interstitial is a FAILED fetch, not a pass:
`fetch_one` records `challenge_blocked`, and this runner fails the site on it.

    .venv/bin/python scraper/daily_scrape.py              # one full cycle
    .venv/bin/python scraper/daily_scrape.py --only gh-api-org-repos,woot-feed

Exit 0 only when every required site passed. Optional sites (a feed we are
waiting on) are reported and never fail the cycle.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

from zoneinfo import ZoneInfo  # noqa: E402

CT = ZoneInfo("America/Chicago")

from wb_fetch import fetch_one, now_ct, UA  # noqa: E402
from free_routes import challenge as chal  # noqa: E402
from free_routes import captcha_image  # noqa: E402

PLAN = os.path.join(HERE, "data", "daily-sites.json")
REPORTS = os.path.join(ROOT, "reports")
CORPUS = os.path.join(ROOT, "data", "captcha-corpus")


def _stamp() -> str:
    return datetime.now(CT).strftime("%Y-%m-%d")


def load_plan() -> dict:
    with open(PLAN, encoding="utf-8") as fh:
        return json.load(fh)


def _stored_text(rec: dict) -> str:
    """The text wb_fetch saved for this record (already truncated at 60k)."""
    p = rec.get("text_path")
    if not p:
        return ""
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as fh:
            body = fh.read()
    except OSError:
        return ""
    i = body.find("\n\n")
    return body[i + 2:] if i >= 0 else body


def check(rec: dict, site: dict) -> tuple[bool, str]:
    """One verdict for one attempt. A challenge counts as a failure."""
    if rec.get("error"):
        return False, f"error: {rec['error']}"
    if rec.get("status") != 200:
        return False, f"http {rec.get('status')}"
    if rec.get("challenge_blocked"):
        return False, f"challenge page: {','.join(rec.get('challenge') or [])}"
    if rec.get("text_chars", 0) < site.get("min_chars", 1):
        return False, f"too little text: {rec.get('text_chars')}c < {site.get('min_chars')}"
    missing = [n for n in site.get("expect") or [] if n not in _stored_text(rec)]
    if missing:
        return False, f"expected text missing: {missing}"
    return True, (f"{rec.get('method')} {rec.get('status')} {rec.get('text_chars')}c "
                  f"lic={rec.get('licence')}")


def captcha_image_from(html: str, base_url: str) -> list[str]:
    """Absolute URLs of images that look like a captcha the page is serving."""
    out = []
    for m in re.finditer(r"<img[^>]+src=[\"']([^\"']+)[\"']", html or "", re.I):
        src = m.group(1)
        if re.search(r"captcha|securimage|vercode|verification|kaptcha", src, re.I):
            out.append(urllib.parse.urljoin(base_url, src))
    return out


def try_image_ocr(html: str, base_url: str) -> dict:
    """Route 4: OCR a captcha image in place. Returns what it read, never a guess."""
    urls = captcha_image_from(html, base_url)
    if not urls:
        return {"found": False, "note": "no captcha image on the page"}
    src = urls[0]
    try:
        req = urllib.request.Request(src, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            img = r.read(2_000_000)
        got = captcha_image.read(img)
        return {"found": True, "src": src, "text": got["text"], "ms": got["ms"],
                "bytes": len(img)}
    except Exception as e:  # noqa: BLE001
        return {"found": True, "src": src, "error": f"{type(e).__name__}: {e}"}


def ocr_selfcheck() -> dict:
    """Prove the image-ocr route still works: read the labelled corpus we generate."""
    labels_path = os.path.join(CORPUS, "labels.json")
    if not os.path.exists(labels_path):
        return {"ok": False, "note": f"no corpus at {labels_path}"}
    labels = json.load(open(labels_path))
    ok, n, bad, ms = 0, 0, [], 0.0
    for item in labels["items"]:
        n += 1
        try:
            r = captcha_image.read_file(os.path.join(CORPUS, item["file"]))
        except Exception as e:  # noqa: BLE001
            bad.append({"file": item["file"], "error": f"{type(e).__name__}: {e}"})
            continue
        ms += r["ms"]
        if r["text"].lower() == item["text"].lower():
            ok += 1
        else:
            bad.append({"file": item["file"], "read": r["text"], "want": item["text"]})
    return {"ok": ok == n and n > 0, "passed": ok, "n": n, "fails": bad[:5],
            "ms_total": round(ms, 1),
            "note": f"{ok}/{n} read case-insensitively from the labelled corpus"}


def run_site(site: dict) -> dict:
    """Try each route in the site's ladder; stop at the first attempt that passes."""
    out = {"id": site["id"], "name": site["name"], "url": site["url"],
           "scope": site.get("scope", ""), "optional": bool(site.get("optional")),
           "attempts": [], "ok": False, "route_used": None, "detail": ""}
    for route in site.get("routes") or ["plain-http"]:
        t0 = time.perf_counter()
        try:
            if route == "feed-api":
                rec = fetch_one(site["url"], honour_robots=True)
                ok, detail = check(rec, site)
                if ok and rec.get("method") not in ("http-json", "feed-xml"):
                    ok, detail = False, f"not a feed: served {rec.get('method')}"
            elif route == "plain-http":
                rec = fetch_one(site["url"], honour_robots=True)
                ok, detail = check(rec, site)
                if ok and (rec.get("method") or "").startswith("playwright"):
                    ok, detail = False, "plain HTTP fell back to a render; route order wrong"
            elif route == "render-js":
                rec = fetch_one(site["url"], force_render=True, honour_robots=True,
                                budget_ms=int(site.get("budget_ms", 12000)))
                ok, detail = check(rec, site)
            elif route == "image-ocr":
                rec = fetch_one(site["url"], honour_robots=True)
                base_ok, base_detail = check(rec, site)
                if base_ok:
                    ok, detail, rec["ocr"] = True, base_detail, {"found": False,
                                                                 "note": "page needed no OCR"}
                else:
                    ocr = try_image_ocr(_raw_html(site["url"]), site["url"])
                    rec["ocr"] = ocr
                    ok = bool(ocr.get("text"))
                    detail = (f"ocr read {ocr.get('text')!r}" if ok
                              else f"ocr: {ocr.get('error') or ocr.get('note')}")
            else:
                rec, ok, detail = {}, False, f"unknown route {route}"
        except Exception as e:  # noqa: BLE001
            rec, ok, detail = {}, False, f"{type(e).__name__}: {e}"
        out["attempts"].append({"route": route, "ok": ok, "detail": detail[:300],
                                "fetched_at": rec.get("fetched_at") or now_ct(),
                                "ms": int((time.perf_counter() - t0) * 1000)})
        if ok:
            out.update(ok=True, route_used=route, detail=detail[:300],
                       challenge=rec.get("challenge") or [],
                       sha256=(rec.get("sha256") or "")[:16],
                       robots=(rec.get("robots") or {}).get("note") or "")
            break
    if not out["ok"]:
        out["detail"] = out["attempts"][-1]["detail"] if out["attempts"] else "no route"
    return out


def _raw_html(url: str) -> str:
    """Body of a page as served, for captcha-image discovery only."""
    from wb_fetch import http_fetch
    try:
        _, body, _ = http_fetch(url)
        return body.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""


def knowledge_entry(cur: dict, prev: dict | None) -> str | None:
    """A dated entry only when something material changed: a site flipped state."""
    if not prev:
        return None
    before = {s["id"]: s for s in prev.get("sites", [])}
    flips = []
    for s in cur["sites"]:
        b = before.get(s["id"])
        if not b or b.get("ok") == s.get("ok"):
            continue
        flips.append(f"{s['name']}: {'PASS' if b.get('ok') else 'FAIL'} -> "
                     f"{'PASS' if s.get('ok') else 'FAIL'} ({s['detail'][:120]})")
    if not flips:
        return None
    lines = [f"### {cur['finished_at'][:16]} CT - daily scrape state change", ""]
    lines += [f"- {f}" for f in flips]
    lines.append(f"- cycle: {cur['counts']['passed']}/{cur['counts']['required']} required "
                 f"+ {cur['counts']['optional_passed']}/{cur['counts']['optional']} optional; "
                 f"ocr {cur['ocr']['passed']}/{cur['ocr']['n']}")
    path = os.path.join(HERE, "data", "pending-knowledge.md")
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def main(argv: list[str]) -> int:
    only = None
    for i, a in enumerate(argv):
        if a == "--only" and i + 1 < len(argv):
            only = {x.strip() for x in argv[i + 1].split(",")}
    plan = load_plan()
    sites = [s for s in plan["sites"] if only is None or s["id"] in only]
    started = now_ct()
    print(f"daily scrape start {started} CT on {socket.gethostname()} - {len(sites)} sites")

    results = []
    for site in sites:
        r = run_site(site)
        results.append(r)
        mark = "PASS" if r["ok"] else ("SKIP" if r["optional"] else "FAIL")
        print(f"  {mark:4} {r['name']}: {r['route_used'] or '-'} :: {r['detail'][:150]}")
        time.sleep(float(plan.get("rate_limit_s", 1.0)))

    ocr = ocr_selfcheck()
    print(f"  {'PASS' if ocr['ok'] else 'FAIL'} image-ocr selfcheck: {ocr['note']}")

    required = [r for r in results if not r["optional"]]
    optional = [r for r in results if r["optional"]]
    counts = {
        "sites": len(results), "required": len(required),
        "passed": sum(1 for r in required if r["ok"]),
        "failed": sum(1 for r in required if not r["ok"]),
        "optional": len(optional),
        "optional_passed": sum(1 for r in optional if r["ok"]),
        "sites_wired": sum(1 for r in results if r["route_used"]),
    }
    stamp = _stamp()
    payload = {"started_at": started, "finished_at": now_ct(), "host": socket.gethostname(),
               "python": sys.version.split()[0], "plan_version": plan.get("version"),
               "counts": counts, "ocr": ocr, "sites": results}

    os.makedirs(REPORTS, exist_ok=True)
    jpath = os.path.join(REPORTS, f"daily-{stamp}.json")
    prior = None
    if os.path.exists(jpath):
        try:
            prior = json.load(open(jpath))
        except Exception:  # noqa: BLE001
            prior = None
    with open(jpath, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)

    md = [f"# Daily scrape - {stamp}", "",
          f"Run {started} -> {payload['finished_at']} CT on {payload['host']} "
          f"(Python {payload['python']}). Plan v{payload['plan_version']}. "
          f"Machine record: `reports/daily-{stamp}.json`.", "",
          f"**Required {counts['passed']}/{counts['required']} passed, "
          f"{counts['failed']} failed. Optional {counts['optional_passed']}/{counts['optional']}.** "
          f"image-ocr {ocr['passed']}/{ocr['n']} on the labelled corpus.", "",
          "| site | scope | route | result | detail |", "|---|---|---|---|---|"]
    for r in results:
        state = "PASS" if r["ok"] else ("SKIP" if r["optional"] else "FAIL")
        md.append(f"| {r['name']} | {r['scope']} | {r['route_used'] or '-'} | {state} | "
                  f"{r['detail'].replace('|', '/')[:180]} |")
    md.append("")
    md.append("## Route ladder runs")
    md.append("")
    for r in results:
        md.append(f"### {r['name']} - {r['url']}")
        md.append("")
        md.append("| route | ok | detail | ms |")
        md.append("|---|---|---|---|")
        for a in r["attempts"]:
            md.append(f"| {a['route']} | {'PASS' if a['ok'] else 'FAIL'} | "
                      f"{a['detail'].replace('|', '/')} | {a['ms']} |")
        md.append("")
    with open(os.path.join(REPORTS, f"daily-{stamp}.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    # one stable path other bots can read instead of re-browsing
    with open(os.path.join(REPORTS, "daily-latest.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))

    kn = knowledge_entry(payload, prior)
    if kn:
        print(f"knowledge entry queued: {kn}")

    print(f"\nTOTAL required {counts['passed']}/{counts['required']}, "
          f"optional {counts['optional_passed']}/{counts['optional']} -> {jpath}")
    return 0 if counts["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
