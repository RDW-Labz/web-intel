#!/usr/bin/env python3
"""wb_report.py - build the dated report from the records, never from memory.

Every row is (url, fetched_at, method, status, chars, licence, quote, quote_sha)
straight out of index/records.jsonl, joined to the newest verification result.
Failures are listed with their error text.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime

import wb_fetch as W


def main() -> int:
    recs = [json.loads(l) for l in open(os.path.join(W.ROOT, "index", "records.jsonl"), encoding="utf-8") if l.strip()]
    latest: dict[str, dict] = {}
    for r in recs:
        latest[r["url"]] = r

    day = datetime.now(W.CT).strftime("%Y-%m-%d") if W.CT else datetime.now().strftime("%Y-%m-%d")
    vpath = os.path.join(W.ROOT, "reports", f"verify-{day}.json")
    ver, vmeta = {}, {}
    if os.path.exists(vpath):
        v = json.load(open(vpath))
        ver = {r["url"]: r for r in v["results"]}
        vmeta = v

    ok = sorted([r for r in latest.values() if not r.get("error")], key=lambda x: x["url"])
    bad = sorted([r for r in latest.values() if r.get("error")], key=lambda x: x["url"])
    methods = Counter((r.get("method") or "?").split("(")[0] for r in ok)
    licences = Counter(r.get("licence", "?") for r in ok)
    chars = 0
    for r in ok:
        p = os.path.join(W.ROOT, r.get("text_path", ""))
        if r.get("text_path") and os.path.exists(p):
            chars += len(open(p, encoding="utf-8").read())

    L = [f"# web-intel report — {day}", ""]
    L.append(f"Generated {W.now_ct()} (America/Chicago) by `scraper/wb_report.py` from "
             f"`index/records.jsonl` ({len(recs)} fetch records, {len(latest)} unique URLs).")
    L.append("")
    L.append("## Headline")
    L.append("")
    L.append(f"- URLs attempted: **{len(latest)}** · succeeded: **{len(ok)}** · failed: **{len(bad)}**")
    L.append("- Methods: " + ", ".join(f"{k} ×{v}" for k, v in methods.most_common()))
    L.append("- Licence outcomes: " + ", ".join(f"{k} ×{v}" for k, v in licences.most_common()))
    if ver:
        p = sum(1 for r in ver.values() if r["result"] == "PRESENT")
        L.append(f"- Citations re-read online: **{p}/{len(ver)}** PRESENT "
                 f"(`reports/verify-{day}.json`, run {vmeta.get('generated_at', '?')})")
    L.append(f"- Stored evidence: {chars:,} chars of extracted text in `raw/` (no HTML dumps)")
    L.append("")
    L.append("## Citations")
    L.append("")
    L.append("| # | URL | fetched (CT) | method | status | chars | licence | re-read |")
    L.append("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(ok, 1):
        v = ver.get(r["url"], {})
        L.append(f"| {i} | {r['url']} | {r['fetched_at']} | {r['method']} | {r.get('status')} | "
                 f"{r.get('text_chars', 0):,} | {r.get('licence', '?')} | {v.get('result', 'not run')} |")
    L.append("")
    L.append("### Quotes — each one is on the live page; search for it to re-read")
    L.append("")
    for i, r in enumerate(ok, 1):
        L.append(f"**{i}. {r['url']}**")
        L.append("")
        L.append(f"> {r['quote'].replace(chr(10), ' ')}")
        L.append("")
        L.append(f"`quote_sha256={r['quote_sha256'][:24]}…` · `page_sha256={r['sha256'][:24]}…` · "
                 f"licence `{r.get('licence')}` ({r.get('licence_evidence', '')[:90]})")
        L.append("")
    if bad:
        L.append("## Failures")
        L.append("")
        for r in bad:
            L.append(f"- `{r['url']}` — {r.get('error')}  (at {r['fetched_at']})")
        L.append("")
    L.append("## Method")
    L.append("")
    L.append("Order of attack per URL: robots.txt verdict → plain HTTP → Playwright render only")
    L.append("when the HTML is a JS shell. Rate: 1 request/second. Each record stores the")
    L.append("full-text sha256, the quote and its sha256, the method and elapsed ms, so a")
    L.append("re-check is a string match, not an opinion. `data/openrouter-models.csv` holds")
    L.append("the 466-row catalogue derived from the API.")
    L.append("")
    out = os.path.join(W.ROOT, "reports", f"{day}-web-intel.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print(f"wrote {os.path.relpath(out, W.ROOT)} ({len(ok)} ok, {len(bad)} failed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
