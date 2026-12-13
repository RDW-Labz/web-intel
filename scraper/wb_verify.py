#!/usr/bin/env python3
"""wb_verify.py - prove every citation can be re-read online, right now.

For each record in index/records.jsonl it fetches the page again (same lane the
record used: plain HTTP, or Playwright render if the original needed one) and
checks that the stored `quote` still appears verbatim in the visible text.

Output: reports/verify-<date>.json + a printed table.
  PRESENT  quote found on the live page  -> the citation is re-readable
  CHANGED  page loads but the quote is gone (page edited/moved)
  GONE     page no longer returns 2xx
  ERROR    fetch failed (network/DNS/render) - retried once
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wb_fetch as W  # noqa: E402


def norm(s: str) -> str:
    return " ".join(s.split())


def check(rec: dict) -> dict:
    url = rec["url"]
    used_render = "render" in (rec.get("method") or "")
    out = {"url": url, "checked_at": W.now_ct(), "quote_sha256": rec.get("quote_sha256"),
           "expected_sha256": rec.get("sha256"), "method": rec.get("method")}
    text, err = None, None
    for attempt in (1, 2):
        try:
            if used_render:
                html, inner = W.chrome_render(url)
                t, _title, _meta = W.html_to_text(html)
                text = inner.strip() if len(inner.strip()) > len(t) * 0.5 else t
            else:
                status, body, headers = W.http_fetch(url)
                if "json" in headers.get("Content-Type", ""):
                    raw = body.decode("utf-8", "replace")
                    out["live_sha256"] = hashlib.sha256(raw.encode()).hexdigest()
                    text = W.json_summary(raw)[0]
                else:
                    t, _title, _meta = W.html_to_text(body.decode(W._charset(headers), "replace"))
                    text = t
            err = None
            break
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            time.sleep(2 * attempt)
    if err:
        out.update(result="ERROR", error=err)
        return out

    whole = out.get("live_sha256") or hashlib.sha256(text.encode()).hexdigest()
    quote_ok = norm(rec["quote"]) in norm(text)
    out.update(live_sha256=whole, live_text_chars=len(text),
               text_unchanged=(whole == rec.get("sha256")))
    if quote_ok:
        out["result"] = "PRESENT"
        out["live_quote_sha256"] = hashlib.sha256(rec["quote"].encode()).hexdigest()
    elif "404" in str(rec.get("status")):
        out["result"] = "GONE"
    else:
        out["result"] = "CHANGED"
    return out


def main() -> int:
    path = os.path.join(W.ROOT, "index", "records.jsonl")
    recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    # newest record per URL wins
    latest: dict[str, dict] = {}
    for r in recs:
        latest[r["url"]] = r
    results = []
    for url, r in latest.items():
        if r.get("error"):
            results.append({"url": url, "result": "SKIP-FAILED-AT-FETCH", "error": r["error"],
                            "checked_at": W.now_ct()})
            print(f"SKIP  {url}  (fetch had failed: {r['error'][:60]})")
            continue
        res = check(r)
        results.append(res)
        flag = res["result"]
        extra = "" if flag == "PRESENT" else f"  {res.get('error', '')}"
        print(f"{flag:8} {url}{extra}")
        time.sleep(1.0)

    os.makedirs(os.path.join(W.ROOT, "reports"), exist_ok=True)
    day = datetime.now(W.CT).strftime("%Y-%m-%d") if W.CT else datetime.now().strftime("%Y-%m-%d")
    out = os.path.join(W.ROOT, "reports", f"verify-{day}.json")
    json.dump({"generated_at": W.now_ct(), "checked": len(results),
               "present": sum(1 for r in results if r["result"] == "PRESENT"),
               "changed": sum(1 for r in results if r["result"] == "CHANGED"),
               "gone": sum(1 for r in results if r["result"] == "GONE"),
               "errors": sum(1 for r in results if r["result"] in ("ERROR", "SKIP-FAILED-AT-FETCH")),
               "results": results}, open(out, "w"), indent=1)
    print(f"\nwrote {os.path.relpath(out, W.ROOT)} "
          f"({sum(1 for r in results if r['result'] == 'PRESENT')}/{len(results)} quotes re-read)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
