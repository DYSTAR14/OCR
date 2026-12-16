"""Turn an invoice, receipt or bank statement (PDF or image) into Markdown with PP-StructureV3.

Usage (from the repo root, in the paddle-env environment):
    python examples/extract_document.py test_data/docs/invoice.pdf
    python examples/extract_document.py test_data/docs/statement.png --out statement.md
    python examples/extract_document.py scan.pdf --device cpu

Tables come out as HTML inside the Markdown, so every cell keeps its row and column.

Two rules from the tests in this repo (design/Dual-Check_Extraction_Pipeline_Design.md):
  * PDF pages are rendered at 300 dpi here first. PP-StructureV3's own PDF input is lower resolution
    and dropped a digit from a VAT number.
  * Straighten phone photos before extraction. A 3.5 degree tilt put every value in the wrong row
    (0 of 12 invoice cells right); the straightened photo scored 12 of 12.

--rec picks the text recognition model: arabic_PP-OCRv5_mobile_rec (default, reads Arabic and English)
or en_PP-OCRv5_mobile_rec (English-only documents).
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ocr_lab as L  # noqa: E402


def pdf_pages_300dpi(pdf: Path, out_dir: Path) -> list[Path]:
    """Render every PDF page to PNG at 300 dpi, one at a time."""
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(str(pdf))
    pages = []
    try:
        for i in range(len(doc)):
            png = out_dir / f"page_{i + 1:03d}.png"
            doc[i].render(scale=300 / 72).to_pil().convert("RGB").save(png)
            pages.append(png)
    finally:
        doc.close()
    return pages


def main() -> None:
    ap = argparse.ArgumentParser(description="Invoice / receipt / statement to Markdown (PP-StructureV3).")
    ap.add_argument("file", help="PDF or image (PNG/JPG)")
    ap.add_argument("--out", help="write the Markdown to this file instead of printing it")
    ap.add_argument("--device", default="gpu:0", help="gpu:0 (default) or cpu")
    ap.add_argument("--rec", default="arabic_PP-OCRv5_mobile_rec", help="text recognition model name")
    args = ap.parse_args()

    src = Path(args.file)
    if not src.is_file():
        sys.exit(f"File not found: {src}")

    eng = L.Engines(device=args.device, structure_rec=args.rec)
    parts, seconds = [], 0.0
    with tempfile.TemporaryDirectory() as tmp:
        pages = pdf_pages_300dpi(src, Path(tmp)) if src.suffix.lower() == ".pdf" else [src]
        for n, page in enumerate(pages, 1):
            r = eng.structure(str(page))
            seconds += r.seconds
            parts.append(f"<!-- page {n} -->\n\n{r.text}" if len(pages) > 1 else r.text)

    md = "\n\n".join(parts)
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"Wrote {args.out}: {len(pages)} page(s), {seconds:.1f} s of OCR", file=sys.stderr)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(md)
        print(f"\n[{len(pages)} page(s), {seconds:.1f} s of OCR]", file=sys.stderr)


if __name__ == "__main__":
    main()
