# Extraction API — Design

Sep 26, 2026 · @DY

## Summary and principles

The extraction service offers **two APIs**. The **ID API** reads ID cards and passports with PP-OCRv5 + PaddleOCR-VL-1.6. The **Documents API** reads invoices, receipts and bank statements with PP-StructureV3 + PaddleOCR-VL-1.6. Both return structured JSON in which every value says whether it was **verified, agreed by two readers,** or needs **review**, using the pipelines described in the Dual-Check Extraction Pipeline design document.

**First release** (decided Sep 27): both APIs ship **India only** first. `POST /v1/id/extract` covers five India document types (`in_aadhaar`, `in_pan`, `in_voter_id`, `in_driving_licence`, `in_passport`) plus generic `passport`; Bahrain and the Arabic set are fully designed but move to phase 2. `POST /v1/documents/extract` ships with deep, India-specific handling for **bank statements** (`bank_statement.v1`: narration-channel tagging, balance reconciliation) and **GST invoices** (`invoice.v1`: subtype classification, HSN validation, two QR types); other document types keep the generic every-field contract.

The service does **extraction only**. Projects that call it store whatever they need in their own systems.

**Principles**

1. **Stateless.** No database, no file store, no job history. A request's bytes live in memory until its response is sent.
2. **Zero data retention.** Nothing from a document is written to disk or logs. Logs and metrics hold request ids, page counts, timings and outcomes only. Tested: a PDF and a photo went through the engines with no file written.
3. **Two APIs, one platform.** Each API has its own endpoint, contract, limits and API-key scope. Both share one codebase and, on one GPU, one process and one copy of VL-1.6.
4. **Complete responses.** Because nothing is kept, the response must carry everything a project needs to store, review and audit the result.
5. **Small models.** PP-OCRv5, PP-StructureV3 and PaddleOCR-VL-1.6, all 2B parameters or fewer.

**Goals**

- Any project can extract ID data or document data with one HTTP call to the right API.
- No personal or financial data held by the service, so less to secure and audit.
- Each API scales on its own, by adding identical GPU machines with no shared state.

## Two APIs

ID cards and business documents differ in size, speed, GPU needs and sensitivity, so each gets its own API on a shared platform.

|  | ID API | Documents API |
| --- | --- | --- |
| Endpoint | `POST /v1/id/extract` | `POST /v1/documents/extract` |
| Reads | ID documents from India, Bahrain and the Arabic set (12 types), and any passport by its MRZ | invoices, receipts, bank statements: every printed field, table and QR code |
| Input | front and back image, or a 1–2 page PDF | digital or scanned PDF, image, phone photo; up to 30 digital or 10 scanned pages |
| Engines | PP-OCRv5 + VL-1.6 | PP-StructureV3 + VL-1.6 (plus the PDF text layer) |
| Two readers | VL-1.6 reads the text; PP-OCRv5 re-reads numbers with 2.0× wider lines and reads the MRZ | PP-StructureV3 reads every page; the text layer (digital pages) or VL-1.6 (rows that fail checks on scans) is the second reader |
| Layer 2 checks | MRZ check digits, ID-number rules (Verhoeff for Aadhaar), the signed Aadhaar QR, dates | sums, VAT and GST, running balance, IBAN, GSTIN, ZATCA and India e-invoice QR |
| Output | `id_document.v1` | `invoice.v1`, `receipt.v1`, `bank_statement.v1` |
| Response | plain JSON | plain JSON, or an NDJSON stream for scans and long PDFs |
| Time | 3.4 s median per side, 5.3 s at the 90th percentile (Test C, 208 cards) | \~6 s per digital page; scans 1–4 s per page plus re-reads (to be measured) |
| GPU memory, VL-1.6 in float16 | holds 2.9 GB; peaks 3.8 GB per card, 6.1 GB while loading | PP-StructureV3 holds 1.2 GB, peaks 5.4 GB on a 300 dpi page; with VL-1.6 loaded, holds 4.0 GB and peaks about 8.2 GB |
| Data | sensitive personal data | financial data |
| Status | reading tested (Tests A–C, 0 wrong); fields and card finding not built | designed; 3 synthetic documents tested; engine not built |

**Why two APIs**

1. **No waiting behind long documents.** An ID card takes about 3 s; a scanned statement can take minutes. Separate queues keep ID requests fast.
2. **Different GPU needs.** The ID engines fit an 8 GB GPU with room. The Documents engines with VL-1.6 loaded peak at about 8.2 GB on a 300 dpi page, so they are the ones that need a 12 GB GPU.
3. **Different data rules.** ID data is sensitive personal data: its own API-key scope, stricter logging, no face images, no raw output.
4. **Different contracts and limits.** Two images and plain JSON, against up to 30 pages with streaming.
5. **Independent change.** A new invoice rule ships without touching the ID path or its validation evidence.

**What the split costs**

- Both APIs use VL-1.6. Two separate processes on one 8 GB GPU would each load it (2.8 GB each) and would not fit, so on one GPU both APIs run in one process and share the engines (combined mode, see Architecture).
- Callers choose the API; there is no cross-API `auto`. Each consuming flow already knows what it sends: onboarding sends IDs, accounting sends documents.
- Two services to operate once the APIs run on separate GPUs (split mode).

