# Design documents: two extraction APIs

Stateless OCR extraction service with two APIs on one platform, using models of 2B parameters or fewer:

- **ID API** (`POST /v1/id/extract`): ID cards, residence permits and passports, read with PP-OCRv5 + PaddleOCR-VL-1.6.
- **Documents API** (`POST /v1/documents/extract`): invoices, receipts and bank statements, read with PP-StructureV3 + PaddleOCR-VL-1.6.

On one GPU both APIs run in one process and share one copy of VL-1.6 (combined mode); in production each API gets its own GPU (split mode).

First release (decided Sep 27): **India only**. Bahrain and the Arabic set (Saudi Arabia, UAE, Egypt) are fully designed — country packs, number rules, second-reader models — but move to a second phase; a country pack is data, not code, so phase 2 needs no pipeline change, just real cards.

- **ID API:** five India document types (Aadhaar, PAN, voter ID, driving licence, passport) plus any passport by its MRZ. Aadhaar numbers are masked by default; the signed Aadhaar Secure QR is the strongest check. Passport address (the demographic page) gets the same treatment — masked by default, a scope required to return it, since newer books are moving it onto a barcode read only by immigration systems.
- **Documents API:** every printed field, in four parts: `fields` (standard names from EN 16931, India's GST e-invoice schema and ISO 20022 camt.053), `other_fields` (everything else, under its printed label), `tables` (every column) and `codes` (decoded QR codes). Each value is `verified`, `agreed`, `single_read` or `review`. First deep-dive targets: **bank statements** (rule-based narration-channel classifier — UPI/NEFT/RTGS/IMPS/NACH/cheque/ATM/POS — plus a balance-reconciliation check) and **GST invoices** (subtype classification — tax invoice / bill of supply / credit-debit note / export / reverse charge — HSN/SAC digit-length validation, and two QR types: signed `irn_qr` and unsigned `b2c_dynamic_qr`).

| File | What it is |
| --- | --- |
| `Dual-Check_Extraction_Pipeline_Design.pdf` / `.md` | The two pipelines: two readers and two layers of checks per value; the documents pipeline (reading, verification, checks per document type including GST, every field on the page); the ID pipeline (`read_card()`, checks, Tests A–C evidence, first countries: readers per script, Aadhaar Secure QR, Bahrain CPR); engine loading and GPU memory; risks; validation plan |
| `Extraction_API_Design.pdf` / `.md` | The two APIs: why two, endpoints and parameters (12 ID document types), architecture and deployment modes, request flows, response contracts (`id_document.v1` with an Aadhaar example, `invoice.v1` every-field example, `receipt.v1`, `bank_statement.v1`), limits, security (`id:aadhaar_full` scope), capacity per API, plan of action |
| `html/dual_check_document_reader.html` | Visual design page for the pipelines (open in a browser) |
| `html/extraction_api_blueprint.html` | Visual design page for the two APIs (open in a browser) |

The PDFs and HTML pages include the diagrams; the Markdown files mark where each diagram belongs.

Live versions (editable, private until shared):

- Dual-Check Extraction Pipeline, design doc: https://claude.ai/code/artifact/d7180a33-1d54-462d-ad1e-d027ba6a31c8
- Extraction API, design doc: https://claude.ai/code/artifact/9076120d-9137-4923-829e-10257d426f37
- Dual-Check Document Reader, design page: https://claude.ai/artifact/8WxubwtAL7p6xyxwxhZLnL
- Extraction API Blueprint, design page: https://claude.ai/artifact/4c748J7RQWJeCQ7GfH6BTS

Evidence behind the numbers:

- Documents: `test_data/docs/`
- ID cards: `test_data/arabic/card_testC.csv` (Test C) and `card_testC_lazy.csv` (the same 208 cards with the float16 engine)
- GPU memory and load times: `test_data/arabic/gpu_memory.json`

Code: `read_card()` in `arabic_lab.py` (ID pipeline); lazy-loading `Engines` in `ocr_lab.py` (float16 VL-1.6, one shared PP-OCRv5 copy, cache release, `unload()`, `structure()` for PP-StructureV3). Exported Sep 27 2026: India-first refocus — passport deep dive, bank statement narration/balance check, GST invoice subtypes and HSN validation.
