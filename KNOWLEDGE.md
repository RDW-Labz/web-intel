# KNOWLEDGE.md — what the web told us, dated

The shared read cache for every RDW Labz / Cluer Holdings bot. Read this before
browsing: if a fact is here and not expired, cite it instead of re-fetching.
Newest first. Summaries only — never page dumps. Every entry names its source
and the minute we read it; every raw text behind an entry is in `raw/` with a
sha256 in `index/records.jsonl`, so a citation can be re-checked offline and
re-read online with `scraper/wb_verify.py`.

Archive rule: entries older than 30 days move to `archive/KNOWLEDGE-<YYYY-MM>.md`
and stay indexed here as one line. No entry may claim a licence or a price it
did not read on the page.

## Index

| # | Topic | Read (CT) | Source host | Why it matters | Expires |
|---|---|---|---|---|---|
| 1 | Captcha route costs, per route and per 1000 | 2026-12-13 11:18 | 2captcha.com, anti-captcha.com, capsolver.com, capmonster.cloud | Web Wizard: pick the cheapest legitimate route before solving anything | 2027-01-12 |
| 2 | OpenRouter model index: 466 models with per-token prices | 2026-12-13 11:18 | openrouter.ai | Model Works / Toadfish: price a lane without asking a vendor | 2026-12-20 |
| 3 | GitHub org RDW-Labz: 9 public repos | 2026-12-13 11:18 | api.github.com | Company Standards: what the public face actually exposes | 2027-01-12 |
| 4 | Woot robots.txt forbids every product category | 2026-12-13 11:18 | www.woot.com | PORF Dojo: do not scrape Woot product pages; use a feed/API | 2027-06-11 |
| 5 | Hugging Face robots.txt allows all of `/` | 2026-12-13 11:18 | huggingface.co | Model Works / Distill Lab: HF fetches are permitted at 1 rps | 2027-06-11 |
| 6 | Qwen3-Coder-30B-A3B-Instruct is Apache-2.0 | 2026-12-13 11:18 | huggingface.co | Loop Smith: coder base licence is clean for shipping | 2027-01-12 |
| 7 | Apache-2.0 canonical terms (patent grant, attribution) | 2026-12-13 11:18 | www.apache.org | Standards: what attribution we owe and what patent cover we get | stable |
| 8 | CC-BY-4.0 deed: attribution required | 2026-12-13 11:18 | creativecommons.org | Assets: how CC-BY material must be credited | stable |

---

## 1. 2026-12-13 — Captcha route costs — every legitimate route, in dollars

Read 2026-12-13 11:18–11:18 CT. Sources: https://2captcha.com/pricing ·
https://anti-captcha.com/ · https://www.capsolver.com/ ·
https://capmonster.cloud/en/ (all HTTP 200, robots allow; raw text and sha256 in
`raw/` + `index/records.jsonl`).

Our four routes, cheapest first, before any vendor is paid:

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

## 2. 2026-12-13 — OpenRouter model index — 466 models with prices per token

Read 2026-12-13 11:18 CT. Sources: https://openrouter.ai/api/v1/models (JSON,
928,216 B, `data[]` length 466) and https://openrouter.ai/models?order=newest
(Playwright render, 12 s budget).

The API is one unauthenticated GET and returns every model with `pricing`
(prompt/completion USD per token), `context_length`, modalities, supported
parameters and arena benchmarks. First entries by recency: `openai/gpt-6.3-astra`
at $8/M prompt and $40/M completion with a 1,050,000-token context;
`google/gemini-nano-banana-3` for image output. Four endpoints advertised:
chat/completions, completions, messages, responses.

Why it matters: Model Works and Toadfish can price any lane (per 1M tokens) from
one call instead of asking a vendor, and the same payload lists open-weight
flags — useful when a straight answer beats a browser. No key needed for the
listing.
Expires 2026-12-20 (index changes weekly).

## 3. 2026-12-13 — GitHub org RDW-Labz — 9 public repos, id 323003348

