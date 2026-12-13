#!/usr/bin/env bash
# run.sh - one reproducible collection pass.
#
# Order of attack per source: robots.txt decision -> plain HTTP ->
# Playwright render (only where the HTML is a shell). Never bypass robots.
#
#   1. plain-HTTP lane (APIs, model cards, licence texts, robots, pricing pages)
#   2. render lane (JS-shell homepages)
#   3. rebuild SITES.md from index/sites.json, print knowledge-file stats
#
# 1 request/second/URL. Re-running appends new records; wb_sites.py and
# knowledge_stats.py read the whole history, so nothing is lost.
set -euo pipefail
cd "$(dirname "$0")/.."

# 1. plain HTTP (JSON APIs first, then HTML)
python3 scraper/wb_fetch.py \
  "https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct" \
  "https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct" \
  "https://www.apache.org/licenses/LICENSE-2.0" \
  "https://creativecommons.org/licenses/by/4.0/" \
  "https://huggingface.co/robots.txt" \
  "https://www.woot.com/robots.txt" \
  "https://openrouter.ai/api/v1/models" \
  "https://api.github.com/orgs/RDW-Labz" \
  "https://api.github.com/orgs/RDW-Labz/repos?per_page=5"

# captcha route prices: the four vendor pages the route table is built from
python3 scraper/wb_fetch.py \
  "https://2captcha.com/pricing" \
  "https://anti-captcha.com/" \
  "https://www.capsolver.com/" \
  "https://capmonster.cloud/en/"

# 2. shell pages: render required
python3 scraper/wb_fetch.py --render \
  "https://www.woot.com/" \
  "https://openrouter.ai/models?order=newest"

# 3. per-site memory + knowledge-file stats
python3 scraper/wb_sites.py
python3 scraper/knowledge_stats.py
