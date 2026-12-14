# Daily scrape - 2026-12-14

Run 2026-12-14T06:20:18-06:00 -> 2026-12-14T06:21:02-06:00 CT on Dev5 (Python 3.14.8). Plan v2. Machine record: `reports/daily-2026-12-14.json`.

**Required 9/9 passed, 0 failed. Optional 0/1.** image-ocr 24/24 on the labelled corpus.

| site | scope | route | result | detail |
|---|---|---|---|---|
| GitHub API - RDW-Labz org repos | own org, public API | feed-api | PASS | http-json 200 2773c lic=N/A (API response) |
| Hugging Face model API - Qwen3-Coder-30B-A3B | public API | feed-api | PASS | http-json 200 1197c lic=N/A (API response) |
| OpenRouter model list (API) | public API, terms allow | feed-api | PASS | http-json 200 2821c lic=N/A (API response) |
| nanospatial.ai sitemap | ours | feed-api | PASS | feed-xml 200 234c lic=N/A (feed response) |
| nanospatial.ai home | ours | plain-http | PASS | http 200 1703c lic=UNVERIFIED |
| cluerholdings.com home | ours | plain-http | PASS | http 200 655c lic=UNVERIFIED |
| game.cluerholdings.com library | ours | plain-http | PASS | http 200 3389c lic=UNVERIFIED |
| scattermind.app healthz | ours | plain-http | PASS | http 200 2c lic=UNVERIFIED |
| OpenRouter models page (JS shell) | terms allow | render-js | PASS | playwright-render(12000ms) 200 8941c lic=UNVERIFIED |
| Woot (feed/API only) | feed/API only - never rendered, never a product path | - | SKIP | error: robots disallowed: robots HTTP 403 - site refuses crawlers |

## Route ladder runs

### GitHub API - RDW-Labz org repos - https://api.github.com/orgs/RDW-Labz/repos?per_page=100

| route | ok | detail | ms |
|---|---|---|---|
| feed-api | PASS | http-json 200 2773c lic=N/A (API response) | 5913 |

### Hugging Face model API - Qwen3-Coder-30B-A3B - https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct

| route | ok | detail | ms |
|---|---|---|---|
| feed-api | PASS | http-json 200 1197c lic=N/A (API response) | 279 |

### OpenRouter model list (API) - https://openrouter.ai/api/v1/models

| route | ok | detail | ms |
|---|---|---|---|
| feed-api | PASS | http-json 200 2821c lic=N/A (API response) | 299 |

### nanospatial.ai sitemap - https://nanospatial.ai/sitemap.xml

| route | ok | detail | ms |
|---|---|---|---|
| feed-api | PASS | feed-xml 200 234c lic=N/A (feed response) | 8443 |

### nanospatial.ai home - https://nanospatial.ai/

| route | ok | detail | ms |
|---|---|---|---|
| plain-http | PASS | http 200 1703c lic=UNVERIFIED | 198 |

### cluerholdings.com home - https://cluerholdings.com/

| route | ok | detail | ms |
|---|---|---|---|
| plain-http | PASS | http 200 655c lic=UNVERIFIED | 4470 |

### game.cluerholdings.com library - https://game.cluerholdings.com/

| route | ok | detail | ms |
|---|---|---|---|
| plain-http | PASS | http 200 3389c lic=UNVERIFIED | 295 |

### scattermind.app healthz - https://scattermind.app/healthz

| route | ok | detail | ms |
|---|---|---|---|
| plain-http | PASS | http 200 2c lic=UNVERIFIED | 354 |

### OpenRouter models page (JS shell) - https://openrouter.ai/models

| route | ok | detail | ms |
|---|---|---|---|
| render-js | PASS | playwright-render(12000ms) 200 8941c lic=UNVERIFIED | 12865 |

### Woot (feed/API only) - https://api.woot.com/v1/deals

| route | ok | detail | ms |
|---|---|---|---|
| feed-api | FAIL | error: robots disallowed: robots HTTP 403 - site refuses crawlers | 165 |
