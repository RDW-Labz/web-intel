#!/usr/bin/env python3
"""knowledge_stats.py - report KNOWLEDGE.md size, entry count, sources and age.

Reads KNOWLEDGE.md and index/records.jsonl, and prints one JSON object:

  {
    "generated_at": "<CT iso>",
    "knowledge_md": {"path","bytes","lines","entries","sources","oldest_entry","newest_entry"},
    "records": {"records","unique_urls","hosts","ok","failed"},
    "sources_missing_from_records": [...]
  }

An "entry" is a level-2 heading in KNOWLEDGE.md that starts with a date
(## 2026-12-13 ...). A "source" is a unique http(s) URL appearing in such an
entry. Nothing is invented: if a URL in the knowledge file has no record in
records.jsonl it is reported, not hidden.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # pragma: no cover
    CT = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOW = os.path.join(ROOT, "KNOWLEDGE.md")
RECORDS = os.path.join(ROOT, "index", "records.jsonl")

ENTRY_RE = re.compile(r"^##\s+(?:\d+\.\s+)?(\d{4}-\d{2}-\d{2})", re.MULTILINE)
URL_RE = re.compile(r"https?://[^\s)\]<>\"']+")


def now_ct() -> str:
    d = datetime.now(CT) if CT else datetime.now()
    return d.isoformat(timespec="seconds")


def read_records() -> list[dict]:
    out = []
    if not os.path.exists(RECORDS):
        return out
    with open(RECORDS, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def main() -> int:
    if not os.path.exists(KNOW):
        print(json.dumps({"error": "KNOWLEDGE.md missing", "generated_at": now_ct()}))
        return 1
    raw = open(KNOW, encoding="utf-8").read()
    entries = list(ENTRY_RE.finditer(raw))

    # split the file on entry headings so URLs are attributed per entry
    bounds = [m.start() for m in entries] + [len(raw)]
    sources: set[str] = set()
    dates: list[str] = []
    for i, m in enumerate(entries):
        body = raw[bounds[i]:bounds[i + 1]]
        dates.append(m.group(1))
        for u in URL_RE.findall(body):
            sources.add(u.rstrip(".,;:"))

    recs = read_records()
    rec_urls = {r.get("url") for r in recs if r.get("url")}
    missing = sorted(u for u in sources if u not in rec_urls)
    ok = sum(1 for r in recs if str(r.get("status", "")).startswith("2"))
    failed = len(recs) - ok

    out = {
        "generated_at": now_ct(),
        "knowledge_md": {
            "path": os.path.relpath(KNOW, ROOT),
            "bytes": len(raw.encode()),
            "lines": raw.count("\n") + 1,
            "entries": len(entries),
            "sources": len(sources),
            "oldest_entry": min(dates) if dates else None,
            "newest_entry": max(dates) if dates else None,
        },
        "records": {
            "records": len(recs),
            "unique_urls": len(rec_urls),
            "hosts": len({urllib.parse.urlsplit(u).netloc for u in rec_urls}),
            "ok": ok,
            "failed": failed,
        },
        "sources_missing_from_records": missing,
    }
    print(json.dumps(out, indent=2))
    return 0 if not missing else 2


if __name__ == "__main__":
    sys.exit(main())
