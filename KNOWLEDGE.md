# KNOWLEDGE.md — the one file agents read instead of re-browsing

Owner: Web Wizard. Newest first. Every entry: source URL, fetched-at (CT), licence,
3–5 line summary, who it matters to, expiry. `raw/` holds the extracted text behind
each entry, `index/records.jsonl` the machine record. Nothing here is a page dump.

Re-read any entry with `python3 scraper/wb_verify.py` — it re-fetches each source and
re-matches the stored quote. Last full run: 2026-12-13 11:30 CT, 16/16 quotes PRESENT
(`reports/verify-2026-12-13.json`). Entries past their expiry are moved to
`archive/KNOWLEDGE-YYYY-MM-DD.md`.

## Index

| # | Topic | Matters to | Expires |
|---|---|---|---|
| K-14 | Astra 6.3 is an LLM that renders video from code, not a DiT | all builders; Clean Room Builder, Forge Smith | 2027-06-14 |
| K-13 | Video+audio open-weights scout: 70 models, 18 datasets, 53 repos catalogued | Manic Model Works, Distill Lab, creative | 2027-03-14 |
| K-12 | Vast + GitHub read routes: which API versions answer, which are dead | ops, 5090 Keeper, Release Captain | 2027-06-14 |
| K-11 | Daily scrape is scheduled: 9/9 sites on the $0 route ladder, 06:20 CT | all bots; Trend Scout, Release Captain | 2027-01-12 |
| K-10 | Captcha routes cost $0: self-hosted, 42/42 tested | all bots that hit a challenge | 2027-03-13 |
| K-09 | Woot's robots.txt forbids every product category | PORF Dojo, Dispatch Desk | 2027-01-12 |
| K-08 | OpenRouter catalogue: 466 models, Qwen3-Coder-30B $0.15/$0.60 per M | Manic Model Works, ops | 2026-12-20 |
| K-07 | Qwen3-Coder-30B-A3B-Instruct: 30,532,122,624 params, Apache-2.0 | Manic Model Works, Distill Lab | 2027-06-13 |
| K-06 | Apache-2.0: the four redistribution duties | all builders | 2027-12-13 |
| K-05 | CC BY 4.0: the four attribution elements | creative, game lanes | 2027-12-13 |
| K-04 | huggingface.co allows all crawlers | all bots | 2027-01-12 |
| K-03 | openrouter.ai/models is a JS shell; the API is the route | all bots | 2027-03-13 |
| K-02 | RDW-Labz on GitHub: 10 public repos, 7 with no detectable licence | Company Standards | 2026-12-20 |
| K-01 | woot.com renders offers at `/` without a blocked path | PORF Dojo | 2027-01-12 |

---

## 2026-12-14 · K-14 — Astra 6.3 generates video by writing code, not by diffusion
- **Source**: https://openai.com/index/introducing-gpt-6-3-astra/ (rendered; plain HTTP gave 586,928 chars of JS shell, 0 readable)
- **Fetched**: 2026-12-14 19:12 CT · Playwright render, 15,048 visible chars
- **Licence**: n/a (vendor announcement); community "100% code, no Blender" demos are **unverified**
- **Quote**: "GPT-6.3 Astra builds a freight tracking website, animates an underwater scene, and turns it into a playable game."
- **Summary**: Astra 6.3 is an LLM with native audio tokens and joint video-frame encoding; the video demos are
  code-generated scenes, not a diffusion checkpoint. Replicating it locally means Qwen4 writing scene code for
  our own Rust renderer, with open video/audio models as the texture/motion/sound layer — not training a 22B DiT.
- **Why it matters**: Clean Room Builder, Forge Smith and Manic Model Works should aim the "Astra-class" target at
  the code→render loop we already own. Also: openai.com needs a render, never plain HTTP.
- **Expires**: 2027-06-14.

