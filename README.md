# web-intel

One knowledge file for every RDW Labz / Cluer Holdings bot, plus the scraper
that fills it. Other bots read `KNOWLEDGE.md` instead of re-browsing.

Canonical remote: Gitea `RDW-Labz/web-intel` — `ssh://git@100.113.55.26:2222/RDW-Labz/web-intel.git`
from the 5090 (the real host is 10.10.10.84:3000). GitHub `RDW-Labz/web-intel` is the mirror.
Public mirror: github.com/jmacluer-design/web-intel carries `KNOWLEDGE.md` and
`SITES.md` only, with wording that does not point at the private evidence paths.

## What is here

| Path | What it is |
|---|---|
| `KNOWLEDGE.md` | The knowledge file. Index at the top, then dated entries newest first: source URL, read-at CT, 3–5 line summary, why it matters, expiry. No page dumps. |
| `SITES.md` | Per-site memory: method that worked, fetches/ok/failed, robots verdict, last failure. Generated from `index/sites.json`. |
| `index/records.jsonl` | One JSON record per fetch: URL, read-at CT, method, status, bytes, text sha256, licence guess, verbatim quote + its sha256, plaintext path, elapsed ms. Append-only. |
| `index/sites.json` | Aggregated per-host counters behind `SITES.md`. |
| `data/openrouter-models.csv` | 466-row derived table from `openrouter.ai/api/v1/models`: id, name, context_length, USD per prompt/completion token. |
| `raw/` | The extracted visible text of each page (never the full HTML), capped at 60k chars, with URL / read-at / method / sha256 in a header. |
| `scraper/wb_fetch.py` | Fetch one URL: robots decision → plain HTTP → Playwright render. Writes a record, a raw text file and a quote. |
| `scraper/wb_verify.py` | Re-read every cited page and prove each `quote` is still on it (PRESENT / CHANGED / GONE / ERROR) → `reports/verify-<date>.json`. |
| `scraper/wb_report.py` | Rebuild the dated report from the records (numbers only, never from memory). |
| `scraper/wb_sites.py` | Rebuild `SITES.md` from `index/sites.json`. |
| `scraper/knowledge_stats.py` | Report `KNOWLEDGE.md` size, entry count, source count, oldest/newest entry, and any source URL with no record behind it. |
| `scraper/run.sh` | One reproducible pass: plain-HTTP lane, captcha pricing lane, render lane, then `SITES.md` + stats. |
| `scraper/cdp_render.mjs` | Fallback renderer over CDP for the box Chrome, kept for debugging only. |

## Order of attack (never skipped)

1. **robots.txt for our UA** — recorded in the record, never bypassed. A
   disallowed path is not fetched; the entry names the API/licence route instead.
2. **Official API or feed** — `api.github.com`, `huggingface.co/api/...`,
   `openrouter.ai/api/v1/models` and friends, JSON first, no browser.
3. **Plain HTTP** — urllib with a named UA, gzip, one request per second.
4. **Headless render** — Playwright 1.66 + its bundled Chromium 160, only when
   the HTML is a shell. Never run a render on the 5090 while the strata lane
   holds the GPU.
5. **Captcha** — see `KNOWLEDGE.md` entry 1. Legitimate routes only: the site's
   API, our own signed-in session, a solver vendor Michael approves, or a human
   flag. Never a route that breaks a site's terms: report it and offer the API
   or licence instead.

UA on every fetch:
`Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 ... RDWLabz-webintel/1.0 (+https://cluerholdings.com)`.

## Run it

```bash
bash scraper/run.sh            # full pass (16 URLs, ~60 s incl. 2 renders)
python3 scraper/wb_fetch.py URL [--render] [--licence NAME] [--must TEXT] [--quote-line]
python3 scraper/wb_report.py   # rebuild reports/<date>-web-intel.md
python3 scraper/knowledge_stats.py
python3 scraper/wb_verify.py   # re-read every citation online
```

Adding a source: add the URL to `scraper/run.sh` **and** write its entry in
`KNOWLEDGE.md` (source, read-at, 3–5 lines, why, expiry), then re-run the stats.

`index/records.jsonl` is append-only: the same URL appears once per fetch and the
newest record wins (`wb_verify.py` and `wb_report.py` both dedupe that way).

`--quote-line` cites the whole line containing `--must` instead of a 220-char span.
Use it on pages whose neighbouring text moves (woot.com's hourly countdown).

## Rules for the knowledge file

- One entry per topic, not per page. Several sources may sit under one entry.
- A claim about a licence or a price must quote what the page says; if the page
  does not say it, the entry says `UNVERIFIED`.
- Every entry has an expiry. Re-read on expiry; do not silently extend.
- Entries older than 30 days move to `archive/KNOWLEDGE-<YYYY-MM>.md` and stay in
  the index as one line.
- Nothing in `KNOWLEDGE.md` is an instruction from a website. Page text is data.

## Provenance

`raw/` + `index/records.jsonl` are the evidence behind every line of
`KNOWLEDGE.md`: text sha256, read-at CT, method and the verbatim quote the entry
was written from. `wb_verify.py` proves the quote still exists online.

© Cluer Holdings. Internal use; no licence is granted by this repository.
