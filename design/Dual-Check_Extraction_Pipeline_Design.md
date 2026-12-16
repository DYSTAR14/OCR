# Dual-Check Extraction Pipeline — Design

Sep 26, 2026 · @DY

## Summary and goals

This document specifies the two extraction pipelines and how each decides which values are safe to return as **verified**. The **ID pipeline** (PP-OCRv5 + VL-1.6) reads ID cards, residence permits and passports; the **documents pipeline** (PP-StructureV3 + VL-1.6) reads invoices, receipts and bank statements. In both, every value is read by **two different engines** (layer 1) and must also satisfy the **document's own arithmetic, check digits and rules** (layer 2). A value is marked verified only when both layers agree; everything else is returned with status `review` and the candidate readings, so a person in the consuming project can decide.

Each pipeline is served by its own stateless API: the ID pipeline by the ID API, the documents pipeline by the Documents API. Both APIs are specified in the Extraction API design document.

**First release** (decided Sep 27): the ID API ships **India only** first — five document types (`in_aadhaar`, `in_pan`, `in_voter_id`, `in_driving_licence`, `in_passport`) plus generic `passport` by MRZ. Bahrain and the Arabic set move to a second phase; their country packs, number rules and readers stay fully designed, just not in the first build. The Documents API ships with deep, India-specific checks for **bank statements** (narration-channel classification, balance reconciliation) and **GST invoices** (subtype classification, HSN validation, two QR types) first; the generic every-field architecture covers other document types unchanged.

**Goals**

- Never mark a wrong value as verified. Target on the held-out test set: **0 wrong verified values**.
- Keep the share of values sent to review low enough for the consuming teams to handle.
- Return structured JSON with evidence for every value, so results can be audited without the original service.

**Scope**

| In scope | Out of scope (for now) |
| --- | --- |
| Invoices: every printed field (standard fields, all other labelled values, every table and column) and QR codes | Purchase orders, contracts |
| Receipts: every field and item; ZATCA QR (Saudi Arabia), UPI QR (India); untested so far | Handwritten documents |
| Bank statements: every header field and every transaction column | ID documents from other countries (added one country pack at a time) |
| ID documents, first release: India (Aadhaar, PAN, voter ID, driving licence, passport), Bahrain (identity card, passport), the Arabic set (Saudi ID and Iqama, Emirates ID, Egyptian ID), and any passport by its MRZ | Proving an ID is genuine, beyond the Aadhaar QR signature; face matching; liveness |
| Arabic, English, Hindi and mixed text; Western, Eastern (٠-٩) and Persian (۰-۹) digits; other Indian scripts are read, with a second reader where PaddleOCR has one | Storage, review UI, corrections (owned by consuming projects) |
| Digital PDFs, scanned PDFs, images and phone photos |  |

**Constraints**

- Models of **2B parameters or fewer**. Current stack: PP-StructureV3 (about 950 MB across 9 small models) and PaddleOCR-VL-1.6 (0.9B). ID cards use PP-OCRv5 (about 90 MB), the same text models PP-StructureV3 loads, plus VL-1.6.
- Current hardware: one NVIDIA RTX 2060 SUPER, 8 GB, Windows 11; all installs under `G:\program_file`.
- No document data is stored by the engine: all processing happens in memory for the duration of one request.

## Two pipelines, two APIs

The two pipelines share VL-1.6 and the two-layer rule, and differ in everything else.

|  | ID pipeline | Documents pipeline |
| --- | --- | --- |
| API | ID API, `POST /v1/id/extract` | Documents API, `POST /v1/documents/extract` |
| Reads | ID documents from India, Bahrain and the Arabic set (12 types), and any passport by its MRZ | invoices, receipts, bank statements: every printed field, table and QR code |
| Engines | PP-OCRv5 + VL-1.6 | PP-StructureV3 + VL-1.6, plus the PDF text layer |
| Layer 1: two readers | VL-1.6 against PP-OCRv5 read with 2.0× wider lines | PP-StructureV3 against the PDF text layer (digital pages) or a VL-1.6 re-read (rows that fail their checks on scans) |
| Layer 2: the document's own rules | MRZ check digits, ID-number rules (Verhoeff for Aadhaar), the signed Aadhaar QR, dates | sums, VAT and GST, running balance, IBAN, GSTIN, ZATCA and India e-invoice QR |
| GPU memory, VL-1.6 in float16 | holds 2.9 GB, peaks 3.8 GB per card | holds 1.2 GB (4.0 GB with VL-1.6), peaks 5.4 GB on a 300 dpi page (about 8.2 GB with VL-1.6) |
| Status | reading tested on 584 synthetic card images (Tests A–C), 0 wrong in Test C; named fields and card finding not built | 3 synthetic documents tested; engine not built |

The documents pipeline is described first, then the ID pipeline.

## Documents pipeline: reading stage

Each page is read by two engines that share no model, so they don't repeat each other's mistakes. In the ID-card tests, two passes of the *same* model agreed on the same wrong numbers; two different models never did.

[Diagram, see the PDF or HTML version: reading stage · two paths, reader A and reader B per page]

**Reader A is always PP-StructureV3** (layout, table structure, Arabic recognition). **Reader B is the PDF's own text layer on digital pages, and PaddleOCR-VL-1.6 on scanned pages.**

