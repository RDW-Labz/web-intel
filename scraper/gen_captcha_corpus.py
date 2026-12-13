#!/usr/bin/env python3
"""gen_captcha_corpus.py - build a captcha corpus we own, for honest OCR tests.

No third-party captcha is scraped for this. The images are drawn here with
Pillow: random 5-character strings, random font size, rotation, per-character
colour offset, noise dots and two interference lines - the shape of a typical
"image captcha" a login form serves. Labels are kept beside the images, so the
OCR score is exact-match against a known answer.

    python3 scraper/gen_captcha_corpus.py [--n 24] [--out data/captcha-corpus]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import string

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# 0/O and 1/I removed: real forms drop them, and they would only measure the font.
CHARS = "".join(c for c in (string.ascii_uppercase + string.digits) if c not in "O0I1")
FONTS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]
SIZE = (150, 50)
LEN = 5


def draw(text: str, rng: random.Random) -> Image.Image:
    img = Image.new("RGB", SIZE, tuple(rng.randint(235, 255) for _ in range(3)))
    d = ImageDraw.Draw(img)
    for _ in range(rng.randint(3, 6)):                       # interference lines
        d.line([(rng.randint(0, SIZE[0]), rng.randint(0, SIZE[1])),
                (rng.randint(0, SIZE[0]), rng.randint(0, SIZE[1]))],
               fill=tuple(rng.randint(120, 200) for _ in range(3)), width=1)
    x = 12
    for ch in text:
        font = ImageFont.truetype(rng.choice(FONTS), rng.randint(26, 34))
        glyph = Image.new("RGBA", (40, 44), (0, 0, 0, 0))
        ImageDraw.Draw(glyph).text((2, 2), ch, font=font,
                                   fill=tuple(rng.randint(0, 90) for _ in range(3)) + (255,))
        glyph = glyph.rotate(rng.uniform(-18, 18), expand=1, resample=Image.BICUBIC)
        img.paste(glyph, (x, rng.randint(0, 8)), glyph)
        x += rng.randint(24, 28)
    for _ in range(rng.randint(60, 140)):                    # noise dots
        d.point((rng.randint(0, SIZE[0] - 1), rng.randint(0, SIZE[1] - 1)),
                fill=tuple(rng.randint(0, 255) for _ in range(3)))
    return img.filter(ImageFilter.SMOOTH)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=24)
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "captcha-corpus"))
    ap.add_argument("--seed", type=int, default=20261213)
    a = ap.parse_args()

    rng = random.Random(a.seed)
    img_dir = os.path.join(a.out, "img")
    os.makedirs(img_dir, exist_ok=True)
    rows = []
    for i in range(1, a.n + 1):
        text = "".join(rng.choice(CHARS) for _ in range(LEN))
        name = f"{i:03d}.png"
        draw(text, rng).save(os.path.join(img_dir, name))
        rows.append({"file": f"img/{name}", "text": text})
    with open(os.path.join(a.out, "labels.json"), "w") as fh:
        json.dump({"generator": "scraper/gen_captcha_corpus.py",
                   "seed": a.seed, "len": LEN, "charset": CHARS,
                   "count": len(rows), "items": rows}, fh, indent=1)
    print(f"{len(rows)} images -> {img_dir}, labels.json (seed {a.seed})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
