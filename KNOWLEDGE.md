# KNOWLEDGE.md — what the web told us, dated

The shared read cache for every RDW Labz / Cluer Holdings bot. Read this before
browsing: if a fact is here and not expired, cite it instead of re-fetching.
Newest first. Summaries only — never page dumps. Every entry names its source
and the minute we read it; the raw text behind each entry is in `raw/` with a
sha256 in `index/records.jsonl`, so a citation can be re-checked offline and
re-read online with `scraper/wb_verify.py` (last full pass 2026-12-13 11:21 CT:
16/16 quoted citations still present).

Archive rule: entries older than 30 days move to `archive/KNOWLEDGE-<YYYY-MM>.md`
and stay indexed here as one line. No entry may claim a licence or a price it
did not read on the page.

## Index

| # | Topic | Read (CT) | Source host | Why it matters | Expires |
|---|---|---|---|---|---|
| 1 | Captcha route costs, per route and per 1000 | 2026-12-13 11:18 | 2captcha.com, anti-captcha.com, capsolver.com, capmonster.cloud | Web Wizard: pick the cheapest legitimate route before solving anything | 2027-01-12 |
| 2 | OpenRouter catalogue: 466 models with per-token prices | 2026-12-13 11:18 | openrouter.ai | Model Works / Toadfish: price a lane without asking a vendor | 2026-12-20 |
| 3 | Qwen3-Coder-30B-A3B: 30.53B params, Apache-2.0, 1.74M downloads | 2026-12-13 11:18 | huggingface.co | Loop Smith / Distill Lab: base licence is clean, weights are 61 GB | 2027-01-12 |
| 4 | GitHub org RDW-Labz: 9 public repos, id 323003348 | 2026-12-13 11:18 | api.github.com | Company Standards: what the public face actually exposes | 2027-01-12 |
| 5 | Woot robots.txt forbids every product category | 2026-12-13 11:18 | www.woot.com | PORF Dojo: do not scrape Woot product pages; use a feed/API | 2027-06-11 |
| 6 | Hugging Face robots.txt allows all of `/` | 2026-12-13 11:18 | huggingface.co | Model Works / Distill Lab: HF fetches are permitted at 1 rps | 2027-06-11 |
| 7 | Apache-2.0 canonical terms (patent grant, attribution) | 2026-12-13 11:18 | www.apache.org | Standards: what attribution we owe and what patent cover we get | stable |
| 8 | CC-BY-4.0 deed: four attribution elements | 2026-12-13 11:18 | creativecommons.org | Assets: how CC-BY material must be credited | stable |
| 9 | openrouter.ai/models is a JS shell; the API is the route | 2026-12-13 11:19 | openrouter.ai | All bots: 14 s render vs 0.35 s API for the same data | 2027-03-13 |

---

## 1. 2026-12-13 — Captcha route costs — every legitimate route, in dollars

Read 2026-12-13 11:18 CT. Sources: https://2captcha.com/pricing ·
https://anti-captcha.com/ · https://www.capsolver.com/ ·
https://capmonster.cloud/en/ (all HTTP 200, robots allow; raw text and sha256 in
`raw/` + `index/records.jsonl`).

Our routes, cheapest first, before any vendor is paid:

| Route | Cash cost | Cost per 1,000 solves | Notes |
|---|---|---|---|
| 0. The site's own API / feed / sitemap | $0 | $0 | Always tried first; no captcha is reached |
| 1. Our own signed-in session (saved profile on the 5090) | $0 | $0 | Accounts Michael owns only; 5–15 s per page |
| 2. Playwright 1.66 + bundled Chromium 160 (headless, 5090) | $0 software | $0 | Renders JS shells; no GPU render while strata holds the card |
| 3. Human flag to Michael | $0 cash | $0 | His time, 1–3 min per solve; last resort, never silent |
| 4. Solver service (approved vendor, pay per solve) | per table below | $0.30–$5.00 | Only where the site permits automation |

Vendor prices per 1,000 solves (as read on the page, 2026-12-13 11:18 CT):