1. **Preflight.** Open the file from bytes; count pages; reject encrypted files and files over the limits.
2. **Classify each page as digital or scanned.** A page counts as digital only when it has a *visible* text layer. Scanner-made "searchable PDFs" put invisible OCR text over a full-page image; those pages are treated as scanned, because that text can be wrong.
3. **Prepare the image.** Digital pages are rendered at 300 dpi (PP-StructureV3's own PDF input is too low-resolution: it dropped a digit from a VAT number). Scans and photos get a rotation fix (0/90/180/270) and a straighten step; a 3.5° tilt put every value in the wrong row until the image was straightened.
4. **Read.** Reader A on every page; reader B as above.
5. **Normalise.** Digits ٠-٩ and ۰-۹ to 0-9; separators `٬` `٫` `,`; negative forms such as `(1,250.00)` and trailing minus.
6. **Order and stitch tables.** Put rows in order by date and by the direction in which the running balance holds (PP-StructureV3 once returned 40 rows bottom to top). Continuation pages without a header row inherit the previous page's column map when the column count matches.
7. **Map columns by header text, not position.** Right-to-left tables come out with columns reversed, and headers have OCR errors (`دانى` for `دائن`), so matching is fuzzy and bilingual.

On digital pages the text layer gives exact digits but no rows or columns, so layer 1 there confirms that a number *exists*; its position in the table is proven by layer 2.

## Documents pipeline: verification stage

Every extracted value goes through two independent layers of checks.

[Diagram, see the PDF or HTML version: verification stage · two layers, one decision per value]

- **Layer 1 · agreement.** Do reader A and reader B return the same value? This catches anything one engine misreads, including fields with no arithmetic (dates, invoice numbers, names).
- **Layer 2 · the document agrees with itself.** Sums, VAT, running balance, check digits and formats (section below). This catches errors both engines make together, and it settles disagreements: when A and B differ, the value that makes the arithmetic work wins.
- **Re-read.** When checks fail on a page not yet re-read, VL-1.6 reads the failing regions once more as a fresh reader B, and the value goes through both layers again.

**Decision rule per value**

| Layer 1 | Layer 2 | Decision |
| --- | --- | --- |
| A = B | passes | ✓ verified |
| A ≠ B | exactly one candidate passes | ✓ verified, that candidate |
| A ≠ B | neither or both pass | ⚠ review, both candidates returned |
| A = B | fails | ⚠ review, flagged: a shared misread, or the document itself doesn't add up |
| A = B | a format rule applies, not arithmetic (date, tax ID, IBAN) | ✓ verified if the format is valid (real date inside the statement period, IBAN mod 97, VAT number rule) |
| A = B | no rule of any kind (names, addresses, free text, labels outside the standard list) | ◐ agreed |
| A ≠ B | no arithmetic applies | ⚠ review |
| A only (text in a row whose arithmetic passes, targeted coverage) | none | ◐ single\_read |
| Eastern or Persian digits (٠-٩, ۰-۹) | any | ⚠ review unless arithmetic or the QR confirms the value |

The last rule comes from the ID-card tests, where ٥/٠ and ۴/۳ confusions got through two-reader agreement.

The running balance is checked as a chain: each row is compared with the previous *verified* balance, so one wrong row doesn't cascade into the rows after it.

## Documents pipeline: layer 2 checks per document type

| Document | Check | Rule |
| --- | --- | --- |
| Invoice | Line amount | quantity × unit price − discount = amount |
| Invoice | Subtotal | sum of line amounts = subtotal |
| Invoice | VAT | rate × taxable amount, rounded to the currency's minor unit: 15 % in Saudi Arabia, 10 % in Bahrain (5 % before 2022), 5 % in the UAE, 14 % in Egypt |
| Invoice | Total | subtotal − discounts + charges + tax ± rounding = total; a rounding line stays under one main currency unit |
| Invoice | ZATCA QR | base64 TLV: tag 4 total with VAT, tag 5 VAT amount, tag 2 VAT number must match the page |
| Invoice | Saudi VAT number | 15 digits, starts and ends with 3 |
| Invoice | UAE TRN | 15 digits, starts with 100 |
| Invoice (India) | GSTIN | 15 characters: state code, the business's PAN, entity number, `Z`, then a mod-36 check character (weights 1 and 2 alternating) |
| Invoice (India) | GST split | seller's state (GSTIN characters 1–2) equal to the place of supply → CGST = SGST, each half the rate; otherwise IGST only |
| Invoice (India) | GST per line | taxable value × rate = tax; the rate is a slab in force on the invoice date (the slabs changed on 22 Sep 2025) |
| Invoice (India) | e-invoice QR | a JWT signed by the Invoice Registration Portal: seller and buyer GSTIN, invoice number and date, total, item count, main HSN code and IRN must match the page; the signature is checked with the portal's public key |
| Receipt | Items and total | sum of item amounts = subtotal (or total when VAT is included); VAT and total as for invoices; tendered − total = change |
| Receipt | ZATCA QR | Saudi simplified tax invoices carry the same QR: total with VAT, VAT amount, seller VAT number |
| Invoice or receipt (India) | UPI QR | `upi://pay?pa=…&am=…`: payee and amount match the page; unsigned, so a second reader, not proof |
| Statement | Running balance | previous balance − debit + credit = balance, every row; a balance marked Dr is negative |
| Statement | Opening and closing | first row ties to the opening balance, last row to the closing balance |
| Statement | Page carry-over | the balance at the top of a page equals the last balance of the previous page |
| Statement | Totals | opening + Σ credits − Σ debits = closing |
| Statement | Dates | in order, inside the statement period |
| Statement | IBAN | ISO 13616 check digits (mod 97); Saudi, UAE, Bahraini and Egyptian accounts use IBANs, Indian accounts do not |
| Statement (India) | IFSC, MICR | IFSC: 4 letters + `0` + 6 characters; MICR: 9 digits |

All arithmetic uses exact decimals; amounts are never converted to floating point. The QR and IBAN checks are independent of both readers, so they can confirm a value even when the readers disagree.

## Documents pipeline: every field on the page

The Documents API returns everything printed on the page, not a fixed list. The result has four parts: standard fields, every other labelled value (with its label as printed), every table with every column, and every QR code or barcode, decoded. A value is `verified` only when a rule checks it. A value that no rule covers can at best be `agreed`: two readers read the same thing. Each consuming project decides whether that is enough.

| Part | What it holds | Found by | Best status |
| --- | --- | --- | --- |
| `fields` | Standard fields with fixed names (invoice number, seller tax ID, total, IBAN …), one list per document type | label words in Arabic, English and Hindi, plus position (seller block, totals block) | `verified` when a rule covers the field |
| `other_fields` | Every other label–value pair on the page, with the label as printed | the pairing rules below | `agreed` |
| `tables` | Every table: every row and column, the header as printed, and the column's standard role when it has one (quantity, amount, balance …) | PP-StructureV3; statement tables joined across pages | `verified` for numbers in rows whose arithmetic passes |
| `codes` | Every QR code and barcode, decoded: ZATCA, India's e-invoice, UPI, plain links | zxing-cpp or OpenCV on the CPU | `verified` when the code is signed and the signature checks |
| `text` | Reading-order text of each page (with `include=text`) | PP-StructureV3 | not checked |

**Standard fields**

Fixed names let a consuming project map its fields once. The lists come from published e-invoice and bank-statement standards, so they already cover what tax authorities and banks print.

| Document | Taken from | Groups |
| --- | --- | --- |
| Invoice | EN 16931, the e-invoice model that UBL 2.1 and ZATCA follow; India's GST e-invoice schema (INV-01) | document: number, type, issue and due dates, currency, order and contract references · seller and buyer: name, address, VAT number, TRN, GSTIN, PAN, commercial registration · delivery and place of supply · payment: terms, bank, IBAN, UPI ID · totals: line total, discounts, charges, tax per rate (VAT, CGST, SGST, IGST, cess), rounding, total, paid, due · e-invoice: IRN, acknowledgement number and date |
| Receipt | the invoice list, plus point-of-sale fields | merchant, branch, tax ID, receipt number, date and time, cashier, terminal, items, subtotal, discounts, tax, total, rounding, tendered, change, payment method, card brand and last 4 digits, approval code |
| Bank statement | ISO 20022 camt.053, the bank-to-customer statement | bank, branch, SWIFT/BIC, IFSC, MICR, account holder and address, account number, IBAN, account type, currency, period, opening and closing balance, totals · per transaction: date, value date, description, reference, cheque number, debit, credit, balance |

These line-item columns have a standard role: description, item or HSN/SAC code, quantity, unit, unit price, discount, net amount, tax rate, tax amount (VAT, CGST, SGST, IGST) and line total. Any other column is kept under its printed header.

**Pairing labels with values** (not built)

1. A line with a separator splits at it: `:`, `-` or `#` (`Invoice No: 1234`, `رقم الفاتورة: ١٢٣٤`).
2. A label on its own pairs with the nearest text in the reading direction: to the right in English and Hindi, to the left in Arabic. Failing that, it pairs with the line directly below.
3. Bilingual labels (`Invoice No / رقم الفاتورة`) share one value.
4. A two-column table whose first column looks like labels becomes label–value pairs.
5. Labels are matched to standard fields by word lists in Arabic, English and Hindi, fuzzily, the same way column headers are. An unmatched label keeps its printed text, with `key: null`.
6. Text that pairs with nothing stays in `text`.

These are rules, not a model, so their precision and recall can be measured on labelled pages. None of the ≤ 2B models we use can do this job:

- VL-1.6 reads text, tables, formulas and charts, but does not follow instructions such as "list every field".
- A general small vision-language model would need more GPU memory, and it can invent values that no check catches.

**A second reader for values no rule covers**

- **Digital PDFs:** the text layer reads everything, so every value gets two readers at no GPU cost.
- **Scans and photos** (targeted coverage, the default): VL-1.6 re-reads every non-table block (header, parties, totals, footer; usually 3–8 per page) and every table row whose arithmetic fails. Other text in rows that pass, mostly descriptions, has one reader and comes back `single_read`. The time cost of the extra blocks is not measured yet.
- **`coverage=full`:** VL-1.6 re-reads everything, so nothing is `single_read`.

**Reading amounts and dates the same way everywhere**

| Value | What varies | Rule |
| --- | --- | --- |
| Amounts | Indian grouping `1,23,456.78`; Arabic separators `١٬٢٣٤٫٥٦`; negatives as `(120.00)`, `120.00-` or `120.00 Dr`; symbols ₹, ر.س, د.ب, BD, AED | map Eastern digits, drop grouping, take the sign from brackets, a minus or Dr/Cr; return as a string |
| Decimal places | 3 for BHD, KWD, OMR and JOD; 2 for INR, SAR, AED and EGP | the arithmetic tolerance is half a minor unit per step, per currency (ISO 4217) |
| Dates | DD/MM/YYYY in India and the Gulf; DD-MMM-YY; Arabic and Hindi month names; Hijri on Saudi documents | day–month order comes from the country and is never guessed; Hijri dates are converted with the Umm al-Qura calendar and both forms are returned |

**Bank statements (India)** — no bank uses the same layout, so header fields (holder, account number, IFSC, MICR, branch, statement period, opening/closing balance) go through the same generic table-plus-pairing path as any document. Each transaction row also gets a rule-based `channel` tag (`upi`, `neft`, `rtgs`, `imps`, `nach`, `cheque`, `atm`, `pos`, `interest`, `charge`, `unknown`) parsed from the narration, plus whatever sub-reference it carries (VPA, UTR, RRN, counterparty name). New document-level check: opening balance + Σcredits − Σdebits = closing balance; a mismatch sends the whole statement to `review` even when every row parsed cleanly. Password-protected e-statements are rejected like e-Aadhaar and e-PAN PDFs — the caller supplies the password.

**Invoices (India, GST)** — before the GST checks run, an invoice is classified into a subtype (tax invoice, bill of supply, credit/debit note, export under LUT/bond, reverse charge) from header keywords and which tax fields are present, so a bill of supply isn't flagged `review` for having no CGST/SGST. `codes` can carry two QR types: the signed `irn_qr` (unchanged) and, on B2C invoices from sellers above ₹500 crore turnover, an unsigned `b2c_dynamic_qr` (a UPI deep link) that counts only as a second reader, like the UPI static QR. HSN/SAC values are checked against a static prefix table for a valid 4/6/8-digit code; the turnover-based minimum-digit rule is informational only, since turnover isn't knowable from a single invoice. An `eway_bill_no`, when printed, is extracted as a plain reference — no public check digit.

## Error coverage

Neither layer is enough on its own. Arithmetic protects amounts strongly; agreement protects everything else.

| Error | Layer 1 (agreement) | Layer 2 (arithmetic) | Both |
| --- | --- | --- | --- |
| One digit misread in an amount | caught | caught | caught |
| Both readers misread the same digit | missed | caught | caught |
| Row shifted into the wrong column or row | usually | caught (balance breaks) | caught |
| Quantity and unit price swapped (3 × 145.50 = 145.50 × 3) | caught | missed | caught |
| Wrong date, invoice number, seller or description | caught | missed (dates: order and period only) | caught |
| Two missing rows whose amounts cancel | caught | can slip | caught |
| The document itself doesn't add up | missed | flagged | flagged |
| Tampered PDF: text layer differs from what is printed | caught (digital pages) | depends | caught |

The weakest spot is **descriptions and dates on rows whose arithmetic passes**: they depend on layer 1 alone. If VL-1.6 re-reads only failing regions (see Open decisions), those fields have a single reader.

## Components and performance

| Component | Role | Size | Measured time (RTX 2060 SUPER) |
| --- | --- | --- | --- |
| PP-StructureV3 | Reader A for every document: layout and table structure; its text is read by PP-OCRv5. Needs the models named explicitly: `text_detection_model_name="PP-OCRv5_server_det"`, `text_recognition_model_name="arabic_PP-OCRv5_mobile_rec"` (`lang="ar"` is not mapped) | 9 models, \~950 MB on disk, each under 0.2B parameters; holds 1.0–1.3 GB of GPU memory | 1–4 s image · 3–6 s PDF page at 300 dpi |
| PP-OCRv5 (`PP-OCRv5_server_det` + `arabic_PP-OCRv5_mobile_rec`) | The text reader inside PP-StructureV3; on ID cards it reads the MRZ and re-reads numbers | \~90 MB; holds 0.1 GB | 0.1–0.4 s per pass |
| PaddleOCR-VL-1.6 | Reads ID-card text; re-reads document rows whose checks fail | 0.9B; holds 2.8 GB in float16 (3.7 GB in float32) | 2–4 s per card · 18 s (8-row page) · **67 s (40-row page)** |
| PDF text layer (pypdfium2) | Reader B on digital pages | library | under 0.1 s |
| OpenCV | Straighten photos, decode ZATCA QR | library | \~0.1 s |
| Rules | Normalise, stitch, map columns, both layers, decide | Python | under 0.1 s |

**Resources**

- **GPU memory:** see the next section. With VL-1.6 in float16 and lazy loading, documents and ID cards together hold 4.1 GB; a 300 dpi page still peaks at 8.3 GB when both engine sets are loaded, just over the 8 GB card. For production, a GPU with 12 GB or more.
- **Host memory:** a 300 dpi page is about 25 MB as an image array; pages are rendered one at a time, never the whole document at once.
- **Threading:** all engines must be created and used in the same worker thread (tested and working).

**Throughput on one GPU**

| Input | Time | Per hour |
| --- | --- | --- |
| ID card or passport, one side | 3.4 s median | \~1,000 sides |
| Digital PDF page | \~6 s | \~600 pages |
| Scanned page, targeted re-reads (default) | 1–4 s plus re-reads | to be measured |
| Scanned page, full VL-1.6 read, light (\~10 rows) | \~20 s | \~180 pages |
| Scanned page, full VL-1.6 read, dense (\~40 rows) | \~70 s | \~50 pages |

VL-1.6 time grows with the amount of text on the page, so dense scanned statements are the bottleneck; that is why re-reads are targeted by default. In combined mode both APIs share this GPU time.

## Engine loading and GPU memory

Each request loads only the engines it needs, on first use. With VL-1.6 in float16, documents and ID cards together hold 4.1 GB of the 8 GB test card; before these changes the same mix held 8.2 GB and spilled 5.6 GB into system RAM.

[Diagram, see the PDF or HTML version: engine loading · which engines each API needs]

PP-OCRv5 appears twice: it is the text reader inside PP-StructureV3, and it reads the MRZ and re-reads numbers on ID cards. It is the same pair of models (`PP-OCRv5_server_det`, `arabic_PP-OCRv5_mobile_rec`) in both places.

**Measured per engine** (RTX 2060 SUPER, Sep 26)

| Engine | Load + first call | Later calls | Holds | Peak |
| --- | --- | --- | --- | --- |
| PP-OCRv5 | 2.7 s + 0.4 s | 0.1 s per pass | 0.1 GB | 0.6 GB |
| PP-StructureV3 | 17.6 s + 8.2 s | 3.0 s per 300 dpi page | 1.0–1.3 GB | 5.4 GB on a 300 dpi page |
| VL-1.6, float32 | 1.7 s + 7.3 s | 2.3 s per card | 3.7 GB | 8.1 GB while loading |
| VL-1.6, float16 | 5.6 s in total | about the same | 2.8 GB | 6.1 GB while loading |

**Four rules**, built into `Engines` in `ocr_lab.py` for testing:

1. **Load on first use.** Nothing loads at start; `status()` reports what is loaded and how much memory it holds. A documents-only run never loads VL-1.6, so a 300 dpi page peaks at 5.4 GB and fits.
2. **VL-1.6 in float16.** This GPU has no bfloat16, so PaddleX falls back to float32. float16 holds 2.8 GB instead of 3.7 GB, and its load spike is 6.1 GB instead of 8.1 GB. On all 208 Test C cards it accepted exactly the same numbers (235 correct, 0 wrong), with word recall 0.833 against 0.831; the median time per card rose from 2.8 s to 3.4 s.
3. **One PP-OCRv5 copy.** `ar`, `fa`, `ps`, `ug` and `ur` all load the same two models, so one instance serves them all; before, each language code loaded its own copy.
4. **Release Paddle's cache after each heavy call.** Otherwise VL-1.6's load spike stays reserved (about 10 GB on an 8 GB card) and every later request runs partly from system RAM: 6.6 s median per card instead of 3.0–3.5 s.

**Unloading:** `unload()` and `unload_idle()` free a model completely in 0.2 s. Reloading costs about 7 s for VL-1.6 and 26 s for PP-StructureV3. For testing, unload after about 10 minutes idle; in production, preload what the machine serves and warm it up before `/ready` reports ready.

**Limit on 8 GB, per API:** the ID pipeline fits with room (peaks 3.8 GB per card). The documents pipeline with VL-1.6 loaded peaks at about 8.2 GB on a 300 dpi page, just over the card, and runs such pages in 5.5 s instead of 3 s; combined mode peaks at 8.3 GB. Rendering at 150 or 200 dpi, or capping the text detector's image size, dropped digits (the VAT number, the opening balance 12,500.00), so neither is a fix. The fix is a 12 GB or larger GPU for the Documents API in split mode; on the 8 GB card, VL-1.6 stays unloaded until a scanned row fails its checks.

**Sysmem fallback, corrected:** on the 8 GB card keep the NVIDIA driver default, so a brief overflow slows a request down instead of crashing it, and rely on per-request time budgets. On a 12 GB or larger production GPU, set *Prefer No Sysmem Fallback* so an overflow fails fast.

## Output per value

Every value carries its own status and the evidence behind it, so the consuming project can store, review and audit it without calling the service again.

```json
{ "date": "2026-09-07", "description": "شراء - بنده",
  "debit": "486.30", "credit": null, "balance": "18921.55",
  "status": "verified",
  "evidence": ["A≠B on debit", "balance_chain picks A"],
  "page": 1, "box": [612, 118, 840, 142] }
```

| Field | Meaning |
| --- | --- |
| `value` / typed fields | Amounts as strings (`"993.89"`), never floats; dates ISO 8601 |
| `key`, `label` | The standard field name (`null` outside the standard list) and the label as printed on the page |
| `status` | `verified` (both layers), `agreed` (two readers, no rule exists), `single_read` (one reader, targeted coverage) or `review` |
| `evidence` | Which checks confirmed it: `A=B`, `balance_chain`, `subtotal+vat=total`, `zatca_qr_total`, `mod97`, `gstin_mod36`, `einvoice_qr`, `aadhaar_qr` |
| `candidates` | For `review` values: reader A's and reader B's readings |
| `page`, `box` | Where it is on the page, in pixels at 300 dpi |
| `crop_png_base64` | Optional small image of a `review` value, for the reviewer's screen |

The document as a whole is `verified` when no value is `review` and every amount is `verified`. Names can be `agreed` and descriptions `single_read`. Otherwise the document is `needs_review`, and the full result is still returned.

## ID pipeline: ID cards and passports

ID cards and passports follow the same rule as invoices: two different readers must agree (layer 1), and the document must agree with itself (layer 2). Cards have no sums, so layer 2 comes from the card's own codes: MRZ check digits, national ID number rules and date logic. The reading part is `read_card()` in `arabic_lab.py`, tested on synthetic cards (see the next section). Card finding and field extraction are designed here but not built yet.

[Diagram, see the PDF or HTML version: ID card path · three reads, two check layers, one decision per value]

The three reads use two different models, so a number is verified only when VL-1.6 and the widened PP-OCRv5 pass agree, or a valid MRZ confirms it. Two passes of the same model are never counted as a cross-check: in Test B they agreed on the same wrong numbers.

**Steps**

1. **Preflight.** One or two images (front and back), or a PDF of up to 2 pages rendered at 300 dpi.
2. **Find the card** (not built). Fix rotation with PaddleOCR's orientation classifier (`PP-LCNet_x1_0_doc_ori`); find the card outline with OpenCV contours and warp it flat to the ID-1 card shape (85.6 × 54 mm) or the passport data page (125 × 88 mm). The test cards filled the whole frame, so this step is untested.
3. **Read three times** (built and tested).
   - **VL-1.6, output capped at 256 tokens:** the main text. It finds 83 % of words on the test cards. Without the cap it loops on the MRZ's `<` fillers.
   - **PP-OCRv5 with line crops stretched 2.0× wider:** re-reads the numbers as the second reader.
   - **PP-OCRv5 stock:** reads the MRZ. VL-1.6 produced 0 valid MRZs out of 40 passports; PP-OCRv5 produced 39.
4. **Merge.** VL-1.6's text, with its MRZ lines replaced by PP-OCRv5's.
5. **Map fields by label** (not built). Bilingual labels such as الاسم / Name / Nom, تاريخ الميلاد / Date of birth and رقم الهوية / ID No, matched fuzzily as statement column headers are. One small template per card type lists its fields and their formats.

**Decision rule per value**

| Value | Layer 1 | Layer 2 | Decision |
| --- | --- | --- | --- |
| Number, Western digits | VL-1.6 = PP ×2.0 | format rule passes, where one exists | ✓ verified |
| Any number | any | confirmed by a check-digit-valid MRZ | ✓ verified |
| Number in Eastern or Persian digits | any | no MRZ confirmation | ⚠ review |
| Number, readers disagree | VL-1.6 ≠ PP ×2.0 | no MRZ confirmation | ⚠ review, both readings returned |
| MRZ | PP-OCRv5 only | every ICAO check digit passes | ✓ verified; otherwise review, naming the failed checks |
| Name and other text | VL-1.6 = PP stock after normalising | Latin name equals the MRZ name (passports) | ✓ verified; otherwise review (untested: expect most Arabic names in review at first) |

Today the Eastern-digit rule applies to the whole card: one stray Eastern digit sends every number to review. It should apply per number (see the next section).

**Layer 2 checks for ID documents**

| Document | Check | Rule | Status |
| --- | --- | --- | --- |
| Passport (TD3 MRZ, 2 lines × 44) | MRZ check digits | ICAO 9303 weights 7-3-1: document number, birth date, expiry, composite | built; 40/40 valid in Test C |
| ID card (TD1 MRZ, 3 lines × 30) | MRZ check digits | same weights, TD1 positions | to build; the parser handles TD3 only |
| Any document with an MRZ | MRZ against printed zone | document number, birth date, expiry and Latin name equal in both | document number and birth date built |
| Aadhaar | Aadhaar number | 12 digits, first digit 2–9, Verhoeff check digit | to build |
| Aadhaar | Secure QR | UIDAI signature valid; last 4 digits, name, birth date, gender and PIN code equal the printed ones | to build |
| Aadhaar | VID | 16 digits; format only | to build |
| PAN card | PAN | `AAAAA9999A`; 4th letter `P` on a person's card; 5th letter equals the first letter of the surname (a warning only, since naming customs vary); the last letter has no published rule | to build |
| Voter ID | EPIC number | 3 letters + 7 digits; older state formats give a warning, not a failure | to build |
| Driving licence | Licence number | state code (2 letters) + RTO code (2 digits) + year of issue (4 digits) + 7 digits; a known state code; the year no later than the issue date; older formats give a warning | to build |
| Bahrain identity card | Personal number (CPR) | 9 digits; the first 4 are the birth year and month (a warning if not); check-digit rule unpublished | to build |
| Saudi national ID or Iqama | ID number | 10 digits; starts with 1 (citizen) or 2 (resident); Luhn check digit | to build |
| UAE Emirates ID | ID number | 15 digits `784-YYYY-NNNNNNN-C`; YYYY usually equals the birth year (a mismatch is a warning) | to build; the check digit is reported as Luhn but not officially published, so a failure is a warning only |
| Egyptian national ID | ID number | 14 digits: century (2 = 1900s, 3 = 2000s), birth date YYMMDD, governorate code, serial, check digit; the embedded birth date equals the printed one | to build; the check-digit algorithm is not published, so structure only |
| All | Dates | real calendar dates; birth date in the past; issue date before expiry; Hijri dates converted before comparing | to build |
| All | Expiry | an expired document is flagged, not rejected | to build |

An Egyptian ID number whose embedded birth date matches the printed one is a stronger candidate, but both are read by the same readers. Those numbers stay in review until a test shows the match catches the ٥/٠ confusions.

**Out of scope:** proving a card is genuine (security features, tampering), face matching and liveness. The service checks readings, not identities.

## ID pipeline: first countries

The first release is **India only**: five ID document types plus any passport read by its MRZ. Bahrain and the Arabic set (Saudi Arabia, UAE, Egypt) are analyzed and designed the same way, but ship in a second phase — this keeps the first release to one script family plus Latin, and defers the extra PP-OCRv5 models (Bahrain's is already downloaded and kept for phase 2).

A country pack is data, not code. It holds:

- the label words in each language;
- one template per document type (fields, formats, where they sit);
- the number rules;
- the PP-OCRv5 model that is the second reader for each script.

Adding a country later means adding a pack.

**Documents in the first release**

| Pack | Document (`document_type`) | Fields | Printed in | Extra source |
| --- | --- | --- | --- | --- |
| India | Aadhaar: card, letter, e-Aadhaar, PVC (`in_aadhaar`) | Aadhaar number (often masked), VID, name, name in the local script, birth date or year, gender, address (back), issue or download date | English + Hindi or a state language | Secure QR, signed by UIDAI |
| India | PAN card (`in_pan`) | PAN, name, father's name, birth date | English; Hindi headings | none |
| India | Voter ID, EPIC (`in_voter_id`) | EPIC number, name, relative's name, gender, birth date or age, address (back) | English + a state language | none |
| India | Driving licence (`in_driving_licence`) | licence number, name, relative's name, birth date, address, issue date, validity (non-transport, transport), vehicle classes | English; some states add their language | QR on newer cards, not decoded |
| India | Passport (`in_passport`) | MRZ fields, file number; last page: address, father, mother, spouse, old passport number | English + Hindi | TD3 MRZ |
| Bahrain | Identity card, CPR (`bh_identity_card`) | personal number, name in Arabic and English, nationality, birth date, sex, expiry; the full list to be confirmed on real cards | Arabic + English | MRZ if present (to confirm) |
| Bahrain | Passport (`bh_passport`) | MRZ fields and the printed page | Arabic + English | TD3 MRZ |
| Arabic | Saudi national ID and Iqama (`sa_national_id`, `sa_iqama`) | ID number, names, birth date (Hijri or Gregorian), expiry; nationality and employer on the Iqama | Arabic + English | none |
| Arabic | UAE Emirates ID (`ae_emirates_id`) | ID number, names, nationality, sex, birth date, issue and expiry dates, card number | Arabic + English | TD1 MRZ on the back |
| Arabic | Egyptian national ID (`eg_national_id`) | national number, names, address, birth date (inside the number); expiry and occupation on the back | Arabic, Eastern digits | none |
| Any | Passport from any country (`passport`) | MRZ fields and the printed page | any | TD3 MRZ |

First release groups the twelve document types into two phases: **Phase 1 (India)** — `in_aadhaar`, `in_pan`, `in_voter_id`, `in_driving_licence`, `in_passport`, plus generic `passport`. **Phase 2 (Bahrain + Arabic)** — `bh_identity_card`, `bh_passport`, `sa_national_id`, `sa_iqama`, `ae_emirates_id`, `eg_national_id`. A country pack is data, not code, so Phase 2 needs no pipeline changes — only real cards to validate against.

Every card also returns its other labelled text in `other_fields`, with the label as printed, the same way the Documents API does (see Documents pipeline: every field on the page). Some cards print special-category data, such as religion on the back of the Egyptian card or blood group on some licences. Those values are dropped unless the caller asks for them.

**Readers per script**

VL-1.6 is the first reader for every script. The second reader is PP-OCRv5 with line crops stretched 2.0× wider, as in Test C, using the recognition model for that script.

| Script | Where it appears | Second reader (PP-OCRv5 model) | Result |
| --- | --- | --- | --- |
| Latin letters, Western digits | every ID number and date on Indian and Bahraini cards; English names | `en_PP-OCRv5_mobile_rec` for India; `arabic_PP-OCRv5_mobile_rec` for Arabic and Bahraini cards, as tested | accepted when both agree: the Test C path |
| Arabic | names and addresses on Arabic and Bahraini cards | `arabic_PP-OCRv5_mobile_rec` | tested: word recall 0.83 |
| Eastern Arabic digits | Egyptian card | the Arabic model, weak on these digits | review (known gap) |
| Devanagari (Hindi, Marathi) | Aadhaar, voter ID, passport | `devanagari_PP-OCRv5_mobile_rec` | untested |
| Tamil, Telugu | Aadhaar and voter IDs from those states | `ta_PP-OCRv5_mobile_rec`, `te_PP-OCRv5_mobile_rec` | untested |
| Kannada | same | `ka_PP-OCRv3_mobile_rec` (older generation) | untested |
| Bengali, Gujarati, Malayalam, Punjabi, Odia | same | none in PaddleOCR | always review |

The English name is the name of record on every Indian card. The local-script name comes back as its own field, with its own status, and never holds back the rest of the card. Each extra recognition model holds about 0.1 GB of GPU memory (measured for the Arabic model) and loads on first use. Only the Arabic model is downloaded so far; the English and Indian-script models download into `G:\program_file\paddlex_cache` when first used.

**Choosing the document type** (`document_type=auto`)

1. An MRZ decides it: the issuing country, and `P` for a passport or `I`, `A`, `C` for an ID card.
2. Otherwise, anchor words from the first read:
   - India: "Unique Identification Authority of India" or आधार → Aadhaar; "INCOME TAX DEPARTMENT" or आयकर विभाग → PAN; "ELECTION COMMISSION OF INDIA" or भारत निर्वाचन आयोग → voter ID; "Driving Licence" with a state name → licence.
   - Bahrain and the Arabic set: مملكة البحرين or "Kingdom of Bahrain" → Bahrain; المملكة العربية السعودية → Saudi Arabia; الإمارات العربية المتحدة → UAE; جمهورية مصر العربية → Egypt.
3. Otherwise, number shapes: 12 digits in three groups of 4 (Aadhaar); 5 letters, 4 digits, 1 letter (PAN); `784-` (UAE).
4. Nothing matches → `unknown`: the text and any MRZ come back, and every field is `review`.

A type given by the caller wins. If the card looks like something else, the response carries a warning.

**Aadhaar Secure QR**

This is the strongest check on any card in scope. Aadhaar letters, e-Aadhaar PDFs and PVC cards carry a QR code signed by UIDAI.

1. Decode the QR on the CPU with zxing-cpp or OpenCV. This uses no GPU memory.
2. Convert the QR's decimal number to bytes, gunzip it, and split it on byte 255. The fields come in this order:
   - email/mobile indicator;
   - reference ID: the last 4 Aadhaar digits and a timestamp;
   - name, birth date, gender;
   - 11 address parts: care of, district, landmark, house, location, PIN code, post office, state, street, sub-district, village or town.

   Newer versions start with a version marker (`V2` onward). The photo (JPEG 2000) comes next, and the last 256 bytes are the signature.
3. Check the signature (RSA with SHA-256) against UIDAI's published certificate. This works offline.
4. Compare the QR with the printed card: last 4 digits, name, birth date, gender and PIN code.
   - All equal → those fields are `verified` by `aadhaar_qr`.
   - A printed value that differs from a validly signed QR → `review` with the signal `qr_mismatch`, a sign that the card was edited.
5. The QR photo is never returned.

Letters from before 2018 carry an unsigned XML QR that holds the full number. It counts as a second reader, not as proof. Dense QR codes may not decode from phone photos; the card then falls back to OCR alone, and Test D measures how often that happens.

**Aadhaar numbers**

Indian law limits who may store or display a full Aadhaar number: section 29 of the Aadhaar Act 2016, plus UIDAI's rules on masking and Aadhaar Data Vaults. So the ID API:

- returns `XXXX XXXX 1234` by default, and the full number only to keys with the scope `id:aadhaar_full`, for callers authorised to hold it;
- runs the Verhoeff check on the full number before masking it, and reports the result;
- treats masked cards as normal: last 4 digits only, no checksum.

This needs a legal check before go-live, including consent under India's DPDP Act 2023.

**Bahrain**

- **Personal number (CPR):** 9 digits, `YYMMNNNNC`. That is the birth year and month, 4 more digits, then a check digit.
  - YYMM is compared with the birth date. A mismatch is only a warning, because a minority of numbers don't follow the pattern.
  - The check-digit rule is not published, so it is not checked.
- **Two card generations:** an ICAO-aligned card was announced in 2025, and older cards stay valid until they expire. That means two templates.
  - Whether either generation has an MRZ must be confirmed on real cards. If one does, the TD1 parser covers it.
  - The full list of printed fields, for both generations, comes from 10 or more real cards.

**Passport (India)** — TD3 MRZ, two 44-character lines, ICAO-standard with 5 check digits; passport number is 1 letter + 7 digits. A separate, optional demographic page carries father/mother/spouse name, address, old passport number and file number. Newer books are moving the address off the printed page onto a barcode readable only by immigration systems — the address field gets the same treatment as the Aadhaar number: masked by default, returned only under a scope. The 2025 chip rollout doesn't change the OCR path; the chip needs NFC and is out of scope.

## ID pipeline: evidence and gaps

On 208 fresh synthetic card images (Test C), the reading path accepted 235 of 416 numbers automatically with **0 wrong**; the 95 % upper bound on the wrong-acceptance rate is 1.3 %. A full re-run with the lazy float16 engine on Sep 26 accepted exactly the same numbers on all 208.

| Test | Images | Purpose | Result |
| --- | --- | --- | --- |
| A · design set | 168 | build the pipeline | used to design it; not a measure |
| B · first held-out | 208, fresh numbers | find failures | old rule: 214 accepted correctly, **3 wrong**; rule changed |
| C · second held-out | 208, never looked at | prove the fix | old rule 213 correct, 7 wrong; **revised 235 correct (56.5 %), 0 wrong** |
| C re-run, lazy float16 engine | all 208 from Test C | the memory changes keep the results | 208/208 identical accepted numbers, 235 correct, 0 wrong; word recall 0.833 (was 0.831); 40/40 MRZs valid and correct |

**Test C by card type**

| Card | Accepted automatically | Wrong |
| --- | --- | --- |
| Passport, Arabic + French | 100 % (80/80), all confirmed by the MRZ | 0 |
| Arabic + English | 85 % | 0 |
| Arabic ID | 79 % | 0 |
| Uyghur | 75 % | 0 |
| Eastern digits (Egypt), Persian, Pashto | 0 %, by design | 0 |

Damage type barely matters: clean 57 %, blur 58 %, low resolution 59 %, photo-style 53 %, 0 wrong in each. Of the 181 numbers not accepted, 95 appear among the reviewer's candidates and 86 must be typed by hand.

**Speed and GPU memory**

- Test C with VL-1.6 in float32 (before the memory changes): median 2.8 s per card, 90 % under 4.8 s, worst 9.2 s.
- Test C again with the lazy float16 engine: median 3.4 s, 90 % under 5.3 s, worst 11.4 s; peak GPU memory **3.8 GB**, held 2.9 GB.
- Before the memory changes, a re-run hung for over 10 minutes: the process held 7.5 GB of GPU memory plus **2.4 GB spilled into system RAM**. Since driver 536.40, NVIDIA's Windows driver moves overflow into system memory instead of raising an out-of-memory error, and work slows 5–10× ([explainer](https://runaihome.com/blog/shared-gpu-memory-slow-local-ai-sysmem-fallback-fix-2026/)). Fixed by releasing Paddle's cache after heavy calls (see Engine loading and GPU memory), with a time budget per card.

**Not built or not tested yet**

- Real phone photos and scans of real cards: none tested. Test cards are rendered on plain backgrounds, with no guilloche patterns, holograms, glare or laminate reflections.
- Indian and Bahraini cards: none tested. Test C held only Arabic-script cards (Lebanese and Egyptian lines, Arabic/English, Arabic/French passports, Persian, Pashto, Uyghur). No Indian-script reads and no Aadhaar QR decoding yet.
- Finding and cropping the card in a larger photo; rotation; the back side of cards.
- Named fields: `read_card()` returns text, accepted numbers and review numbers, not fields such as name or expiry.
- TD1 MRZ on ID cards; the number rules for all first-release documents; date checks.
- Eastern-digit rule per number: today one stray Eastern digit sends a whole card to review. This happened on 4 of the 136 Western-digit cards.
- Automatic acceptance for Eastern-digit, Persian and Pashto cards: needs a stronger reader for those digits, a separate project.

* Bank statement narration-channel classifier (`upi`/`neft`/`rtgs`/`imps`/`nach`/`cheque`/`atm`/`pos`/…)
* Bank statement balance-reconciliation check (opening + credits − debits = closing)
* Invoice subtype classifier (tax invoice / bill of supply / credit-debit note / export / reverse charge)
* HSN/SAC digit-length validation against a static prefix table
* Passport demographic-page masking (address) under a dedicated scope

## Documents pipeline: evidence so far

Three synthetic documents, generated from HTML with known values: an Arabic/English VAT invoice (4 lines), an 8-row Arabic statement, and a 40-row Arabic statement over 2 PDF pages. Each was tested as PDF, clean image and phone-style photo (3.5° tilt, uneven light, JPEG). Scoring compared every table cell with the known values and ran the layer 2 checks on each engine's output.

| Engine · input | Invoice cells | Short statement | Dense statement (40 rows) | Time |
| --- | --- | --- | --- | --- |
| VL-1.6 · image and photo | 12/12 | 32/32 | 40/40 | 16–22 s · 67 s dense |
| PP-StructureV3 · clean image | 12/12 | 32/32 | values right, **rows reversed** | 0.8–3.5 s |
| PP-StructureV3 · PDF, own PDF input | 12/12, **VAT number lost a digit** | 32/32 | – | 1.0 s |
| PP-StructureV3 · PDF rendered at 300 dpi | 12/12 | 32/32 | 39/40, the bad row flagged by the balance check | 3.7–6 s |
| PP-StructureV3 · tilted photo | **0/12** | **0/32** | – | 0.8 s |
| PP-StructureV3 · photo straightened first | 12/12 | 32/32 | – | 0.8 s |
| PDF text layer only | amounts 11/11 | amounts 16/16 | amounts 80/80, but 2 rows split across lines | under 0.1 s |

**Re-verification: what held and what broke**

| Claim | Result | Change made to the design |
| --- | --- | --- |
| Processing stays in memory | Held: no files written by the pipeline | none |
| Engines run in one worker thread | Held | create models inside the worker thread |
| Both pipelines fit on 8 GB | **At the limit** (7.9 of 8.2 GB) | memory reductions; 12 GB+ GPU for production |
| Scanned page ≈ 20 s | **Wrong**: 67 s on a dense page | always stream scans; targeted re-reads |
| Balance check catches row errors | Held: flagged exactly the one wrong row | none |
| Tables come out in reading order | **Broke**: rows reversed on one image | row-ordering step before checks |
| Columns found by header | **Gap**: continuation page had no header | column map inherited across pages |
| Text layer is an exact second reader | Partly: digits yes, table structure no | layer 1 on digital pages confirms digits only |

These results show the approach works and the checks catch the errors that actually occurred. They do not give an error rate: three documents are far too few.

## Risks and open decisions

**Not yet tested**

- ZATCA QR decoding and IBAN check digits on real layouts
- Indian GST invoices (GSTIN, CGST/SGST/IGST split, the e-invoice QR) and Bahraini VAT invoices with 3-decimal amounts
- Label–value pairing for every field; the VL-1.6 re-read of non-table blocks
- Receipts of any kind; multi-page invoices; statements written in Eastern digits; Hijri dates
- Pages rotated 90° or 180°; real scanner noise, stamps, watermarks, logos
- Scanner "searchable PDFs" with an invisible OCR text layer
- The combined documents pipeline end to end (so far each engine was scored on its own)
- Targeted VL-1.6 re-reads: time per page and GPU memory

**Risks**

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Documents pipeline with VL-1.6 loaded peaks at about 8.2 GB on a 300 dpi page | pages run 5.5 s instead of 3 s on the 8 GB card | float16 VL-1.6, cache release, lazy loading (done); a 12 GB+ GPU for the Documents API in split mode |
| Windows driver spills GPU memory into system RAM | before the fixes, one card took 10+ minutes | cache release after heavy calls (done); time budgets; keep the driver default on 8 GB, *Prefer No Sysmem Fallback* on 12 GB+ |
| VL-1.6 in float16 instead of the float32 fallback | a reading difference on real cards | identical on all 208 Test C cards; re-check on the 20–30 real cards (`vl_dtype=None` restores float32) |
| VL-1.6 slow on dense pages | \~50 dense scanned pages per hour with full coverage | targeted re-reads (the default); vLLM serving under WSL2; second GPU |
| Synthetic test data | real documents score lower | pilot on 50–100 real documents before production |
| Real ID photos: glare, holograms, patterned backgrounds, cards not filling the frame | lower acceptance, possibly wrong reads | card finding step; test on 20–30 real cards first |
| Indian-script reading untested on both readers | local-script names wrong, or all sent to review | the English name is the name of record; local names never hold back a card; Test D and real cards |
| No second reader for Bengali, Gujarati, Malayalam, Punjabi and Odia | those names always go to review | accepted for now; the English name carries the card |
| Aadhaar numbers are legally restricted | penalties and loss of trust if full numbers leak | masked by default; the full number only with `id:aadhaar_full`; no values in logs; legal check before go-live |
| Aadhaar QR does not decode from phone photos | the card falls back to OCR alone | measure the decode rate in Test D; accept the e-Aadhaar PDF, whose QR decodes cleanly |
| Bahraini card layouts and MRZ unconfirmed | wrong template, missed fields | 10+ real cards per generation before the template is built |
| Label–value pairing on unfamiliar layouts | a value filed under the wrong label | the two-reader status still applies; unmatched labels keep their printed text; measure on 30 labelled documents |
| ID data is sensitive personal data | harm if it leaks | no storage, no values in logs, no portrait in responses, special-category fields only on request, separate ID API with its own key scope |
| Invisible text layers trusted as digital | a wrong reader B | treat invisible text over a full-page image as a scan |

**Decided (Sep 26): PP-StructureV3 reads every document; VL-1.6 re-reads only where checks fail.**

- **Option A · full two-reader coverage.** VL-1.6 reads every scanned page. Safest; \~70 s per dense page.
- **Option B · targeted re-reads.** VL-1.6 reads the page header and the rows whose arithmetic failed. Much faster; dates and descriptions on rows that pass arithmetic have a single reader (dates are still checked for order and period).

Option B is the default: PP-StructureV3 takes 3–6 s per page against 18–67 s for VL-1.6, and a documents-only run never loads VL-1.6. Option A stays available per request (`coverage=full`) for projects that need every description confirmed by a second reader.

**Decided (Sep 26), first release:** ID documents from India, Bahrain and the Arabic set come first, in the 12 types listed in ID pipeline: first countries. Documents return every printed field: a standard list for the fields every project needs, and the printed label for everything else.

**Decided (Sep 27):** first release narrows to **India only** across both APIs. The ID API ships the five India document types plus generic passport; Bahrain and the Arabic set move to phase 2 with their designs unchanged. The Documents API's first deep-dive targets are **bank statements** and **GST invoices**; other document types keep the generic every-field path.

## Validation plan

The same method that validated the ID-card pipeline: design on one set, find failures on a second, prove the fix on a third that nobody has looked at.

1. **Build `doc_lab.py`** with the complete pipeline working on bytes and arrays: preflight, page prep, both readers, normalise, row ordering and stitching, extraction, both layers, decision.
2. **Generate the test sets**: about 40 invoices and 40 statements with random values, varied layouts, Arabic/English, Eastern digits, multi-page statements, real ZATCA QR codes; each as digital PDF, scan and photo.
3. **Plant errors** that each layer must catch: swapped quantity and price, a shifted row, a wrong date, a statement that genuinely doesn't balance, a PDF whose text layer differs from the printed page.
4. **Held-out run** on fresh documents with a new random seed.
5. **Pilot** on 50–100 real documents from one consuming project, with hand-checked values.

**ID-card track** (can run in parallel; the readers are already built)

1. **Real-card check first:** 20–30 real scans and phone photos per pack (India, Bahrain, Arabic), with correct values typed by hand, through today's `read_card()`. Indian cards use the English model as the second reader. This shows whether 0 wrong survives real cameras and new layouts before more is built.
2. **Extend `read_card()` into `read_id()`:** the three country packs, card finding and rotation, fields by label with one template per document type, TD1 MRZ, the number rules above, Aadhaar Secure QR, date checks, and the Eastern-digit rule per number.
3. **Test D:** synthetic Indian and Bahraini cards; the Windows font Nirmala UI covers every Indian script. Add patterned backgrounds, glare, cards photographed on a table, front and back, and planted errors: a changed Verhoeff digit, a printed name that differs from the QR, a birth date that disagrees with the MRZ or the CPR.
4. **Pilot:** 100 real cards from one consuming project, with hand-checked values.

**Every-field track** (documents)

1. Label 30 documents with every label–value pair and table cell: 10 invoices (Indian GST, Bahraini and Saudi VAT), 10 receipts, 10 statement pages.
2. Measure the pairing precision and recall, and how many values end `verified`, `agreed`, `single_read` and `review`.
3. Time the VL-1.6 re-read of non-table blocks on scanned pages.

**Measured for every run**

- Values verified and correct; **values verified but wrong (target 0)**
- Share sent to review, split by reason
- Seconds per page by input type; peak GPU memory
- Each layer's contribution: what layer 1 alone, layer 2 alone and both together would have caught

**Exit criteria**

- [ ] 0 wrong verified values on the held-out set (95 % upper bound reported)
- [ ] Every planted error caught by the layer the coverage table says
- [ ] Review rate agreed with the pilot team
- [ ] Peak GPU memory with headroom on the production GPU

## Sources

- [Machine-readable passport: TD1 and TD3 MRZ layouts and check digits](https://en.wikipedia.org/wiki/Machine-readable_passport)
- [Saudi ID validator: 10 digits, prefix 1 or 2, Luhn check](https://github.com/alhazmy13/Saudi-ID-Validator)
- [Egyptian National Identity Card: 14-digit number structure](https://en.wikipedia.org/wiki/Egyptian_National_Identity_Card)
- [Emirates ID number format](https://uaeexplained.com/emirates-id-number/)
- [National identification numbers: Bahrain CPR format YYMMNNNNC](https://en.wikipedia.org/wiki/National_identification_number)
- [Bahrain ID card: ICAO-aligned new card](https://www.bahrain.bh/wps/portal/IDInfo_en)
- [Bahrain adds digital travel credential features to its national ID (Mar 2025)](https://www.biometricupdate.com/202503/bahrain-adds-digital-travel-credential-features-to-national-id-card)
- [pyaadhaar: Aadhaar Secure QR decoding (field order, gzip, 256-byte signature)](https://github.com/tanmoysrt/pyaadhaar)
- [GSTIN structure and mod-36 check character](https://dev.to/tarun_vaghasia_a387e1ac9b/how-gstin-checksum-validation-works-and-why-it-isnt-enough-3l8e)
- [Signed QR code in India's GST e-invoicing: fields, JWT, offline verification](https://www.mastersindia.co/blog/signed-qr-code-e-invoicing-system/)
- [PaddleX: document image preprocessing (orientation, unwarping)](https://paddlepaddle.github.io/PaddleX/3.3/en/pipeline_usage/tutorials/ocr_pipelines/doc_preprocessor.html)
- [NVIDIA sysmem fallback: causes and fix](https://runaihome.com/blog/shared-gpu-memory-slow-local-ai-sysmem-fallback-fix-2026/)
- [PaddleOCR issue #18349: Arabic recognition line width](https://github.com/PaddlePaddle/PaddleOCR/issues/18349)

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
