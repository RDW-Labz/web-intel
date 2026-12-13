# SITES.md - what worked per site

Generated 2026-12-13T12:39:33-06:00 from `index/sites.json`. Newest fetch wins.

Rate default: 1 request/second/URL, one page per call. Raise only per site, deliberately.

| host | fetches | ok | failed | method(s) | robots.txt | last failure |
|---|---|---|---|---|---|---|
| 2captcha.com | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| anti-captcha.com | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| api.github.com | 6 | 6 | 0 | http-json x6 | allow (no rule) |  |
| capmonster.cloud | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| creativecommons.org | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| developers.cloudflare.com | 2 | 2 | 0 | http x2 | allow (ALLOW / (group *)) |  |
| developers.google.com | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| github.com | 3 | 3 | 0 | http x3 | allow (no rule) |  |
| huggingface.co | 4 | 4 | 0 | http x3, http-json x1 | allow (ALLOW / (group *)) |  |
| nanospatial.ai | 1 | 1 | 0 | http x1 | allow (ALLOW / (group *)) |  |
| openrouter.ai | 2 | 2 | 0 | http-json x1, playwright-render(12000ms) x1 | allow (ALLOW / (group *)) |  |
| www.apache.org | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| www.capsolver.com | 1 | 1 | 0 | http x1 | allow (ALLOW / (group *)) |  |
| www.woot.com | 4 | 4 | 0 | http x1, playwright-render(12000ms) x3 | allow (no rule) |  |

## Render lane

- `/usr/bin/google-chrome` 158 on the 5090 hangs on every HTTP request (127.0.0.1 included)
  while `file:` and `data:` URLs render, and `--single-process` segfaults. Do not use it.
- Playwright 1.66 + its bundled Chromium 160 renders the same pages in ~1 s. Use that.
- `--dump-dom` with `--virtual-time-budget` is not a fallback: it hangs the same way.

## Sites we will not scrape

- www.woot.com: robots.txt disallows /accessories/ /account/ /computers/ /electronics/
  /home/ /kids/ /sellout/ /shirt/ /sport/ /tech/ /tools/ /wine/. Every product page the
  PORF desk would want sits under one of those. Ask for the API/licence route or use
  Amazon's Product Advertising API. Do not fetch them with a browser.