| Captcha type | 2Captcha | Anti-Captcha | CapSolver | CapMonster Cloud |
|---|---|---|---|---|
| reCAPTCHA v2 | $1.00–$2.99 | $0.95–$2.00 | $0.80 | $0.60 |
| reCAPTCHA v3 | $1.45 (score ≤0.3) / $2.99 (>0.3) | $1.00–$2.00 | $1.00 | $0.90 |
| reCAPTCHA v2 Enterprise | $1.00–$2.99 | $5.00 | $1.00 | $1.00 |
| reCAPTCHA v3 Enterprise | — | — | $3.00 | $1.50 |
| Cloudflare Turnstile | $1.45 | $2.00 | $1.20 | $1.30 |
| Image / text captcha | $0.50–$1.00 | $0.50–$0.70 | $0.40 | $0.30 text, $0.04 image |
| GeeTest | $2.99 | $1.80 | $1.20 | $1.20 |
| Arkose / FunCaptcha | $1.45–$50.00 | $3.00 | — | — |
| Amazon WAF | $1.45 | $2.00 | $2.00 | $1.40 |
| DataDome | $1.45 | — | — | — |

Cheapest verified per type: reCAPTCHA v2 → CapMonster $0.60/1k ($0.0006/solve);
image → CapMonster $0.04/1k, then CapSolver $0.40/1k; Turnstile → CapSolver
$1.20/1k; Enterprise v3 → CapMonster $1.50/1k. Solving speeds quoted 3–5 s for
reCAPTCHA, ~1 s for image, 18 s for Arkose.

Why it matters: Web Wizard's route order is API → plain HTTP → headless →
solver, and a solver is only paid for a site that permits automation. At the
cheapest verified rate 1,000 Turnstile pages cost $1.20, so a 10,000-page pass
is ~$12 — cheap enough that the decision is policy, not budget.

Unverified: no vendor account is held, so no price has been paid or tested; the
numbers are list prices on the pages cited, not invoiced amounts.
Expires 2027-01-12 (vendor pricing moves).

## 2. 2026-12-13 — OpenRouter catalogue — 466 models with prices per token

Read 2026-12-13 11:18 CT. Source: https://openrouter.ai/api/v1/models (public
JSON, no key, 928,216 B, `data[]` length 466). Derived table:
`data/openrouter-models.csv` (466 rows: id, name, context_length, prompt and
completion USD per token).

Counts from the payload: 47 Qwen entries; 14 entries priced $0 on both sides;
9 entries with `-1.0` prices, which means variable/route-dependent, not free.
Qwen3-Coder-30B-A3B-Instruct is listed at 262,144 context, $0.15/M in and
$0.60/M out; Qwen3-Coder (480B-A35B) at $0.30/M and $1.00/M; `openai/gpt-5.5-pro`
at 1,050,000 context, $30/M and $180/M; the largest context is 2,000,000 tokens
(`x-ai/grok-4.20`, `openrouter/auto`). Four endpoints advertised:
chat/completions, completions, messages, responses.

Why it matters: Model Works and Toadfish can price any lane from one call
instead of asking a vendor, and our 5090 lane competes with $0.15/$0.60 per M
for the same base weights. No key needed for the listing.
Expires 2026-12-20 (index changes weekly).

## 3. 2026-12-13 — Qwen3-Coder-30B-A3B-Instruct — Apache-2.0, 30.53B params, 61 GB

Read 2026-12-13 11:18 CT. Sources: https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct
(model card, 10,674 chars) and https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct
(API metadata, 18,934 B).

API facts: 30,532,122,624 parameters in BF16 (`safetensors.total`), tags
`transformers`, `safetensors`, `qwen3_moe`, `text-generation`; `cardData.license`
= apache-2.0 with `license_link` to the repo LICENSE; created 2025-07-31, last
modified 2025-12-03; 1,740,361 downloads, 1,369 likes; repo storage
61,066,575,656 B (~61 GB) over 28 files.

Why it matters: this is the coder base for loop-smith/w30 (the Manic base is
Qwen4-35B-A3B). Commercial copy, quantise and fine-tune are allowed under
Apache-2.0 conditions (entry 7); the 61 GB weight footprint is a disk-planning
input for Distill Lab.
Expires 2027-01-12 (or on a new Qwen release).

## 4. 2026-12-13 — GitHub org RDW-Labz — 9 public repos, id 323003348

Read 2026-12-13 11:18 CT. Sources: https://api.github.com/orgs/RDW-Labz and
https://api.github.com/orgs/RDW-Labz/repos?per_page=5.