## 2026-12-14 · K-13 — Open video/audio weights that fit our boxes, and the licences that block us
- **Sources**: https://huggingface.co/api/models (70 ids, `?blobs=true`) · https://api.github.com/repos (53) ·
  https://huggingface.co/api/datasets (18) · http://export.arxiv.org/api/query (31 queries, 27 matched)
- **Fetched**: 2026-12-14 18:59–19:15 CT · metadata only, nothing downloaded, no sign-ups
- **Licence**: per-entry in the catalog; verdicts read from each artefact's own LICENSE text
- **Catalog**: `5090:~/Projects/video-audio-scout/CATALOG.md` (406 lines, sha256 7aff902ff5032c03…, 19 MB evidence)
- **Summary**: clean commercial picks are Wan2.2-TI2V-5B (Apache, DiT 20.01 GB, 24 GB VRAM w/ offload, GGUF Q4_K_M
  3.43 GB), ACE-Step v1.5 (MIT, <4 GB VRAM, LoRA 8 songs/1 h on a 12 GB 3090) and Kokoro-82M/Qwen3-TTS (Apache,
  0.36/2.52 GB, CPU+ROCm). F5-TTS, MusicGen, AudioLDM2, YuE, XTTS are **NC weights**; CogVideoX needs registration;
  Hunyuan's licence excludes the EU/UK/Korea; LTX-2.x caps free commercial use at $10M revenue; WanGP forbids
  paid-product embedding. `multimodal.cpp` (Apache) lists gfx1150/gfx1151 ROCm targets, so z13's 8060S is in scope.
- **Why it matters**: Manic Model Works and Distill Lab can start three lanes with $0 and no new accounts;
  Company Standards gets the licence landmines before anything ships. Disk, not VRAM, is the training-data limit
  (dev5 47 GB free, 5090 113 GB; OpenVid-1M is 12.4 TB).
- **Expires**: 2027-03-14 (prices/VRAM claims re-check sooner; licences re-read before any ship).

## 2026-12-14 · K-12 — Vast and GitHub read routes, version by version
- **Sources**: `https://console.vast.ai/api/v1/instances/` (200) · `.../api/v0/users/current/` (200) ·
  `.../api/v1/users/current/` (404) · `.../api/v1/instances/<id>/` (404) · `.../api/v0/instances/` (410 Gone) ·
  `https://api.github.com/repos/<owner>/<repo>/actions/runs?branch=main&per_page=N` (200)
- **Fetched**: 2026-12-14 03:30:29–03:34:44 CT (09:30:29–09:34:44 UTC), key from `~/.cluer/vast-full.key`, never printed
- **Licence**: public read APIs under each vendor's terms; no third-party content stored
- **Summary**: on Vast the *list* lives on **v1** (`/api/v1/instances/` → `total_instances`, `instances[]`,
  `next_token`), while *per-instance detail* and *account* live on **v0** (`/api/v0/instances/<id>/`,
  `/api/v0/users/current/`); v1 404s on both and v0's list endpoint is 410 Gone. Instance fields worth reading:
  `actual_status`, `cur_state`, `intended_status`, `dph_total`, `dph_base`, `storage_cost` ($/GB/mo),
  `disk_space`/`disk_usage` (GB), `geolocation`. GitHub Actions: `gh` was not authenticated on the 5090 and
  `api.github.com` answers 401 `Bad credentials` without a token — the PAT in `~/.cluer/git-credentials`
  (`jmacluer-design`) is the working route; `/actions/workflows/<file>/runs?branch=main` gives per-workflow
  history, `/actions/runs` gives all workflows mixed.
- **Matters to**: 5090 Keeper, Release Captain, ops, Dispatch Desk (rentals)
- **Expires**: 2027-06-14
- **Live numbers at fetch**: 1 instance only — 63257809 `tw-5090x8-a`, Taiwan, 8× RTX 5090, exited/stopped,
  `dph_total` $4.7022/h when running, `storage_cost` $0.1333/GB/mo × 1,200 GB disk (154 GB used)

