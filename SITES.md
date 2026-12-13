# SITES.md - what worked per site

Generated 2026-12-13T15:16:17-06:00 from `index/sites.json`. Newest fetch wins.

Rate default: 1 request/second/URL, one page per call. Raise only per site, deliberately.

| host | fetches | ok | failed | method(s) | robots.txt | last failure |
|---|---|---|---|---|---|---|
| 2captcha.com | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| anti-captcha.com | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| api.github.com | 10 | 10 | 0 | http-json x10 | allow (no robots.txt) |  |
| api.woot.com | 3 | 0 | 3 | robots-guard x3 | DISALLOW (robots HTTP 403 - site refuses crawlers) | 2026-12-13T15:16:15-06:00 robots disallowed: robots HTTP 403 - site refuses crawlers |
| capmonster.cloud | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| cluerholdings.com | 3 | 3 | 0 | http x3 | allow (ALLOW / (group *)) |  |
| creativecommons.org | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| developers.cloudflare.com | 2 | 2 | 0 | http x2 | allow (ALLOW / (group *)) |  |
| developers.google.com | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| game.cluerholdings.com | 3 | 3 | 0 | http x3 | allow (ALLOW / (group *)) |  |
| github.com | 3 | 3 | 0 | http x3 | allow (no rule) |  |
| huggingface.co | 7 | 7 | 0 | http x3, http-json x4 | allow (ALLOW / (group *)) |  |
| nanospatial.ai | 8 | 8 | 0 | feed-xml x4, http x4 | allow (ALLOW / (group *)) |  |
| openrouter.ai | 8 | 8 | 0 | http-json x4, playwright-render(12000ms) x4 | allow (ALLOW / (group *)) |  |
| scattermind.app | 4 | 3 | 1 | http x3, robots-guard x1 | unknown (robots HTTP 401 - unavailable (RFC 9309 allows; rule unknown)) | 2026-12-13T15:12:28-06:00 robots disallowed: robots HTTP 401 |
| www.apache.org | 1 | 1 | 0 | http x1 | allow (no rule) |  |
| www.capsolver.com | 1 | 1 | 0 | http x1 | allow (ALLOW / (group *)) |  |
| www.woot.com | 5 | 5 | 0 | http x2, playwright-render(12000ms) x3 | allow (no rule) |  |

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
- api.woot.com: robots.txt answers 403, so the guard refuses it. Measured 2026-12-13:
  api.woot.com 403, www.woot.com/feed 404, /feed.xml 404, /rss 404. Woot is feed/API only
  and it has no public feed yet; the daily cycle lists it as an optional skip, not a pass.

## Content signals (checked 2026-12-13)

- cluerholdings.com and game.cluerholdings.com serve Cloudflare's managed robots with
  `Content-Signal: search=yes,ai-train=no,use=reference`. Fetching and citing is inside
  `use=reference`; feeding those pages into training data is not. Keep them out of corpora.
- nanospatial.ai allows every AI crawler on public pages and publishes its sitemap.
- scattermind.app answers robots.txt with 401 `{"error":"sign-in required"}`; RFC 9309
  treats a 4xx robots as unavailable, so the fetch proceeds and the record says the rule
  was unknown. The page itself is public.
