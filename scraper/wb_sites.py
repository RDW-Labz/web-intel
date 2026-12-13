#!/usr/bin/env python3
"""wb_sites.py - render index/sites.json into SITES.md (per-site memory).

One row per host: what method worked, how many fetches, how many failed, the
robots.txt verdict, and the last failure text. This is the file that stops the
next bot re-solving the same site.
"""
from __future__ import annotations

import json
import os

import wb_fetch as W


def main() -> int:
    sites_path = os.path.join(W.ROOT, "index", "sites.json")
    sites = json.load(open(sites_path)) if os.path.exists(sites_path) else {}
    lines = [
        "# SITES.md - what worked per site",
        "",
        f"Generated {W.now_ct()} from `index/sites.json`. Newest fetch wins.",
        "",
        "Rate default: 1 request/second/URL, one page per call. Raise only per site, deliberately.",
        "",
        "| host | fetches | ok | failed | method(s) | robots.txt | last failure |",
        "|---|---|---|---|---|---|---|",
    ]
    for host in sorted(sites):
        s = sites[host]
        methods = ", ".join(f"{k} x{v}" for k, v in sorted(s.get("methods", {}).items()))
        rb = s.get("robots", {})
        verdict = "allow" if rb.get("allowed") is True else ("DISALLOW" if rb.get("allowed") is False else "unknown")
        rule = (rb.get("rule") or "no rule")[:70].replace("|", "/")
        last = (s.get("failures") or [""])[-1][:90].replace("|", "/")
        lines.append(f"| {host} | {s.get('fetches', 0)} | {s.get('ok', 0)} | {s.get('failed', 0)} | "
                     f"{methods} | {verdict} ({rule}) | {last} |")
    lines += [
        "",
        "## Render lane",
        "",
        "- `/usr/bin/google-chrome` 158 on the 5090 hangs on every HTTP request (127.0.0.1 included)",
        "  while `file:` and `data:` URLs render, and `--single-process` segfaults. Do not use it.",
        "- Playwright 1.66 + its bundled Chromium 160 renders the same pages in ~1 s. Use that.",
        "- `--dump-dom` with `--virtual-time-budget` is not a fallback: it hangs the same way.",
        "",
        "## Sites we will not scrape",
        "",
        "- www.woot.com: robots.txt disallows /accessories/ /account/ /computers/ /electronics/",
        "  /home/ /kids/ /sellout/ /shirt/ /sport/ /tech/ /tools/ /wine/. Every product page the",
        "  PORF desk would want sits under one of those. Ask for the API/licence route or use",
        "  Amazon's Product Advertising API. Do not fetch them with a browser.",
        "",
    ]
    out = os.path.join(W.ROOT, "SITES.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines))
    print(f"wrote {os.path.relpath(out, W.ROOT)} ({len(sites)} hosts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