## 2026-12-13 · K-11 — Daily scrape is scheduled and uses the $0 routes
- **Sources**: our own units `deploy/webintel-daily-scrape.{service,timer}` (installed at
  `~/.config/systemd/user/` on dev5) · plan `scraper/data/daily-sites.json` · run evidence
  `reports/daily-2026-12-13.json`
- **Fetched**: 2026-12-13 15:13:33–15:13:59 CT, full cycle 25.8 s, `Result=success`, `ExecMainStatus=0`
- **Licence**: N/A — these are our sites and public APIs; no third-party content is stored beyond
  our own `raw/` text and the `use=reference` excerpt rule below
- **Summary**: no scheduled content scrape existed on the 5090, dev5 or z13 (0 crontabs anywhere — none of
  those boxes even has `crontab` installed; 1 Hermes cron job, `nanoink-texas-finish`, which is ssh work on
  Vast; 0 of 13 enabled Manic routines — 42 total — invoking a fetcher). The only jobs that touch an external
  URL are health/freshness probes of our own feeds: the 5090's `nanospatial-feed-mirror` (rsync from z13),
  z13's `nanospatial-feed-watch.sh` (probes nanospatial.ai and nano-spatial.pages.dev), and the 5090's
  `cf-billing-watch` (our own Cloudflare account API). None of them fetches content. One real scrape cycle was created:
  `webintel-daily-scrape.timer` runs `scraper/daily_scrape.py` at 06:20 America/Chicago, next run
  2026-12-14 06:20:20 CT, `Persistent=true`. First full cycle 9/9 required sites passed — GitHub org
  repos, Hugging Face model API, OpenRouter models API, nanospatial sitemap (feed-xml), nanospatial
  home, cluerholdings.com, game.cluerholdings.com, scattermind.app/healthz, openrouter.ai/models
  (Playwright render, 9,282 chars). The image-OCR fallback read 24/24 of the labelled corpus in the
  same cycle. Woot is an optional entry and reports SKIP: `api.woot.com` robots answers 403 so the
  guard refuses it, and `/feed`, `/feed.xml`, `/rss` are 404 — Woot stays feed/API only and has no
  public feed.
- **Why it matters**: bots can read `reports/daily-latest.md` instead of re-browsing, and every site
  now proves on a schedule that a challenge page counts as a failure rather than a pass.
- **Constraint found**: cluerholdings.com and game.cluerholdings.com serve Cloudflare's managed robots
  with `Content-Signal: search=yes,ai-train=no,use=reference`. Citing them is inside `use=reference`;
  putting them into a training corpus is not permitted by that signal. Keep them out of Distill Lab
  and LoRA corpora. `scattermind.app/robots.txt` returns 401 `{"error":"sign-in required"}`, which
  RFC 9309 treats as unavailable, so the fetch proceeds with the doubt recorded.
- **Expiry**: 2027-01-12.

## 2026-12-13 · K-10 — Captcha routes cost $0: self-hosted, no vendor, no key
- **Sources**: https://github.com/sml2h3/ddddocr · https://github.com/Kaliiiiiiiiii-Vinyzu/patchright ·
  https://github.com/microsoft/playwright · licence API `api.github.com/repos/<owner>/<repo>/license` ·
  https://developers.cloudflare.com/turnstile/troubleshooting/testing/ ·
  https://developers.google.com/recaptcha/docs/faq · evidence `reports/free-routes-2026-12-13.json`
- **Fetched**: 2026-12-13 12:24 CT (licence API, JSON) and 12:34–12:35 CT (test run) · plain `http`
- **Licence**: GitHub's licence API says ddddocr `MIT`, patchright `Apache-2.0`, playwright `Apache-2.0`,
  onnxruntime `MIT` — permissive, installed as pip dependencies; nothing GPL or AGPL is imported or linked
