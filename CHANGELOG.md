# Changelog

Notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-16

First public release.

### Added

- `read_card()` for ID cards and passports. PaddleOCR-VL-1.6 reads the fields, PP-OCRv5 reads the MRZ and re-reads numbers, and a number is accepted only when both readings agree or a valid MRZ confirms it. Test C: 235 of 416 numbers accepted, 0 accepted wrongly.
- `ocr_lab.Engines`: loads PP-OCRv5, PP-StructureV3 and PaddleOCR-VL-1.6 on first use, within 8 GB of GPU memory.
- Command-line examples for ID cards (`examples/read_id_card.py`) and invoices or statements (`examples/extract_document.py`).
- Synthetic test sets with ground truth and saved results: Arabic-script cards (Tests A, B and C), multilingual cards, and documents.
- Notebooks with the Arabic-script study and the multilingual comparison.
- PaddleOCR 3.x guide, and design documents for ID-card and document extraction APIs.
- Unit tests for the text checks (MRZ check digits, Arabic normalisation, number matching, metrics), and GitHub Actions CI that runs them with ruff on Linux and Windows.
- Security policy, contributing guide, code of conduct, issue forms and pull request template.

### Security

- Pillow pinned to 13.0.0, which fixes the 43 advisories Dependabot reported for 12.3.0. The ID-card and document examples give the same results as with 12.3.0.

[Unreleased]: https://github.com/DYSTAR14/OCR/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/DYSTAR14/OCR/releases/tag/v0.1.0
