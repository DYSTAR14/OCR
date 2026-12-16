"""Read an ID card or passport image and print the extracted fields as JSON.

Usage (from the repo root, in the paddle-env environment):
    python examples/read_id_card.py test_data/arabic/holdout_c/ar_fr_passport-v0__Arial__photo.png --lang ar
    python examples/read_id_card.py my_card.jpg --lang ar --device cpu

What you get:
    accepted  numbers two different models agree on (or a valid passport MRZ confirms): safe to use automatically
    review    candidate numbers a person must check
    mrz       passport machine-readable zone, with the ICAO 9303 check-digit result
    text      the full card text (PaddleOCR-VL-1.6, with PP-OCRv5's MRZ lines)

--lang is the PP-OCR language code of the card's main script: ar (Arabic), fa (Persian), ps (Pashto),
ug (Uyghur), ur (Urdu), sd (Sindhi). The first run downloads the models (about 2 GB).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import arabic_lab as A  # noqa: E402
import ocr_lab as L  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Read an ID card or passport (PP-OCRv5 + PaddleOCR-VL-1.6).")
    ap.add_argument("image", help="card or passport image (PNG/JPG)")
    ap.add_argument("--lang", default="ar", help="PP-OCR language of the main script (default: ar)")
    ap.add_argument("--device", default="gpu:0", help="gpu:0 (default) or cpu")
    ap.add_argument("--full", action="store_true", help="also print each engine's raw text")
    args = ap.parse_args()

    if not Path(args.image).is_file():
        sys.exit(f"Image not found: {args.image}")

    eng = L.Engines(device=args.device)
    r = A.read_card(args.image, lang=args.lang, eng=eng)

    out = {
        "accepted": r["accepted"],
        "review": r["review"],
        "mrz": r["mrz"],
        "eastern_digits": r["eastern_digits"],
        "seconds": round(r["seconds"], 2),
        "text": r["text"].splitlines(),
    }
    if args.full:
        out.update(vl_text=r["vl_text"], pp_text=r["pp_text"], pp_x2_text=r["pp_x2_text"])
    sys.stdout.reconfigure(encoding="utf-8")  # Arabic text on a Windows console
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