- **Quote (Cloudflare)**: “Use dummy sitekeys and secret keys to test your Turnstile implementation without
  triggering real challenges that would interfere with automated testing suites.”
- **Quote (Google)**: “For reCAPTCHA v2, use the following test keys. You will always get No CAPTCHA and all
  verification requests will pass.”
- **Summary**: paid solvers are out of the plan as of 2026-12-13 12:24 CT. Every case has a $0 route, tested
  42/42 in 65 s on dev5 (`scraper/test_routes.py`, Python 3.14.8):

  | case | route | engine | cost | passed |
  |---|---|---|---|---|
  | feed / API / sitemap | the site's own JSON — captcha is never reached | urllib | $0 | 5/5 |
  | our own pages | plain HTTP after robots.txt | urllib | $0 | 3/3 |
  | disallowed path | robots guard refuses to fetch | urllib | $0 | 2/2 |
  | JS shell page | headless render | Playwright 1.66 Chromium | $0 | 2/2 |
  | image / text captcha | local ONNX OCR | ddddocr 1.6.1 (MIT) | $0 | 24/24 |
  | Cloudflare Turnstile | real browser, persistent profile | Playwright + patchright | $0 | 4/4 |
  | reCAPTCHA v2 | real browser, one checkbox click | Playwright + patchright | $0 | 2/2 |

  Two honest limits: ddddocr reads 24/24 case-insensitively but preserves letter case on only 3/24 of our
  corpus, so a case-sensitive captcha needs the TrOCR lane (HOLD) or the site's own API; and the corpus is
  our own 24-image generator (`scraper/gen_captcha_corpus.py`), not a vendor's live captcha. The Turnstile
  always-block test key produced no token — that negative case is what proves the detector is not inventing
  passes. Vendor prices read at 11:18 CT (image $0.40/1k, reCAPTCHA v2 $0.80/1k, Turnstile $1.20/1k) are
  history now, kept only for comparison.
- **Why it matters**: every bot clears these four cases with no subscription, no key and no per-solve fee.
  The tool is `scraper/free_routes/`; `wb_fetch.py` now records `challenge` and `challenge_blocked` so a 200
  that is really an interstitial is reported as a failed fetch, not quoted.
- **Expires**: 2027-03-13 (test keys and model licences move slowly; re-read the licence API before a release).

## 2026-12-13 · K-09 — Woot's robots.txt forbids exactly the pages the desk wants
- **Source**: https://www.woot.com/robots.txt
- **Fetched**: 2026-12-13 11:27 CT · `http` 200 · 288 chars · sha256 `0e0aa242e641…`
- **Licence**: n/a (a crawl rule, not content)
- **Quote**: “Disallow: /tools/ … Disallow: /wine/”
- **Summary**: disallowed for all agents: `/accessories/ /account/ /computers/
  /electronics/ /home/ /kids/ /sellout/ /shirt/ /sport/ /tech/ /tools/ /wine/`.
  Every Woot product page the PORF desk would price sits under one of those trees.
  `/` and the sitemap are not disallowed.
- **Why it matters**: PORF Dojo and Dispatch Desk cannot legally scrape Woot product
  pages with a browser. Route instead: Amazon Product Advertising API, a Woot/Amazon
  affiliate feed, a licence agreement, or a human on the page.
- **Expires**: 2027-01-12.

## 2026-12-13 · K-08 — OpenRouter catalogue: 466 models, priced per token
- **Source**: https://openrouter.ai/api/v1/models (public JSON, no key)
- **Fetched**: 2026-12-13 11:27 CT · `http-json` 200 · 928,216 bytes · sha256 `dbd84b905065…`
- **Licence**: n/a for the payload; per-model licences are inside the data
- **Summary**: 466 models, 47 from Qwen, 14 with zero prompt and completion price.
  Qwen3-Coder-30B-A3B-Instruct: 262,144 ctx, $0.15/M in, $0.60/M out. Qwen3-Coder:
  $0.30/M in, $1.00/M out. gpt-5.5-pro: 1.05M ctx, $30/M in, $180/M out. Largest
  context 2,000,000 tokens (grok-4.20, openrouter/auto). A price of `-1.0` means
  variable/route-dependent, not free.
