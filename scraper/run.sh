#!/usr/bin/env bash
# run.sh - reproduce the whole collection pass.
# Order of attack per source: robots.txt -> plain HTTP -> Playwright render
# (render only where the HTML is a JS shell that yields no text).
set -euo pipefail
cd "$(dirname "$0")/.."
F=scraper/wb_fetch.py

# --- licences we have to honour ---------------------------------------------------
python3 $F --must "Apache License"                 "https://www.apache.org/licenses/LICENSE-2.0"
python3 $F --must "Attribution 4.0 International"  "https://creativecommons.org/licenses/by/4.0/"

# --- model line: what the base is, its weight, and its licence file ----------------
python3 $F --must "apache-2.0"                     "https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct"
python3 $F --must '"license": "apache-2.0"'        "https://huggingface.co/api/models/Qwen/Qwen3-Coder-30B-A3B-Instruct"
python3 $F --must "Apache License"                 "https://huggingface.co/Qwen/Qwen3-Coder-30B-A3B-Instruct/blob/main/LICENSE"

# --- where we may and may not crawl ------------------------------------------------
python3 $F --must "Allow: /"                       "https://huggingface.co/robots.txt"
python3 $F --must "Disallow: /tools/"              "https://www.woot.com/robots.txt"

# --- API-first: prices, estate, captcha routes (no browser needed) -----------------
python3 $F                                          "https://openrouter.ai/api/v1/models"
python3 $F                                          "https://api.github.com/orgs/RDW-Labz"
python3 $F                                          "https://api.github.com/orgs/RDW-Labz/repos?per_page=100"
python3 $F --must "reCAPTCHA v2"                    "https://2captcha.com/pricing"
python3 $F --must "reCAPTCHA"                       "https://anti-captcha.com/"
python3 $F --must "reCAPTCHA v2"                    "https://www.capsolver.com/"
python3 $F                                          "https://capmonster.cloud/en/"

# --- JS shells: plain HTTP yields <2 KB of text, so render -------------------------
python3 $F --render --quote-line --must "Nah, maybe later" "https://www.woot.com/"
python3 $F --render --must "Models"                 "https://openrouter.ai/models?order=newest"

python3 scraper/wb_sites.py
