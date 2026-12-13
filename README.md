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
| `scraper/free_routes/captcha_image.py` | Image/text captcha OCR with ddddocr (MIT), CPU only, ~1 ms/image — $0 per solve. |
| `scraper/free_routes/render_session.py` | Persistent-profile Playwright / patchright session: a real browser clears Turnstile and reCAPTCHA with no solver and no key. |
| `scraper/free_routes/challenge.py` | Challenge detection: a 200 that is really an interstitial or a widget is reported as a failed fetch. |
| `scraper/test_routes.py` | The route proof — feed/API, plain HTTP, robots guard, render, image OCR, Turnstile, reCAPTCHA — N of N with CT timestamps → `reports/free-routes-<date>.{json,md}`. |
| `scraper/daily_scrape.py` | The scheduled cycle: runs `scraper/data/daily-sites.json` through the route ladder, fails a site on a challenge page, and writes `reports/daily-<date>.{json,md}` + `reports/daily-latest.md`. |
| `scraper/data/daily-sites.json` | Which sites the daily cycle visits and in what route order. Scope is in each entry: ours, public API, terms-allow, or Woot feed-only. |
| `deploy/webintel-daily-scrape.{service,timer}` | The systemd user units: daily at 06:20 America/Chicago on dev5, `Persistent=true`, installed to `~/.config/systemd/user/`. |
| `scraper/gen_captcha_corpus.py` | Draws the 24-image captcha corpus we test against (`data/captcha-corpus/`), labels included. |
| `scraper/testpages/` | Pages we serve ourselves for the widget tests, using Cloudflare's and Google's published test keys. |
| `scraper/requirements.txt` | The free-route engines, pinned, every one MIT or Apache-2.0. |
| `data/free-route-candidates.json` | Every open-source candidate: repo URL, licence, stars, last commit, installs-here, verdict. |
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
5. **Captcha — $0 routes only.** No solver vendor, no key, no subscription:
   the site's own API/feed (the captcha is then never reached), our own
   signed-in profile in a real browser (`scraper/free_routes/render_session.py`)
   for Turnstile and reCAPTCHA, local OCR for image captchas
   (`scraper/free_routes/captcha_image.py`), or flag it for a human. Never a
   route that breaks a site's terms: report it and offer the API or licence
   instead. A 200 that is really a challenge page is recorded as a failure.

UA on every fetch:
`Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 ... RDWLabz-webintel/1.0 (+https://cluerholdings.com)`.

## Run it

```bash
bash scraper/run.sh            # full pass (16 URLs, ~60 s incl. 2 renders)
uv venv --python 3.14 .venv && uv pip install -r scraper/requirements.txt
.venv/bin/playwright install chromium && .venv/bin/patchright install chromium
.venv/bin/python scraper/test_routes.py   # 42-case route proof -> reports/free-routes-<date>.{json,md}
python3 scraper/gen_captcha_corpus.py     # redraw the captcha corpus (fixed seed)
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

## Daily cycle (scheduled)

`deploy/webintel-daily-scrape.timer` runs `scraper/daily_scrape.py` at 06:20
America/Chicago on dev5 (`Persistent=true`, so a missed run catches up):

```bash
systemctl --user start webintel-daily-scrape.service      # forced run now
systemctl --user list-timers webintel-daily-scrape.timer  # next run
journalctl --user -u webintel-daily-scrape.service -n 40  # per-site result
```

Order of attack is enforced per site by the plan, not by hand:

| route | when | what would make it fail |
|---|---|---|
| `feed-api` | the site publishes JSON or an XML feed | body is not a feed, or expected text missing |
| `plain-http` | everything else, robots.txt first | robots disallow, 4xx/5xx, < `min_chars`, challenge page |
| `render-js` | the page is a JS shell or carries a widget | challenge that does not clear, < `min_chars` |
| `image-ocr` | a captcha image is served | OCR reads nothing |

A 200 that is an interstitial fails the site (`challenge_blocked`), so a
Cloudflare "Just a moment" page can never be recorded as a pass. Optional
entries (Woot's missing feed) are reported as SKIP and never fail the cycle.
Results land in `reports/daily-<date>.{json,md}` and, for bots that want one
stable path, `reports/daily-latest.md`.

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