## Endpoints

Six endpoints: one extraction endpoint per API and four shared ones. Every path is the same in combined and split mode, so callers never change.

| Method | Path | API | Purpose | Phase |
| --- | --- | --- | --- | --- |
| POST | `/v1/id/extract` | ID | Front and back of an ID card or passport; `id_document.v1` JSON on the same request | MVP |
| POST | `/v1/documents/extract` | Documents | An invoice, receipt or bank statement; JSON, or an NDJSON stream for long documents | MVP |
| GET | `/v1/schemas/{schema}` | both | Versioned JSON Schemas: `id_document.v1`, `invoice.v1`, `receipt.v1`, `bank_statement.v1` | MVP |
| GET | `/health` | both | The process is alive | MVP |
| GET | `/ready` | both | Per API: engines loaded, queue length and estimated wait; used by the load balancer | MVP |
| GET | `/metrics` | both | Counts and timings per API; never document content | Phase 3 |

**`POST /v1/id/extract` parameters** (multipart)

| Parameter | Values | Notes |
| --- | --- | --- |
| `front` | PNG, JPEG, TIFF, or a PDF of 1–2 pages | a 2-page PDF counts as front and back; an e-Aadhaar PDF is password-protected, so the caller unlocks it first (encrypted PDFs are rejected) |
| `back` | image, optional | Aadhaar and voter ID print the address on the back |
| `document_type` | `in_aadhaar`, `in_pan`, `in_voter_id`, `in_driving_licence`, `in_passport`, `bh_identity_card`, `bh_passport`, `sa_national_id`, `sa_iqama`, `ae_emirates_id`, `eg_national_id`, `passport`, `auto` | `auto`: the MRZ first, then anchor words (आधार, INCOME TAX DEPARTMENT, مملكة البحرين, …), then number shapes; a card nothing matches comes back as `unknown` with generic fields |
| `country` | ISO 3166 code, optional: `IND`, `BHR`, `SAU`, `ARE`, `EGY` | limits `auto` to one country pack |
| `client_reference` | string | echoed back unchanged |
| `include` | `crops`, `sensitive` | `crops`: small images of review values, text fields only, never a face; `sensitive`: special-category fields some cards print (religion, blood group), off by default |

**`POST /v1/documents/extract` parameters** (multipart)

| Parameter | Values | Notes |
| --- | --- | --- |
| `file` | PDF, PNG, JPEG, TIFF | type checked by magic bytes, not name |
| `document_type` | `invoice`, `receipt`, `bank_statement`, `auto` | `auto` classifies by keywords: invoices (فاتورة, Tax Invoice, VAT, GSTIN), receipts (فاتورة ضريبية مبسطة or a narrow receipt layout), statements (كشف حساب, Statement of Account, IBAN, IFSC, رصيد) |
| `coverage` | `targeted` (default), `full` | `targeted`: VL-1.6 re-reads the non-table blocks and the rows whose checks fail; `full`: VL-1.6 reads every scanned page (split mode only) |
| `client_reference` | string | echoed back unchanged |
| `include` | `crops`, `text`, `raw` | `crops`: small images of review values; `text`: reading-order text of each page; `raw`: both readers' raw output for debugging |
| `Accept` header | `application/json`, `application/x-ndjson` | one JSON response, or a stream of events |

**Removed from the earlier job-store design**, because each needs stored data: job status polling, `DELETE`, job listing, corrections, and webhooks. Webhooks in particular can't be retried without storage, so a failed delivery would lose the result.

## Architecture

[Diagram, see the PDF or HTML version: architecture · two APIs, one GPU executor, nothing persisted]

- **HTTP layer** (FastAPI, one uvicorn worker per GPU): two routers, one per API. Each checks the API key's scope (`id:extract` or `documents:extract`), validates the bytes, admits the request into its queue or refuses it with `429`, and returns the result. It never touches the GPU.
- **Two in-memory queues**, one per API, each bounded by estimated wait: 60 s for the ID API, 5 minutes for the Documents API. A request whose caller has disconnected is dropped before it reaches the GPU.
- **GPU executor**: one thread that owns every engine and runs one unit of work at a time: one card side, or one document page with its re-reads. After each unit it takes the next ID request first, so an ID request waits at most one document page. To keep documents moving, at most 5 ID units run between two document pages.
- **Engines**: PP-OCRv5 for the ID API, PP-StructureV3 for the Documents API, and one copy of VL-1.6 in float16 shared by both. While testing they load on first use; in production each machine preloads the engines of the APIs it serves and warms them up before `/ready` reports ready. After each heavy call the executor returns Paddle's cached GPU memory, and idle engines can be unloaded.
- **Load balancer** (optional): routes by path (`/v1/id/…`, `/v1/documents/…`) to the machine with the shortest wait reported by `/ready`.

**Deployment modes**