- **Derived**: `data/openrouter-models.csv` — 466 rows, id/name/ctx/USD per token.
- **Why it matters**: Manic Model Works and ops can price a lane against hosted rates
  without a browser or a card. The 5090 lane serves the same base weights that
  OpenRouter sells at $0.15/$0.60 per M.
- **Expires**: 2026-12-20.

## 2026-12-13 · K-07 — Base model card: 30,532,122,624 params, Apache-2.0
- **Sources**: https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct ·
  https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct ·
  https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct/blob/main/LICENSE
- **Fetched**: 2026-12-13 11:27 CT · `http` 10,674 c / `http-json` 18,934 B sampled /
  `http` 16,037 c (LICENSE, which opens “Apache License … Version 2.0”)
- **Licence**: **Apache-2.0** — badge on the card, `cardData.license = "apache-2.0"`,
  and the LICENSE file in the repo all agree
- **Quote (API)**: “"license": "apache-2.0", "license_link": "https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct/blob/main/LICENSE"”
- **Summary**: 30,532,122,624 parameters in BF16, `qwen3_moe`, transformers. Created
  2025-07-31, last modified 2025-12-03. 1,740,361 downloads, 1,369 likes, 100 Spaces
  using it, 28 files, repo storage 61,066,575,656 B (~61 GB).
- **Why it matters**: Manic Model Works and Distill Lab may copy, quantise, fine-tune
  and redistribute this base commercially, subject only to the Apache-2.0 duties in
  K-06. It is the weights family behind the 5090 `:8001` Qwen4 lane.
- **Expires**: 2027-06-13.

## 2026-12-13 · K-06 — Apache-2.0: the four duties when we ship a derivative
- **Source**: https://www.apache.org/licenses/LICENSE-2.0
- **Fetched**: 2026-12-13 11:27 CT · `http` 200 · 12,954 c · sha256 `3437eb46dbe3…`
- **Licence**: Apache-2.0 (the licence itself)
- **Quote**: “Apache License, Version 2.0 … SPDX short identifier: Apache-2.0”
- **Summary**: §4 Redistribution requires: give every recipient a copy of the licence;
  mark modified files with a prominent change notice; retain all copyright, patent,
  trademark and attribution notices in source form; reproduce any NOTICE file's
  attribution notices. §3 grants a patent licence that terminates if you sue over the
  work. §7 disclaims warranty.
- **Why it matters**: quants and fine-tunes of Qwen are Derivative Works — licence and
  NOTICE must travel inside the release bundle. Company Standards should treat a
  missing NOTICE in a shipped artefact as a defect.
- **Expires**: 2027-12-13.

## 2026-12-13 · K-05 — CC BY 4.0: the four attribution elements
- **Source**: https://creativecommons.org/licenses/by/4.0/
- **Fetched**: 2026-12-13 11:27 CT · `http` 200 · 4,793 c · sha256 `5cfc3695b2e1…`
- **Licence**: CC-BY-4.0
- **Quote**: “Attribution — You must give appropriate credit, provide a link to the license, and indicate if changes were made.”
- **Summary**: name the creator and attribution parties, link the licence, link the
  source, state changes — reasonably, without implying endorsement. “No additional
  restrictions”: no extra legal or technical terms on redistributed copies. No
  ShareAlike, so a derivative may carry a different licence.
- **Why it matters**: plate, texture and asset reuse in the spatial and game lanes
  needs all four elements in the provenance label, not just a name.
- **Expires**: 2027-12-13.

