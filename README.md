# OCR: document extraction with small models

[![CI](https://github.com/DYSTAR14/OCR/actions/workflows/ci.yml/badge.svg)](https://github.com/DYSTAR14/OCR/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)
![PaddleOCR 3.7](https://img.shields.io/badge/PaddleOCR-3.7-blue.svg)

Read **ID cards, passports, invoices and bank statements** with open OCR models of 2B parameters or fewer, on one 8 GB GPU or a CPU. Built on [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) 3.7: PP-OCRv5, PP-StructureV3 and the 0.9B vision-language model PaddleOCR-VL-1.6.

Every claim here comes with test data and results you can re-run. The main idea is **dual reading**: two different models read each value, and a number is only accepted automatically when they agree or when a checksum confirms it. Everything else goes to a person.

> **Status:** research code with tested pipelines, not a packaged library. All test documents are synthetic. Validate on 20 to 30 of your own real scans before relying on it.

## What it does

<img src="test_data/arabic/holdout_c/ar_fr_passport-v0__Arial__photo.png" width="520" alt="Synthetic Arabic/French passport photo: tilted, uneven light, JPEG">

```text
python examples/read_id_card.py test_data/arabic/holdout_c/ar_fr_passport-v0__Arial__photo.png --lang ar
```

```json
{
  "accepted": ["07061958", "4055135"],
  "review": [],
  "mrz": {"line": "RL40551357LBN5806078M2810043<<<<<<<<<<<<<<<6", "doc_no": "RL4055135", "dob": "580607", "expiry": "281004", "valid": true},
  "eastern_digits": false,
  "seconds": 14.82,
  "text": ["جواز سفر - PASSEPORT", "TANIOS / طانيوس : Nom / الشهرة / ...", "P<LBNTANIOS<<WILLIAM<<<<<<<<<<<<<<<<<<<<<<<<", "RL40551357LBN5806078M2810043<<<<<<<<<<<<<<<6"]
}
```

The passport number and date of birth were accepted because the machine-readable zone (MRZ) check digits confirm them. That is the right answer for this card. `seconds` includes model warm-up on the first card; with the models loaded, a card takes about 3 s.

## Results

**ID cards and passports** (`read_card()`). Final test: 208 new synthetic cards that were not used during design. They include Arabic, Arabic + English, Arabic + French passports, Persian, Pashto and Uyghur, each clean, blurred, low-res and photographed.

| | Result |
|---|---|
| Numbers accepted automatically | 235 of 416 (56.5 %) |
| **Wrong numbers accepted automatically** | **0** (95 % upper bound about 1.3 %) |
| Passport MRZ valid and correct | 40 of 40 |
| Time per card (GPU, models loaded) | 2.8 s median, 9.2 s worst |

| Card type | Accepted automatically | Wrong |
|---|---|---|
| Arabic + French passport | 100 % | 0 |
| Arabic + English card | 85 % | 0 |
| Arabic ID card | 79 % | 0 |
| Uyghur | 75 % | 0 |
| Eastern Arabic or Persian digits (Egypt, Iran, Afghanistan) | 0 %: always sent to review, by design | 0 |

**Invoices and bank statements** (PP-StructureV3, every table cell compared with known values):

| Input | Invoice (12 cells) | Statement (32 cells) | Dense statement (40 rows) | Time |
|---|---|---|---|---|
| PDF rendered at 300 dpi | 12/12 | 32/32 | 39/40, the bad row caught by the balance check | 3.7 to 6 s |
| Clean image | 12/12 | 32/32 | values right, rows in reverse order | 0.8 to 3.5 s |
| Phone photo, 3.5° tilt | **0/12** | **0/32** | | |
| Same photo, straightened first | 12/12 | 32/32 | | 0.8 s |

**Plain text from a statement page** (PP-OCRv5 mobile with the English recogniser): 99.5 % of words found, 0.33 s per page on GPU. PP-OCRv6 small found 100 % and was the fastest on CPU (13 s per page).

Hardware: Windows 11, NVIDIA RTX 2060 SUPER 8 GB, AMD Ryzen 5 5500. Details and more benchmarks are in the [guide](PaddleOCR_Ultimate_Guide.md).

## Which tool for which document

| You have | Use | Output |
|---|---|---|
| ID card or passport | `arabic_lab.read_card()` or [`examples/read_id_card.py`](examples/read_id_card.py) | text, numbers accepted or to review, MRZ check |
| Invoice, receipt or bank statement | `Engines.structure()` or [`examples/extract_document.py`](examples/extract_document.py) | Markdown with tables as HTML |
| Any image, you just want the text | `Engines.ppocr(path, lang)` (fast, gives confidence) or `Engines.vl(path)` (one model for all scripts) | text |
| You're choosing a PaddleOCR pipeline | [Guide §13: Which pipeline to use](PaddleOCR_Ultimate_Guide.md#13-which-pipeline-to-use) | |

## Install

Python 3.12. Tested on Windows 11 with an NVIDIA GPU. Pinned to PaddleOCR 3.7.0; 3.8.0 (Dec 2026, PaddleOCR-VL-1.8) is not tested yet. The same packages install on Linux; see the [guide's install section](PaddleOCR_Ultimate_Guide.md#2-installation) for Linux and macOS. CPU works but is much slower.

```bash
conda create -n paddle-env python=3.12 -y
conda activate paddle-env

# 1. PaddlePaddle. GPU (needs only an NVIDIA driver; CUDA comes as pip packages):
python -m pip install paddlepaddle-gpu==3.3.1 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/ --extra-index-url https://pypi.org/simple
#    ...or CPU only:
# python -m pip install paddlepaddle==3.3.1 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ --extra-index-url https://pypi.org/simple

# 2. Everything else
python -m pip install -r requirements.txt
```

The first run downloads the models: about 1.9 GB for ID cards (mostly PaddleOCR-VL-1.6) and about 1 GB for documents. They are cached in `~/.paddlex`; set `PADDLE_PDX_CACHE_HOME` to put them elsewhere.

On Windows, `install_paddleocr.ps1` automates all of this, including a Jupyter kernel. It installs to `G:\program_file` by default; pass `-InstallDir` and `-CacheRoot` to change that.

## Quick start

From the repo root:

```bash
# ID card or passport (--lang: ar, fa, ps, ug, ur, sd)
python examples/read_id_card.py test_data/arabic/holdout_c/ar_fr_passport-v0__Arial__photo.png --lang ar

# Invoice or statement, PDF or image
python examples/extract_document.py test_data/docs/invoice.pdf --out invoice.md

# Add --device cpu if you have no NVIDIA GPU
```

In Python:

```python
import ocr_lab as L, arabic_lab as A

eng = L.Engines(device="gpu:0")      # models load on first use, not here

card = A.read_card("card.png", lang="ar", eng=eng)
card["accepted"]   # numbers safe to use automatically
card["review"]     # numbers a person must confirm
card["mrz"]        # passport MRZ with check-digit result

page = eng.structure("invoice_page_300dpi.png").text   # Markdown, tables as HTML
text = eng.ppocr("scan.png", lang="en").text            # plain text, fast
```

## What's in this repo

| Path | What it is |
|---|---|
| [`ocr_lab.py`](ocr_lab.py) | `Engines`: loads PP-OCRv5, PP-StructureV3 and PaddleOCR-VL-1.6 on first use and manages GPU memory (VL in float16 fits 8 GB cards). Also error-rate metrics and test-image rendering |
| [`arabic_lab.py`](arabic_lab.py) | `read_card()`, the ID pipeline: VL-1.6 reads the fields, PP-OCRv5 reads the MRZ and re-reads numbers, then numbers are accepted or sent to review. Arabic text normalisation, MRZ check digits, fix for mixed Arabic/Latin line order |
| [`examples/`](examples/) | Two command-line scripts: ID cards and documents |
| [`tests/`](tests/) | Unit tests for MRZ check digits, Arabic normalisation, number matching and metrics. Run in seconds without a GPU or models |
| [`arabic_ocr_validation.ipynb`](arabic_ocr_validation.ipynb) | Arabic-script study with saved results: Arabic, Persian, Urdu, Pashto, Kurdish, Uyghur and Sindhi; fonts; image quality; Tests A, B and C |
| [`multilang_ocr_test.ipynb`](multilang_ocr_test.ipynb) | English, Hindi, Telugu, Bengali and Arabic cards: VL-1.6 vs PP-OCRv5 |
| [`PaddleOCR_Ultimate_Guide.md`](PaddleOCR_Ultimate_Guide.md) | Long reference for PaddleOCR 3.x: install on every platform, all pipelines, benchmarks, Arabic and RTL fixes, troubleshooting |
| [`design/`](design/) | Design for two extraction APIs (ID cards; invoices and statements), with diagrams. Start with the PDFs |
| [`test_data/`](test_data/) | Synthetic test sets with ground truth and result CSVs (see below) |
| `install_paddleocr.ps1` | Windows installer for the OCR environment |

Side material, not needed for OCR: `SETUP_WINDOWS.md`, `CONDA_COMMANDS.md`, `setup_conda_jupyter.ps1`, `add_conda_to_path.ps1` and `langchain_check.ipynb` set up a separate conda + JupyterLab + LangChain environment.

## Test data

Everything in `test_data/` is synthetic: generated from HTML with known text, then blurred, shrunk, or made to look like a tilted phone photo. **No real person's document is in this repo.**

| Folder | Contents |
|---|---|
| `arabic/` | Test A (design set) and all result CSVs |
| `arabic/holdout/` | Test B: 208 cards with random numbers, used to find failures |
| `arabic/holdout_c/` | Test C: 208 new cards (different seed), used to confirm the fix |
| `multilang/` | English, Hindi, Telugu, Bengali, Arabic cards |
| `docs/` | Invoice and statements as HTML, PDF, image and photo, plus ground truth and engine outputs |

To regenerate images: `A.build_holdout(seed=2026)` (Test B) or `seed=777` (Test C). Rendering needs Edge, Chrome or Chromium, plus internet access once for the Google fonts.

## Limits

- **Synthetic cards on plain backgrounds.** Real cards add guilloche patterns, holograms, glare and photos, so expect lower auto-accept rates.
- **Eastern Arabic and Persian digits** (٠-٩, ۰-۹) always go to review, unless a passport MRZ confirms them. Confusions such as ٥ read as ٠ caused every wrong number accepted in the earlier test round. Automating them needs a stronger digit model, for example a fine-tuned recogniser.
- **Phone photos must be straightened** before document extraction (see the results table).
- **Arabic words from PP-StructureV3 can come out in reverse order**, in paragraphs and inside table cells. On PDFs rendered at 300 dpi, 5 of the 8 statement descriptions and 3 of the 4 invoice item names were reversed. Numbers in table cells were not affected.
- **The document checks are designed, not built.** The design in [`design/`](design/) describes balance reconciliation, GST invoice rules and field names. The code here covers reading the page.
- **ID-card tests cover Arabic-script cards.** Indian documents (Aadhaar, PAN and others) are designed for, but not yet tested.

## Reproduce the results

Open `arabic_ocr_validation.ipynb` with the `paddle-env` kernel. Section 12 rebuilds the Test A, B and C tables from the saved CSVs in `test_data/arabic/`, so it needs no GPU; only cell 12.6 runs the models, on one passport. Run sections 1 to 2 to read every image again.

## Contributing

Bug reports, results on new document types and fixes are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). **Never attach a real ID card, passport or statement to an issue**; use the synthetic files in `test_data/` ([SECURITY.md](SECURITY.md) explains why and how to report privately). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

To cite this work, use **Cite this repository** in the sidebar ([CITATION.cff](CITATION.cff)).

## License

[MIT](LICENSE). PaddleOCR and its models are Apache-2.0. The Google fonts used in the test images are under the SIL Open Font License.