| Mode | When | Layout | GPU memory |
| --- | --- | --- | --- |
| Combined | now: testing and pilots | one process serves both APIs; the engines are shared and load on first use | one RTX 2060 SUPER 8 GB: everything loaded holds 4.1 GB; a 300 dpi page peaks at 8.3 GB, so pages run 5.5 s instead of 3 s |
| Split | production | the ID service and the Documents service run on separate GPUs and scale on their own; same paths, so callers don't change | ID: 8 GB is enough (peaks 3.8 GB per card). Documents: 12 GB or more |

Why one uvicorn worker per GPU: each worker process would load its own copy of the engines, and everything loaded already holds 4.1 GB of the 8 GB card.

## Request flow and response modes

**ID API: one request**

1. The caller sends `POST /v1/id/extract` with the front image, and the back if there is one.
2. The HTTP layer checks the key's scope, the file types (magic bytes), the sizes and the image dimensions.
3. If the ID queue wait would exceed 60 s it answers `429` with `Retry-After`; otherwise the request joins the ID queue, which the executor serves first.
4. The executor reads each side three times (PP-OCRv5, PP-OCRv5 with 2.0× wider lines using the country pack's script model, VL-1.6). A CPU worker decodes any QR code at the same time (the Aadhaar Secure QR). The executor then runs both check layers and builds `id_document.v1`.
5. The JSON goes back on the same connection, typically 3–6 s per side, and every buffer is released.

**Documents API: one request**

1. The caller sends `POST /v1/documents/extract` with the file.
2. The HTTP layer checks the key's scope, the file type (magic bytes), the size and page count, and estimates the processing time.
3. If the document queue wait would exceed 5 minutes it answers `429` with `Retry-After`; otherwise the request joins the document queue.
4. The executor processes the pages one by one: PP-StructureV3 on every page, the PDF text layer on digital pages, both check layers, and VL-1.6 re-reads of the rows that fail their checks on scans. It reports progress after each page.
5. The result goes back on the same connection and every buffer is released. If the caller disconnects, the executor stops after the current page and moves on.

**Two response modes on the Documents API**

The ID API always answers with plain JSON, because a card side takes seconds.

Proxies close a connection that stays silent for 60 seconds by default (nginx `proxy_read_timeout`), and a single dense scanned page can take over a minute. So:

| Mode | `Accept` header | Use for |
| --- | --- | --- |
| Plain JSON | `application/json` | Digital PDFs up to about 8 pages |
| NDJSON stream | `application/x-ndjson` | All scans, and longer digital PDFs |

The stream sends one JSON object per line, and at least one line every 10 seconds:

```
{"event":"accepted","request_id":"rq_7Hk…","pages":10,"queue_position":1,"estimated_seconds":205}
{"event":"page","page":1,"status":"done","seconds":19.8}
{"event":"heartbeat"}
{"event":"page","page":2,"status":"done","seconds":20.4}
{"event":"result","status":"needs_review","result":{…}}
```

In front of the service, proxies need response buffering off (nginx `proxy_buffering off`) so events arrive as they are sent.

## Response contracts

Both APIs use the same envelope: request id, status, schema, engine versions, summary, and per value its status and evidence, plus review items, checks and timing. The Documents API returns four parts: `fields` (standard names), `other_fields` (everything else, under its printed label), `tables` (every column) and `codes` (decoded QR codes). An Indian GST invoice, digital PDF:

```json
{ "request_id": "rq_7Hk…", "client_reference": "AP-2026-0912",
  "status": "needs_review",
  "document_type": "invoice", "schema": "invoice.v1",
  "source": { "sha256": "9b1e…", "pages": 1, "page_kinds": ["digital"] },
  "engine": { "service": "1.0.0", "reader_a": "PP-StructureV3 / paddleocr 3.7.0", "reader_b": "pdf_text_layer" },
  "summary": { "values": 41, "verified": 29, "agreed": 11, "single_read": 0, "review": 1 },
  "fields": {
    "invoice_number": { "value": "GST/26-27/0457", "label": "Invoice No.", "status": "verified",
                        "evidence": ["A=B", "einvoice_qr"], "page": 1, "box": [612,118,840,142] },
    "seller_gstin": { "value": "27ABCDE1234F1Z0", "label": "GSTIN", "status": "verified",
                      "evidence": ["A=B", "gstin_mod36", "einvoice_qr"] },
    "seller_name": { "value": "Shree Traders", "label": null, "status": "agreed", "evidence": ["A=B"] },
    "total": { "value": "11800.00", "printed": "11,800.00", "currency": "INR", "status": "verified",
               "evidence": ["A=B", "taxable+cgst+sgst=total", "einvoice_qr"] } },
  "other_fields": [
    { "key": null, "label": "Vehicle No.", "value": "MH12 AB 1234", "status": "agreed", "page": 1, "box": [980,210,1180,236] } ],
  "tables": [ { "page": 1, "role": "line_items",
      "columns": [ { "header": "Description of Goods", "role": "description" }, { "header": "HSN/SAC", "role": "item_code" },
                   { "header": "Qty", "role": "quantity" }, { "header": "Rate", "role": "unit_price" },
                   { "header": "Amount", "role": "net_amount" }, { "header": "Batch", "role": null } ],
      "rows": [ { "cells": ["A4 paper", "4802", "10", "1000.00", "10000.00", "B-17"],
                 "status": "verified", "evidence": ["A=B", "qty*price=amount"] } ] } ],
  "codes": [ { "type": "india_einvoice_qr", "signature_valid": true, "matches_page": true } ],
  "review": [ { "field": "tables[0].rows[1].cells[0]", "candidates": ["Printer toner 85A", "Printer toner 8SA"],
               "page": 1, "box": [120,640,520,672] } ],
  "checks": [ { "name": "gst_split_intra_state", "passed": true } ],
  "timing": { "queue_seconds": 0.0, "processing_seconds": 3.9 } }
```

| Rule | Why |
| --- | --- |
| `status` is `verified` only when no value is `review` and every amount is `verified` | the caller can auto-post only documents whose money is checked; names may be `agreed` and descriptions `single_read` |
| Every value carries a `status`: `verified`, `agreed`, `single_read` or `review` | each project sets its own policy per field |
| Standard field names never change within a schema version; new ones are added, not renamed | callers map fields once |
| `other_fields` keep the label as printed, with `key: null` when no standard name fits | nothing on the page is lost |
| Amounts are strings, never floats; `printed` keeps the original form | no rounding errors in accounting systems; Indian and Arabic number formats stay visible |
| `source.sha256` of the uploaded bytes | callers de-duplicate uploads on their side |
| `engine` versions on every response | results stay traceable after the service is upgraded |
| Schemas versioned (`invoice.v1`) | a breaking change ships as `v2`; `v1` keeps working until callers move |
| `crop_png_base64` only with `include=crops` | the service keeps no page images to link to |

**India invoice deep dive.** An invoice is classified into a subtype (tax invoice, bill of supply, credit/debit note, export under LUT/bond, reverse charge) from header keywords and which tax fields are present, before the GST checks run — a bill of supply is not flagged `review` for missing CGST/SGST. `codes` can carry two QR types: `irn_qr` (the signed IRP JWT, unchanged) and, on B2C invoices from sellers above ₹500 crore turnover, an unsigned `b2c_dynamic_qr` (a UPI deep link) that counts only as a second reader. HSN/SAC values are checked against a static prefix table for a valid 4/6/8-digit code — the turnover-based minimum-digit rule is informational only, since turnover isn't knowable from one invoice. An `eway_bill_no`, when printed, is extracted as a plain reference field with no check digit.

Receipts (`receipt.v1`) and bank statements (`bank_statement.v1`) use the same four parts. A statement's `fields` hold the bank, account holder, account number, IBAN or IFSC, period, currency and opening and closing balances. Its transactions are a table with every column the bank prints, each column's standard role (date, value date, description, reference, debit, credit, balance), and a status and evidence per row. Receipts are checked like invoices but are not tested yet.

Each transaction row also carries a `channel` (`upi`/`neft`/`rtgs`/`imps`/`nach`/`cheque`/`atm`/`pos`/`interest`/`charge`/`unknown`), parsed from the narration by rule, plus whatever sub-reference it contains (VPA, UTR, RRN, counterparty name). The statement as a whole is checked with opening balance + Σcredits − Σdebits = closing balance; a mismatch sends it to `review` even if every row parsed cleanly. Password-protected statements are rejected like e-Aadhaar and e-PAN PDFs — the caller supplies the password.

## ID API: contract and rules

The ID API returns `id_document.v1` as plain JSON: 3.4 s median per side on Test C (208 cards), 5.3 s at the 90th percentile, 11.4 s worst.

**Response `id_document.v1`** (same envelope as invoices; a passport shown)

```json
{ "request_id": "rq_9Qm…", "status": "needs_review",
  "document_type": "passport", "schema": "id_document.v1",
  "document": { "kind": "passport", "issuing_country": "LBN", "template": "generic_passport.v1" },
  "engine": { "service": "1.1.0", "readers": ["PaddleOCR-VL-1.6", "PP-OCRv5 x2.0", "PP-OCRv5"] },
  "summary": { "values": 6, "verified": 5, "review": 1 },
  "data": {
    "document_number": { "value": "RL4827193", "status": "verified", "evidence": ["mrz_check_digit", "mrz=printed"], "side": "front", "box": [412,210,598,236] },
    "date_of_birth": { "value": "1984-07-12", "printed": "12/07/1984", "status": "verified", "evidence": ["mrz_check_digit", "mrz=printed"] },
    "expiry_date": { "value": "2031-02-03", "status": "verified", "evidence": ["mrz_check_digit"] },
    "surname_latin": { "value": "HADDAD", "status": "verified", "evidence": ["A=B", "mrz=printed"] },
    "given_names_latin": { "value": "KARIM", "status": "verified", "evidence": ["A=B", "mrz=printed"] },
    "surname_ar": { "value": null, "status": "review", "candidates": ["حداد", "حداده"] } },
  "mrz": { "format": "TD3", "valid": true, "checks": { "document_number": true, "birth_date": true, "expiry": true, "composite": true } },
  "flags": { "expired": false, "eastern_digits": false },
  "timing": { "queue_seconds": 0.0, "processing_seconds": 9.6 } }
```

An Aadhaar PVC card, front and back, with a validly signed QR:

```json
{ "request_id": "rq_2Vd…", "status": "verified",
  "document_type": "in_aadhaar", "schema": "id_document.v1",
  "document": { "kind": "id_card", "issuing_country": "IND", "template": "in_aadhaar_pvc.v1" },
  "engine": { "service": "1.1.0", "readers": ["PaddleOCR-VL-1.6", "PP-OCRv5 en x2.0", "PP-OCRv5 devanagari x2.0", "aadhaar_secure_qr"] },
  "summary": { "values": 6, "verified": 5, "agreed": 1, "review": 0 },
  "data": {
    "aadhaar_number": { "value": "XXXX XXXX 4820", "masked": true, "checksum": "pass", "status": "verified",
                        "evidence": ["A=B", "verhoeff", "aadhaar_qr_last4"], "side": "front" },
    "name_latin": { "value": "Rahul Sharma", "status": "verified", "evidence": ["A=B", "aadhaar_qr"] },
    "name_local": { "value": "राहुल शर्मा", "script": "Deva", "status": "agreed", "evidence": ["A=B"] },
    "date_of_birth": { "value": "1990-08-15", "printed": "15/08/1990", "status": "verified", "evidence": ["A=B", "aadhaar_qr"] },
    "sex": { "value": "M", "printed": "पुरुष / MALE", "status": "verified", "evidence": ["A=B", "aadhaar_qr"] },
    "address": { "value": "S/O Mohan Sharma, 12 MG Road, Pune, Maharashtra 411001", "status": "verified",
                 "evidence": ["aadhaar_qr"], "side": "back" } },
  "other_fields": [],
  "codes": [ { "type": "aadhaar_secure_qr", "version": "V2", "signature_valid": true, "matches_print": true } ],
  "flags": { "expired": false, "eastern_digits": false, "qr_mismatch": false },
  "timing": { "queue_seconds": 0.0, "processing_seconds": 4.1 } }
```

Common fields: document or ID number, names in Latin script and in the card's own script (Arabic, Devanagari …), date of birth, sex, nationality, issue date, expiry date, place of birth, address. Each document type's template adds its own fields:

- Aadhaar: VID and the QR result;
- PAN: father's name;
- voter ID: the relative's name;
- driving licence: validity and vehicle classes;
- Bahraini card: the personal number (CPR);
- Iqama: employer.

Anything else labelled on the card comes back in `other_fields` under its printed label. Dates are ISO 8601; a Hijri date keeps its printed form in `printed`, with `"calendar": "hijri"`. The document is `verified` when no value is `review` and the ID number is `verified`.

**Rules for ID documents**

| Rule | Why |
| --- | --- |
| Never return the portrait, the signature or any image of a face (including the photo inside the Aadhaar QR); `include=crops` returns crops of text fields only | the service must not become a source of face images |
| Aadhaar numbers come back masked (`XXXX XXXX 1234`) unless the key has the scope `id:aadhaar_full`; the Verhoeff result is still reported | Indian law limits storing and displaying full Aadhaar numbers |
| A printed value that disagrees with a validly signed Aadhaar QR sets `flags.qr_mismatch` and goes to `review` | a sign of an edited card |
| Special-category fields (religion, blood group) only with `include=sensitive` | return only what a project needs |
| ID values never appear in logs, metrics or error messages | ID data is sensitive personal data |
| ID document types are enabled per API key | projects that only send invoices can't send IDs |
| `include=raw` is off for ID types unless enabled for that key | raw text holds every field on the card |
| An expired document returns `flags.expired: true`, not an error | the consuming project decides what to do |
| A result states what the card says, not that the card is genuine | no authenticity, face or liveness checks; a valid Aadhaar QR signature proves the QR data came from UIDAI, not who is holding the card |

**Errors specific to the ID API:** no card found, or an unsupported card type, returns `422`.

## Status codes, limits and time budgets

| Code | When | What the caller does |
| --- | --- | --- |
| `200` | Finished; `status` is `verified` or `needs_review` | Save the JSON; send `review` items to a person |
| `400` / `415` | Not a PDF, PNG, JPEG or TIFF by magic bytes; encrypted or corrupt file | Fix the input; don't retry |
| `401` | Missing or unknown API key | Fix the key |
| `413` | Over the size or page limit | Split the document and send the parts |
| `422` | Not a supported document type, no card found, or nothing readable | Manual handling |
| `429` | Queue wait would exceed the API's bound (ID 60 s, Documents 5 minutes); `Retry-After` says when | Retry later or on another machine |
| `503` | Models still loading after a restart | Retry after a few seconds |
| `504` | Over the time budget | Retry once; then manual handling |

In stream mode, errors after the stream has started arrive as an `{"event":"error","code":…}` line, because the HTTP status has already been sent.

**Limits (defaults, configurable)**

| Limit | ID API | Documents API | Reason |
| --- | --- | --- | --- |
| File size | 10 MB per image | 20 MB | memory per request |
| Pages or images | front and back, or a 2-page PDF | 30 digital, 10 scanned pages | keeps a document request under \~12 minutes |
| Image size | longest side capped at 4,000 px | 300 dpi, longest side capped at 5,000 px | blocks oversized inputs |
| Time budget | 30 s per side | 20 s per digital page, 120 s per scanned page | measured 3.4 s median and 11.4 s worst per side; 6 s and up to 67 s per page |
| Queue wait | 60 s | 5 minutes | beyond that, `429` |
| Response | plain JSON | JSON, or an NDJSON stream |  |

## Security and data protection

- **Transport:** HTTPS only, terminated at the load balancer or a reverse proxy.
- **Authentication:** one API key per consuming project, scoped to the APIs it may call (id:extract, documents:extract; id:aadhaar\_full only for projects authorised to receive full Aadhaar numbers), sent as `Authorization: Bearer`. Keys live in the service configuration, not in code; rotation by adding the new key before removing the old one.
- **Upload validation** (OWASP file-upload guidance): check magic bytes (`%PDF`, PNG, JPEG, TIFF), never the extension or `Content-Type`; enforce size and page limits before rendering; reject encrypted PDFs; cap rendered pixels.
- **No retention:** bytes are held in memory only and released in a `finally` block after each response; no temporary files (tested); no result caching.
- **Logging:** request id, project, page count, timings, status and error codes. Never file names, document text or extracted values.
- **Operating-system leaks:** memory can reach disk through crash dumps or the page file. Disable crash dumps for the service process; optionally keep the page file on an encrypted drive.
- **Rate limiting:** per API key and per API, so one project can't fill a queue for everyone.
- **Tamper signal:** on digital PDFs, a text layer that disagrees with the rendered page is reported in `checks`, since it can indicate an edited PDF. On ID cards, a printed value that disagrees with a signed Aadhaar QR is reported the same way.

* Passport `address` (the demographic-page fields) follows the same rule as the Aadhaar number: masked by default, returned only under a dedicated scope, since newer books are moving it off the printed page entirely.

**Offline verification keys:** UIDAI's certificate (Aadhaar QR) and the e-invoice portal's public key (India e-invoice QR) ship in the service configuration. Both are checked for renewal at every release. An expired or unknown key makes the QR a second reader, not proof, and never fails the request.

The ID API carries extra rules: no face images in any response, `include=raw` not offered, no ID values anywhere in logs, and its own key scope, so projects that only send documents can't send IDs (see ID API: contract and rules).

## Responsibilities

| Extraction service | Each consuming project |
| --- | --- |
| Validate the upload; reject what it can't read | Store the original file and the JSON, under its own retention rules |
| Read every page with two readers; run both check layers | Review screen for `review` values; save corrections |
| Return complete JSON with status and evidence per value | Retry on `429`, `503`, `504`; de-duplicate by `sha256` |
| Publish versioned output schemas | Split documents over the page limit |
| Keep counts and timings only | Audit trail: who uploaded, who approved |

Improvement loop without storage: consuming projects periodically share selected, consented documents and their corrected values. These become new test cases, and improvements ship as new service versions.

## Capacity, scaling and deployment

**One RTX 2060 SUPER (measured)**

| API | Input | Per unit | Units per hour | Response |
| --- | --- | --- | --- | --- |
| ID | ID card or passport, one side | 3.4 s median, 5.3 s at the 90th percentile (Test C, float16) | \~1,000 sides | JSON |
| Documents | Digital PDF | \~6 s per page | \~600 pages | JSON up to \~8 pages, stream beyond |
| Documents | Scan, targeted re-reads (default) | 1–4 s per page plus re-reads | to be measured in Phase 1b | stream |
| Documents | Scan, `coverage=full`, light page (\~10 rows) | \~20 s per page | \~180 pages | stream |
| Documents | Scan, `coverage=full`, dense page (\~40 rows) | \~70 s per page | \~50 pages | stream |

In combined mode both APIs share this GPU time.

**GPU memory per API** (measured Sep 26, RTX 2060 SUPER 8 GB, VL-1.6 in float16)

| Setup | Engines loaded | GPU memory | Fits 8 GB |
| --- | --- | --- | --- |
| ID API alone | PP-OCRv5 + VL-1.6 | holds 2.9 GB; peaks 3.8 GB per card, 6.1 GB while loading | yes |
| Documents API alone, digital PDFs | PP-StructureV3 | holds 1.2 GB; peaks 5.4 GB on a 300 dpi page | yes |
| Documents API alone, scans | PP-StructureV3 + VL-1.6 | holds 4.0 GB; peaks about 8.2 GB on a 300 dpi page | just over: pages slow to \~5.5 s |
| Both APIs, combined mode | all three, VL-1.6 shared | holds 4.1 GB; peaks 8.3 GB on a 300 dpi page | just over: pages slow to \~5.5 s |

**Scaling levers, in order of effort**

1. Targeted VL-1.6 re-reads instead of full scanned pages (the default; to be measured).
2. Memory: float16 VL-1.6, one PP-OCRv5 copy, cache release and lazy loading are done; everything loaded holds 4.1 GB instead of 8.2 GB.
3. Split mode: the ID API on its own 8 GB GPU, the Documents API on a 12 GB or larger GPU.
4. More identical machines per API behind the load balancer, routed by path and by `/ready` wait time.
5. Linux containers with GPU through Docker Desktop and WSL2, which unlock PaddleOCR's high-stability serving (Triton) and vLLM acceleration for VL-1.6.

**Deployment**

- **Now, combined mode:** native Windows, one service process on the RTX 2060 SUPER serving both APIs, run as a Windows service; engines load on first use; all files under `G:\program_file`.
- **Production, split mode:** one service per API on its own GPU, each preloading its engines; the load balancer routes `/v1/id/…` and `/v1/documents/…`.
- **Later:** Docker with the WSL2 GPU backend, with Docker's disk image kept on `G:`.
- No queue broker needed: Celery is not supported on Windows (single-task `solo` pool only), and in-memory queues suit a stateless service.

## Trade-offs and risks

| Trade-off or risk | Effect | Mitigation |
| --- | --- | --- |
| Restart or crash mid-request | That request is lost | Caller retries; extraction has no side effects. `/ready` keeps traffic away from a restarting machine |
| No server-side idempotency | A retried upload is processed twice | Costs only GPU time; callers de-duplicate by `sha256` |
| Long documents hold a connection | Minutes-long requests | NDJSON stream with heartbeats; page limits; proxy buffering off |
| No stored corrections | The service can't learn from reviewers directly | Consented samples shared back as test cases |
| Combined mode: one GPU executor for both APIs | An ID request can wait behind one document page (3–6 s) | ID units go first between pages; `coverage=full` (up to 67 s per page) only in split mode |
| Split mode: VL-1.6 on both GPUs | 2.8 GB of the same model on each machine | Accepted: it buys isolation and independent scaling |
| Combined mode peaks at 8.3 GB on a 300 dpi page | Pages run 5.5 s instead of 3 s on the 8 GB card | float16 VL-1.6, one PP-OCRv5 copy, cache release, lazy loading (done); split mode or a 12 GB+ GPU |
| Windows driver spills GPU memory into system RAM | Before the fixes, one card took 10+ minutes | Cache release (done); time budgets; keep the driver default on 8 GB so a brief peak slows down instead of crashing; *Prefer No Sysmem Fallback* on 12 GB+ |
| Lazy loading | The first request after a load waits \~7 s (VL-1.6) or \~26 s (PP-StructureV3) | Testing only; production preloads each API's engines before `/ready` |
| Callers pick the wrong API | `422`: no card found, or not an invoice, receipt or statement | Each API's `auto` works within its own document types; the error names the other API |
| ID cards tested on synthetic images only | Real photos (glare, holograms, patterned backgrounds) will score lower | 20–30 real cards before building further; pilot before rollout |
| Eastern-digit, Persian and Pashto IDs | Every number goes to review | Correct and safe; automation needs a stronger digit reader, a separate project |
| Documents engine tested on 3 synthetic documents | Real documents will score lower | Held-out test set, then a pilot with one project |
| OS can write memory to disk | Data could reach disk indirectly | Crash dumps off; encrypted page file |

## Plan of action

| Phase | Effort | Work | Exit criteria |
| --- | --- | --- | --- |
| 0 · Contracts | 1–2 days | standard field lists per document type (ID countries and "every field" decided Sep 26); limits per API; key scopes per project; production GPUs for split mode | `id_document.v1`, `invoice.v1`, `receipt.v1` and `bank_statement.v1` JSON Schemas signed off |
| 1a · ID engine | 2–3 weeks | 20–30 real cards per pack (India, Bahrain, Arabic) through today's `read_card()` first; then `read_id()`: three country packs, fields by label, card finding and rotation, TD1 MRZ, the number rules (Aadhaar Verhoeff, PAN, EPIC, licence, CPR, Saudi, UAE, Egyptian), Aadhaar Secure QR and masking, date checks, the Eastern-digit rule per number; Test D with Indian and Bahraini cards | 0 wrong verified on real cards and Test D; review rate per card type measured |
| 1b · Documents engine | 2–3 weeks, in parallel | `doc_lab.py`: PP-StructureV3 as reader A, the text layer and targeted VL-1.6 re-reads as reader B, both check layers; every-field output (standard field lists, label–value pairing, all tables, QR decoding); GST, GSTIN and e-invoice QR checks; test generator with planted errors; 30 documents labelled field by field | 0 wrong verified on the held-out set; pairing precision and recall, seconds per page, re-read time and peak GPU memory measured |
| 2 · Platform and two APIs | 1 week | FastAPI with two routers and the shared endpoints; two queues with ID-first scheduling; GPU executor with lazy loading or preload; JSON and NDJSON; time budgets; upload validation; scoped API keys; no-content logging; crash dumps off | Combined mode on the 8 GB GPU: 100 cards and 100 documents through the APIs; disk-write audit shows zero files; restart test passes |
| 3 · Pilots | 1–2 weeks | One consuming project per API: 100 real cards; 50–100 real documents; `/metrics` and alerts | Still 0 wrong verified; review rates agreed with each team |
| 4 · Split and scale | as needed | ID service and Documents service on separate GPUs (Documents on 12 GB+); more machines per API behind the load balancer | Throughput meets demand per API |

**Done on Sep 26:** lazy `Engines` in `ocr_lab.py` (load on first use, VL-1.6 in float16, one PP-OCRv5 copy, cache release, unload). Test C re-run with it: 208 of 208 cards gave identical accepted numbers, 235 correct, 0 wrong; peak GPU memory 3.8 GB.

**Decisions needed before Phase 1**

- [x] ID card types and countries to support first: India, Bahrain and the Arabic set (decided Sep 26)
- [x] Fields from invoices, receipts and bank statements: every printed field, generic (decided Sep 26)
- [ ] Document countries: assumed to match the ID packs (India, Bahrain, Saudi Arabia, UAE, Egypt); confirm
- [ ] Legal check on Aadhaar handling: masking, the `id:aadhaar_full` scope, consent under the DPDP Act 2023
- [ ] 20–30 real ID cards per pack with hand-typed values, including 10 or more Bahraini cards of each generation
- [ ] Production GPUs for split mode (ID: 8 GB; Documents: 12 GB or more)

* [ ] Validate the bank statement narration classifier against the top 5–6 Indian banks' real statement formats
* [ ] Validate the GST invoice subtype classifier against 20+ real invoices per subtype (tax invoice, bill of supply, credit/debit note, export, reverse charge)

## Sources

- [Mistral: zero data retention](https://docs.mistral.ai/admin/monitor-comply/zero-data-retention)
- [LlamaIndex: zero data retention document processing](https://www.llamaindex.ai/services/zero-data-retention-document-processing)
- [Azure Document Intelligence: analyze response](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/concept/analyze-document-response?view=doc-intel-4.0.0)
- [AWS Textract: analyzing invoices and receipts](https://docs.aws.amazon.com/textract/latest/dg/invoices-receipts.html)
- [Google Document AI: limits](https://docs.cloud.google.com/document-ai/limits)
- [nginx timeouts (Netdata)](https://www.netdata.cloud/academy/nginx-eliminate-upstream-timeout/)
- [OWASP File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
- [Running Celery 5 on Windows](https://www.simplethread.com/running-celery-5-on-windows/)
- [Docker Desktop GPU support on Windows](https://docs.docker.com/desktop/features/gpu/)
- [PaddleOCR 3.0 technical report](https://arxiv.org/pdf/2507.05595)
- [PaddleOCR issue #18349: Arabic recognition line width](https://github.com/PaddlePaddle/PaddleOCR/issues/18349)
- [PaddleX: document image preprocessing (orientation, unwarping)](https://paddlepaddle.github.io/PaddleX/3.3/en/pipeline_usage/tutorials/ocr_pipelines/doc_preprocessor.html)
- [Machine-readable passport: TD1 and TD3 MRZ layouts](https://en.wikipedia.org/wiki/Machine-readable_passport)
- [Saudi ID validator: 10 digits, prefix 1 or 2, Luhn](https://github.com/alhazmy13/Saudi-ID-Validator)
- [Egyptian National Identity Card: 14-digit number structure](https://en.wikipedia.org/wiki/Egyptian_National_Identity_Card)
- [Emirates ID number format](https://uaeexplained.com/emirates-id-number/)
- [National identification numbers: Bahrain CPR format YYMMNNNNC](https://en.wikipedia.org/wiki/National_identification_number)
- [Bahrain ID card: ICAO-aligned new card](https://www.bahrain.bh/wps/portal/IDInfo_en)
- [pyaadhaar: Aadhaar Secure QR decoding](https://github.com/tanmoysrt/pyaadhaar)
- [GSTIN structure and mod-36 check character](https://dev.to/tarun_vaghasia_a387e1ac9b/how-gstin-checksum-validation-works-and-why-it-isnt-enough-3l8e)
- [Signed QR code in India's GST e-invoicing](https://www.mastersindia.co/blog/signed-qr-code-e-invoicing-system/)
- [NVIDIA sysmem fallback: causes and fix](https://runaihome.com/blog/shared-gpu-memory-slow-local-ai-sysmem-fallback-fix-2026/)

* [E-Invoice Limit in India 2026](https://www.xflowpay.com/blog/e-invoice-limit)
* [GST Invoice mandatory fields, Rule 46](https://zapinvoice.in/blog/gst-invoice-format-requirements)
* [Dynamic QR code, B2C, ₹500 crore rule](https://irisgst.com/e-invoicing-and-b2c-transactions-qr-code)
* [HSN code digit requirements 2025–26](https://www.india-briefing.com/news/india-hsn-code-guidebook-2025-explained-40494.html/)
* [Indian passport](https://en.wikipedia.org/wiki/Indian_passport)
* [EPIC number format](https://www.bankbazaar.com/voter-id/epic-number-in-voter-id.html)
* [PAN 2.0 and the PAN QR code (Ministry of Finance press release)](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2077922)
* [Driving licence number format](https://www.zoho.com/mail/help/adminconsole/pi-defn-india-driving-license.html)
* [Bank statement narration patterns, India](https://www.terra-insight.com/insights/bank-statement-narration-patterns-india/)
* [UPI/NEFT/IMPS/RTGS codes, 2026](https://mybankstatementanalysis.com/blog/upi-neft-imps-rtgs-codes-explained)
