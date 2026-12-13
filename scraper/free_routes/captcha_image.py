"""captcha_image.py - read an image/text captcha locally with ddddocr (MIT).

ddddocr ships a small ONNX classifier inside the wheel; inference is CPU-only
(6 ms measured on dev5) and needs no key, no account, no network. It is a
replacement for the $0.40-1.00/1k image-captcha rows of the paid vendors.

    python3 -m free_routes.captcha_image IMG [IMG ...]
    python3 -m free_routes.captcha_image --digits IMG     # 0-9 only
"""
from __future__ import annotations

import sys
import time

_ocr = None
_kind = None


def reader(digits_only: bool = False, beta: bool = True):
    """Lazy singleton - model load is 30 ms, but keep it out of import time.

    beta=True is ddddocr's second model: on our 24-image corpus it reads 24/24
    case-insensitively against 23/24 for the default model (measured
    2026-12-13). Neither preserves case (0-3 of 24 exact), so compare case-
    insensitively, which is what a login form does.
    """
    global _ocr, _kind
    kind = "digits" if digits_only else ("beta" if beta else "default")
    if _ocr is not None and _kind == kind:
        return _ocr
    import ddddocr

    _ocr = ddddocr.DdddOcr(show_ad=False, beta=beta)
    if digits_only:
        _ocr.set_ranges("0123456789")
    _kind = kind
    return _ocr


def read(image: bytes, digits_only: bool = False, beta: bool = True) -> dict:
    """OCR one image -> {text, ms}. Raises on a broken image; never guesses."""
    t0 = time.perf_counter()
    text = reader(digits_only, beta).classification(image)
    return {"text": text or "", "ms": round((time.perf_counter() - t0) * 1000, 2)}


def read_file(path: str, digits_only: bool = False, beta: bool = True) -> dict:
    with open(path, "rb") as fh:
        out = read(fh.read(), digits_only, beta)
    out["path"] = path
    return out


def main(argv: list[str]) -> int:
    digits = "--digits" in argv
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    for p in paths:
        r = read_file(p, digits)
        print(f"{r['path']}\t{r['text']!r}\t{r['ms']} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