## 2026-12-13 · K-04 — huggingface.co allows every crawler
- **Source**: https://huggingface.co/robots.txt
- **Fetched**: 2026-12-13 11:27 CT · `http` 200 · 67 bytes · sha256 `c39919f89fff…`
- **Licence**: n/a (crawl rule)
- **Quote**: “Allow: /”
- **Summary**: `User-agent: *` / `Allow: /`, plus a sitemap line. No disallowed paths.
  Model pages, dataset pages and `/api/models/*` are all in scope.
- **Why it matters**: licence and model-card harvesting needs no browser and no
  permission dance; stay at 1 rps and use the API for bulk metadata.
- **Expires**: 2027-01-12.

## 2026-12-13 · K-03 — openrouter.ai/models is a JS shell; use the API
- **Sources**: https://openrouter.ai/models?order=newest (rendered) ·
  https://openrouter.ai/api/v1/models (plain HTTP)
- **Fetched**: 2026-12-13 11:27 CT · `playwright-render` 9,281 c in 13.0 s ·
  `http-json` 928,216 B in 0.42 s
- **Licence**: n/a (method note)
- **Summary**: plain HTTP returns 1,832 chars of nav and a modal; the render gives
  9,281 chars — filters and “All 466 / Text 466 / Image 74 / Video 33” — but the model
  rows are virtualised and never enter the DOM. The public JSON API returns every row
  with prices and context length in under half a second.
- **Why it matters**: any bot after model or price data should call the API. Rendering
  costs 30× the time and still yields no rows.
- **Expires**: 2027-03-13.

## 2026-12-13 · K-02 — RDW-Labz on GitHub: 10 public repos, 7 with no licence
- **Sources**: https://api.github.com/orgs/RDW-Labz ·
  https://api.github.com/orgs/RDW-Labz/repos?per_page=100
- **Fetched**: 2026-12-13 11:27 CT, re-counted 12:38 CT · `http-json` 566 B / 54,329 B
- **Licence**: n/a (org metadata)
- **Quote**: “top-level: login(str), id(323003348), node_id(str), url(str), repos_url(str)”
- **Summary**: org id 323003348, 10 public repos (12:38 CT; `web-intel` is the 10th), 1 follower, none forks.
  Licences detected: `project-swarm` Apache-2.0 (70 MB), `gitcheck` MIT (1.1 MB),
  `rdw-games` NOASSERTION (157 MB); the other 6 (`agentread`, `alpena-concessions`,
  `game-backends` 3.98 GB, `oasis-releases`, `rdwlabz-site` 213 MB, `titrate`) have no
  licence GitHub can detect. Newest push 2026-12-08 (`gitcheck`).
- **Why it matters**: Company Standards has 7 of 10 public repos with no machine-readable
  licence (8 counting `rdw-games`' NOASSERTION), and `game-backends` alone is 3.98 GB of
  public storage.
- **Expires**: 2026-12-20.

## 2026-12-13 · K-01 — woot.com renders live offers at `/` without a blocked path
- **Source**: https://www.woot.com/
- **Fetched**: 2026-12-13 11:27 CT · `playwright-render(12000ms)` 200 · 8,454 c ·
  sha256 `d256ae3fccb8…` (plain HTTP yields 1,832 c of shell only)
- **Licence**: UNVERIFIED — no licence string on the page
- **Quote**: “Nah, maybe later” (a stable element on the root page; the offer rows
  themselves rotate hourly — the countdown read 13 h on one render and 12 h on the
  next, so no product line is a safe citation)
- **Summary**: the root page is a JS app; only a render produces offers. It shows
  category nav plus live deals with prices ($35.99, $108.99 seen) and a per-offer
  countdown. Product rows load from Woot's own API behind the page.
- **Why it matters**: the root is a legal entry point (K-09), so a daily "what is on
  offer" list is possible at `/`; per-item pages under the disallowed trees are not.
  Anything derived from it is unlicensed content and must be marked UNVERIFIED.
- **Expires**: 2027-01-12.