Read 2026-12-13 11:18 CT. Sources: https://api.github.com/orgs/RDW-Labz and
https://api.github.com/orgs/RDW-Labz/repos?per_page=5.

Org id 323003348, created 2026-08-31, `public_repos` 9, 0 gists, 1 follower, no
description/company/blog filled in. The newest five include
`RDW-Labz/project-swarm` ("Coordinate Claude, Hermes, Qwen and API workers with
scoped tasks, up to 32 concurrent jobs"), `RDW-Labz/oasis-releases` (release
manifests only, "No source code") and `RDW-Labz/rdwlabz-site`.

Why it matters: Company Standards owns the public face; this is what an outsider
reads today, and the org profile fields are empty. Note the canonical git host
for repo work is still Gitea at 10.10.10.84:3000 — GitHub is the mirror.
Expires 2027-01-12.

## 4. 2026-12-13 — Woot robots.txt forbids every product category

Read 2026-12-13 11:18 CT. Sources: https://www.woot.com/robots.txt (288 chars)
and the rendered homepage https://www.woot.com/ (Playwright, 8,454 chars).

`User-agent: *` disallows /accessories/ /account/ /computers/ /electronics/
/home/ /kids/ /sellout/ /shirt/ /sport/ /tech/ /tools/ /wine/. The homepage
itself is not disallowed and renders fine (event titles and prices present).

Why it matters: the PORF Dojo and Dispatch Desk want Woot product data, and
every product URL sits under a disallowed prefix. Route: Woot's own API/feed or
Amazon Product Advertising API — never a browser crawl of those paths.
Expires 2027-06-11.

## 5. 2026-12-13 — Hugging Face robots.txt allows all of `/`

Read 2026-12-13 11:18 CT. Source: https://huggingface.co/robots.txt (68 B).

`User-agent: * / Allow: /` plus a sitemap at /sitemap.xml. Model cards and the
/api/models endpoints are both allowed.

Why it matters: Model Works, Distill Lab and Loop Smith can fetch model metadata
and cards without a workaround; keep the 1 rps default and identify the bot in
the UA. Expires 2027-06-11.

## 6. 2026-12-13 — Qwen3-Coder-30B-A3B-Instruct — Apache-2.0, 30B MoE / 3B active

Read 2026-12-13 11:18 CT. Sources: https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct
(model card) and https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct
(API metadata).

The card names Apache-2.0 and the API metadata carries tags `transformers`,
`safetensors`, `qwen3_moe`, `text-generation` with pipeline tag
text-generation. It is the coder base for loop-smith/w30 (note: not the Manic
base — that is Qwen4-35B-A3B).

Why it matters: shipping derived work is allowed with attribution and the
patent grant; no Llama-style field limits. Re-check on any base-model upgrade.
Expires 2027-01-12.

## 7. 2026-12-13 — Apache-2.0 canonical terms

Read 2026-12-13 11:18 CT. Source: https://www.apache.org/licenses/LICENSE-2.0
(37,486 B, 12,954 chars of text).

Section 3 gives an express patent licence from contributors; section 4 requires
that redistributions keep the licence text, mark modified files and retain
notices; section 7 disclaims warranty. The text version is at
https://www.apache.org/licenses/LICENSE-2.0.txt.

Why it matters: this is the licence on the model line and most of our tooling —
attribution is the obligation, patent cover is the benefit. Stable; re-read only
if a § appears in a dispute.

## 8. 2026-12-13 — CC-BY-4.0 deed — attribution required

Read 2026-12-13 11:18 CT. Source: https://creativecommons.org/licenses/by/4.0/
(32,708 B, 4,793 chars of text).

Attribution 4.0 International: reuse and adaptation allowed for any purpose
including commercial, provided credit is given, a link to the licence is
included and changes are indicated. No share-alike, no non-commercial term.

Why it matters: asset and dataset licences in the studio shelf must carry the
creator credit and change note; this is the text to cite in a provenance label.
Stable.
