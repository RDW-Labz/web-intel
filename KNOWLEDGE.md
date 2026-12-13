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
| K-10 | Captcha route costs: $0.40–$50 per 1,000 solves | all bots that hit a challenge | 2027-01-12 |
| K-09 | Woot's robots.txt forbids every product category | PORF Dojo, Dispatch Desk | 2027-01-12 |
| K-08 | OpenRouter catalogue: 466 models, Qwen3-Coder-30B $0.15/$0.60 per M | Manic Model Works, ops | 2026-12-20 |
| K-07 | Qwen3-Coder-30B-A3B-Instruct: 30,532,122,624 params, Apache-2.0 | Manic Model Works, Distill Lab | 2027-06-13 |
| K-06 | Apache-2.0: the four redistribution duties | all builders | 2027-12-13 |
| K-05 | CC BY 4.0: the four attribution elements | creative, game lanes | 2027-12-13 |
| K-04 | huggingface.co allows all crawlers | all bots | 2027-01-12 |
| K-03 | openrouter.ai/models is a JS shell; the API is the route | all bots | 2027-03-13 |
| K-02 | RDW-Labz on GitHub: 9 public repos, 7 with no detectable licence | Company Standards | 2026-12-20 |
| K-01 | woot.com renders offers at `/` without a blocked path | PORF Dojo | 2027-01-12 |

---

## 2026-12-13 · K-10 — Captcha route costs, per captcha type, in dollars
- **Sources**: https://2captcha.com/pricing · https://www.capsolver.com/ ·
  https://anti-captcha.com/ · https://capmonster.cloud/en/
- **Fetched**: 2026-12-13 11:27 CT · all four plain `http` 200 · 8,317 / 7,682 /
  3,811 / 9,352 chars · sha256 in `index/records.jsonl`
- **Licence**: n/a (vendor price pages); robots.txt allowed each fetch
- **Quote (CapSolver)**: “reCAPTCHA v2 < 5S $0.8 / 1k … Cloudflare Turnstile < 3S $1.2 / 1k”
- **Summary**: route 0 is the site's own API/feed/sitemap at $0 — always first, and the
  captcha is never reached. Paid routes, price per 1,000 solves:

  | type | 2Captcha | CapSolver | Anti-Captcha |
  |---|---|---|---|
  | reCAPTCHA v2 | $1–$2.99 | $0.80 | $0.95–$2 |
  | reCAPTCHA v3 | $1.45 (≤0.3) / $2.99 (>0.3) | $1.00 | $1–$2 |
  | reCAPTCHA Enterprise | $1–$2.99 | $1.00 (v2) / $3.00 (v3) | $5.00 |
  | Cloudflare Turnstile | $1.45 | $1.20 | — |
  | GeeTest | $2.99 | $1.20 | $1.80 |
  | Image / text | $0.50–$1 | $0.40 | $0.50–$0.70 |
  | Arkose / FunCaptcha | $1.45–$50 | — | — |
  | DataDome / Imperva | $1.45 / $2.99 | — | — |
  | Akamai / Kasada | $0 | — | — |

  Cheapest verified: image $0.40/1k (CapSolver), reCAPTCHA v2 $0.80/1k (CapSolver),
  Turnstile $1.20/1k (CapSolver). CapMonster's `/en/` page lists the supported types
  but carries no prices — its pricing page was not fetched, so no CapMonster figure
  is asserted here.
- **Why it matters**: a solver is paid per solve, so the route order in `README.md`
  is a cost rule, not a preference. CapMonster states its service is for testing your
  own or authorised sites; we use a solver only where the site's terms allow it.
- **Expires**: 2027-01-12 (vendor prices move).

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

## 2026-12-13 · K-02 — RDW-Labz on GitHub: 9 public repos, 7 unlicensed
- **Sources**: https://api.github.com/orgs/RDW-Labz ·
  https://api.github.com/orgs/RDW-Labz/repos?per_page=100
- **Fetched**: 2026-12-13 11:27 CT · `http-json` 566 B / 54,329 B
- **Licence**: n/a (org metadata)
- **Quote**: “top-level: <list>(9)”
- **Summary**: org id 323003348, 9 public repos, 1 follower, all public and none forks.
  Licences detected: `project-swarm` Apache-2.0 (70 MB), `gitcheck` MIT (1.1 MB),
  `rdw-games` NOASSERTION (157 MB); the other 6 (`agentread`, `alpena-concessions`,
  `game-backends` 3.98 GB, `oasis-releases`, `rdwlabz-site` 213 MB, `titrate`) have no
  licence GitHub can detect. Newest push 2026-12-08 (`gitcheck`).
- **Why it matters**: Company Standards has 7 of 9 public repos with no machine-readable
  licence, and `game-backends` alone is 3.98 GB of public storage. `web-intel` is the
  10th repo, created this session.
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