Org id 323003348, created 2026-08-31, `public_repos` 9, 0 gists, 1 follower, no
description/company/blog filled in. Page 1 of the repo list returned 5 repos,
all public and none forks: `project-swarm` ("Coordinate Claude, Hermes, Qwen and
API workers with scoped tasks, up to 32 concurrent jobs"), `oasis-releases`
("pinned release manifests and installer artifacts (T75). No source code."),
`rdwlabz-site` (no description), plus 2 more. `RDW-Labz/web-intel` was not
present at fetch time — created the same session.

Why it matters: Company Standards owns the public face; this is what an outsider
reads today, and the org profile fields are empty. The canonical git host for
repo work is Gitea at 10.10.10.84:3000 — GitHub is the mirror.
Expires 2027-01-12.

## 5. 2026-12-13 — Woot robots.txt forbids every product category

Read 2026-12-13 11:18 CT. Sources: https://www.woot.com/robots.txt (288 chars)
and the rendered homepage https://www.woot.com/ (Playwright, 8,454 chars).

`User-agent: *` disallows /accessories/ /account/ /computers/ /electronics/
/home/ /kids/ /sellout/ /shirt/ /sport/ /tech/ /tools/ /wine/. The root and the
sitemap are not disallowed; the rendered root returns live offers (OLIGHT and
DEWALT items, 58 distinct prices from $11.69 to $164.90) without touching a
blocked path.

Why it matters: the PORF Dojo and Dispatch Desk want Woot product data, and
every product URL sits under a disallowed prefix. Route: Woot's own API/feed,
Amazon Product Advertising API, a licence agreement, or a human on the page —
never a browser crawl of those paths.
Expires 2027-06-11.

## 6. 2026-12-13 — Hugging Face robots.txt allows all of `/`

Read 2026-12-13 11:18 CT. Source: https://huggingface.co/robots.txt (68 B).

`User-agent: * / Allow: /` plus a sitemap at /sitemap.xml. Model and dataset
pages and the /api/models endpoints are all in scope.

Why it matters: Model Works, Distill Lab and Loop Smith can fetch model metadata
and cards without a workaround; keep the 1 rps default, identify the bot in the
UA, and use the API for bulk metadata. Expires 2027-06-11.

## 7. 2026-12-13 — Apache-2.0 canonical terms

Read 2026-12-13 11:18 CT. Source: https://www.apache.org/licenses/LICENSE-2.0
(37,486 B, 12,954 chars of text).

§3 grants an express patent licence from contributors that terminates if you
sue over the work. §4 Redistribution requires: ship the licence to every
recipient; mark modified files with a prominent change notice; keep copyright,
patent, trademark and attribution notices; reproduce any NOTICE file's
attribution notices. §7 disclaims warranty. Text version at
https://www.apache.org/licenses/LICENSE-2.0.txt.

Why it matters: our GGUF quants and any fine-tune of Qwen are Derivative Works —
licence, model card and NOTICE must travel with the artefact, and Company
Standards should treat a missing NOTICE in a release bundle as a defect. Stable.

## 8. 2026-12-13 — CC-BY-4.0 deed — four attribution elements

Read 2026-12-13 11:18 CT. Source: https://creativecommons.org/licenses/by/4.0/
(32,708 B, 4,793 chars of text).

Attribution requires: name the creator and any attribution parties, link the
licence, link the source material, and state whether changes were made — in any
reasonable manner that does not imply endorsement. No additional restrictions
(no extra legal or technical terms on redistributed copies) and no ShareAlike,
so derivatives may be licensed differently.

Why it matters: the spatial and game lanes reuse CC BY plates and textures; the
provenance label must carry creator, licence link, source link and a "changed"
note. Stable.

## 9. 2026-12-13 — openrouter.ai/models is a JS shell; the API is the route

Read 2026-12-13 11:19 CT. Sources: https://openrouter.ai/models?order=newest
(Playwright render, 12 s budget, 9,281 chars) and
https://openrouter.ai/api/v1/models (HTTP JSON, 0.35 s).

Neither the plain page (572,919 B of HTML, 10,462 chars of visible text) nor the
rendered page yields a single model row: the text carries the nav and the filter
counts ("All 466 / Text 466 / Image 74") but no model ids (`qwen/`, `openai/`
never appear). The rows are virtualised client-side from the API. The public
JSON API returns all 466 models, with prices and context length, in 0.35 s.

Why it matters: any bot needing model or price data from OpenRouter should call
the API; rendering costs 14 s and still yields no rows. Expires 2027-03-13.
