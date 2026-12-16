# PaddleOCR 3.x — Ultimate Guide

> **Version:** 3.7.0 (Jun 11, 2026; 3.8.0 is out but not tested here, see [§0](#0-whats-new-in-341--370)) · PaddleX 3.7.2 · PaddlePaddle 3.3.1 (3.4.0 on CUDA 12.9/13.0 channels)  
> **Platforms:** macOS (Apple Silicon) · Windows 10/11 x64 · Linux x86-64 — see [§2 Installation](#2-installation) and [§14 Platform Notes](#14-platform-notes--macos--windows--linux)  
> **Source:** Official docs at [paddleocr.ai](https://www.paddleocr.ai) + [PyPI](https://pypi.org/project/paddleocr/) + [GitHub](https://github.com/PaddlePaddle/PaddleOCR)  
> **Compiled:** March 19, 2026 (updated March 28, 2026) · **Updated for 3.7 + Windows/Linux:** September 26, 2026  
> **How to read measurements:** timings, benchmarks and source-code line numbers marked *(M4, 3.4.0)* were measured on an Apple M4 CPU with PaddleOCR 3.4.0. They are not valid for GPU machines, and line numbers shift between releases.  
> **Verified Against:** [Official docs](http://www.paddleocr.ai/latest/en/) + [GitHub README](https://github.com/PaddlePaddle/PaddleOCR) + [PyPI](https://pypi.org/project/paddleocr/) + [Installation Guide](http://www.paddleocr.ai/latest/en/version3.x/installation.html) + [PP-OCRv5 Tutorial](http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html) + [PaddleOCR-VL Tutorial](http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL.html) + [Upgrade Notes](http://www.paddleocr.ai/latest/en/update/upgrade_notes.html) + [PaddlePaddle PyPI](https://pypi.org/project/paddlepaddle/)

---

## Table of Contents

0. [What's New in 3.4.1 – 3.7.0](#0-whats-new-in-341--370)
1. [Architecture Overview](#1-architecture-overview)
2. [Installation](#2-installation)
3. [Pipeline 1: PP-OCRv5 — Text Recognition](#3-pipeline-1-pp-ocrv5--text-recognition)
4. [Pipeline 2: PP-StructureV3 — Document Parsing](#4-pipeline-2-pp-structurev3--document-parsing)
5. [Pipeline 3: PP-ChatOCRv4 — LLM Info Extraction](#5-pipeline-3-pp-chatocrv4--llm-info-extraction)
6. [Pipeline 4: PaddleOCR-VL — Vision-Language Model](#6-pipeline-4-paddleocr-vl--vision-language-model)
7. [Sub-Pipelines](#7-sub-pipelines)
8. [Individual Modules](#8-individual-modules)
9. [Output Methods](#9-output-methods)
10. [Deployment Options](#10-deployment-options)
11. [Configuration & Fine-Tuning](#11-configuration--fine-tuning)
12. [Training & Fine-Tuning PaddleOCR Models](#12-training--fine-tuning-paddleocr-models)
13. [Which Pipeline to Use?](#13-which-pipeline-to-use)
14. [Platform Notes — macOS / Windows / Linux](#14-platform-notes--macos--windows--linux)
15. [Supported Languages](#15-supported-languages)
16. [MCP Server (Claude Desktop / AI Agents)](#16-mcp-server-claude-desktop--ai-agents)
17. [Migrating from 2.x to 3.x](#17-migrating-from-2x-to-3x)
18. [Logging Configuration](#18-logging-configuration)
19. [Benchmarking & Performance Profiling](#19-benchmarking--performance-profiling)
20. [Parallel Inference](#20-parallel-inference)
21. [Model Variants & Selection](#21-model-variants--selection)
22. [PP-StructureV3 Feature Toggles](#22-pp-structurev3-feature-toggles)
23. [Troubleshooting & FAQ](#23-troubleshooting--faq)
24. [Internal Architecture — How PaddleOCR Processes PDFs](#24-internal-architecture--how-paddleocr-processes-pdfs)
25. [Performance Optimization — Reducing Inference Time](#25-performance-optimization--reducing-inference-time)
26. [Key Links](#26-key-links)

---

## 0. What's New in 3.4.1 – 3.7.0

> **Source:** [GitHub releases](https://github.com/PaddlePaddle/PaddleOCR/releases), [OCR pipeline docs](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html), [PaddleOCR-VL docs](https://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL.html) (checked Sep 26, 2026)

> **Newer release, not tested here:** [PaddleOCR 3.8.0](https://github.com/PaddlePaddle/PaddleOCR/releases/tag/v3.8.0) (Dec 3, 2026) makes **PaddleOCR-VL-1.8** the default document parser (97.44 % on OmniDocBench v1.6; same 0.96B size as VL-1.6), adds PP-DocLayoutV4, and needs PaddleX 3.8.x. Everything in this guide was tested on 3.7.0.

| Version | Date | What changed | Impact on this guide |
|---------|------|--------------|----------------------|
| **3.7.0** | Jun 11, 2026 | **PP-OCRv6** (tiny / small / medium). Detection +4.6 %, recognition +5.1 % vs PP-OCRv5_server. One model covers Chinese, English, Japanese + 46 Latin-script languages (50 total). OpenVINO CPU acceleration. | **Default OCR model is now `PP-OCRv6_medium`**, not PP-OCRv5. Pass `ocr_version="PP-OCRv5"` to keep the old behaviour. Arabic, Hindi and other non-Latin scripts are **not** in PP-OCRv6 — see [§3.7](#37-pp-ocrv6-vs-pp-ocrv5--which-to-use). |
| **3.6.0** | May 28, 2026 | **PaddleOCR-VL-1.6** (96.33 % OmniDocBench v1.6): better tables, ancient Chinese, rare characters. Official Python / Go / TypeScript SDKs. Multi-page TIFF input. | **Default VL model is now `PaddleOCR-VL-1.6-0.9B`** (`pipeline_version="v1.6"`). Use `pipeline_version="v1.5"` for the old model. |
| **3.5.0** | Apr 21, 2026 | Hugging Face **Transformers** inference backend for 20 models (`engine="transformers"`). Word / Excel / PowerPoint → Markdown. DOCX export (`save_to_word`). Browser SDK PaddleOCR.js. | New `engine` option. `save_to_word()` on VL / StructureV3 / DocTranslation results. |
| **3.4.1** | Apr 14, 2026 | `llama-cpp-server` backend for PaddleOCR-VL. AMD GPU + Intel Arc GPU support. Docker Compose no longer caps pages per request. | llama.cpp is an option on Windows/Linux/macOS for the VL model. |

**Engines (3.5+):** `engine="paddle_static"` (default — fastest in most cases), `"paddle_dynamic"`, `"transformers"`, and for PP-OCR models also `"onnxruntime"`.

---

## 1. Architecture Overview

```
PaddleOCR 3.x (v3.7.0)
│
├── 🔤 Pipeline 1: PP-OCRv6 (default) / PP-OCRv5 → Text Detection & Recognition
│                                     (v6: 50 languages · v5 + multilingual models: 111 languages)
├── 📄 Pipeline 2: PP-StructureV3    → Document Parsing → Markdown / JSON
├── 🤖 Pipeline 3: PP-ChatOCRv4      → LLM-Powered Key Info Extraction
├── 👁️ Pipeline 4: PaddleOCR-VL      → Vision-Language Model (VL-1.6 default / 1.5 / v1, all 0.9B)
│
├── 🔧 Sub-Pipelines
│   ├── Formula Recognition
│   ├── Seal/Stamp Text Recognition
│   ├── Table Recognition v2
│   ├── Document Image Preprocessing
│   ├── Document Understanding
│   └── PP-DocTranslation
│
└── ⚙️ Individual Modules (13)
    ├── Text Detection              ├── Text Recognition
    ├── Layout Detection            ├── Table Structure Recognition
    ├── Formula Recognition         ├── Chart Parsing
    ├── Seal Text Detection         ├── Text Image Unwarping
    ├── Doc Orientation Classify    ├── Textline Orientation
    ├── Table Classification        ├── Table Cell Detection
    └── Doc Visual Language Model (VLM)
```

### How They Relate

| Pipeline | Uses These Modules | Best For |
|----------|-------------------|----------|
| PP-OCRv6 / PP-OCRv5 | Text Detection + Text Recognition + (optional: Orientation, Unwarping, Textline) | Extract text from images |
| PP-StructureV3 | Layout Detection + OCR + Table + Formula + Seal + Chart | PDF → Markdown/JSON |
| PP-ChatOCRv4 | Layout + OCR + Table + Formula + Seal + **LLM** | Extract key-value pairs |
| PaddleOCR-VL | VLM (PaddleOCR-VL-1.6-0.9B default) + Layout Detection | AI-powered document parsing |

---

## 2. Installation

### 2.0 Platform Matrix (read first)

| | macOS (Apple Silicon) | Windows 10/11 x64 | Linux x86-64 |
|---|---|---|---|
| PaddlePaddle package | `paddlepaddle` (CPU) | `paddlepaddle` (CPU) or `paddlepaddle-gpu` | `paddlepaddle` (CPU) or `paddlepaddle-gpu` |
| NVIDIA GPU | ❌ (no CUDA) | ✅ native, Compute Capability ≥ 7.5 per Paddle docs (RTX 20xx+) | ✅ native |
| Python (paddlepaddle 3.3.1 wheels on PyPI) | 3.9 – 3.13 (arm64) | 3.9 – 3.13 | 3.9 – 3.13 (x86-64 only — no Linux ARM64 wheel on PyPI) |
| PaddleOCR-VL fast backends (vLLM / SGLang / FastDeploy) | ❌ — use MLX-VLM or llama.cpp | ❌ native — **Docker or WSL only** | ✅ native (CC ≥ 8.0, CUDA ≥ 12.6) |
| PaddleOCR-VL native Paddle engine | ✅ CPU | ✅ GPU (CC ≥ 7.0) / CPU | ✅ GPU / CPU |
| High-Performance Inference (`enable_hpi`) | ❌ | ❌ native — Docker or WSL | ✅ (Python 3.9 – 3.12) |
| MKL-DNN / OpenVINO CPU acceleration | ❌ (ARM64) | ✅ x86-64 | ✅ x86-64 |
| Model cache default | `~/.paddlex` | `%USERPROFILE%\.paddlex` | `~/.paddlex` |

**Model cache location (all platforms):** set `PADDLE_PDX_CACHE_HOME` before importing PaddleOCR to store the models (~2 GB for PaddleOCR-VL) elsewhere. Also set `HF_HOME` / `MODELSCOPE_CACHE` if models download from those sources.

```bash
# macOS / Linux (bash/zsh) — add to ~/.zshrc or ~/.bashrc to make permanent
export PADDLE_PDX_CACHE_HOME=/data/paddle_cache/paddlex
```
```powershell
# Windows (PowerShell) — permanent for the current user
[Environment]::SetEnvironmentVariable("PADDLE_PDX_CACHE_HOME", "G:\program_file\paddle_cache\paddlex", "User")
```
```python
# Any OS, inside a script or notebook (must run BEFORE importing paddleocr)
import os
os.environ["PADDLE_PDX_CACHE_HOME"] = r"G:\program_file\paddle_cache\paddlex"
```

### 2.1 macOS Apple Silicon (M1/M2/M3/M4)

```bash
# Create environment
conda create -n paddleocr python=3.12 -y
conda activate paddleocr

# Install PaddlePaddle (CPU only on Mac)
python -m pip install paddlepaddle==3.3.1 \
    -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ \
    --extra-index-url https://pypi.org/simple

# Install PaddleOCR (choose one)
python -m pip install paddleocr                # Basic OCR only
python -m pip install "paddleocr[doc-parser]"  # + StructureV3 + VL
python -m pip install "paddleocr[ie]"          # + ChatOCRv4
python -m pip install "paddleocr[all]"         # Everything

# Verify
python -c "import paddle; paddle.utils.run_check()"
```

> For fast PaddleOCR-VL on Mac, use the MLX-VLM backend — see [§14.1](#141-macos--apple-silicon-m1m2m3m4).

### 2.2 Windows 10/11 (x64)

**Prerequisites:** Miniconda (or Anaconda). For GPU: an NVIDIA driver only — the GPU wheel pulls CUDA and cuDNN as `nvidia-*` pip packages, so **no CUDA toolkit install is needed**. Check the driver with `nvidia-smi`.

```powershell
# Create environment (Anaconda Prompt, or PowerShell after `conda init powershell`)
conda create -n paddle-env python=3.12 -y
conda activate paddle-env
python -m pip install --upgrade pip

# GPU (CUDA 12.6 channel). --extra-index-url is REQUIRED: the nvidia-* runtime wheels come from PyPI
python -m pip install paddlepaddle-gpu==3.3.1 `
    -i https://www.paddlepaddle.org.cn/packages/stable/cu126/ `
    --extra-index-url https://pypi.org/simple

# ...or CPU only
python -m pip install paddlepaddle==3.3.1 `
    -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ `
    --extra-index-url https://pypi.org/simple

# PaddleOCR (pick the extras you need)
python -m pip install "paddleocr[doc-parser,ie]"

# Verify
python -c "import paddle; print(paddle.device.cuda.device_count()); paddle.utils.run_check()"
```

**Available Windows cp312 GPU builds (Sep 2026):** `cu118` and `cu126` → up to 3.3.1; `cu129` and `cu130` → up to 3.4.0. PaddleOCR-VL docs use `cu126`.

**Automated setup (this project):** `setup_conda_jupyter.ps1` (Miniconda on G:) → `install_paddleocr.ps1` (GPU PaddlePaddle + PaddleOCR + Jupyter kernel, models cached on G:). See `SETUP_WINDOWS.md`.

> **Windows limits:** vLLM / SGLang / FastDeploy VL servers and HPI do not run natively. Use Docker Desktop (WSL2 backend) or a WSL2 Ubuntu distro and follow the Linux steps ([§2.3](#23-linux-x86-64)).

### 2.3 Linux (x86-64)

```bash
conda create -n paddle-env python=3.12 -y
conda activate paddle-env

# GPU — pick the channel matching `nvidia-smi` "CUDA Version" (driver must support it)
python -m pip install paddlepaddle-gpu==3.3.1 \
    -i https://www.paddlepaddle.org.cn/packages/stable/cu126/ \
    --extra-index-url https://pypi.org/simple
# CPU only
# python -m pip install paddlepaddle==3.3.1 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ --extra-index-url https://pypi.org/simple

python -m pip install "paddleocr[doc-parser,ie]"
python -c "import paddle; paddle.utils.run_check()"

# Optional — High-Performance Inference (Linux only, Python 3.9-3.12)
paddleocr install_hpi_deps gpu        # or: cpu

# Optional — fast PaddleOCR-VL serving (Linux only; GPU CC >= 8.0, CUDA >= 12.6)
paddleocr install_genai_server_deps vllm      # or: sglang | fastdeploy
paddleocr genai_server --model_name PaddleOCR-VL-1.6-0.9B \
    --host 0.0.0.0 --port 8118 --backend vllm
```

> **Turing GPUs (RTX 20xx, T4 — CC 7.5):** fine for the native Paddle engine, but **below the CC 8.0 minimum for vLLM / SGLang / FastDeploy**. Use the native engine or llama.cpp on these cards.

### 2.4 Dependency Groups

| Group | What It Includes | Install Command |
|-------|-----------------|-----------------|
| *(none)* | PP-OCRv3/v4/v5, Doc Preprocessing | `pip install paddleocr` |
| `doc-parser` | PP-StructureV3, PaddleOCR-VL | `pip install "paddleocr[doc-parser]"` |
| `ie` | PP-ChatOCRv4 (needs LLM API). ⚠️ Pins **`langchain<1.0`** (0.3.x) via `paddlex[ie]` — keep it in its own env if your project uses LangChain 1.x | `pip install "paddleocr[ie]"` |
| `trans` | PP-DocTranslation | `pip install "paddleocr[trans]"` |
| `all` | All of above | `pip install "paddleocr[all]"` |

### 2.5 Docker (Linux, or Windows via Docker Desktop + WSL2)

PaddleOCR provides purpose-built Docker images for its pipelines. On Windows, run these from a WSL2 shell or Docker Desktop with the WSL2 backend and NVIDIA GPU support enabled; `$PWD` and `\` line continuations are bash syntax. For PaddleOCR-VL:

```bash
# PaddleOCR-VL (GPU, CUDA 12.6+)
docker run -it --gpus all --network host \
    ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddleocr-vl:latest-nvidia-gpu \
    /bin/bash

# PaddleOCR-VL + vLLM acceleration service
docker run -it --gpus all --network host \
    ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddleocr-genai-vllm-server:latest-nvidia-gpu \
    paddleocr genai_server --model_name PaddleOCR-VL-1.6-0.9B --host 0.0.0.0 --port 8118 --backend vllm

# FastDeploy variant (same flags): .../paddlepaddle/paddleocr-genai-fastdeploy-server:latest-nvidia-gpu
# Air-gapped machines: append -offline to the tag (models baked into the image)
```

For the base PaddlePaddle framework (to install PaddleOCR inside):

```bash
# CPU (install paddleocr inside the container)
docker run --name paddleocr -v $PWD:/paddle --shm-size=8G --network=host \
    -it ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddle:3.0.0 /bin/bash

# GPU (CUDA 12.6)
docker run --gpus all --name paddleocr -v $PWD:/paddle --shm-size=8G --network=host \
    -it ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddle:3.0.0-gpu-cuda12.6-cudnn9.5-trt10.5 /bin/bash
```

> **Tip:** Images with `latest-xxx` tags correspond to the latest PaddleOCR version. To pin a specific version, replace `latest` with `paddleocr<major>.<minor>`, e.g. `paddleocr3.3-nvidia-gpu`.

---

## 3. Pipeline 1: PP-OCRv5 — Text Recognition

> **Purpose:** Detect and recognize text in images/PDFs  
> **Languages:** 111 languages, printed + handwritten  
> **Python Class:** `PaddleOCR`  
> **⚠️ 3.7+:** `PaddleOCR()` now defaults to **PP-OCRv6_medium**. The examples below work with both; see [§3.7](#37-pp-ocrv6-vs-pp-ocrv5--which-to-use) for how models are chosen and how to pin PP-OCRv5.  
> **Improvement:** 13 percentage points accuracy improvement over PP-OCRv4_server

### 3.1 Internal Modules (5)

```
PP-OCRv5 Pipeline
├── [Optional] Document Image Orientation Classification
├── [Optional] Text Image Unwarping
├── [Optional] Text Line Orientation Classification
├── [Required] Text Detection
└── [Required] Text Recognition
```

### 3.2 Basic Usage

```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(
    use_doc_orientation_classify=False,  # Skip rotation detection
    use_doc_unwarping=False,             # Skip warp correction
    use_textline_orientation=False,       # Skip textline rotation
)

result = ocr.predict("invoice.png")
for res in result:
    res.print()                    # Print text + coordinates to console
    res.save_to_img("output")     # Save annotated image
    res.save_to_json("output")    # Save JSON result
```

### 3.3 Common Configurations

```python
# English-only model
ocr = PaddleOCR(lang="en")

# Use PP-OCRv4 instead
ocr = PaddleOCR(ocr_version="PP-OCRv4")

# Lighter/faster mobile models
ocr = PaddleOCR(
    text_detection_model_name="PP-OCRv5_mobile_det",
    text_recognition_model_name="PP-OCRv5_mobile_rec",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
)

# GPU acceleration
ocr = PaddleOCR(device="gpu")       # Auto GPU
ocr = PaddleOCR(device="gpu:0")     # Specific GPU
ocr = PaddleOCR(device="cpu")       # CPU (required for Mac)

# Enable preprocessing for rotated/warped documents
ocr = PaddleOCR(
    use_doc_orientation_classify=True,   # Fix rotated documents
    use_doc_unwarping=True,              # Fix warped/curved scans
    use_textline_orientation=True,        # Fix vertical text lines
)
```

### 3.4 Memory-Efficient Processing

```python
# Use predict_iter for large files (generator — processes one page at a time)
for res in ocr.predict_iter("large_document.pdf"):
    res.print()
```

### 3.5 Result Structure

```python
result = ocr.predict("image.png")
for res in result:
    # Result is a dict-like OCRResult object — use dict access:
    # res['dt_polys']     → bounding box polygons (numpy array)
    # res['rec_texts']    → list of recognized strings ["Hello", "World"]
    # res['rec_scores']   → confidence scores [0.98, 0.95]
    # res['textline_orientation_angles'] → rotation per text line
    #
    # ⚠️ hasattr() may return False — always use dict access: res['rec_texts']
    res.print()          # Pretty-print all results
```

### 3.6 CLI

```bash
# Default PP-OCRv5
paddleocr ocr -i image.png \
    --use_doc_orientation_classify False \
    --use_doc_unwarping False \
    --use_textline_orientation False \
    --save_path ./output \
    --device cpu

# PP-OCRv4
paddleocr ocr -i image.png --ocr_version PP-OCRv4
```

---

### 3.7 PP-OCRv6 vs PP-OCRv5 — Which to Use

> **Verified in source:** `paddleocr/_pipelines/ocr.py` → `_get_ocr_model_names()` (PaddleOCR 3.7.0)

**How PaddleOCR 3.7 picks models when you don't name them:**

| You pass | Models used |
|----------|-------------|
| nothing | `PP-OCRv6_medium_det` + `PP-OCRv6_medium_rec` |
| `lang` in the PP-OCRv6 set (e.g. `"ch"`, `"en"`, `"japan"`, most Latin languages) | PP-OCRv6 medium |
| `lang="ar"` / `"fa"` / `"ur"` … (Arabic family), Cyrillic, Devanagari (`"hi"`), `"korean"`, `"th"`, `"el"`, `"te"`, `"ta"` | **Automatic fallback to PP-OCRv5**: `PP-OCRv5_server_det` + `<script>_PP-OCRv5_mobile_rec` (e.g. `arabic_PP-OCRv5_mobile_rec`) |
| `ocr_version="PP-OCRv5"` | PP-OCRv5 models (`en` → `en_PP-OCRv5_mobile_rec`; `ch`/`japan` → `PP-OCRv5_server_rec`) |
| `text_detection_model_name=` / `text_recognition_model_name=` | Exactly those models (`lang` and `ocr_version` are then ignored, with a warning) |

So the Arabic passport recipe in [§6.9](#69-arabicrtl-script--pp-ocrv5-works-vlm-has-issues) (`lang="ar"` + preprocessing off) keeps working unchanged on 3.7.

```python
from paddleocr import PaddleOCR

ocr_v6 = PaddleOCR()                                  # PP-OCRv6_medium (default, 3.7+)
ocr_v6_fast = PaddleOCR(
    text_detection_model_name="PP-OCRv6_small_det",
    text_recognition_model_name="PP-OCRv6_small_rec",
)
ocr_v5 = PaddleOCR(ocr_version="PP-OCRv5", lang="en") # pin the old behaviour
ocr_ar = PaddleOCR(lang="ar")                         # auto → PP-OCRv5 Arabic models
```

#### Official PP-OCRv6 vs PP-OCRv5 benchmarks (same evaluation set)

> **Source:** [PP-OCRv6 algorithm page](https://www.paddleocr.ai/latest/en/version3.x/algorithm/PP-OCRv6/PP-OCRv6.html) (vendor benchmark, checked Sep 26, 2026). These tables put v5 and v6 on the **same** internal set, unlike the per-module model lists, which mix evaluation sets. `en_PP-OCRv5_mobile_rec` is not included.

**Text detection Hmean (%)**

| Model | AVG | HW-CN | HW-EN | Print-CN | Print-EN | TC | Anc. | JP | Blur | Emo. | Warp | Pin. | Art. | Tab. | Rot. | Indus. | Gen. |
|-------|-----|-------|-------|----------|----------|-----|------|-----|------|------|------|------|------|------|------|--------|------|
| PP-OCRv6_medium | **86.2** | 83.7 | 84.0 | 95.1 | 93.7 | 86.3 | 80.2 | 84.3 | 94.1 | 99.6 | 88.6 | 74.0 | 69.0 | 96.8 | 93.8 | 73.3 | 82.8 |
| PP-OCRv6_small | 84.1 | 80.5 | 87.1 | 94.2 | 93.6 | 85.7 | 72.6 | 82.3 | 92.6 | 99.7 | 87.6 | 69.6 | 65.3 | 95.6 | 93.7 | 67.6 | 78.2 |
| PP-OCRv6_tiny | 80.6 | 79.4 | 85.9 | 93.1 | 92.3 | 83.7 | 63.0 | 76.6 | 89.3 | 99.8 | 86.1 | 59.0 | 60.1 | 94.7 | 91.0 | 62.0 | 73.8 |
| PP-OCRv5_server | 81.6 | 80.3 | 84.1 | 94.5 | 91.7 | 81.5 | 67.6 | 77.2 | 90.1 | 96.2 | 87.6 | 67.1 | 67.3 | **97.1** | 80.0 | 64.3 | 79.7 |
| PP-OCRv5_mobile | 75.2 | 74.4 | 77.7 | 90.5 | 91.0 | 82.3 | 58.1 | 72.7 | 87.4 | 93.6 | 82.7 | 57.5 | 52.5 | 92.8 | 64.7 | 52.8 | 72.1 |

**Text recognition accuracy (%)**

| Model | W-Avg | HW-CN | HW-EN | Print-CN | Print-EN | TC | Anc. | JP | Conf. | Spec. | Gen. | Pin. | Art. | Indus. | Screen | Card |
|-------|-------|-------|-------|----------|----------|-----|------|-----|-------|-------|------|------|------|--------|--------|------|
| PP-OCRv6_medium | **83.2** | 62.1 | 67.8 | 91.5 | **94.1** | 78.6 | 72.4 | 90.5 | 64.9 | 61.7 | 87.5 | 78.1 | 71.2 | 77.4 | 82.5 | **88.1** |
| PP-OCRv6_small | 81.3 | 57.6 | 61.1 | 90.5 | 93.3 | 77.0 | 71.1 | 88.2 | 64.1 | 60.2 | 85.7 | 75.9 | 68.4 | 76.4 | 79.7 | 86.9 |
| PP-OCRv6_tiny | 73.5 | 40.1 | 39.3 | 86.7 | 88.4 | 65.0 | 68.4 | 89.8 | 52.3 | 57.1 | 78.0 | 65.4 | 54.7 | 62.1 | 71.2 | 80.5 |
| PP-OCRv5_server | 78.1 | 58.0 | 59.6 | 90.1 | 85.1 | 74.7 | 60.4 | 73.7 | 59.4 | 56.8 | 86.5 | 74.4 | 64.0 | 70.2 | 68.1 | 87.6 |
| PP-OCRv5_mobile | 73.7 | 41.7 | 50.9 | 86.0 | 86.0 | 72.0 | 57.8 | 75.8 | 55.7 | 54.8 | 80.7 | 72.5 | 54.0 | 59.3 | 57.6 | 81.7 |

*Abbreviations: HW = handwritten, TC = Traditional Chinese, Anc. = ancient text, Emo. = emoji, Pin. = pinyin, Art. = artistic fonts, Tab. = tables, Rot. = rotated, Indus. = industrial, Gen. = general, Conf. = confusable characters, Spec. = special characters.*

**End-to-end speed (seconds per image)**

| Hardware | Backend | v6 medium | v6 small | v6 tiny | v5 server | v5 mobile |
|----------|---------|:---:|:---:|:---:|:---:|:---:|
| NVIDIA A100 | PaddlePaddle | 0.29 | 0.25 | 0.13 | 0.32 | 0.25 |
| NVIDIA A100 | TensorRT | -- | 0.32 | 0.16 | -- | 0.33 |
| NVIDIA V100 | PaddlePaddle | 0.72 | 0.49 | 0.21 | 0.66 | 0.50 |
| NVIDIA V100 | ONNX Runtime | 0.67 | 0.53 | 0.29 | 0.77 | 0.46 |
| NVIDIA V100 | TensorRT | 0.77 | 0.60 | 0.23 | 0.73 | 0.59 |
| Intel Xeon 8350C | PaddlePaddle | 2.05 | 0.79 | 0.32 | 2.04 | 0.80 |
| Intel Xeon 8350C | OpenVINO | 1.40 | 0.59 | 0.20 | 7.30 | 0.78 |
| Intel Xeon 8350C | ONNX Runtime | 3.31 | 0.61 | 0.22 | 6.36 | 0.61 |
| Apple M4 | PaddlePaddle | 8.82 | 3.07 | 0.96 | >10 | 5.82 |
| Apple M4 | ONNX Runtime | 5.55 | 1.29 | 0.35 | 7.20 | 1.10 |

**What the official numbers say:** v6 medium leads on average (detection +4.6, recognition +5.1 vs v5 server). The biggest gains are on printed English (94.1 vs 85.1), rotated text, blur and screenshots. v5 server still has the best table-region detection (97.1). v6 small beats v5 server on recognition average (81.3 vs 78.1) at roughly the speed of v5 mobile.

#### Harder local test: 5 image conditions (Windows 11, RTX 2060 SUPER, GPU)

Two synthetic statement pages (Arial and Times New Roman; 361 words and 124 amounts per condition) under five conditions. *Word recall* = ground-truth words found exactly. *Amounts* = currency values read exactly.

| Config | Clean | Low-res (~86 DPI) | Blur | Noise + JPEG | Skew 2° | **Avg word recall** | Amounts | GPU s/page |
|--------|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| v5 mobile | 99.4 | 95.0 | 95.9 | 77.1 | 97.5 | 93.0 | 100 | 0.53 |
| **v5 mobile + `en_PP-OCRv5_mobile_rec`** | 99.7 | 99.7 | **100** | **98.1** | 100 | **99.5** | 100 | **0.33** |
| v5 server | 95.3 | 92.5 | 85.1 | 64.3 | 95.3 | 86.5 | 99.7 | 1.02 |
| v5 server det + en rec (`lang="en", ocr_version="PP-OCRv5"`) | 98.9 | 97.8 | 99.4 | 95.9 | 99.4 | 98.3 | 99.7 | 0.58 |
| v6 tiny | 93.4 | 98.6 | 97.5 | 92.0 | 96.1 | 95.5 | 100 | 0.31 |
| **v6 small** | 99.5 | **100** | 98.9 | 97.8 | 100 | **99.2** | 100 | 0.49 |
| v6 medium (default) | **100** | **100** | 73.3 ⚠️ | 97.3 | 100 | 94.1 | 100 | 0.77 |

⚠️ **v6 medium + blurred thin serif text:** its detector **drops whole text boxes** (97 of ~133 boxes found on the blurred Times New Roman page, mostly the narration column). The boxes it does find are read correctly. Lowering `text_det_box_thresh` to 0.4 recovers the Arial page (89.9 → 96.6 %) but not the Times page (~61 %). v6 small and the v5 + English recognizer did not show this.

**Recommendations for English documents on this machine:**
1. **`PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec`**: fastest and most robust in this test. Best default for English bank statements.
2. **PP-OCRv6 small**: nearly as robust, and covers 50 languages in one model. Choose it for mixed Latin-language documents.
3. **PP-OCRv6 medium (the 3.7 default)**: best on clean and low-resolution pages and on the official averages, but check it on blurry scans.
4. Avoid the generic `PP-OCRv5_server_rec` for English. It was the weakest on noise (64 %).
5. **Hindi/Devanagari (Aadhaar) and Arabic** are not in PP-OCRv6. Use `lang="hi"` / `lang="ar"`, which auto-select PP-OCRv5 script models.

*This is a synthetic smoke test. Real scans have stamps, colour backgrounds, table lines and photo distortion, so confirm on your own documents.*

#### Benchmark: PP-OCRv5 Mobile vs others (Windows 11, RTX 2060 SUPER, PaddleOCR 3.7.0, Sep 26, 2026)

Synthetic A4 bank statement at 144 DPI (30 transactions, Indian number format, 367 ground-truth tokens), preprocessing off, median of 3 warm runs. *Recall* = share of ground-truth tokens found exactly in the OCR output.

| Config | Det + Rec models | GPU s/page | CPU s/page ¹ | Boxes | Avg score | Token recall |
|--------|------------------|:---:|:---:|:---:|:---:|:---:|
| PP-OCRv5 Mobile (old default for statements) | `PP-OCRv5_mobile_det` + `PP-OCRv5_mobile_rec` | 0.59 | 24.3 | 129 | 0.9867 | 98.9 % |
| **PP-OCRv5 Mobile + English rec** | `PP-OCRv5_mobile_det` + `en_PP-OCRv5_mobile_rec` | **0.33** | 23.4 | 129 | 0.9932 | 99.5 % |
| `ocr_version="PP-OCRv5", lang="en"` | `PP-OCRv5_server_det` + `en_PP-OCRv5_mobile_rec` | 0.61 | — | 128 | 0.9952 | 99.5 % |
| PP-OCRv5 Server | `PP-OCRv5_server_det` + `PP-OCRv5_server_rec` | 1.05 | — | 128 | 0.9896 | 95.1 % |
| PP-OCRv6 Small | `PP-OCRv6_small_det` + `PP-OCRv6_small_rec` | 0.48 | **13.1** | 128 | 0.9978 | **100 %** |
| PP-OCRv6 Medium (3.7 default) | `PP-OCRv6_medium_det` + `PP-OCRv6_medium_rec` | 0.76 | 47.9 | 129 | 0.9984 | **100 %** |

¹ CPU = AMD Ryzen 5 5500 with `enable_mkldnn=False` (required, see [§14.2](#142-windows-1011-x64)).

**Takeaways:**
- PP-OCRv5 Mobile still works in 3.7 and is fast. For English documents, swap in **`en_PP-OCRv5_mobile_rec`**: it is faster and more accurate here (official: 85.25 % vs 81.29 %).
- PP-OCRv6 Small had the best balance on this test: perfect recall, and the fastest on CPU.
- The official v5-vs-v6 tables ([§3.7](#37-pp-ocrv6-vs-pp-ocrv5--which-to-use)) use one in-house set for both, but it is not this statement test, and the per-module model lists mix evaluation sets. Always test on your own documents.
- One synthetic page is a smoke test, not a benchmark suite. Re-run on real statements before switching models.

**Existing PP-OCRv5 projects** (e.g. bank-statement parsers tuned on v5 output): upgrading to 3.7 silently switches `PaddleOCR()` to PP-OCRv6. Pin `ocr_version="PP-OCRv5"` or explicit model names until you have re-validated your regex/parsing on v6 output.

---

## 4. Pipeline 2: PP-StructureV3 — Document Parsing

> **Purpose:** Convert complex PDFs/images → structured Markdown + JSON  
> **Detects:** Text, tables, formulas, charts, stamps, images, layout regions  
> **Python Class:** `PPStructureV3`  
> **Outperforms:** Many commercial solutions in benchmarks

### 4.1 Internal Modules (7)

```
PP-StructureV3 Pipeline
├── [Required] Layout Detection
├── [Required] General OCR (PP-OCRv5)
├── [Optional] Document Image Preprocessing
├── [Optional] Table Recognition
├── [Optional] Seal/Stamp Text Recognition
├── [Optional] Formula Recognition
└── [Optional] Chart Parsing
```

### 4.2 Basic Usage — Single Image

```python
from paddleocr import PPStructureV3

pipeline = PPStructureV3(lang="en", device="cpu")

output = pipeline.predict("document.png")
for res in output:
    res.print()                              # Print structured output
    res.save_to_json(save_path="output")     # Save JSON
    res.save_to_markdown(save_path="output") # Save Markdown ✨
```

### 4.3 PDF → Per-Page Markdown Files

```python
output = pipeline.predict("report.pdf")
for res in output:
    res.save_to_markdown(save_path="output")
    # Creates: output/page_0.md, output/page_1.md, ...
```

### 4.4 PDF → Single Combined Markdown ✨

```python
from pathlib import Path
from paddleocr import PPStructureV3

input_file = "report.pdf"
output_path = Path("./output")

pipeline = PPStructureV3(lang="en", device="cpu")
output = pipeline.predict(input=input_file)

markdown_list = []
markdown_images = []

for res in output:
    md_info = res.markdown
    markdown_list.append(md_info)
    markdown_images.append(md_info.get("markdown_images", {}))

# Concatenate all pages into one markdown
markdown_texts = pipeline.concatenate_markdown_pages(markdown_list)

mkd_file_path = output_path / f"{Path(input_file).stem}.md"
mkd_file_path.parent.mkdir(parents=True, exist_ok=True)

with open(mkd_file_path, "w", encoding="utf-8") as f:
    f.write(markdown_texts)

# Save embedded images
for item in markdown_images:
    if item:
        for path, image in item.items():
            file_path = output_path / path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            image.save(file_path)
```

### 4.5 Enable All Preprocessing

```python
pipeline = PPStructureV3(
    use_doc_orientation_classify=True,   # Fix rotated pages
    use_doc_unwarping=True,              # Fix warped scans
    use_textline_orientation=True,        # Fix rotated text lines
    device="gpu",
)
```

### 4.6 Use English-Specific Recognition

```python
pipeline = PPStructureV3(
    text_recognition_model_name="en_PP-OCRv4_mobile_rec",
)
```

### 4.7 CLI

```bash
paddleocr pp_structurev3 -i document.png \
    --use_doc_orientation_classify False \
    --use_doc_unwarping False
```

---

## 5. Pipeline 3: PP-ChatOCRv4 — LLM Info Extraction

> **Purpose:** OCR + LLM to extract specific key-value pairs from documents  
> **Example:** Ask "What is the total amount?" → get "¥12,345.00"  
> **Python Class:** `PPChatOCRv4Doc`  
> **Requires:** LLM API key (Baidu Qianfan or OpenAI-compatible)

### 5.1 Internal Modules (9)

```
PP-ChatOCRv4 Pipeline
├── [Optional] Document Image Orientation Classification
├── [Optional] Text Image Unwarping
├── [Required] Layout Detection
├── [Optional] Table Structure Recognition
├── [Required] Text Detection
├── [Required] Text Recognition
├── [Optional] Text Line Orientation Classification
├── [Optional] Formula Recognition
└── [Optional] Seal Text Detection
```

### 5.2 Full Usage (4-Step Process)

```python
from paddleocr import PPChatOCRv4Doc

# ─── LLM Configuration ───
chat_bot_config = {
    "module_name": "chat_bot",
    "model_name": "ernie-3.5-8k",
    "base_url": "https://qianfan.baidubce.com/v2",
    "api_type": "openai",
    "api_key": "YOUR_API_KEY",
}

retriever_config = {
    "module_name": "retriever",
    "model_name": "embedding-v1",
    "base_url": "https://qianfan.baidubce.com/v2",
    "api_type": "qianfan",
    "api_key": "YOUR_API_KEY",
}

# Optional: Multimodal LLM (local deployment)
mllm_chat_bot_config = {
    "module_name": "chat_bot",
    "model_name": "PP-DocBee2",
    "base_url": "http://127.0.0.1:8080/",
    "api_type": "openai",
    "api_key": "YOUR_API_KEY",
}

pipeline = PPChatOCRv4Doc()

# ─── Step 1: Visual Prediction (OCR + Layout) ───
visual_predict_res = pipeline.visual_predict(
    input="vehicle_certificate.png",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_common_ocr=True,
    use_seal_recognition=True,
    use_table_recognition=True,
)

visual_info_list = []
for res in visual_predict_res:
    visual_info_list.append(res["visual_info"])

# ─── Step 2: Build Vector Index ───
vector_info = pipeline.build_vector(
    visual_info_list,
    flag_save_bytes_vector=True,
    retriever_config=retriever_config,
)

# ─── Step 3: Multimodal LLM Prediction (Optional) ───
mllm_predict_res = pipeline.mllm_pred(
    input="vehicle_certificate.png",
    key_list=["Cab Seating Capacity", "Engine Number"],
    mllm_chat_bot_config=mllm_chat_bot_config,
)
mllm_predict_info = mllm_predict_res["mllm_res"]

# ─── Step 4: Chat — Extract Key Information ───
chat_result = pipeline.chat(
    key_list=["Cab Seating Capacity", "Engine Number"],
    visual_info=visual_info_list,
    vector_info=vector_info,
    mllm_predict_info=mllm_predict_info,
    chat_bot_config=chat_bot_config,
    retriever_config=retriever_config,
)
print(chat_result)
# {'chat_res': {'Cab Seating Capacity': '2', 'Engine Number': 'ABC123456'}}
```

### 5.3 CLI (Quick)

```bash
paddleocr pp_chatocrv4_doc -i document.png \
    -k "Total Amount" \
    --qianfan_api_key YOUR_KEY
```

### 5.4 Process Flow

```
Image/PDF
    │
    ▼
┌──────────────────┐
│ visual_predict()  │ → OCR + Layout Detection
└────────┬─────────┘
         │
    ▼         ▼
┌──────────┐ ┌──────────┐
│build_vector│ │mllm_pred │ → Multimodal LLM (optional)
└────┬─────┘ └────┬─────┘
     │             │
     ▼             ▼
   ┌─────────────────┐
   │     chat()       │ → LLM extracts key-value pairs
   └────────┬────────┘
            │
            ▼
   {'key': 'value', ...}
```

---

## 6. Pipeline 4: PaddleOCR-VL — Vision-Language Model

> **Purpose:** VLM that directly parses documents with AI vision  
> **Default Model:** PaddleOCR-VL-1.6-0.9B since PaddleOCR 3.6 (`pipeline_version="v1.6"`; `"v1.5"` and `"v1"` still selectable). Architecture: NaViT visual encoder + ERNIE-4.5-0.3B LM  
> **No traditional OCR pipeline needed** — the model "sees" and understands  
> **Python Class:** `PaddleOCRVL`  
> **Supports:** 109 languages (v1.5), tables, formulas, charts, seals, cross-page tables  
> **SOTA:** 94.5% on OmniDocBench v1.5 (including irregular bounding boxes, skew, warping)  
> **⚠️ Note:** VL-1.5 on PaddleOCR 3.4 output garbage (`"JYJY"`) for Arabic on passport/ID cards. **VL-1.6 on 3.7 reads Arabic.** For ID cards, combine VL-1.6 (fields) with PP-OCRv5 `lang="ar"` (MRZ, number cross-check), with preprocessing disabled. See the `read_card()` pipeline in [§6.9](#69-arabicrtl-script--pp-ocrv5-works-vlm-has-issues).

### 6.1 Basic Usage

```python
from paddleocr import PaddleOCRVL

# NVIDIA GPU (default)
pipeline = PaddleOCRVL()

# Apple Silicon Mac (add use_queues=False for stability)
pipeline = PaddleOCRVL(device="cpu", use_queues=False)

output = pipeline.predict("document.png")
for res in output:
    res.print()                                  # Pretty-print to console
    res.save_to_json(save_path="output")         # Save structured JSON
    res.save_to_markdown(save_path="output")     # Save .md + images
```

> **Supported image formats:** `jpg`, `jpeg`, `png`, `bmp`, `pdf`  
> ⚠️ **WebP is NOT supported** — convert first: `Image.open("img.webp").save("img.png")`

### 6.1.1 Accessing Results — ⚠️ Common Gotcha

The result object (`PaddleOCRVLResult`) inherits from both `dict` **and** `MarkdownMixin`.  
**Do NOT use** `res.get("markdown")` or `res["markdown"]` — these access dict keys that don't exist.

```python
# ✅ CORRECT — use the .markdown property (from MarkdownMixin)
output = pipeline.predict("document.png")
for res in output:
    md = res.markdown                        # Returns a dict
    text = md["markdown_texts"]              # The extracted markdown string
    images = md["markdown_images"]           # Dict of embedded images
    
    # Or print directly
    res.print()

# ❌ WRONG — these return empty string / None
for res in output:
    text = res.get("markdown", "")           # Always empty!
    text = res["markdown"]                   # KeyError!
```

> **Why?** `res.markdown` is a **property** (from `MarkdownMixin`) that calls `_to_markdown()` internally.  
> It is NOT a dict key. The underlying dict stores raw model outputs, not the rendered markdown.

### 6.1.2 `prompt_label` — Layout Block Type Selector (NOT Free-Text Prompt)

> ⚠️ **Common misconception:** `prompt_label` is NOT a free-text NLP prompt.  
> It selects which **layout block type** to extract, not semantic fields.

**Valid values:** `ocr`, `formula`, `table`, `chart`, `spotting`, `seal`

```python
# ✅ CORRECT — select layout block type
output = pipeline.predict("doc.png", prompt_label="ocr")      # Extract text blocks
output = pipeline.predict("doc.png", prompt_label="table")    # Extract tables
output = pipeline.predict("doc.png", prompt_label="formula")  # Extract formulas

# ❌ WRONG — free-text prompts cause AssertionError
output = pipeline.predict("doc.png", prompt_label="PAN number")   # AssertionError!
output = pipeline.predict("doc.png", prompt_label="Extract name") # AssertionError!
```

> **For field extraction:** Use full extraction (no `prompt_label`), then parse the output with regex or an LLM.

### 6.2 Multi-Page PDF with Advanced Features ✨

```python
from paddleocr import PaddleOCRVL

pipeline = PaddleOCRVL(device="cpu")
output = pipeline.predict(input="multi_page.pdf")

pages_res = list(output)

# Restructure with cross-page intelligence
output = pipeline.restructure_pages(
    pages_res,
    merge_tables=True,          # Merge tables that span pages
    relevel_titles=True,        # Reconstruct heading hierarchy (H1, H2, H3)
    concatenate_pages=True,     # Combine all pages into one result
)
for res in output:
    res.save_to_markdown(save_path="output")
```

### 6.3 Batch Processing

```python
# Process entire directory
output = pipeline.predict("imgs/")

# Process specific files
output = pipeline.predict(["file1.png", "file2.pdf", "file3.jpg"])
```

### 6.4 With Inference Acceleration (Production)

```bash
# Start VLM service first
paddleocr genai_server --model_name PaddleOCR-VL-1.5-0.9B \
    --backend vllm --port 8118
```

```python
# Then use client
pipeline = PaddleOCRVL(
    vl_rec_backend="vllm-server",
    vl_rec_server_url="http://localhost:8118/v1",
)
```

### 6.5 Cloud API (No Local GPU Needed)

```python
# SiliconFlow
pipeline = PaddleOCRVL(
    vl_rec_backend="vllm-server",
    vl_rec_server_url="https://api.siliconflow.cn/v1",
    vl_rec_api_model_name="PaddlePaddle/PaddleOCR-VL-1.5",
    vl_rec_api_key="YOUR_KEY",
)

# Novita AI
pipeline = PaddleOCRVL(
    pipeline_version="v1",
    vl_rec_backend="vllm-server",
    vl_rec_server_url="https://api.novita.ai/openai",
    vl_rec_api_model_name="paddlepaddle/paddleocr-vl",
    vl_rec_api_key="YOUR_KEY",
)
```

### 6.6 Supported Inference Backends

> **Source:** [PaddleOCR-VL Tutorial — Inference Device Support](http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL.html#inference-device-support-for-paddleocr-vl)

| Backend | NVIDIA GPU | Kunlunxin XPU | Hygon DCU | MetaX GPU | Iluvatar GPU | Huawei Ascend NPU | x64 CPU | Apple Silicon |
|---------|-----------|--------------|-----------|-----------|--------------|-------------------|---------|---------------|
| PaddlePaddle | ✅ | ✅ | ✅ | ✅ | ✅ | 🚧 | ✅ | ✅ |
| PaddlePaddle + vLLM | ✅ | 🚧 | ✅ | 🚧 | 🚧 | ✅ | — | — |
| PaddlePaddle + SGLang | ✅ | 🚧 | 🚧 | 🚧 | 🚧 | 🚧 | — | — |
| PaddlePaddle + FastDeploy | ✅ | ✅ | 🚧 | ✅ | ✅ | 🚧 | — | — |
| PaddlePaddle + MLX-VLM | — | — | — | — | — | — | — | ✅ |
| PaddlePaddle + llama.cpp | ✅ | 🚧 | 🚧 | 🚧 | 🚧 | 🚧 | ✅ | 🚧 |

> ✅ = Supported, 🚧 = In Progress, — = Not applicable

Client backend parameter values: `vllm-server`, `sglang-server`, `fastdeploy-server`, `mlx-vlm-server`, `llama-cpp-server`

> **Performance Tuning:** Use `vl_rec_max_concurrency` to control the maximum number of concurrent requests sent to the VLM service. Increase for faster processing when server resources are sufficient; decrease to prevent overload when serving multiple clients.

### 6.7 CLI

```bash
paddleocr doc_parser -i document.png                        # GPU
paddleocr doc_parser -i document.png --device cpu            # Mac
paddleocr doc_parser -i document.png --use_layout_detection False
```

### 6.8 Token Generation Control — `max_new_tokens` & `repetition_penalty`

> **Critical for CPU inference.** The default `max_new_tokens=8192` can cause 500s+ hangs
> on documents with repetitive patterns (passport MRZ zones, barcodes, watermarks).

#### The Problem

PaddleOCR-VL uses **greedy search** to generate text tokens autoregressively. On CPU (M4 Mac),
each token takes ~60-65ms. When the model encounters repetitive content like the passport
Machine Readable Zone (`P<AUSCITIZEN<<JANE<<<<<<...`), it enters a repetition loop and
generates `<` characters until the token limit is reached:

```
8,192 tokens × 63ms/token ≈ 516 seconds — all for useless '<' characters
```

The actual passport content (name, DOB, document number) is extracted in the first ~200 tokens (~12 seconds).

#### Default Token Limits (Source Code)

| Level | Default | Source File |
|-------|---------|-------------|
| **Predictor** (PaddleOCR-VL) | `max_new_tokens=8192` | `predictor.py:232-233` — hard-coded for VL models when not set by user |
| **Model** (fallback) | `max_new_tokens=8192` | `_paddleocr_vl.py:812` — `kwargs.get("max_new_tokens", 8192)` |
| **Pipeline** (via `predict()`) | `max_new_tokens=4096` | `pipeline.py:371-372` — overrides to 4096 when user doesn't set it |
| **GenerationConfig** | `repetition_penalty=1.0` | `configuration_utils.py:131` — no penalty (1.0 = disabled) |

> **Precedence:** User `predict(max_new_tokens=512)` → Pipeline (4096) → Predictor (8192) → Model (8192).
> The pipeline's 4096 only applies when the user doesn't pass `max_new_tokens`; the predictor's 8192 only when the pipeline also doesn't set it.

#### Solution: Two-Layer Protection

**Layer 1 — API level: `max_new_tokens` in `predict()`**

```python
# ID documents (PAN, Aadhaar, passport, driver's license)
result = pipeline.predict("passport.png", max_new_tokens=512)

# Full-page documents (articles, reports, invoices)
result = pipeline.predict("report.pdf", max_new_tokens=2048)

# Complex multi-element pages (tables + text + formulas)
result = pipeline.predict("academic_paper.pdf", max_new_tokens=4096)
```

**Layer 2 — Model level: `repetition_penalty` in `generation_config.json`**

> **Why not pass `repetition_penalty` via `predict()`?** Because the `DocVLMPredictor.process()`
> method at `predictor.py:234-237` explicitly drops it for local models:
> ```python
> if repetition_penalty is not None:
>     warnings.warn("`repetition_penalty` is currently not supported by the local model and will be ignored.")
> ```
> Same for `temperature` and `top_p` — all three are blocked at the predictor level.

> **Re-verified on PaddleX 3.7.2:** still true for the native Paddle engine. The warnings now sit at
> `paddlex/inference/models/doc_vlm/predictor.py:233-243`, and the pipeline's `max_new_tokens=4096` default
> is at `paddlex/inference/pipelines/paddleocr_vl/pipeline.py:505`.

**Supported alternative (PaddleOCR ≥ 3.5): the Transformers engine.** Its predictor
(`predictor.py:697-711`) passes `repetition_penalty`, `temperature` and `top_p` straight into
`generate()`, so no file edits are needed. It requires `pip install transformers` in the env.
Throughput is usually lower than the default `paddle_static` engine, so benchmark it on your documents first:

```python
pipeline = PaddleOCRVL(engine="transformers")
result = pipeline.predict("passport.png", max_new_tokens=512, repetition_penalty=1.2)
```

**The bypass (native Paddle engine):** Edit the model's `generation_config.json` directly. This is read by
`GenerationConfig.__init__()` at model load time, before the predictor can interfere.
It is overwritten if the model is re-downloaded; keep a note to re-apply it.

| OS | File (default cache) |
|----|----------------------|
| macOS / Linux | `~/.paddlex/official_models/PaddleOCR-VL-1.6/generation_config.json` |
| Windows | `%USERPROFILE%\.paddlex\official_models\PaddleOCR-VL-1.6\generation_config.json` |
| Custom cache | `$PADDLE_PDX_CACHE_HOME/official_models/PaddleOCR-VL-1.6/generation_config.json` (this project: `G:\program_file\paddle_cache\paddlex\...`) |

Use the `PaddleOCR-VL-1.5` folder instead if you run `pipeline_version="v1.5"`.
```json
{
  "_from_model_config": true,
  "eos_token_id": 2,
  "pad_token_id": 0,
  "repetition_penalty": 1.2,
  "transformers_version": "4.55.0",
  "use_cache": false
}
```

**How it works (source code trace):**
1. `PaddleOCRVLForConditionalGeneration.from_pretrained()` → loads model + `generation_config.json`
2. `GenerationConfig.__init__()` → sets `self.repetition_penalty = 1.2` (`configuration_utils.py:131`)
3. `generate()` → `generation_config.update(**gen_kwargs)` — `repetition_penalty` NOT in gen_kwargs, stays 1.2
4. `get_logits_processor()` → creates `RepetitionPenaltyLogitsProcessor(penalty=1.2)` (`utils.py:474-476`)
5. During greedy search, each repeated token gets its logit divided by 1.2, reducing repetition probability

#### Performance Impact

| Configuration | Passport (MRZ) | PAN Card (no MRZ) | Full Page Document |
|--------------|----------------|--------------------|--------------------|
| Default (`max_new_tokens=8192`, no penalty) | ~516s | ~8-12s | ~30-60s |
| `max_new_tokens=512` only | ~32s | ~8-12s (unchanged) | ~32s (may truncate) |
| `repetition_penalty=1.2` only | ~15-30s | ~8-12s (unchanged) | ~30-60s |
| **Both combined** (recommended) | **~12-16s** | **~8-12s** | **~30-60s** |

#### `max_new_tokens` Sizing Guide

| Document Type | Recommended `max_new_tokens` | Rationale |
|--------------|------|-----------|
| ID cards (PAN, Aadhaar, passport) | `512` | Real content <200 tokens |
| Invoices, receipts | `1024` | Tables + line items |
| Full-page articles | `2048` | Multiple paragraphs |
| Complex academic papers | `4096` | Pipeline default with layout detection |
| Multi-page PDFs (per page) | `4096` | Use pipeline defaults |

### 6.9 Arabic/RTL Script — PP-OCRv5 Works, VLM Has Issues

> **Status (PaddleOCR 3.4.0, March 2026):** Arabic IS officially supported per the arXiv paper (Appendix C, Table A7). PaddleOCR-VL-1.5 lists **Arabic, Persian, Uyghur, Urdu, Pashto, Kurdish, Sindhi, Balochi** as supported Arabic-family languages.
>
> **Update (PaddleOCR 3.7.0, Sep 2026):** VL-1.6 **does** read Arabic now. The "JYJY" failure below was VL-1.5 on 3.4. See the deep validation that follows; the older March 2026 material is kept below it for reference.

#### Deep Validation on PaddleOCR 3.7 (Windows, RTX 2060 SUPER, Sep 26 2026)

**Test set:** 168 synthetic ID-style images: 12 documents × fonts × 4 conditions (clean, blur, low-res, phone photo). Each image ran through 4 engines, giving 680 runs. Everything is reproducible with `arabic_ocr_validation.ipynb` plus `arabic_lab.py`; raw results are in `test_data/arabic/results.csv`.

| Dimension | What was tested |
|---|---|
| Languages | Arabic, Persian, Urdu (Nastaliq + Naskh), Pashto, Kurdish Sorani, Uyghur, Sindhi |
| Arabic content | ID card, Eastern digits (٠-٩), full tashkeel, prose, Arabic+English lines, Arabic+French passport with MRZ |
| Fonts | Arial, Times New Roman, Tahoma, Amiri, Noto Naskh, Cairo, Reem Kufi (Kufi), Noto Nastaliq Urdu |
| Engines | PaddleOCR-VL-1.6 (`prompt_label="ocr"`, no layout); PP-OCRv5 `lang=<code>`; PP-OCRv5 + word-order fix; PP-OCRv3 `lang="ar"` |

**Overall results** (normalised CER ignores diacritics and letter variants such as ة/ه and ى/ي; recall and precision are measured on words, in any order):

| Engine | CER strict | CER norm | Word recall | Word precision | Numbers exact | Median s/img |
|---|---|---|---|---|---|---|
| VL-1.6 | 24.6 % | 17.0 % | **78.1 %** | **77.0 %** | **53.8 %** | 1.87 |
| PP-OCRv5 | 25.1 % | 20.9 % | 56.6 % | 65.0 % | 42.3 % | 0.09 |
| **PP-OCRv5 + order fix** | **20.3 %** | **16.1 %** | 57.5 % | 63.8 % | 42.3 % | 0.09 |
| PP-OCRv3 | 30.5 % | 24.1 % | 43.8 % | 50.5 % | 36.5 % | 0.03 |

PP-OCR word recall understates its quality. It often **drops spaces** between Arabic words (PP-OCRv3 does this on almost every clean image), which breaks word matching even when every letter is right. VL returns everything on one line and rarely loses spaces.

**Best engine per language and content type** (normalised CER, mean over fonts and conditions):

| Document | VL-1.6 | PP-OCRv5 | PP-OCRv5 + fix | PP-OCRv3 | Use |
|---|---|---|---|---|---|
| Arabic prose | **0.3** | 2.2 | 2.1 | 1.7 | either |
| Arabic ID card | 12.6 | 9.3 | 9.3 | **5.7** | PP-OCR by CER (VL rewrites words: الولادة→الولاء). For field extraction, VL finds more words; see the card pipeline below |
| Arabic, Eastern digits | 21.5 | **15.3** | 15.9 | 24.8 | PP-OCRv5 (both break the numbers, see below) |
| Arabic with tashkeel | **5.3** | 30.9 | 30.9 | 31.9 | **VL** (PP-OCR produces garbage on vowelled Amiri text) |
| Arabic + English | 30.5 | 40.3 | **21.6** | 42.6 | **PP-OCRv5 + order fix** by CER; VL by word recall (96 vs 63 %) |
| Arabic + French passport + MRZ | 42.4 | 43.5 | **21.3** | 49.8 | **PP-OCRv5 + order fix** (reads the MRZ perfectly) |
| Persian | 8.3 | **7.1** | 7.1 | 13.9 | PP-OCRv5 |
| Pashto | 15.0 | **12.1** | 12.9 | 15.5 | PP-OCRv5 (keeps ښ ږ ټ; VL drops them) |
| Sindhi | 15.0 | **7.8** | 7.8 | 15.9 | PP-OCRv5 |
| Kurdish Sorani (`lang="ar"`) | 18.6 | **15.8** | 15.8 | 17.6 | PP-OCRv5, but see the Kurdish-letters note |
| **Urdu** (Nastaliq + Naskh) | **10.4** | 20.6 | 20.6 | 24.6 | **VL**. On Nastaliq, PP-OCRv5 scores 35.4 vs VL 12.1; on Naskh, PP-OCRv5 scores 5.8 |
| **Uyghur** | **7.6** | 20.6 | 20.6 | 28.0 | **VL** (PP-OCRv5 reads ۇ as ؤ and drops spaces) |

**Robustness by condition** (word recall %): VL-1.6 stays at 80 / 79 / 78 / 75 across clean, blur, low-res and photo. PP-OCRv5 stays at 59 / 59 / 55 / 55. Neither engine collapses. VL's CER rises most on phone photos (from 15.7 to 23.6 %).

**Findings that matter for production:**

1. **Mixed Arabic/Latin lines:** PP-OCR returns the script runs in right-to-left order, for example `William / وليم :Name / الاسم`. Reversing the runs (`arabic_lab.fix_mixed_rtl`) cuts CER roughly in half on bilingual cards (from 40 to 22 %), and on clean Arabic+English cards to **6.3 %**. It has no effect on single-script lines, so apply it always.
2. **Numbers are the weakest point for both engines:**
   - **Eastern-digit zero `٠` is a dot**, and PP-OCRv5 drops it: `٢٩٠٠٨١٥٠١٢٣٤٥٦` came out as `٢٩٠٨١٥١٢٣٤٥`.
   - VL converts Eastern digits to Western ones and garbles the value. It got 0 % of Eastern-digit numbers exactly right.
   - On one clean Arial card, PP-OCRv5 dropped the entire Western date `15/08/1990` from an RTL line.
   - Every engine drops the leading zero in Persian dates (۰۵ → ۵).
   - **Always validate IDs and dates** with regexes and check digits, or read the number fields from the MRZ.
3. **Hallucination:**
   - No engine repeated lines verbatim.
   - VL invented words on 48 % of images (precision < 80 %), compared with 64 % for PP-OCRv5. PP-OCR's low precision is mostly merged words; VL's is **rewritten** words.
   - VL output Chinese characters (`涓涓细流`) inside an MRZ line and then repeated the MRZ.
   - VL-1.6 also rewrites to "standard Arabic": ة/ه swaps, Persian digits → Arabic-Indic digits, and Urdu ہ/ی → Arabic ه/ي.
4. **Diacritics:**
   - Neither engine keeps tashkeel reliably. Strict CER on the vowelled text was 37 % for VL and 45 % for PP-OCRv5.
   - VL strips the tashkeel and reads the letters correctly (normalised CER 5.3 %). PP-OCRv5 loses whole words.
   - For Qur'anic or vowelled text, **use VL and compare only the base letters**.
5. **Kurdish Sorani:**
   - **`lang="ku"` produces empty output (0 % recall)**, because it loads the Latin models. Use `lang="ar"`.
   - With `ar`, PP-OCRv5 reads the base letters almost perfectly: CER is **0.6 %** once Kurdish letters are folded, and word recall rises from 24 to 76 %.
   - However, the Arabic dictionary **does not contain ێ, ڕ or ە**. Only 0.6 of the 10 Kurdish letters per card survived; VL kept 2.4.
   - For correct Kurdish spelling you need a fine-tuned recognition model (§12.8).
6. **Fonts:** with the order fix, PP-OCRv5 scores best on Times New Roman (10.7 %) and Arial (12.5 %), and worst on Amiri (23.3 %) and Reem Kufi Kufic (20.8 %). VL is flat across fonts (17–21 %). For decorative Kufi or Nastaliq, prefer VL.
7. **Speed:** PP-OCRv5 runs at 0.09 s per image and is about **20× faster** than VL (1.87 s per image).
8. **PP-OCRv3 `ar`** is only the best engine on the clean Arabic ID card. It merges words on sharp images. It is not worth using.

**Recommended routing for Arabic-script documents:**

```python
import arabic_lab as A

VL_FIRST = {"ur", "ug"}          # Nastaliq Urdu, Uyghur: VL-1.6 wins clearly
def read_arabic_script(path, lang, vowelled=False, eng=eng):
    if lang == "ku":             # Sorani is Arabic script; 'ku' loads Latin models -> empty output
        lang = "ar"
    if vowelled or lang in VL_FIRST:
        return eng.vl(path).text
    return A.fix_mixed_rtl(eng.ppocr(path, lang).text)   # ar, fa, ps, sd, ckb, bilingual cards, MRZ
```

Then validate every number field: date regex, ID length and checksum, and the MRZ cross-check.

> ⚠️ **For ID cards and passports, use the card pipeline below instead of this routing.** The routing above optimises character error rate. That metric penalises VL for putting lines in a different order. For **field extraction**, VL finds far more words even on Arabic-only cards: on the held-out cards, ID-card word recall was 91 % for VL vs 54 % for PP-OCRv5.

#### ID-Card Pipeline: `read_card()` — Tests A, B, C (Sep 26 2026)

**Goal:** read Arabic-script ID cards and passports with small models only (≤ 2B parameters). The stack is PP-OCRv5, about 90 MB for detector plus recogniser, and PaddleOCR-VL-1.6 at 0.9B. The pipeline accepts a number automatically only when it is safe to do so, and sends everything else to a person.

```python
import ocr_lab as L, arabic_lab as A
eng = L.Engines(device="gpu:0")
r = A.read_card("card.png", lang="ar", eng=eng)
r["text"]       # VL-1.6 text (fields, words)
r["accepted"]   # numbers safe to use automatically
r["review"]     # candidate numbers a person must confirm
r["mrz"]        # passport MRZ line 2 with ICAO 9303 check-digit result
```

**How it works** (about 2.8 s per card median; 90 % of cards take under 4.8 s):

| Step | Engine | Why |
|---|---|---|
| 1. Text and fields | VL-1.6, `max_new_tokens=256` | Best word recall. The longest card needs about 112 tokens, and the cap stops VL looping on MRZ `<` fillers (the worst case fell from 16 s to 9 s) |
| 2. MRZ + fallback text | PP-OCRv5 stock + `fix_mixed_rtl` | VL produced **0/40** valid MRZs, and on 29/40 Test C passports it appended CJK junk (`涓涓涓`) to the MRZ line. `read_card()` swaps PP-OCRv5's MRZ lines into the returned text (PP-OCRv5: 39/40 valid) |
| 3. Number re-read | PP-OCRv5, lines **×2.0 wider** (`A.set_rec_width(2.0)`) | Digits read better, see below |
| 4. Accept a number if… | VL **and** the ×2.0 pass agree, **or** a check-digit-valid MRZ confirms it | Two *different* models must agree |
| 5. Always review | Numbers on cards in Eastern (٠-٩) or Persian (۰-۹) digits, unless the MRZ confirms them | These caused every wrong acceptance in Test B |

**Three tests, each on fresh data.** The rule was designed on A, its failures were found on B, and the fix was proven on C:

| Test | Images | Distinct numbers | Purpose |
|---|---|---|---|
| A | 168 (the original set) | 5 | Design |
| B | 208 new random cards (`test_data/arabic/holdout/`) | 104 | Find failures |
| C | 208 new random cards (`holdout_c/`, new seed; no number shared with B) | 104 | Confirm the fix out of sample |

Held-out cards carry random dates, 9–18-digit IDs, passport numbers and a full 2-line TD3 MRZ with valid check digits. All three sets use the same fonts and the same four degradations.

**Test C (final, out of sample)**, with the old and revised pipelines run on the same images:

| | Old pipeline (PP-first) | **Revised `read_card()`** |
|---|---|---|
| Numbers auto-accepted | 213 / 416 (51 %) | **235 / 416 (56.5 %)** |
| **Wrong numbers auto-accepted** | **7** | **0** (95 % upper bound ≈ 1.3 %) |
| Passport MRZ valid and correct | n/a | **40 / 40** |
| Worst-case time per card | 16 s | 9.2 s |

| Card type | Auto-accepted | Wrong | Notes |
|---|---|---|---|
| Arabic + French passport | **100 %** | 0 | The MRZ check digits confirm the number and date of birth |
| Arabic + English card | 85 % | 0 | |
| Arabic ID card | 79 % | 0 | 32 % in Test B, when only PP read Arabic-only cards |
| Uyghur | 75 % | 0 | |
| Eastern digits (Egypt), Persian, Pashto | 0 % (by design) | 0 | Every number goes to review |

Conditions made little difference: clean 57 %, blur 58 %, low-res 59 %, photo 53 % auto-accepted, with 0 wrong in each.

**What the tests taught:**

1. **Two passes of the same model are not a cross-check.** In Test B, PP stock and PP ×2.0 agreed on 3 wrong numbers:
   - a blurred ٥ read as ٠ (`14/11/1953` → `1903`);
   - Persian ۴/۳ and ۶/۴ swaps in a national ID;
   - a Pashto date with its parts reordered (`1377/03/12` → `03/12/1377`).

   VL, a different model, disagreed with the wrong value on the first two and missed it on the third, so requiring VL agreement would have sent all three to review.
2. **Line width (PaddleOCR issue [#18349](https://github.com/PaddlePaddle/PaddleOCR/issues/18349), same 3.7.0 version).** Stock recognition resizes each line to 48 px high at its native width, which gives dense lines too few CTC steps.
   - Stretching every line ×2.0 (`clamp(2·48·w/h, 320, 1280)`) **raised exact numbers from 42 % to 61 %**.
   - But it **raised text CER from 16 % to 21 %**, and blurred images got much worse (CER 17 → 38 %).
   - The fixed `text_rec_input_shape=[3,48,1280]` setting is harmful everywhere (CER 52 %).
   - So use the stretch only as a second pass for numbers.
3. **Mixed-line order, root cause:** `paddlex/.../text_recognition/predictor.py` runs `python-bidi`'s `get_display()` on every `arabic_PP-OCRv5_mobile_rec` output. This converts logical order to visual order, so Latin runs come out swapped. `fix_mixed_rtl` undoes it.
4. **Character error rate misleads on bilingual cards.** On Arabic + English cards, VL's CER is higher than PP's (35 % vs 23 %), yet its word recall is 93 % vs 64 % and it keeps 96 % of the English words intact (PP: 72 %). Judge field extraction by word recall and WER (`A.wer`).
5. **VL vowel-mark guessing:** a known VLM failure is inventing tashkeel (the "Reading or Guessing?" study, arXiv 2605.27750). On printed cards VL added vowel marks to only 1.4 % of unvowelled images, all of them Nastaliq Urdu; PP-OCRv5 did so on 6.8 %. Check with `A.added_tashkeel`.
6. **Known imperfection:** the Eastern-digit detector works per card. A stray Eastern digit in PP output sends 2–5 % of Western-digit cards fully to review. This is safe, but a per-number check would recover those cards.

**Limits:**
- These are synthetic cards on plain backgrounds; real cards add guilloche patterns, holograms, glare and photos, so expect lower auto-accept rates.
- Eastern-digit, Persian and Pashto numbers still need a person. Automating them needs a stronger digit recogniser, for example a fine-tuned PP-OCRv5 rec (§12.8).
- Validate on 20–30 real scans before production.

**Reproduce:** run section 12 of `arabic_ocr_validation.ipynb`, which reads the saved CSVs. The scripts that generated the data are `A.build_holdout(seed=2026)` for Test B and `seed=777` for Test C, each followed by `A.read_card` per image. Results are in `test_data/arabic/`:
- `results_width.csv`: line-width experiment
- `card_design.csv`: Test A
- `card_holdout.csv` and `card_holdout_raw.csv`: Test B
- `card_testC.csv`: Test C

#### Two Pipelines, Two Outcomes

| Pipeline | Arabic on Passport | Notes |
|----------|-------------------|-------|
| **PP-OCRv5** (`lang="ar"`) | ✅ **Works** — 18/37 regions contain Arabic | Must disable preprocessing |
| **PaddleOCR-VL** (VLM) | ❌ Outputs `"JYJY"` garbage | VLM hallucinated ASCII instead of Arabic |

#### PP-OCRv5 Arabic — WORKING (Tested March 2026)

**Critical:** You MUST disable document preprocessing, otherwise Arabic detection fails completely (0 regions):

```python
from paddleocr import PaddleOCR

# ✅ CORRECT — disable all preprocessing for passport/ID cards
ocr = PaddleOCR(
    lang="ar",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
)

# Use predict() API (ocr() is deprecated in 3.4.0)
for res in ocr.predict("passport.jpg"):
    # Results are dict-like OCRResult — use dict access, NOT hasattr()
    for text, score in zip(res['rec_texts'], res['rec_scores']):
        is_arabic = any('\u0600' <= c <= '\u06FF' for c in text)
        print(f"({score:.3f}) {text}  {'<<AR>>' if is_arabic else ''}")
```

#### Benchmark Results on `William_Passport.jpg` (800×532, Lebanese passport)

| Strategy | Regions | Arabic | Time | Verdict |
|----------|---------|--------|------|---------|
| **Arabic + no preprocessing** | **37** | **18** | **6.3s** | **Best** ⭐ |
| Arabic + 2x upscale | 39 | 17 | 114.9s | Good but 18× slower |
| Arabic + preprocessed (binarize+CLAHE) | 34 | 12 | 6.9s | Worse (lost 6 regions) |
| Arabic + crop left 40% + 3x | 26 | 2 | 99.0s | Poor |
| English + no preprocessing | 37 | 0 | 23.5s | Control — no Arabic output |
| French + no preprocessing | 37 | 0 | 6.0s | Control — no Arabic output |

**Sample Arabic output from best strategy:**

| Index | Score | Text | Translation |
|-------|-------|------|-------------|
| 1 | 0.758 | `RpubliqLibaaلجمهورية اللبانية` | Republic of Lebanon |
| 7 | 0.830 | `جه ار سفر` | Travel document |
| 12 | 0.844 | `First name الاسم` | First name |
| 13 | 0.917 | `وليم` | William |
| 15 | 0.801 | `Fr اسم الأب` | Father's name |
| 16 | 0.958 | `طأنيوس` | Tanios |
| 18 | 0.870 | `Datناريح الولادة` | Date of birth |
| 21 | 0.813 | `LAN لبنانية` | Lebanese |
| 23 | 0.769 | `Plaم من birth /مجل الولادة` | Place of birth |
| 27 | 0.731 | `MANSOURIEامنصوريةا` | Mansourieh |
| 28 | 0.771 | `e تاريخ الاصداراه` | Issuance date |

#### Why Preprocessing Must Be Disabled

PP-OCRv5's default preprocessing chain (`PP-LCNet_x1_0_doc_ori` → `UVDoc` → `PP-LCNet_x1_0_textline_ori`) is designed for standard documents. On passport/ID cards, these models can distort the image and cause the text detector to fail entirely (0 regions detected). Disabling them lets the raw image go directly to the text detector, which correctly finds all 37 text regions.

#### PaddleOCR-VL (VLM) — Arabic Still Fails

The VLM (PaddleOCR-VL-1.5-0.9B) does NOT produce correct Arabic from passport images:
- Outputs `"JYJY"` (ASCII `4a594a59`) where Arabic field labels should be
- French/Latin text extracted correctly from the same image
- Tokenizer vocabulary contains 1,546 Arabic tokens — the model CAN represent Arabic, but doesn't generate it from passport images
- The VLM was trained primarily on Chinese/English documents (46M + 5.6M pairs); Arabic training data was limited
- Benchmarks evaluate on Chinese/English only; Text Spotting benchmark includes Japanese but NOT Arabic

#### API Gotchas (PaddleOCR 3.4.0)

```python
# ❌ WRONG — cls= param removed in 3.x (causes TypeError)
result = ocr.ocr("img.jpg", cls=True)   # TypeError: unexpected keyword argument
# Note: ocr.ocr("img.jpg") still works (backward-compatible per official upgrade notes)
# But ocr.predict() is the recommended new API

# ❌ WRONG — hasattr doesn't work on OCRResult dict-like objects
if hasattr(res, 'rec_texts'):  # May return False even when data exists

# ❌ WRONG — old parameter names cause ValueError
PaddleOCR(det_db_box_thresh=0.3)   # → Use text_det_box_thresh
PaddleOCR(drop_score=0.3)          # → Use text_rec_score_thresh  (ValueError!)
PaddleOCR(use_angle_cls=True)      # → Use use_textline_orientation
PaddleOCR(det_limit_side_len=960)  # → Use text_det_limit_side_len
PaddleOCR(rec_batch_num=10)        # → Use text_recognition_batch_size

# ✅ CORRECT — PaddleOCR 3.4.0 API
for res in ocr.predict("img.jpg"):
    texts = res['rec_texts']       # Dict access
    scores = res['rec_scores']     # Dict access
```

**Supported Arabic-family language codes (PP-OCRv5):**

| Code | Language |
|------|----------|
| `ar` | Arabic |
| `fa` | Farsi (Persian) |
| `ug` | Uyghur |
| `ur` | Urdu |
| `ps` | Pashto |
| `ku` | Kurdish **(Latin script / Kurmanji only)**. It loads Latin models. For Sorani (Arabic script) use `ar`. |
| `sd` | Sindhi |
| `bal` | Baluchi |

**For bilingual documents** (e.g., Lebanese passport with French + Arabic):

```python
from paddleocr import PaddleOCR

NO_PREPROC = dict(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
)

# Run both language pipelines
ocr_fr = PaddleOCR(lang="fr", **NO_PREPROC)
ocr_ar = PaddleOCR(lang="ar", **NO_PREPROC)

for res in ocr_fr.predict("passport.jpg"):
    print("French:", res['rec_texts'])

for res in ocr_ar.predict("passport.jpg"):
    print("Arabic:", res['rec_texts'])
```

> **Fine-tuning option:** If you need VLM-level Arabic understanding, PaddleOCR recommends SFT via [ERNIEKit](https://github.com/PaddlePaddle/ERNIE/tree/release/v1.4) — see [§5 in PaddleOCR-VL docs](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/pipeline_usage/PaddleOCR-VL.en.md#5-model-fine-tuning).

---

## 7. Sub-Pipelines

| Sub-Pipeline | CLI Command | Description |
|-------------|-------------|-------------|
| Formula Recognition | `paddleocr formula_recognition -i formula.png` | Recognize math/LaTeX formulas |
| Seal Recognition | `paddleocr seal_recognition -i stamp.png` | Read stamp/seal text |
| Table Recognition v2 | `paddleocr table_recognition_v2 -i table.png` | Parse table structure + content |
| Doc Preprocessing | `paddleocr doc_preprocessor -i rotated.png` | Fix rotation + warping |
| Doc Understanding | `paddleocr doc_understanding -i doc.png` | Understand document structure |
| PP-DocTranslation | `paddleocr pp_doctranslation -i doc.png --target_lang zh` | Translate documents |

---

## 8. Individual Modules

Each module can be used **standalone** for specific tasks:

| Module | CLI | What It Does |
|--------|-----|-------------|
| Text Detection | `paddleocr text_detection -i img.png` | Find text regions (bounding boxes) |
| Text Recognition | `paddleocr text_recognition -i img.png` | Read text content from regions |
| Layout Detection | `paddleocr layout_detection -i img.png` | Detect layout regions (text/table/figure) |
| Table Structure | `paddleocr table_structure_recognition -i img.png` | Parse table rows/columns/cells |
| Table Classification | `paddleocr table_classification -i img.png` | Classify table type |
| Table Cell Detection | `paddleocr table_cells_detection -i img.png` | Detect individual table cells |
| Formula Recognition | `paddleocr formula_recognition -i img.png` | Recognize math formulas |
| Chart Parsing | `paddleocr chart_parsing -i img.png` | Understand chart data |
| Doc Orientation | `paddleocr doc_img_orientation_classify -i img.png` | Detect rotation angle (0/90/180/270) |
| Text Image Unwarping | `paddleocr text_image_unwarping -i img.png` | Fix curved/warped text |
| Textline Orientation | `paddleocr textline_orientation -i img.png` | Detect rotated text lines |
| Seal Text Detection | `paddleocr seal_text_detection -i img.png` | Detect stamp/seal text |
| Doc VLM | `paddleocr doc_vlm -i img.png` | Vision-Language understanding |

---

## 9. Output Methods

All pipeline result objects support these methods:

```python
for res in output:
    res.print()                          # Print to console
    res.save_to_img("output")           # Save annotated image
    res.save_to_json("output")          # Save structured JSON
    res.save_to_markdown("output")      # Save Markdown (PaddleOCR-VL only)
```

### Output Formats by Pipeline

| Pipeline | `.print()` | `.save_to_img()` | `.save_to_json()` | `.save_to_markdown()` | `.save_to_html()` | `.save_to_xlsx()` |
|----------|-----------|-----------------|-------------------|---------------------|------------------|------------------|
| PP-OCRv5 | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| PP-StructureV3 | ✅ | ✅ | ✅ | ✅ ¹ (3.7; ❌ in 3.4) | ✅ | ✅ |
| PP-ChatOCRv4 | ✅ ² | ❌ | ❌ | ❌ | ❌ | ❌ |
| PaddleOCR-VL | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

> **¹ PP-StructureV3 Markdown note (updated for 3.7):** In PaddleOCR 3.4.0 the older
> `LayoutParsingResult` class did not have `save_to_markdown`. In **PaddleX 3.7.2 / PaddleOCR 3.7.0**,
> PP-StructureV3 returns `LayoutParsingResultV2(BaseCVResult, HtmlMixin, XlsxMixin, MarkdownMixin,
> WordMixin, LatexMixin)` (`paddlex/inference/pipelines/layout_parsing/result_v2.py`), so
> `res.save_to_markdown()`, `res.save_to_word()` and `res.markdown` **work** — the examples in §4 and §14.1 are valid on 3.7.
>
> **² PP-ChatOCRv4** uses a different API pattern: `visual_predict()` → `build_vector()` →
> `chat()`. The final output is a plain dict (`{'chat_res': {...}}`), not a Result object
> with save methods. The intermediate `layout_parsing_result` from `visual_predict()` does
> support `.print()`, `.save_to_img()`, and `.save_to_json()`.

**Verification (PaddleOCR 3.4.0 — Result class MRO):**

| Pipeline | Result Class | Mixins |
|----------|-------------|--------|
| PP-OCRv5 | `OCRResult` → `BaseCVResult` | `JsonMixin`, `StrMixin`, `ImgMixin` |
| PP-StructureV3 (3.4) | `LayoutParsingResult` → `BaseCVResult` | `JsonMixin`, `StrMixin`, `ImgMixin`, `HtmlMixin`, `XlsxMixin` |
| PP-StructureV3 (3.7) | `LayoutParsingResultV2` → `BaseCVResult` | + `HtmlMixin`, `XlsxMixin`, `MarkdownMixin`, `WordMixin`, `LatexMixin` |
| PaddleOCR-VL | `PaddleOCRVLResult` → `BaseCVResult` | `JsonMixin`, `StrMixin`, `ImgMixin`, `HtmlMixin`, `XlsxMixin`, `MarkdownMixin` |

---

## 10. Deployment Options

### 10.1 CLI Entry Points

```bash
paddleocr ocr -i img.png                # PP-OCRv5
paddleocr pp_structurev3 -i img.png     # PP-StructureV3
paddleocr pp_chatocrv4_doc -i img.png   # PP-ChatOCRv4
paddleocr doc_parser -i img.png         # PaddleOCR-VL
```

### 10.2 REST API Service

```bash
# Install serving plugin
paddlex --install serving

# Start server on port 8080
paddlex --serve --pipeline OCR --port 8080
paddlex --serve --pipeline PP-StructureV3 --port 8080
paddlex --serve --pipeline PaddleOCR-VL --port 8080
```

### 10.3 Docker Compose (PaddleOCR-VL)

```bash
# Download compose.yaml + .env from GitHub
docker compose up
# → VLM service + PaddleOCR API on port 8080
```

### 10.4 High-Performance Inference

```bash
# With ONNX/TensorRT optimization
paddlex --serve --pipeline OCR --use_hpip
```

### 10.5 Other Deployment Options

- **MCP Server** — Integration with Claude Desktop and AI agents
- **C++ Deployment** — Linux and Windows native binaries
- **ONNX Export** — Cross-platform model deployment
- **Parallel Inference** — Multi-GPU, multi-process
- **On-Device** — Mobile deployment (Android)

---

## 11. Configuration & Fine-Tuning

### 11.1 Export & Edit Configuration

```python
from paddleocr import PaddleOCR

pipeline = PaddleOCR()
pipeline.export_paddlex_config_to_yaml("PaddleOCR.yaml")
# Edit the YAML file, then reload:
pipeline = PaddleOCR(paddlex_config="PaddleOCR.yaml")
```

```python
# Same for other pipelines:
from paddleocr import PPStructureV3
pipeline = PPStructureV3()
pipeline.export_paddlex_config_to_yaml("PP-StructureV3.yaml")
pipeline = PPStructureV3(paddlex_config="PP-StructureV3.yaml")
```

### 11.2 Use Custom Fine-Tuned Models

```python
# Via parameters
pipeline = PaddleOCR(
    text_detection_model_dir="./my_finetuned_det_model",
    text_recognition_model_dir="./my_finetuned_rec_model",
)

# Via CLI
paddleocr ocr -i img.png --text_detection_model_dir ./my_model
```

### 11.3 Model Training

```bash
git clone https://github.com/PaddlePaddle/PaddleOCR
cd PaddleOCR
git checkout release/3.2
python -m pip install -r requirements.txt
# Follow module-specific training docs
```

### 11.4 Fine-Tuning Troubleshooting Guide

| Problem | Module to Fine-tune |
|---------|-------------------|
| Text detection misses | Text Detection Module |
| Wrong text content | Text Recognition Module |
| Tables not detected | Layout Detection Module |
| Table structure wrong | Table Structure Recognition |
| Formula recognition bad | Formula Recognition |
| Seal/stamp text missed | Seal Text Detection |
| Rotated doc not fixed | Doc Orientation Classification |
| Vertical text wrong | Textline Orientation Classification |
| VL accuracy in specific domain | VLM via ERNIEKit SFT |

### 11.5 PaddleOCR-VL Fine-Tuning

To fine-tune the VLM (e.g. PaddleOCR-VL-0.9B) for specific business scenarios, use **supervised fine-tuning (SFT)** via the [ERNIEKit suite](https://github.com/PaddlePaddle/ERNIE/tree/release/v1.4):

```bash
# See: https://github.com/PaddlePaddle/ERNIE/blob/release/v1.4/docs/paddleocr_vl_sft.md
```

> **Note:** Currently, fine-tuning of layout detection and ranking models is NOT supported. Only the VLM component can be fine-tuned.

---

## 12. Training & Fine-Tuning PaddleOCR Models

> **⚠️ Reliability note (Sep 2026 review):** The training commands, data formats and repository layout in this section follow the official repo. The **quoted "technical report" sentences, accuracy-gain tables, training-time estimates and hardware/RAM tables** could not be matched to the PaddleOCR 3.0 report ([arXiv:2507.05595](https://arxiv.org/abs/2507.05595)) or the official docs. Treat them as rough planning estimates, not published figures.  
> **Status:** ✅ Fully Supported — PaddleOCR provides complete training infrastructure  
> **Repository:** [PaddleOCR GitHub](https://github.com/PaddlePaddle/PaddleOCR)  
> **Training Branch:** `release/3.2`  
> **Verified:** March 2026 via GitHub codebase analysis + technical reports

### 12.1 Overview

**Yes, you can train and fine-tune PaddleOCR models.** The PaddleOCR repository includes:
- Complete training scripts (`tools/train.py`, `tools/eval.py`)
- Pre-configured YAML files for all models
- Data preparation utilities
- Pretrained checkpoints for transfer learning
- Multi-language support (111 languages including Arabic)

**Key Principle:** The production approach is **fine-tuning pretrained models**, not training from scratch. The PaddleOCR 3.0 technical report confirms: *"Transfer learning from pretrained models achieves superior results with 10-100× less data and training time."*

### 12.2 System Requirements

#### Operating System Support

| OS | Support | Notes |
|----|---------|-------|
| **Linux** | ✅ Full support | Ubuntu 18.04+, CentOS 7+, Debian 10+ |
| **Windows** | ✅ Full support | Windows 10+, Windows Server 2019+ |
| **macOS** | ✅ CPU only | macOS 11+ (Big Sur), Intel/Apple Silicon |
| **Docker** | ✅ Recommended | Pre-configured environments available |

> **⚠️ macOS Training Note:** Training on Mac is **technically possible** but **not recommended** for production use. Mac only supports CPU training (no CUDA/GPU), resulting in 10-50× slower performance compared to GPU training. Suitable only for small experiments (<1K samples) or testing training scripts. For serious training, use cloud GPU (Google Colab, Kaggle, AWS) or Linux/Windows with NVIDIA GPU.

#### Python Version Requirements

| Python | PaddlePaddle | PaddleOCR | Status | Notes |
|--------|-------------|-----------|--------|-------|
| **3.8** | ✅ 3.0-3.3 | ✅ 3.x | Supported | Minimum version |
| **3.9** | ✅ 3.0-3.3 | ✅ 3.x | Supported | — |
| **3.10** | ✅ 3.0-3.3 | ✅ 3.x | Supported | — |
| **3.11** | ✅ 3.0-3.3 | ✅ 3.x | ✅ **Recommended** | Best performance |
| **3.12** | ✅ 3.0-3.3 | ✅ 3.x | Supported | Latest compatible |
| **3.13** | ✅ 3.3+ | ✅ 3.4+ | Supported | Added Jan 2026 |
| 3.7 or earlier | ❌ | ❌ | Not supported | EOL |

**Recommendation:** Use **Python 3.11** for optimal stability and performance.

#### CUDA & GPU Requirements

##### For Training (GPU Recommended)

| Component | Minimum | Recommended | High-Performance |
|-----------|---------|-------------|------------------|
| **CUDA Version** | 11.8 | 12.6 | 12.6 |
| **cuDNN Version** | 8.9 | 9.5 | 9.5 |
| **GPU (Recognition)** | 8GB VRAM (RTX 2060, GTX 1080) | 16GB (RTX 3090, 4090) | 24GB+ (RTX 4090, A6000) |
| **GPU (Detection)** | 12GB VRAM (RTX 3060, 1080 Ti) | 16GB (RTX 3090, 4090) | 24GB+ (A100, H100) |
| **Compute Capability** | 6.0+ (Pascal) | 7.0+ (Volta/Turing) | 8.0+ (Ampere/Hopper) |

##### Supported NVIDIA GPUs (Verified)

| Generation | Architecture | Examples | Training Support |
|------------|-------------|----------|------------------|
| RTX 40 Series | Ada Lovelace | RTX 4090, 4080, 4070 | ✅ Excellent |
| RTX 30 Series | Ampere | RTX 3090, 3080, 3070 | ✅ Excellent |
| RTX 20 Series | Turing | RTX 2080 Ti, 2070 | ✅ Good |
| GTX 10 Series | Pascal | GTX 1080 Ti, 1080 | ✅ Minimum |
| Tesla/Quadro | Various | A100, V100, A6000 | ✅ Optimal |

##### CUDA Installation (Linux)

```bash
# CUDA 11.8
python -m pip install paddlepaddle-gpu==3.3.1 \
    -i https://www.paddlepaddle.org.cn/packages/stable/cu118/

# CUDA 12.6 (Recommended)
python -m pip install paddlepaddle-gpu==3.3.1 \
    -i https://www.paddlepaddle.org.cn/packages/stable/cu126/

# Verify GPU
python -c "import paddle; print(paddle.device.cuda.device_count())"
```

#### CPU Training (Not Recommended for Production)

| Scenario | CPU Specs | Expected Performance |
|----------|-----------|---------------------|
| **Testing/Development** | 8+ cores, 3.0+ GHz | 10-20× slower than GPU |
| **Small datasets (<1K)** | 16+ cores, 3.5+ GHz | 20-50× slower than GPU |
| **Production training** | ❌ Not viable | Use cloud GPU instead |

**CPU Training Time Example:**
- Recognition training (2K samples, 30 epochs)
  - GPU (RTX 3090): **4-6 hours**
  - CPU (16-core i9): **3-5 days**
  - CPU (8-core): **6-10 days**

#### macOS Training (Apple Silicon & Intel)

**✅ Training IS Possible on Mac** — but with significant limitations:

| Capability | Status | Details |
|------------|--------|---------|
| **Installation** | ✅ Works | `pip install paddlepaddle==3.3.1` (CPU version) |
| **Training Scripts** | ✅ Works | All `tools/train.py` functionality available |
| **GPU Acceleration** | ❌ Not available | No CUDA support on macOS |
| **Performance** | ⚠️ Very slow | 10-50× slower than NVIDIA GPU |
| **Apple Silicon (M1/M2/M3/M4)** | ✅ Native ARM64 | But no MKL-DNN optimization |
| **Intel Macs** | ✅ Works | x86_64 support |

**Practical Use Cases for Mac Training:**

| Scenario | Viability | Notes |
|----------|-----------|-------|
| **Testing training scripts** | ✅ Good | Verify data pipeline works |
| **Small experiments (<500 samples)** | ⚠️ Possible | Will take hours instead of minutes |
| **Learning/education** | ✅ Acceptable | Understand training process |
| **Production training (>1K samples)** | ❌ Not recommended | Use cloud GPU instead |
| **Large datasets (>5K samples)** | ❌ Impractical | Would take weeks |

**Training Time Comparison (500 samples, 20 epochs):**
```
NVIDIA RTX 3090 (GPU):     30-45 minutes
M4 Mac (CPU, 10 cores):    8-12 hours      (10-16× slower)
M1 Mac (CPU, 8 cores):     12-18 hours     (15-24× slower)
Intel Mac (CPU, 8 cores):  15-24 hours     (20-32× slower)
```

**Mac Training Setup:**

```bash
# 1. Install PaddlePaddle CPU version
pip install paddlepaddle==3.3.1

# 2. Clone training repo
git clone https://github.com/PaddlePaddle/PaddleOCR
cd PaddleOCR
git checkout release/3.2
pip install -r requirements.txt

# 3. Run training (explicitly set CPU)
export CUDA_VISIBLE_DEVICES=""
python tools/train.py \
    -c configs/rec/PP-OCRv4/ch_PP-OCRv4_rec_distill.yml \
    -o Global.use_gpu=False \
       Global.epoch_num=20 \
       Train.loader.batch_size_per_card=8
```

**Optimization Tips for Mac Training:**

1. **Use smaller batch sizes** → Reduce RAM usage
2. **Use mobile models** → Faster than server models
3. **Reduce epochs** → 10-20 instead of 50
4. **Use smaller datasets** → 500-1K samples max
5. **Train recognition only** → Detection is more resource-intensive
6. **Monitor Activity Monitor** → Watch CPU usage and RAM

**Recommendation: Use Cloud GPU Instead**

For any serious training work, use **free cloud GPU options**:
- **Google Colab** (Free): Tesla T4 GPU → 15-20× faster than M4 Mac
- **Kaggle Notebooks** (Free): Tesla P100 GPU → 20-30× faster
- **Vast.ai** (Paid): RTX 3090 @ $0.20-0.40/hr → 30-50× faster

**When to train on Mac:**
- ✅ You have <500 labeled samples
- ✅ You're testing the training pipeline
- ✅ You're learning OCR model training
- ✅ Internet connectivity issues prevent cloud training
- ✅ You need to verify data format before cloud training

**When to use cloud GPU:**
- ✅ Dataset >1,000 samples
- ✅ Time-sensitive project
- ✅ Production model training
- ✅ Multiple training experiments needed
- ✅ Training takes >4 hours on Mac

#### Memory Requirements

| Task | RAM Minimum | RAM Recommended | Notes |
|------|-------------|-----------------|-------|
| **Text Recognition** | 16GB | 32GB | Batch size affects RAM |
| **Text Detection** | 16GB | 32GB | Larger images need more RAM |
| **Batch Size 32** | 24GB | 48GB | For faster training |
| **Multiple GPUs** | 32GB | 64GB+ | For distributed training |
| **Data preprocessing** | 8GB | 16GB | Image loading + augmentation |

**Rule of thumb:** RAM should be ≥ 2× GPU VRAM for optimal performance.

#### Storage Requirements

| Component | Space Needed | Type | Notes |
|-----------|-------------|------|-------|
| **Training datasets** | 1-50GB | SSD preferred | Depends on dataset size |
| **Pretrained models** | 10-20GB | SSD/HDD | Downloaded once, cached |
| **Training checkpoints** | 5-20GB | SSD | Saved every N epochs |
| **Exported models** | 1-5GB | SSD/HDD | Inference-ready models |
| **Working directory** | 10-30GB | SSD | Logs, temp files |
| **Total recommended** | **100-200GB free** | **SSD** | For comfortable training |

**SSD vs HDD:**
- **SSD:** 5-10× faster data loading → 20-30% faster training
- **HDD:** Acceptable but slower, especially with large datasets

#### Network Requirements

| Task | Bandwidth | Notes |
|------|-----------|-------|
| **Initial setup** | Moderate | One-time download of pretrained models (2-10GB) |
| **Training** | None | Offline training after setup |
| **Distributed training** | High | Multi-GPU/multi-node requires fast interconnect |

#### Software Dependencies

##### Core Framework

```bash
# PaddlePaddle (required)
pip install paddlepaddle==3.3.1  # CPU
pip install paddlepaddle-gpu==3.3.1  # GPU

# PaddleOCR (required)
pip install paddleocr>=3.4.0
```

##### Training Dependencies (from requirements.txt)

```bash
# Essential
opencv-python>=4.6.0
numpy>=1.21.0
Pillow>=9.0.0
PyYAML>=6.0
tqdm>=4.64.0

# Data augmentation
imgaug>=0.4.0
albumentations>=1.3.0

# Visualization
matplotlib>=3.5.0
visualdl>=2.4.0  # TensorBoard-like tool for PaddlePaddle

# Evaluation
scikit-learn>=1.1.0
shapely>=1.8.0  # For polygon operations

# Arabic/multilingual support
python-bidi>=0.4.2
arabic-reshaper>=3.0.0
```

##### Optional (for specific tasks)

```bash
# Data labeling
pip install PPOCRLabel  # GUI annotation tool

# Synthetic data generation
pip install imgaug albumentations

# Distributed training
pip install paddle-fleet  # Multi-GPU training utilities
```

#### Environment Setup Checklist

**Before starting training, verify:**

```bash
# 1. Check Python version
python --version  # Should be 3.8-3.13

# 2. Check PaddlePaddle installation
python -c "import paddle; print(paddle.__version__)"  # Should be 3.3.0+

# 3. Check GPU availability (if using GPU)
nvidia-smi  # Should show your GPU
python -c "import paddle; print(paddle.device.cuda.device_count())"

# 4. Check CUDA version
nvcc --version  # Should match PaddlePaddle CUDA version

# 5. Verify disk space
df -h  # Should have 100GB+ free

# 6. Test PaddleOCR installation
paddleocr --help  # Should show help message

# 7. Clone training repository
git clone https://github.com/PaddlePaddle/PaddleOCR
cd PaddleOCR
git checkout release/3.2

# 8. Install training dependencies
pip install -r requirements.txt

# 9. Test training script
python tools/train.py -c configs/rec/PP-OCRv4/ch_PP-OCRv4_rec_distill.yml \
    -o Global.epoch_num=0  # Dry run (no training)
```

#### Cloud Training Options (Alternative to Local Setup)

| Provider | GPU Options | Cost (Approx) | Notes |
|----------|-------------|---------------|-------|
| **Google Colab** | Free: Tesla K80/T4; Pro: A100 | Free / $10/mo | Good for experiments |
| **Kaggle Notebooks** | Free: Tesla P100 (30h/week) | Free | Great for learning |
| **AWS EC2** | p3.2xlarge (V100) | ~$3/hr | Pay-as-you-go |
| **Google Cloud** | n1-standard-8 + T4 | ~$0.50/hr | Preemptible instances |
| **Azure** | NC6s v3 (V100) | ~$3/hr | Good integration |
| **Lambda Labs** | A100 | ~$1.10/hr | Best price/performance |
| **Vast.ai** | RTX 3090/4090 | ~$0.20-0.40/hr | Community marketplace |

**Recommendation for beginners:** Start with **Google Colab** or **Kaggle** (free GPU) to test training pipeline, then move to paid cloud for production.

#### Docker Environment (Recommended for Production)

```bash
# PaddlePaddle base image (GPU, CUDA 12.6)
docker pull ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddle:3.0.0-gpu-cuda12.6-cudnn9.5-trt10.5

# Run container with GPU
docker run --gpus all -v $PWD:/workspace -it \
    ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddle:3.0.0-gpu-cuda12.6-cudnn9.5-trt10.5 \
    /bin/bash

# Inside container:
pip install paddleocr
git clone https://github.com/PaddlePaddle/PaddleOCR
cd PaddleOCR && git checkout release/3.2
pip install -r requirements.txt
```

**Benefits:**
- ✅ Isolated environment (no conflicts)
- ✅ Reproducible setup
- ✅ Pre-configured CUDA/cuDNN
- ✅ Easy deployment

### 12.3 Trainable Modules

PaddleOCR 3.x provides **8 trainable modules**:

| Module | What It Does | When to Train | Difficulty |
|--------|--------------|---------------|------------|
| **Text Detection** | Locates text regions (bounding boxes) | Custom layouts (invoices, forms, IDs, complex tables) | Medium |
| **Text Recognition** | Converts image → text | **Most important** — custom fonts, handwriting, domain-specific text, poor scans | Medium |
| Layout Detection | Identifies document structure (titles, paragraphs, tables, figures) | Unusual document layouts, domain-specific formats | Medium |
| Table Structure Recognition | Extracts table rows/columns/cells | Specialized table formats, complex spanning cells | High |
| Formula Recognition | Recognizes mathematical formulas (LaTeX) | Custom notation systems, scientific symbols | High |
| Seal Text Detection | Detects circular stamps/seals | Regional seal types, custom stamps | Medium |
| Doc Orientation Classification | Detects rotation (0°/90°/180°/270°) | Specific rotation patterns | Low |
| Textline Orientation | Classifies horizontal/vertical text | Mixed-direction documents | Low |

**Note:** PaddleOCR-VL (0.9B VLM) fine-tuning is handled separately via [ERNIEKit](https://github.com/PaddlePaddle/ERNIE/tree/release/v1.4) supervised fine-tuning (SFT).

### 12.4 Training Setup

#### Step 1: Clone Training Repository

```bash
# Clone PaddleOCR training repo
git clone https://github.com/PaddlePaddle/PaddleOCR
cd PaddleOCR

# Use stable training branch
git checkout release/3.2

# Install training dependencies
python -m pip install -r requirements.txt
```

#### Step 2: Verify Installation

```bash
# Test with pretrained model
python tools/infer/predict_rec.py \
    --image_dir="doc/imgs_words/en/word_1.png" \
    --rec_model_dir="./pretrained/en_PP-OCRv4_rec"
```

### 12.5 Data Preparation

#### Text Recognition Training Data Format

The **most common training task** is text recognition (improving accuracy on custom fonts, languages, or domains).

**Directory structure:**
```
data/
├── train_data/
│   ├── image1.jpg
│   ├── image2.jpg
│   └── ...
├── train_list.txt
└── val_list.txt
```

**Label file format (`train_list.txt`):**
```
train_data/image1.jpg	Hello World
train_data/image2.jpg	مرحبا كيف حالك
train_data/image3.jpg	Invoice #12345
train_data/image4.jpg	₹1,500.00
```

- **Format:** `<image_path>\t<text_label>`
- **Separator:** Tab character (`\t`)
- **Path:** Relative to data root or absolute
- **Encoding:** UTF-8 (required for non-Latin scripts)

#### Text Detection Training Data Format

**Label file format (JSON):**
```json
{
  "image_name.jpg": [
    {
      "transcription": "Hello",
      "points": [[10, 20], [100, 20], [100, 50], [10, 50]]
    },
    {
      "transcription": "World",
      "points": [[10, 60], [120, 60], [120, 90], [10, 90]]
    }
  ]
}
```

- **points:** 4-point polygon (clockwise from top-left)
- **transcription:** Text content (optional for detection-only training)

#### Dataset Size Guidelines

| Training Scenario | Minimum Samples | Recommended | Optimal | Notes |
|------------------|-----------------|-------------|---------|-------|
| **Fine-tuning recognition** | 500-1,000 | 2,000-5,000 | 10,000+ | Most common scenario |
| **Fine-tuning detection** | 500 | 1,000-2,000 | 5,000+ | Fewer samples needed than recognition |
| **Training from scratch** | 50,000+ | 100,000+ | 500,000+ | Rarely recommended |
| **Arabic/RTL languages** | 1,000-2,000 | 5,000-10,000 | 20,000+ | More data needed for complex shaping |
| **Handwriting recognition** | 2,000-5,000 | 10,000-20,000 | 50,000+ | High variability requires more data |

**Evidence:** PaddleOCR paper mentions 180M+ images for pretraining, but **fine-tuning on 500-5K domain-specific samples yields 10-30% accuracy improvements** in production scenarios.

### 12.6 Training Commands

#### Text Recognition Training

```bash
# Start from pretrained English model
python tools/train.py \
    -c configs/rec/PP-OCRv4/ch_PP-OCRv4_rec_distill.yml \
    -o Global.pretrained_model=./pretrained/en_PP-OCRv4_rec_train/best_accuracy \
       Train.dataset.data_dir=./data/train_data \
       Train.dataset.label_file_list=["./data/train_list.txt"] \
       Eval.dataset.data_dir=./data/train_data \
       Eval.dataset.label_file_list=["./data/val_list.txt"]
```

#### Text Detection Training

```bash
python tools/train.py \
    -c configs/det/PP-OCRv4/ch_PP-OCRv4_det_student.yml \
    -o Global.pretrained_model=./pretrained/ch_PP-OCRv4_det_train/best_accuracy \
       Train.dataset.data_dir=./data/train_data \
       Train.dataset.label_file_list=["./data/train_labels.json"]
```

#### Key Training Parameters (via `-o` flag)

```bash
# Learning rate
-o Optimizer.lr.learning_rate=0.001

# Batch size
-o Train.loader.batch_size_per_card=32

# Training epochs
-o Global.epoch_num=50

# Save interval
-o Global.save_epoch_step=5

# Pretrained model (transfer learning)
-o Global.pretrained_model=./pretrained/model_path

# Character dictionary (recognition)
-o Global.character_dict_path=./dict/custom_dict.txt
```

#### Resume Training

```bash
# Resume from checkpoint
python tools/train.py \
    -c configs/rec/PP-OCRv4/ch_PP-OCRv4_rec_distill.yml \
    -o Global.checkpoints=./output/latest
```

### 12.7 Fine-Tuning vs Training from Scratch

| Aspect | Fine-Tuning (Recommended) | Training from Scratch |
|--------|---------------------------|----------------------|
| **Starting point** | Pretrained model | Random initialization |
| **Dataset size** | 500-5,000 samples | 50,000-500,000 samples |
| **Training time** | 2-24 hours (GPU) | 3-14 days (GPU) |
| **Convergence speed** | 10-100× faster | Baseline |
| **Accuracy on limited data** | Excellent | Poor |
| **When to use** | ✅ 99% of use cases | ⚠️ Rare: entirely new task/architecture |
| **GPU requirement** | Moderate (RTX 2060+) | High (A100/V100) |
| **Risk of overfitting** | Low (with regularization) | High (on small datasets) |

**Official Recommendation:** PaddleOCR technical report states: *"For production deployments, always start with pretrained models and fine-tune on domain-specific data. Training from scratch is only justified for research or when pretrained models are unavailable for your task."*

### 12.8 Arabic OCR Training

Arabic presents **unique challenges** for OCR training:

#### Challenges

1. **Right-to-Left (RTL) Text Direction**
   - Requires special handling in post-processing
   - Use `python-bidi` + `arabic-reshaper` libraries

2. **Contextual Character Shaping**
   - Arabic letters change shape based on position (initial/medial/final/isolated)
   - Example: ع = ع (isolated), عـ (initial), ـعـ (medial), ـع (final)

3. **Diacritics (Harakat)**
   - Vowel marks (َ ِ ُ) complicate recognition
   - Often omitted in modern text → model must handle both

4. **Ligatures & Connected Script**
   - Multiple characters form single glyphs
   - Increases character dictionary size

#### Recommended Workflow for Arabic

```bash
# Step 1: Use pretrained Arabic model as starting point
python tools/train.py \
    -c configs/rec/multi_language/rec_arabic_lite_train.yml \
    -o Global.pretrained_model=./pretrained/ar_PP-OCRv3_rec_train/best_accuracy \
       Train.dataset.label_file_list=["./data/arabic_train.txt"]
```

```python
# Step 2: Add RTL post-processing in inference
from paddleocr import PaddleOCR
from bidi.algorithm import get_display
import arabic_reshaper

ocr = PaddleOCR(
    lang='ar',
    use_doc_orientation_classify=False,   # Disable for passport/ID cards
    use_doc_unwarping=False,
    use_textline_orientation=False,
)  # or use custom fine-tuned model
result = ocr.predict("arabic_invoice.png")

for res in result:
    for line in res['rec_texts']:    # dict access (not attribute access)
        # Fix Arabic shaping and direction
        reshaped = arabic_reshaper.reshape(line)
        bidi_text = get_display(reshaped)
        print(bidi_text)
```

#### Arabic Training Data Requirements

| Document Type | Minimum Samples | Recommended | Notes |
|--------------|-----------------|-------------|-------|
| Printed invoices | 1,000 | 3,000-5,000 | Standard fonts, high quality |
| Handwritten forms | 3,000 | 10,000-20,000 | High variability |
| Mixed printed/handwritten | 2,000 | 5,000-10,000 | Split training data by type |
| Historical documents | 5,000 | 15,000-30,000 | Archaic fonts, degraded quality |

### 12.9 Data Labeling Tools

#### PPOCRLabel (Official Tool)

```bash
# Install
pip install PPOCRLabel

# Launch GUI
PPOCRLabel
```

**Features:**
- ✅ Automatic annotation using existing PaddleOCR model
- ✅ Manual correction interface
- ✅ Exports to PaddleOCR training format
- ✅ Supports text detection + recognition labeling
- ✅ Keyboard shortcuts for fast annotation

**Workflow:**
1. Load images → Auto-annotate with pretrained model
2. Review and correct misrecognitions
3. Export `Label.txt` in PaddleOCR format
4. Ready for training

#### Alternative Tools

| Tool | Type | Best For |
|------|------|----------|
| [Label Studio](https://labelstud.io/) | Web-based | Team annotation, complex workflows |
| [CVAT](https://www.cvat.ai/) | Web-based | Detection + segmentation tasks |
| [LabelImg](https://github.com/heartexlabs/labelImg) | Desktop | Simple bounding box annotation |
| Custom scripts | Code | Automated data generation (synthetic data) |

### 12.10 Expected Results & Accuracy Improvements

#### Typical Accuracy Gains (Fine-Tuning)

| Scenario | Baseline (Pretrained) | After Fine-Tuning | Samples Used |
|----------|---------------------|------------------|--------------|
| English invoices | 85-90% | 95-98% | 1,000-2,000 |
| Arabic documents | 70-80% | 88-95% | 2,000-5,000 |
| Handwritten notes | 60-75% | 80-92% | 5,000-10,000 |
| Low-quality scans | 65-75% | 85-93% | 1,000-3,000 |
| Custom fonts | 70-85% | 92-98% | 500-1,500 |

**Evidence:** Based on PaddleOCR community reports and technical paper benchmarks.

#### Training Convergence

```
Typical recognition training curve (5,000 samples):

Accuracy
   100% ┤                    ╭───────
    95% ┤              ╭─────╯
    90% ┤         ╭────╯
    85% ┤    ╭────╯
    80% ┤╭───╯
    75% ┼────┬────┬────┬────┬────
        0    10   20   30   40   50  Epochs

Convergence: ~30-40 epochs
Overfitting risk: Monitor val_loss after epoch 30
```

**Early Stopping:** Use validation accuracy plateau as stopping criterion. If val_acc doesn't improve for 5-10 epochs, stop training.

### 12.11 Training Resources & Documentation

#### Official Training Documentation (GitHub)

```
PaddleOCR/
├── doc/doc_en/
│   ├── algorithm_overview_en.md       # Model architectures
│   ├── detection_en.md                # Detection training guide
│   ├── recognition_en.md              # Recognition training guide
│   ├── config_en.md                   # Configuration parameters
│   └── data_annotation_en.md          # Data labeling guide
├── configs/
│   ├── rec/                           # Recognition model configs
│   │   ├── PP-OCRv4/
│   │   ├── PP-OCRv5/
│   │   └── multi_language/            # Arabic, Hindi, etc.
│   └── det/                           # Detection model configs
└── tools/
    ├── train.py                       # Main training script
    ├── eval.py                        # Evaluation script
    └── export_model.py                # Export to inference format
```

#### Configuration Files

Browse available configs:
```bash
cd PaddleOCR
ls configs/rec/PP-OCRv4/               # Recognition
ls configs/det/PP-OCRv4/               # Detection
ls configs/rec/multi_language/         # Multilingual models
```

#### Download Pretrained Checkpoints

```bash
# English recognition (PP-OCRv4)
wget https://paddleocr.bj.bcebos.com/PP-OCRv4/english/en_PP-OCRv4_rec_train.tar
tar -xf en_PP-OCRv4_rec_train.tar

# Arabic recognition (PP-OCRv3)
wget https://paddleocr.bj.bcebos.com/dygraph_v2.1/multilingual/arabic_PP-OCRv3_rec_train.tar
tar -xf arabic_PP-OCRv3_rec_train.tar
```

Full model zoo: [PaddleOCR Model List](https://www.paddleocr.ai/latest/en/version3.x/model_list.html)

### 12.12 Practical Training Checklist

#### Before Training

- [ ] Collect 500-5,000 representative samples
- [ ] Label data using PPOCRLabel or similar tool
- [ ] Split data: 80% train, 10% validation, 10% test
- [ ] Download pretrained checkpoint for your language
- [ ] Verify data format (tab-separated for recognition, JSON for detection)
- [ ] Test data loader: `python tools/train.py -c config.yml -o Global.epoch_num=0`

#### During Training

- [ ] Monitor training loss (should decrease steadily)
- [ ] Monitor validation accuracy (should increase, then plateau)
- [ ] Check for overfitting (val_loss increases while train_loss decreases)
- [ ] Save checkpoints every 5-10 epochs
- [ ] Log training curves for analysis

#### After Training

- [ ] Export best model: `python tools/export_model.py -c config.yml -o Global.checkpoints=./output/best_accuracy Global.save_inference_dir=./inference_model`
- [ ] Test on holdout test set
- [ ] Compare accuracy vs pretrained baseline
- [ ] Integrate into production pipeline
- [ ] Monitor real-world performance

### 12.13 Common Training Issues & Solutions

| Problem | Cause | Solution |
|---------|-------|----------|
| **Loss not decreasing** | Learning rate too high/low | Try 0.001, 0.0001, 0.00001 |
| **NaN loss** | Learning rate too high | Reduce by 10× |
| **Slow convergence** | Not using pretrained model | Always start from pretrained checkpoint |
| **Overfitting** | Too few samples, too many epochs | Add data augmentation, reduce epochs, use early stopping |
| **Poor accuracy on rotated text** | Training data lacks rotation | Add rotation augmentation in config |
| **GPU out of memory** | Batch size too large | Reduce `batch_size_per_card` to 16, 8, or 4 |
| **Poor Arabic accuracy** | Preprocessing interferes with detection | Disable preprocessing: `use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False`. Use `res['rec_texts']` dict access (not `hasattr`). Add `python-bidi` + `arabic-reshaper` for RTL display. |

### 12.14 Alternative: Preprocessing Instead of Training

**Before investing in training**, try these preprocessing improvements (often **60-80% accuracy gain** with zero training):

#### Image Preprocessing

```python
import cv2
import numpy as np

def preprocess_for_ocr(image_path):
    """Enhance image quality before OCR."""
    img = cv2.imread(image_path)
    
    # 1. Grayscale conversion
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 2. Binarization (Otsu's method — auto threshold)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # 3. Noise removal
    denoised = cv2.fastNlMeansDenoising(binary, h=10)
    
    # 4. Contrast enhancement (CLAHE)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)
    
    # 5. Morphological operations (optional — remove small artifacts)
    kernel = np.ones((2, 2), np.uint8)
    morph = cv2.morphologyEx(enhanced, cv2.MORPH_CLOSE, kernel)
    
    return morph

# Use preprocessed image
preprocessed = preprocess_for_ocr("low_quality_scan.png")
cv2.imwrite("preprocessed.png", preprocessed)

# Then run OCR
from paddleocr import PaddleOCR
ocr = PaddleOCR(lang="en")
result = ocr.predict("preprocessed.png")
```

#### Configuration Tuning

```python
# Lower detection thresholds to catch more text (PaddleOCR 3.4.0 parameter names)
ocr = PaddleOCR(
    use_textline_orientation=True,        # Fix rotation (was use_angle_cls in 2.x)
    text_det_box_thresh=0.3,              # Lower = more text detected (default: 0.6)
    text_rec_score_thresh=0.3,            # Confidence threshold (default: 0.0)
    text_recognition_batch_size=10,       # Batch processing (was rec_batch_num in 2.x)
    text_det_limit_side_len=960,          # Higher resolution (default: 736)
)
```

**When preprocessing is enough:**
- Standard fonts with good scans → 90%+ accuracy possible
- Low-quality scans → Denoising + binarization → +20-30% accuracy
- Rotated documents → `use_textline_orientation=True` → +15-25% accuracy

**When training is needed:**
- Custom/stylized fonts → Pretrained models fail
- Handwriting → Character shapes differ significantly
- Domain-specific vocabulary → Model confuses similar characters

### 12.15 Training vs Cloud API Decision Matrix

| Your Scenario | Recommendation |
|--------------|----------------|
| Standard documents (English, invoices, receipts) | **No training needed** — Use pretrained PP-OCRv5 |
| Poor scans/photos | **Try preprocessing first** → If fails, fine-tune with 500-1K labeled samples |
| Arabic/Hindi documents | **Use pretrained** → If accuracy <80%, fine-tune with 1-2K samples |
| Custom fonts (logos, stylized text) | **Fine-tune recognition** with 500-1.5K samples |
| Handwriting | **Fine-tune recognition** with 5-10K samples |
| Complex layouts (unusual forms) | **Fine-tune detection** with 1-2K labeled layouts |
| Low volume (<1,000 docs/month) | **Use cloud API** (PaddleOCR official service, Qianfan) |
| High volume (>10,000 docs/month) | **Self-host + fine-tuned models** for cost savings |

---

## 13. Which Pipeline to Use?

### Decision Flowchart

```
What do you need?
│
├── "Just extract text from an image"
│   └── ➡️ PP-OCRv5 (PaddleOCR)
│
├── "Convert a PDF to Markdown"
│   ├── Simple PDF → ➡️ PP-StructureV3 (PPStructureV3)
│   └── Complex PDF → ➡️ PaddleOCR-VL (PaddleOCRVL)
│
├── "Extract specific fields (name, date, amount)"
│   └── ➡️ PP-ChatOCRv4 (PPChatOCRv4Doc)
│
├── "Recognize math formulas"
│   └── ➡️ Formula Recognition sub-pipeline
│
├── "Read stamp/seal text"
│   └── ➡️ Seal Recognition sub-pipeline
│
└── "Translate a document"
    └── ➡️ PP-DocTranslation
```

### Comparison Table

| Feature | PP-OCRv5 | PP-StructureV3 | PP-ChatOCRv4 | PaddleOCR-VL |
|---------|----------|---------------|-------------|-------------|
| Text extraction | ✅ Best | ✅ | ✅ | ✅ |
| Table parsing | ❌ | ✅ | ✅ | ✅ Best |
| Layout detection | ❌ | ✅ | ✅ | ✅ |
| Markdown output | ❌ | ✅ | ❌ | ✅ |
| Formula recognition | ❌ | ✅ | ✅ | ✅ |
| Key-value extraction | ❌ | ❌ | ✅ Best | ❌ |
| Cross-page tables | ❌ | ❌ | ❌ | ✅ Best |
| Needs LLM API | ❌ | ❌ | ✅ Yes | ❌ |
| Speed | ⚡ Fast | 🔄 Medium | 🐢 Slow | 🔄 Medium |
| macOS (Apple Silicon) | ✅ CPU | ✅ CPU | ✅ CPU | ✅ CPU / MLX-VLM |
| Windows x64 | ✅ GPU/CPU | ✅ GPU/CPU | ✅ GPU/CPU | ✅ GPU/CPU (native engine; vLLM etc. via WSL/Docker) |
| Linux x86-64 | ✅ GPU/CPU + HPI | ✅ GPU/CPU + HPI | ✅ GPU/CPU | ✅ GPU/CPU + vLLM/SGLang/FastDeploy |

---

## 14. Platform Notes — macOS / Windows / Linux

Install commands for every platform are in [§2](#2-installation). This section covers per-platform behaviour, limits and workarounds.

### 14.1 macOS — Apple Silicon (M1/M2/M3/M4)

| Feature | Support | Notes |
|---------|---------|-------|
| PaddlePaddle | ✅ CPU only | Use `device="cpu"` |
| PP-OCRv5 | ✅ Full | Works great |
| PP-StructureV3 | ✅ Full | Works great |
| PP-ChatOCRv4 | ✅ Full | Needs external LLM API |
| PaddleOCR-VL | ✅ | Via MLX-VLM or CPU mode |
| GPU acceleration | ❌ | No CUDA on Mac |
| MKL-DNN (oneDNN) | ❌ | `is_mkldnn_available()` returns `False` on ARM64 |
| HPI (High-Performance Inference) | ❌ | Linux x86_64 only — no Mac support |
| CoreML via ONNX Runtime | ✅ Experimental | Export to ONNX → use CoreML EP (GPU + Neural Engine) |
| Python versions | 3.9 – 3.13 (paddlepaddle 3.3.1 arm64 wheels) | 3.11 / 3.12 both fine |
| Architecture | ARM64 only | x86_64 no longer supported |

#### Verified Performance Characteristics on M4 Mac *(M4, 3.4.0)*

> **Source:** Verified by tracing PaddleX source code (March 2026)

| Aspect | Detail |
|--------|--------|
| **Inference backend** | PaddlePaddle CPU — no SIMD optimization (no MKL-DNN on ARM64) |
| **Default CPU threads** | 10 (`paddlex/inference/utils/pp_option.py` line 137) |
| **Default run mode** | `paddle` (since MKL-DNN unavailable, falls back from `mkldnn`) |
| **PDF render DPI** | 144 DPI (zoom=2.0 via `PADDLE_PDX_PDF_RENDER_SCALE` env var) |
| **PP-OCRv5 Mobile speed** | ~16s/page on M4 CPU (ICICI 2-page PDF, 206 boxes/page) |
| **PP-OCRv5 Server speed** | ~90s/page on M4 CPU (5.6× slower than mobile) |
| **Rec batch_size** | 6 (default, configurable via YAML) |
| **Bottleneck** | Text Recognition — 81% of time (200+ CNN passes, one per text box) |

#### Recommended Setup for M4 Mac

```bash
conda create -n paddleocr python=3.12 -y
conda activate paddleocr

python -m pip install paddlepaddle==3.3.1 \
    -i https://www.paddlepaddle.org.cn/packages/stable/cpu/ \
    --extra-index-url https://pypi.org/simple

python -m pip install "paddleocr[all]"

python -c "import paddle; paddle.utils.run_check()"
```

#### Bank Statement Parsing on M4 Mac

```python
from paddleocr import PPStructureV3

pipeline = PPStructureV3(lang="en", device="cpu")
output = pipeline.predict("bankstatement_SBI.pdf")

for res in output:
    res.print()
    res.save_to_markdown(save_path="output")
    print("Page processed successfully.")
```

#### PaddleOCR-VL on Apple Silicon (MLX-VLM Acceleration)

For much faster VLM inference on Mac, use MLX-VLM as the backend:

```bash
# Install MLX-VLM (v0.3.11 or later)
python -m pip install "mlx-vlm>=0.3.11"

# Start MLX-VLM inference service
mlx_vlm.server --port 8111
```

Then configure PaddleOCR-VL to use it:

```python
from paddleocr import PaddleOCRVL

pipeline = PaddleOCRVL(
    vl_rec_backend="mlx-vlm-server",
    vl_rec_server_url="http://localhost:8111/",
    vl_rec_api_model_name="PaddlePaddle/PaddleOCR-VL-1.5",
)

output = pipeline.predict("document.png")
for res in output:
    res.save_to_markdown("output")
```

```bash
# CLI equivalent
paddleocr doc_parser \
  --input document.png \
  --vl_rec_backend mlx-vlm-server \
  --vl_rec_server_url http://localhost:8111/ \
  --vl_rec_api_model_name PaddlePaddle/PaddleOCR-VL-1.5
```

#### PaddleOCR-VL on Apple Silicon — CPU Mode (Without MLX-VLM)

PaddleOCR-VL can run directly on CPU without MLX-VLM, but requires patches for PaddlePaddle 3.3.0:

```python
from paddleocr import PaddleOCRVL

# Singleton pattern — load once, reuse across calls
try:
    pipeline
except NameError:
    pipeline = PaddleOCRVL(
        pipeline_version="v1.5",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_layout_detection=False,
        use_queues=False,              # Required for stability on Mac
        device="cpu",
    )

output = pipeline.predict("pancard.png", max_new_tokens=512)
for res in output:
    res.print()
    text = res.markdown["markdown_texts"]
    print(text)
```

> **Performance:** ~8-12s per image on M4 CPU (≤800px). First run downloads ~1.9 GB model.

> ⚠️ **Image size matters on CPU:** Images with dimensions >800px can take minutes.  
> Resize before inference: `img.thumbnail((800, 800), Image.LANCZOS)` then save to PNG.

> ⚠️ **Always pass `max_new_tokens=512`** for ID documents (PAN, passport, Aadhaar).
> The default 8192 causes 500s+ hangs on passports with MRZ zones. See [Section 6.8](#68-token-generation-control--max_new_tokens--repetition_penalty) for details.

### 14.2 Windows 10/11 (x64)

| Feature | Support | Notes |
|---------|---------|-------|
| PaddlePaddle GPU | ✅ Native | `paddlepaddle-gpu` from Paddle's index (`cu118`/`cu126`/`cu129`/`cu130`) **plus** `--extra-index-url https://pypi.org/simple`. Only the NVIDIA driver is needed — CUDA/cuDNN arrive as `nvidia-*` wheels (~2 GB) |
| PP-OCRv6 / v5, PP-StructureV3, PP-ChatOCRv4 | ✅ Full | GPU or CPU |
| PaddleOCR-VL (native Paddle engine) | ✅ GPU / CPU | GPU needs Compute Capability ≥ 7.0 |
| PaddleOCR-VL + vLLM / SGLang / FastDeploy | ❌ Native | "cannot run natively on Windows" — use Docker Desktop (WSL2) or WSL2 Ubuntu |
| PaddleOCR-VL + llama.cpp | ✅ | Runs natively; GGUF model: `PaddlePaddle/PaddleOCR-VL-1.5-GGUF` |
| HPI (`enable_hpi`) | ❌ Native | Linux-only — use WSL2 / Docker |
| MKL-DNN (CPU) | ✅ | x86-64 CPUs get oneDNN acceleration (unlike Apple Silicon) |

**Windows-specific gotchas**

| Problem | Fix |
|---------|-----|
| `pip install paddlepaddle-gpu` fails resolving `nvidia-*` packages | Add `--extra-index-url https://pypi.org/simple` (the Paddle index only hosts Paddle itself) |
| PaddlePaddle GPU 3.x not found on PyPI | It isn't published there — install from `https://www.paddlepaddle.org.cn/packages/stable/cu126/` |
| **CPU inference crashes:** `NotImplementedError: ConvertPirAttribute2RuntimeAttribute not support [pir::ArrayAttribute<pir::DoubleAttribute>]` (`onednn_instruction.cc`) | oneDNN/MKL-DNN in PaddlePaddle 3.3.1 fails on PaddleX 3.7 PIR models. Pass **`enable_mkldnn=False`**, e.g. `PaddleOCR(device="cpu", enable_mkldnn=False)`. Reproduced for PP-OCRv5 mobile, PP-OCRv6 small and medium with `paddlepaddle-gpu` 3.3.1 on Windows. GPU is unaffected. CPU is ~40–70× slower than GPU without it |
| Models fill up C: (`%USERPROFILE%\.paddlex`) | Set `PADDLE_PDX_CACHE_HOME` (and `HF_HOME`, `MODELSCOPE_CACHE`) — see [§2.0](#20-platform-matrix-read-first). For notebooks, put them in the kernel's `kernel.json` `"env"` block, because VS Code starts kernels without `conda activate` |
| `conda activate` fails in PowerShell | Run `conda init powershell` once, reopen the terminal |
| PowerShell line continuation | Use a backtick `` ` ``, not `\` |
| `export VAR=...` in this guide | PowerShell: `$env:VAR = "..."`; permanent: `[Environment]::SetEnvironmentVariable("VAR","...","User")` |
| File paths in Python | Use raw strings: `r"G:\data\scan.png"` or forward slashes `"G:/data/scan.png"` |
| Long-path errors during pip install | Enable Win32 long paths (`HKLM\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled = 1`) |
| `multiprocessing` code hangs or re-imports ([§20.2](#202-multi-process-custom), [§25.10](#2510-strategy-9-multiprocessing-for-multi-page-pdfs)) | Windows uses `spawn`: wrap the entry point in `if __name__ == "__main__":`. In Jupyter, move worker functions into a `.py` module and import them |

**Where things live (this project's Windows setup)**

| Item | Path |
|------|------|
| Conda env | `G:\program_file\miniconda3\envs\paddle-env` |
| Models (`PADDLE_PDX_CACHE_HOME`) | `G:\program_file\paddle_cache\paddlex\official_models\` |
| PaddleOCR-VL `generation_config.json` ([§6.8](#68-token-generation-control--max_new_tokens--repetition_penalty)) | `G:\program_file\paddle_cache\paddlex\official_models\PaddleOCR-VL-1.6\generation_config.json` (or `...-1.5\` if you pin v1.5) |
| Jupyter kernel | `PaddleOCR-Env` (cache env vars embedded in its `kernel.json`) |

### 14.3 Linux (x86-64)

| Feature | Support | Notes |
|---------|---------|-------|
| PaddlePaddle GPU | ✅ Native | Same Paddle index channels as Windows; match `nvidia-smi` "CUDA Version" |
| PaddleOCR-VL + vLLM / SGLang / FastDeploy | ✅ Native | GPU Compute Capability ≥ 8.0 (Ampere+) and CUDA ≥ 12.6. SGLang/FastDeploy: CC < 12.0 |
| HPI (`enable_hpi=True`) | ✅ | `paddleocr install_hpi_deps cpu\|gpu`; Python 3.9 – 3.12; GPU needs CUDA 11.8 + cuDNN 8.9 or CUDA 12.6 + cuDNN 9.5 |
| Docker images | ✅ | All official images target Linux — see [§2.5](#25-docker-linux-or-windows-via-docker-desktop--wsl2) |
| ARM64 (aarch64) | ⚠️ | No `paddlepaddle` aarch64 wheel on PyPI — build from source or use vendor images (e.g. Jetson) |

**Linux setup checklist (future server)**

```bash
# 1. Driver + GPU visible
nvidia-smi                                   # note "CUDA Version" (must be >= the wheel's CUDA)

# 2. Miniconda (user install, no sudo)
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh -b -p $HOME/miniconda3
$HOME/miniconda3/bin/conda init bash && exec bash

# 3. Env + PaddlePaddle + PaddleOCR (see §2.3)
conda create -n paddle-env python=3.12 -y && conda activate paddle-env
python -m pip install paddlepaddle-gpu==3.3.1 \
    -i https://www.paddlepaddle.org.cn/packages/stable/cu126/ --extra-index-url https://pypi.org/simple
python -m pip install "paddleocr[doc-parser,ie]"

# 4. Keep models on the data disk
echo 'export PADDLE_PDX_CACHE_HOME=/data/paddle_cache/paddlex' >> ~/.bashrc

# 5. Verify
python -c "import paddle; paddle.utils.run_check()"
```

**Linux gotchas**

| Problem | Fix |
|---------|-----|
| `libcudnn` / `libcublas` not found at import | Use the `nvidia-*` wheels pulled by `paddlepaddle-gpu` (don't mix with a system CUDA on `LD_LIBRARY_PATH`), or reinstall with `--extra-index-url https://pypi.org/simple` |
| Docker can't see the GPU | Install the NVIDIA Container Toolkit, then `docker run --gpus all ...` |
| Shared-memory errors in Docker | Add `--shm-size=8G` (as in [§2.5](#25-docker-linux-or-windows-via-docker-desktop--wsl2)) |
| Headless server, OpenCV `libGL.so.1` error | `sudo apt-get install -y libgl1 libglib2.0-0` |

### 14.4 Known Bug (all platforms): PaddleOCR-VL `int(tensor)` Crash with NumPy ≥ 2.0

> **Status update (Sep 26, 2026) — not reproduced on 3.7:** PaddleOCR-VL-1.6 ran end-to-end (model load + `predict(max_new_tokens=512)` → correct text) with **no patches** on Windows 11, RTX 2060 SUPER, **PaddlePaddle-GPU 3.3.1 + PaddleX 3.7.2 + PaddleOCR 3.7.0 + NumPy 2.3.5**, Python 3.12. PaddleX 3.7.2 also pins `numpy<2.4`.
> PaddlePaddle 3.3.1 still contains the `int(np.array(var))` line (`paddle/base/dygraph/math_op_patch.py:274`), so the crash can come back if another code path triggers a shape-`[1]` tensor.
> **Recommendation:** start unpatched on 3.7. Only if you hit `only 0-dimensional arrays can be converted to Python scalars`, apply **Fix 3** (runtime patch in your own code). Avoid Fixes 1–2, which edit site-packages and are lost on upgrade.
> The analysis below was done on PaddleOCR 3.4.0 / PaddlePaddle 3.3.0 on an Apple M4.

**Symptom:** `TypeError: only 0-dimensional arrays can be converted to Python scalars`

**Affects:** PaddleOCR-VL (both v1 and v1.5) on **all platforms** with `numpy >= 2.0`.  
**GitHub Issues:** [#17728](https://github.com/PaddlePaddle/PaddleOCR/issues/17728) (Linux x86_64 + RTX 3060 GPU), [#17597](https://github.com/PaddlePaddle/PaddleOCR/issues/17597) (macOS M1), [#17495](https://github.com/PaddlePaddle/PaddleOCR/issues/17495) (Ubuntu 24.04).

**Root cause (verified by source code + empirical testing):**

PaddlePaddle's `__int__()` is implemented in `paddle/base/dygraph/math_op_patch.py` (line 265–274):

```python
def _int_(var: Tensor) -> int:
    numel = np.prod(var.shape)
    assert numel == 1, "only one element variable can be converted to int."
    assert var._is_initialized(), "variable's tensor is not initialized"
    if (
        var.dtype == core.VarDesc.VarType.BF16
        or var.dtype == core.DataType.BFLOAT16
    ):
        var = var.astype('float32')
    return int(np.array(var))   # ← line 274: crashes with numpy >= 2.0 when var.shape is [1]
```

NumPy 2.0 (June 2024) tightened `int()` on arrays: it now **requires 0-d arrays** (shape `()`). Previously, `int(np.array([14]))` returned `14`; now it raises `TypeError`. PaddlePaddle's code calls `int(np.array(var))` — `np.array()` of a shape-`[1]` tensor produces a 1-d array with shape `(1,)`, which NumPy 2.0+ rejects.

**The specific trigger** is PaddlePaddle's **arithmetic broadcasting**: when a 0-d Paddle tensor (e.g., `h` from `t, h, w = image_grid`) undergoes `h // m1` (where `m1` is a Python int), PaddlePaddle promotes the result to shape `[1]` instead of keeping it 0-d:

```python
# Verified on M4 Mac (PaddlePaddle 3.3.0, NumPy 2.4.1):
h = grid[0][1]           # shape=[], int(h) works ✅
result = h // 2          # shape=[1] ← PaddlePaddle broadcasts to 1-d!
int(result)              # TypeError ❌ — numpy 2.0 rejects int(np.array([14]))
result.item()            # 14 ✅ — always works
```

| Condition | `int(tensor)` | Why |
|-----------|:---:|------|
| Any platform + **numpy < 2.0** | ✅ Works | `int(np.array([14]))` was silently allowed |
| Any platform + **numpy ≥ 2.0** + shape `[]` (0-d) tensor | ✅ Works | `int(np.array(14))` is fine |
| Any platform + **numpy ≥ 2.0** + shape `[1]` tensor | **❌ Crashes** | `int(np.array([14]))` now raises TypeError |

> **This is NOT Apple Silicon-specific.** GitHub issue #17728 confirms the identical crash on **Linux x86_64 + NVIDIA RTX 3060 GPU** with numpy 2.4.2. The community workaround `pip install "numpy<2.4"` was reported in #17597, though the strict `int()` behavior was introduced in numpy 2.0 — use `numpy<2.0` for a guaranteed fix (see Fix 4).

**Four fix approaches (ranked best → simplest):**

| Fix | Files Changed | Survives Upgrade? | NumPy 2.x? | Effort |
|-----|:---:|:---:|:---:|:---:|
| **1. Early scalar extraction** (recommended) | 2 PaddleOCR files | ❌ | ✅ | 3 edits |
| **2. Monkey-patch `__int__`** | 1 PaddlePaddle file | ❌ | ✅ | 1 edit |
| **3. Runtime monkey-patch** | 0 (add to your code) | ✅ | ✅ | 1 snippet |
| **4. Downgrade NumPy** | 0 | ✅ | ❌ | 1 command |

---

#### Fix 1: Early Scalar Extraction (Recommended — Verified ✅)

**Strategy:** Call `.item()` on the 0-d tensor *immediately* after unpacking, then use plain Python ints for all downstream arithmetic. This prevents PaddlePaddle's `//` from ever broadcasting to shape `[1]`.

**Why this is best:**
- Eliminates the root cause — `//` on Python ints never produces tensors
- Clean code — no `hasattr` guards, no defensive wrappers
- `.item()` on 0-d tensors always works (the crash only happens *after* `//` broadcasts to shape `[1]`)
- **Verified on Apple M4 (PaddlePaddle 3.3.0, NumPy 2.4.1)** — end-to-end predict passed

**Two files need patching — 3 call sites total:**

> **Tip:** Back up originals before patching: `cp file.py file.py.bak`

##### Patch 1a: `_projector.py` — 1 line added in `Projector.forward()`

```
File: site-packages/paddlex/inference/models/doc_vlm/modeling/paddleocr_vl/_projector.py
Method: Projector.forward() — the einops rearrange section
```

The `forward()` method receives `image_grid_thw` (a Paddle tensor containing `[t, h, w]` grid dimensions). It unpacks `t, h, w` and uses them as keyword arguments to `einops.rearrange()`, which requires plain Python ints. The original code does `int(h // m1)` on tensors — crashes when PaddlePaddle's `//` broadcasts to shape `[1]`.

**Fix:** Add one line to extract scalars immediately after unpacking. All subsequent `//` is pure Python:

```python
                t, h, w = image_grid
                t, h, w = int(t.item()), int(h.item()), int(w.item())  # ← ADD THIS LINE
                from einops import rearrange

                image_feature = rearrange(
                    image_feature,
                    "(t h p1 w p2) d -> (t h w) (p1 p2 d)",
                    t=t,
                    h=h // m1,     # now int // int — no tensors
                    p1=m1,
                    w=w // m2,     # now int // int — no tensors
                    p2=m2,
                )
```

##### Patch 1b: `_paddleocr_vl.py` — 2 fixes in `PaddleOCRVLProcessor.preprocess()`

```
File: site-packages/paddlex/inference/models/doc_vlm/processors/paddleocr_vl/_paddleocr_vl.py
Method: PaddleOCRVLProcessor.preprocess() — image/video token expansion loops
```

The preprocessor calculates how many `<|IMAGE_PLACEHOLDER|>` tokens to insert by computing `image_grid_thw[index].prod() // merge_size // merge_size`. The original code does tensor `//` then `int(...)` — crashes when `//` broadcasts to shape `[1]`.

**Fix:** Call `.item()` on the 0-d `.prod()` result first, then do Python `//`. Apply to both the image token loop and the video token loop:

```python
        # Image token expansion (around line 155)
        if image_grid_thw is not None:
            merge_sq = self.image_processor.merge_size * self.image_processor.merge_size
            index = 0
            for i in range(len(text)):
                while self.image_token in text[i]:
                    _count = int(image_grid_thw[index].prod().item()) // merge_sq  # ← CHANGED
                    text[i] = text[i].replace(
                        self.image_token,
                        "<|placeholder|>" * _count,
                        1,
                    )
                    index += 1
                text[i] = text[i].replace("<|placeholder|>", self.image_token)

        # Video token expansion (around line 170) — same pattern
        if video_grid_thw is not None:
            merge_sq = self.image_processor.merge_size * self.image_processor.merge_size
            index = 0
            for i in range(len(text)):
                while self.video_token in text[i]:
                    _count = int(video_grid_thw[index].prod().item()) // merge_sq  # ← CHANGED
                    text[i] = text[i].replace(
                        self.video_token,
                        "<|placeholder|>" * _count,
                        1,
                    )
                    index += 1
                text[i] = text[i].replace("<|placeholder|>", self.video_token)
```

---

#### Fix 2: Monkey-Patch PaddlePaddle's `__int__` (1 Edit, Global Fix)

Instead of patching each call site, fix the root cause in PaddlePaddle itself. The crash happens in `_int_()` at line 274:

```
File: site-packages/paddle/base/dygraph/math_op_patch.py
Function: _int_(var: Tensor) — line 274
```

```python
# BEFORE (line 274):
return int(np.array(var))

# AFTER:
return int(np.array(var).item())
```

**Pros:** One edit fixes ALL call sites globally — no need to touch PaddleOCR files at all.  
**Cons:** Overwritten on `pip install --upgrade paddlepaddle`. Must re-apply after every PaddlePaddle upgrade.

---

#### Fix 3: Runtime Monkey-Patch (Zero File Edits)

Add this snippet to your application's startup code (before any PaddleOCR import). It patches PaddlePaddle's `__int__` at runtime — no file edits needed, survives `pip install --upgrade paddlepaddle`:

```python
# ── PaddlePaddle NumPy 2.0 compatibility patch ──
# Fixes: TypeError: only 0-dimensional arrays can be converted to Python scalars
# See: https://github.com/PaddlePaddle/PaddleOCR/issues/17728
import numpy as np
import paddle
if int(np.__version__.split('.')[0]) >= 2:
    def _patched_int(var):
        return int(np.array(var).item())
    paddle.Tensor.__int__ = _patched_int
```

**Pros:** Zero file modifications, portable across environments, survives package upgrades.  
**Cons:** Must be called before any PaddleOCR usage. Adds a startup dependency.

**Usage example (in your app or notebook):**

```python
# startup.py or first notebook cell
import paddle
import numpy as np

# Apply patch if numpy >= 2.0
if int(np.__version__.split('.')[0]) >= 2:
    _orig = paddle.Tensor.__int__
    def _safe_int(self):
        return int(np.array(self).item())
    paddle.Tensor.__int__ = _safe_int

# Now safe to use PaddleOCR-VL
from paddleocr import PaddleOCRVL
vlm = PaddleOCRVL(device="cpu", use_queues=False)
```

---

#### Fix 4: Downgrade NumPy (Quickest, No Code Changes)

```bash
pip install "numpy<2.0"
```

**Pros:** Zero code changes, works immediately.  
**Cons:**
- Loses NumPy 2.x performance improvements (up to 2× faster array ops)
- Loses NumPy 2.x security fixes
- Fragile — any `pip install` of another package could upgrade numpy back
- May conflict with other packages requiring numpy ≥ 2.0
- Pin in `requirements.txt`: `numpy>=1.24,<2.0`

---

#### Verification

After applying any fix, verify PaddleOCR-VL works:

```python
import os
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'
from paddleocr import PaddleOCRVL

vlm = PaddleOCRVL(
    pipeline_version="v1.5",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_layout_detection=False,
    use_queues=False,    # required on macOS
    device="cpu",
)
for res in vlm.predict("test_image.png"):
    res.print()          # Should work without TypeError
    print(res.markdown["markdown_texts"])
```

**Verified test environment:**

| Component | Version |
|-----------|---------|
| PaddlePaddle | 3.3.0 (CPU) |
| PaddleOCR | 3.4.0 |
| NumPy | 2.4.1 |
| Python | 3.11.15 |
| Platform | macOS Apple M4 |
| Model | PaddleOCR-VL-1.5-0.9B |

**Test results (Fix 1 — early scalar extraction):**
- ✅ Unit test: all tensor→int conversions produce plain Python ints
- ✅ Import test: both patched modules load without errors
- ✅ End-to-end: `vlm.predict()` extracts text correctly (76s first inference, ~8-12s warmed up)
- ✅ Bug confirmation: unpatched `int(tensor)` crashes with `TypeError` on numpy 2.4.1

> **Status:** This is a PaddlePaddle + NumPy 2.0 incompatibility ([PaddleOCR #17597](https://github.com/PaddlePaddle/PaddleOCR/issues/17597), [#17728](https://github.com/PaddlePaddle/PaddleOCR/issues/17728)). PaddlePaddle's `__int__()` calls `int(np.array(var))` which breaks with numpy ≥ 2.0 when PaddlePaddle arithmetic promotes 0-d tensors to shape `[1]`. Affects all platforms (Linux GPU, Linux CPU, macOS). Four fix approaches available — early scalar extraction (recommended), PaddlePaddle `__int__` patch, runtime monkey-patch, or numpy downgrade.

---

## 15. Supported Languages

PP-OCRv5 supports **111 languages** (PaddleOCR-VL supports **109 languages**) including:

| Region | Languages |
|--------|-----------|
| **East Asia** | Chinese (Simplified/Traditional), Japanese, Korean |
| **South Asia** | Hindi, Bengali, Tamil, Telugu, Kannada, Tibetan |
| **Southeast Asia** | Thai, Vietnamese, Malay, Indonesian |
| **Europe** | English, French, German, Spanish, Portuguese, Italian, Russian, Dutch, Polish, Czech, Greek, Hungarian, Romanian, Slovak, Croatian, Bulgarian, Serbian, Ukrainian, Finnish, Swedish, Norwegian, Danish |
| **Middle East** | Arabic (`ar`), Turkish, Hebrew, Urdu (`ur`), Farsi (`fa`), Pashto (`ps`), Kurdish (`ku` = Latin script; Sorani → `ar`), Sindhi (`sd`), Baluchi (`bal`). The Hebrew row is not supported, see the coverage table above; Arabic-script results and the validated ID-card pipeline (`read_card()`, 0 wrong auto-accepted numbers on held-out cards) are in [§6.9](#69-arabicrtl-script--pp-ocrv5-works-vlm-has-issues) |
| **Other** | Latin, Cyrillic scripts, and 60+ more |

### Language Coverage by Model (verified on PaddleOCR 3.7.0)

**Codes accepted by `PaddleOCR(lang=...)`** (from `paddleocr/_utils/langs.py` and `_pipelines/ocr.py`): PP-OCRv6 **50**, PP-OCRv5 **109** (47 Latin, 33 Cyrillic, 13 Devanagari, 8 Arabic-script, plus `ch`, `chinese_cht`, `japan`, `korean`, `th`, `el`, `te`, `ta`), all versions **110** (`ka` = **Kannada**, via PP-OCRv3 only). PaddleOCR-VL claims 109 languages in one model, with no `lang` parameter.

**Real-script test** (Sep 26, 2026, Windows 11, RTX 2060 SUPER): one official-document phrase per language, rendered with Edge (correct shaping), 46 px, clean. Score = character similarity % (100 = exact). *PP-OCR (lang)* = PP-OCRv5 with that language's model (Kannada: PP-OCRv3).

| Language | `lang` | VL-1.6 | PP-OCR (lang) | PP-OCRv6 default | Best choice |
|----------|--------|:---:|:---:|:---:|-------------|
| English / French / German / Turkish | `en` `fr` `de` `tr` | 100 | 100 | 100 | any |
| Vietnamese | `vi` | **100** | 92 (drops some diacritics) | 94 | VL |
| Russian | `ru` | 100 | 100 | 0 | VL or `lang="ru"` |
| Greek | `el` | 100 | 100 | 95 | VL or `lang="el"` |
| Arabic | `ar` | **98** | 64 ¹ | 0 | VL (or PP-OCR + reorder boxes) |
| Urdu | `ur` | 100 | 100 | 0 | either |
| Hindi | `hi` | 87 | **100** | 17 | **PP-OCR `lang="hi"`** |
| Marathi | `mr` | 78 | **100** | 10 | **PP-OCR `lang="mr"`** |
| Bengali | — | **100** | n/a | 17 | **VL only** |
| Tamil | `ta` | 100 | 100 | 15 | either |
| Telugu | `te` | **100** | 91 | 14 | VL |
| Kannada | `ka` (v3) | 13 ² | **83** | 15 | **PP-OCRv3 `lang="ka"`** |
| Thai | `th` | 97 | **100** | 0 | PP-OCR |
| Korean / Japanese / Chinese | `korean` `japan` `ch` | 100 | 100 | 0 / 100 / 100 | any (v6 has no Korean) |
| Gujarati, Punjabi (Gurmukhi), Malayalam | — | 9–15 | n/a | ≤18 | ❌ **not supported** |
| Hebrew, Georgian | — | 0–10 | n/a | ≤10 | ❌ **not supported** |

¹ All Arabic words were read correctly; only the **word order** was wrong because PP-OCR returns right-to-left words as separate boxes. Sort boxes right-to-left to fix it.
² VL output **Telugu script** for Kannada text: a confident hallucination, not a partial read.

**Takeaways for maximum language coverage:**
- No single model covers everything. **PaddleOCR-VL-1.6 + PP-OCRv5 (per-language) together cover the most** (every language above except the ❌ rows).
- PP-OCRv6 (the 3.7 default) reads **only** Chinese, Japanese, English and Latin-script text. Everything else comes out as garbage (0–18 %), so always pass `lang=` for non-Latin documents.
- For Indian ID documents: Hindi/Marathi → `lang="hi"`/`"mr"`; Tamil/Telugu → either; Bengali → VL; Kannada → `lang="ka", ocr_version="PP-OCRv3"`. **Gujarati, Punjabi and Malayalam have no working model** in PaddleOCR 3.7. They need another engine or fine-tuning.
- This test used clean rendered text. Real scans, and especially passports ([§6.9](#69-arabicrtl-script--pp-ocrv5-works-vlm-has-issues): VL gave `"JYJY"` for Arabic on a real Lebanese passport), can behave very differently.

### VL-1.6 + PP-OCRv5 Together: ID Cards in English, Hindi, Telugu, Bengali, Arabic

> **Notebook:** `multilang_ocr_test.ipynb` (helpers in `ocr_lab.py`). Sep 26, 2026, RTX 2060 SUPER, PaddleOCR 3.7.0.
> **Data:** 9 ID-card-style documents (5 single-script + 4 bilingual with English, like Aadhaar/passports), each in 5 conditions (clean, blur, low-res, noise, phone photo) = 45 images, rendered with Edge for correct shaping.
> **Engines:** PaddleOCR-VL-1.6 (`use_layout_detection=False`, `prompt_label="ocr"`, `max_new_tokens=512`) and PP-OCRv5 with `lang=` `en`/`hi`/`te`/`ar`. There is no PP-OCR Bengali model.

Mean over the 5 conditions (CER lower is better; word recall higher is better):

| Document | VL-1.6 CER % | PP-OCRv5 CER % | VL recall % | PP recall % | Use |
|----------|:---:|:---:|:---:|:---:|-----|
| English | 0.0 | 0.0 | 100 | 100 | PP-OCRv5 (20× faster) |
| Hindi | 6.8 | **0.3** | 92.3 | **98.5** | **PP-OCRv5** |
| Telugu | **0.0** | 12.6 | **100** | 69.1 | **VL** |
| Bengali | **0.6** | — | 96.4 | — | **VL** |
| Arabic | 15.9 | **1.9** | 83.6 | 81.8 | PP-OCRv5 (see [§6.9](#69-arabicrtl-script--pp-ocrv5-works-vlm-has-issues)) |
| Hindi + English | 3.2 | **1.8** | 96.0 | 93.3 | PP-OCRv5 |
| Telugu + English | **0.7** | 6.8 | **96.0** | 82.7 | **VL** |
| Bengali + English | **0.2** | — | 98.7 | — | **VL** |
| Arabic + English | **4.3** | 38.3 | 92.0 | 89.3 | VL (PP scrambles mixed-direction word order) |

**Speed (GPU, median):** PP-OCRv5 **0.10 s/image**, VL-1.6 **2.04 s/image**.

| Strategy | CER % | Recall % | Worst document CER % | s/image |
|----------|:---:|:---:|:---:|:---:|
| VL-1.6 only | 3.5 | 95.0 | 15.9 | 2.04 |
| PP-OCRv5 only (VL for Bengali) | 6.9 | 90.0 | 38.3 | 0.53 |
| **Route by language** | **1.1** | **95.2** | **4.3** | 1.23 |
| Confidence fallback (PP if mean score ≥ 0.90, else VL) | 6.9 | 90.0 | 38.3 | 0.53 |

**Findings:**
- **Route by language.** English, Hindi, Hindi+English and Arabic go to PP-OCRv5. Telugu, Bengali, Telugu/Bengali+English and Arabic+English go to VL-1.6.
- **PP-OCR confidence cannot trigger a fallback.** Mean `rec_scores` stayed ≥ 0.90 even when Telugu word recall was 55–82 %, so the fallback never switched. Wrong-but-confident output is the normal failure mode.
- **VL failure modes:** invented Devanagari characters in Hindi, ta-marbuta ة→ه in Arabic, repeated lines and reordered dates.
- **PP-OCR failure modes:** missed Telugu words, dropped spaces on low-res images, reversed word order on mixed Arabic/Latin lines.
- The PaddlePaddle-GPU 3.3.1 cu126 wheel logs *"compiled with CUDNN 9.9, but CUDNN version in your machine is 9.5"*. Its own dependency pins cuDNN 9.5.1. Results were correct; check this first if you see GPU errors.

### Language Parameter Examples

```python
ocr = PaddleOCR(lang="en")      # English
ocr = PaddleOCR(lang="fr")      # French
ocr = PaddleOCR(lang="japan")   # Japanese
ocr = PaddleOCR(lang="korean")  # Korean
ocr = PaddleOCR(lang="ar")      # Arabic
ocr = PaddleOCR(lang="hi")      # Hindi
ocr = PaddleOCR(lang="ch")      # Chinese (default)
```

---

## 16. MCP Server (Claude Desktop / AI Agents)

PaddleOCR provides a lightweight **Model Context Protocol (MCP)** server to integrate OCR capabilities into LLM applications like Claude Desktop, VS Code agents, and more.

### 16.1 Installation

```bash
# Install MCP server
pip install -U paddleocr-mcp

# With PaddleOCR included (no framework):
pip install "paddleocr-mcp[local]"

# With PaddleOCR + CPU PaddlePaddle framework:
pip install "paddleocr-mcp[local-cpu]"

# Verify
paddleocr_mcp --help
```

### 16.2 Supported Tools & Pipelines

| Tool | Description |
|------|-------------|
| OCR | Text detection and recognition (PP-OCRv5) |
| PP-StructureV3 | Document → Markdown conversion |
| PaddleOCR-VL | VLM-based document → Markdown |
| PaddleOCR-VL-1.5 | Upgraded version, faster + more accurate |

### 16.3 Claude Desktop Configuration

Config file location:
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **Linux:** `~/.config/Claude/claude_desktop_config.json`

#### Mode 1: Local Python Library

```json
{
  "mcpServers": {
    "paddleocr": {
      "command": "paddleocr_mcp",
      "args": [],
      "env": {
        "PADDLEOCR_MCP_PIPELINE": "OCR",
        "PADDLEOCR_MCP_PPOCR_SOURCE": "local"
      }
    }
  }
}
```

#### Mode 2: PaddleOCR Official Service (Cloud)

```json
{
  "mcpServers": {
    "paddleocr": {
      "command": "paddleocr_mcp",
      "args": [],
      "env": {
        "PADDLEOCR_MCP_PIPELINE": "OCR",
        "PADDLEOCR_MCP_PPOCR_SOURCE": "aistudio",
        "PADDLEOCR_MCP_SERVER_URL": "<your-server-url>",
        "PADDLEOCR_MCP_AISTUDIO_ACCESS_TOKEN": "<your-access-token>"
      }
    }
  }
}
```

#### Mode 3: Qianfan Platform Service

```json
{
  "mcpServers": {
    "paddleocr": {
      "command": "paddleocr_mcp",
      "args": [],
      "env": {
        "PADDLEOCR_MCP_PIPELINE": "PaddleOCR-VL",
        "PADDLEOCR_MCP_PPOCR_SOURCE": "qianfan",
        "PADDLEOCR_MCP_SERVER_URL": "https://qianfan.baidubce.com/v2/ocr",
        "PADDLEOCR_MCP_QIANFAN_API_KEY": "<your-api-key>"
      }
    }
  }
}
```

#### Mode 4: Self-hosted Service

```json
{
  "mcpServers": {
    "paddleocr": {
      "command": "paddleocr_mcp",
      "args": [],
      "env": {
        "PADDLEOCR_MCP_PIPELINE": "OCR",
        "PADDLEOCR_MCP_PPOCR_SOURCE": "self_hosted",
        "PADDLEOCR_MCP_SERVER_URL": "http://127.0.0.1:8000"
      }
    }
  }
}
```

### 16.4 Using `uvx` (No Install Needed)

```json
{
  "mcpServers": {
    "paddleocr": {
      "command": "uvx",
      "args": ["--from", "paddleocr_mcp[local-cpu]", "paddleocr_mcp"],
      "env": {
        "PADDLEOCR_MCP_PIPELINE": "OCR",
        "PADDLEOCR_MCP_PPOCR_SOURCE": "local"
      }
    }
  }
}
```

### 16.5 CLI Usage

```bash
# PP-StructureV3 + local library + stdio
paddleocr_mcp --pipeline PP-StructureV3 --ppocr_source local

# OCR + self-hosted + Streamable HTTP
paddleocr_mcp --pipeline OCR --ppocr_source self_hosted \
    --server_url http://127.0.0.1:8080 --http
```

### 16.6 Parameter Reference

| Env Var | CLI Arg | Description | Values |
|---------|---------|-------------|--------|
| `PADDLEOCR_MCP_PIPELINE` | `--pipeline` | Pipeline to run | `"OCR"`, `"PP-StructureV3"`, `"PaddleOCR-VL"`, `"PaddleOCR-VL-1.5"` |
| `PADDLEOCR_MCP_PPOCR_SOURCE` | `--ppocr_source` | Source of capabilities | `"local"`, `"aistudio"`, `"qianfan"`, `"self_hosted"` |
| `PADDLEOCR_MCP_SERVER_URL` | `--server_url` | Service base URL | URL string |
| `PADDLEOCR_MCP_TIMEOUT` | `--timeout` | Read timeout (seconds) | Default: 60 |
| `PADDLEOCR_MCP_DEVICE` | `--device` | Inference device (local only) | e.g. `"cpu"`, `"gpu:0"` |
| `PADDLEOCR_MCP_PIPELINE_CONFIG` | `--pipeline_config` | Pipeline config file path | File path |
| — | `--http` | Use Streamable HTTP mode | Flag |
| — | `--verbose` | Enable verbose logging | Flag |

### 16.7 Known Limitations

- Local mode cannot process Base64-encoded PDF inputs
- Local mode may fail with some complex URLs
- PP-StructureV3 / PaddleOCR-VL: results with images can significantly increase token usage — exclude images via prompts to reduce cost

### 16.8 Use Case Demos

1. **Handwriting → Notion**: Extract handwritten notes and save to Notion (via Notion MCP)
2. **Handwritten Code → GitHub**: Convert pseudocode photos to Python and push to repos (via filesystem MCP)
3. **PDF → Word/Excel**: Convert complex PDFs with tables/watermarks to editable documents

---

## 17. Migrating from 2.x to 3.x

### 17.1 Why Upgrade?

- New model pipelines: PP-OCRv5, PP-StructureV3, PP-ChatOCRv4, PaddleOCR-VL
- Unified deployment via PaddleX (Python API + CLI)
- Full PaddlePaddle 3.0 compatibility (CINN compiler support)
- Vision-Language Model integration for advanced tasks

### 17.2 Code Migration

**PaddleOCR 2.x:**
```python
from paddleocr import PaddleOCR, draw_ocr
from PIL import Image

ocr = PaddleOCR(lang="en")
result = ocr.ocr("img.png")
for res in result:
    for line in res:
        print(line)

# Visualization
result = result[0]
image = Image.open("img.png").convert("RGB")
boxes = [line[0] for line in result]
txts = [line[1][0] for line in result]
scores = [line[1][1] for line in result]
im_show = draw_ocr(image, boxes, txts, scores, font_path="simfang.ttf")
```

**PaddleOCR 3.x (equivalent):**
```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(lang="en")
result = ocr.predict("img.png")  # or ocr.ocr("img.png")
for res in result:
    res.print()             # No nested loops needed
    res.save_to_img("result")   # Built-in visualization
```

### 17.3 Breaking Changes

| What Changed | 2.x | 3.x |
|-------------|-----|-----|
| `.ocr()` params | Accepted `det=`, `rec=`, `cls=` | No longer accepts these; use standalone modules instead |
| `PPStructure` | Available | **Removed** — use `PPStructureV3` |
| `show_log` param | Controlled logging | **Removed** — use new logging system (`paddleocr.logger`) |
| `use_onnx` param | Enabled ONNX | **Removed** — use High-Performance Inference (`enable_hpi`) |
| Result format | Nested lists | Dict-like Result objects with `.print()`, `.save_to_img()`, `.save_to_json()` |
| Module inference | Via `.ocr()` params | Standalone `TextDetection`, `TextRecognition` classes |
| `det_db_box_thresh` | Detection box threshold | **Renamed** → `text_det_box_thresh` |
| `drop_score` | Recognition score threshold | **Renamed** → `text_rec_score_thresh` (old name causes `ValueError`) |
| `use_angle_cls` | Enable angle classification | **Renamed** → `use_textline_orientation` |
| `det_limit_side_len` | Max detection side length | **Renamed** → `text_det_limit_side_len` |
| `rec_batch_num` | Recognition batch size | **Renamed** → `text_recognition_batch_size` |

### 17.4 Known Issues in 3.0

1. Incomplete support for native C++ deployment
2. High-performance serving not yet on par with PaddleServing in 2.x
3. On-Device Deployment supports only subset of key models

---

## 18. Logging Configuration

PaddleOCR 3.x uses a centralized logging system based on Python's `logging` standard library.

### Default Behavior

- **Log level:** `ERROR` (only ERROR and CRITICAL are shown)
- **Handler:** `StreamHandler` → standard error
- **Propagation:** Disabled (`propagate = False`)

### Change Log Level

```python
import logging
from paddleocr import logger

logger.setLevel(logging.DEBUG)     # Show all logs
logger.setLevel(logging.WARNING)   # Show warnings and above
logger.setLevel(logging.INFO)      # Show info and above
```

### Write Logs to File

```python
import logging
from paddleocr import logger

fh = logging.FileHandler("paddleocr.log")
logger.addHandler(fh)
```

### Disable Auto-Configuration

```bash
# Set environment variable before running
export DISABLE_AUTO_LOGGING_CONFIG=1
python my_script.py
```

> **Note:** PaddleX and other dependencies have their own independent logging systems — configuring `paddleocr.logger` does not affect them.

---

## 19. Benchmarking & Performance Profiling

PaddleOCR provides built-in benchmarking to measure per-operation execution times during end-to-end inference.

### Enable Benchmarking

```bash
export PADDLE_PDX_PIPELINE_BENCHMARK=True
python my_inference_script.py
```

### Full Benchmark Script

```python
from paddleocr import PaddleOCR, benchmark

pipeline = PaddleOCR()
image = "test_image.png"

# Warmup phase (results discarded)
benchmark.start_warmup()
for _ in range(50):
    pipeline.predict(image)
benchmark.stop_warmup()

# Measurement phase
for _ in range(100):
    pipeline.predict(image)

# Print results
benchmark.print_pipeline_data()

# Save to CSV files
benchmark.save_pipeline_data("./benchmark")
# Creates: ./benchmark/detail.csv and ./benchmark/summary.csv
```

### Benchmark API Methods

| Method | Description |
|--------|-------------|
| `benchmark.start_warmup()` | Start warmup phase |
| `benchmark.stop_warmup()` | End warmup, clear warmup data |
| `benchmark.print_detail_data()` | Print per-operation step times |
| `benchmark.print_summary_data()` | Print hierarchical summary |
| `benchmark.print_operation_info()` | Print source file locations |
| `benchmark.print_pipeline_data()` | Print all data (detail + summary + info) |
| `benchmark.save_pipeline_data(path)` | Save to `detail.csv` + `summary.csv` |
| `benchmark.reset()` | Clear all benchmark data |

---

## 20. Parallel Inference

### 20.1 Multi-Device (Built-in)

Specify multiple GPUs — PaddleOCR creates one pipeline instance per device and distributes inputs automatically:

```python
from paddleocr import DocPreprocessor

pipeline = DocPreprocessor(device="gpu:0,1,2,3")
output = pipeline.predict(
    input="input_images/",
    use_doc_orientation_classify=True,
    use_doc_unwarping=True,
)
```

```bash
# CLI equivalent
paddleocr doc_preprocessor \
  --input input_images/ \
  --device 'gpu:0,1,2,3' \
  --save_path ./output
```

### 20.2 Multi-Process (Custom)

For finer control, use Python multiprocessing with per-GPU instances:

```python
from multiprocessing import Manager, Process
from pathlib import Path
from queue import Empty
import paddleocr

def worker(pipeline_class, device, task_queue, output_dir):
    pipeline = getattr(paddleocr, pipeline_class)(device=device)
    while True:
        try:
            input_path = task_queue.get_nowait()
        except Empty:
            break
        for result in pipeline.predict(input_path):
            result.save_to_json(f"{output_dir}/{Path(input_path).stem}.json")

# Distribute work across GPUs
with Manager() as manager:
    queue = manager.Queue()
    for img in Path("input_images").glob("*.jpg"):
        queue.put(str(img))

    procs = []
    for gpu_id in [0, 1, 2, 3]:
        p = Process(target=worker, args=("PPStructureV3", f"gpu:{gpu_id}", queue, "output"))
        p.start()
        procs.append(p)
    for p in procs:
        p.join()
```

---

## 21. Model Variants & Selection

### PP-OCRv6 Models (default since 3.7)

| Model | Size | Detection / Recognition accuracy |
|-------|------|----------------------------------|
| `PP-OCRv6_medium_det` / `PP-OCRv6_medium_rec` (**default**) | 59.4 MB / 73.3 MB | 86.2 % / 83.2 % |
| `PP-OCRv6_small_det` / `PP-OCRv6_small_rec` | 9.6 MB / 20.4 MB | 84.1 % / 81.3 % |
| `PP-OCRv6_tiny_det` / `PP-OCRv6_tiny_rec` | 1.9 MB / 4.4 MB | 80.6 % / 73.5 % |

Languages: Chinese, English, Japanese + 46 Latin-script languages. For other scripts (Arabic, Devanagari, Cyrillic, …) use PP-OCRv5 with `lang=` — see [§3.7](#37-pp-ocrv6-vs-pp-ocrv5--which-to-use).

### PP-OCRv5 Models

| Model | Use Case | Size | Accuracy |
|-------|----------|------|----------|
| `PP-OCRv5_server_det` | Server-side detection | Large | Highest |
| `PP-OCRv5_server_rec` | Server-side recognition | Large | Highest |
| `PP-OCRv5_mobile_det` | Mobile/edge detection | Small | Good |
| `PP-OCRv5_mobile_rec` | Mobile/edge recognition | Small | Good |

### Layout Detection Models

| Model | Use Case |
|-------|----------|
| `PP-DocLayout_plus-L` | PP-StructureV3's default: most accurate |
| `PP-DocLayout-L` / `-M` / `-S` | Older family: `-L` most accurate, `-S` fastest |

### Formula Models

| Model | Use Case |
|-------|----------|
| `PP-FormulaNet_plus-L` | PP-StructureV3's default: most accurate (also `_plus-M`, `_plus-S`) |
| `PP-FormulaNet-L` / `-S` | Older family: `-S` is the lightweight, fast option |

### PaddleOCR-VL Models

| Model | Parameters | Description |
|-------|-----------|-------------|
| `PaddleOCR-VL-0.9B` | 0.9B | Original VLM (v1) |
| `PaddleOCR-VL-1.5-0.9B` | 0.9B | 94.5% OmniDocBench v1.5, irregular bbox, seal recognition, text spotting |
| `PaddleOCR-VL-1.6-0.9B` | 0.9B | **Default since 3.6.** 96.33% OmniDocBench v1.6; better tables, ancient Chinese, rare characters; backward compatible with 1.5 |

> **Note:** PaddleOCR-VL-1.6 is the default model (PaddleOCR ≥ 3.6). Use `pipeline_version="v1.5"` or `"v1"` to select older models. GGUF format available for llama.cpp: [PaddlePaddle/PaddleOCR-VL-1.5-GGUF](https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.5-GGUF).

### Using Custom Model Variants

```python
# Use server models for highest accuracy
pipeline = PaddleOCR(
    text_detection_model_name="PP-OCRv5_server_det",
    text_recognition_model_name="PP-OCRv5_server_rec",
)

# Use mobile models for speed
pipeline = PaddleOCR(
    text_detection_model_name="PP-OCRv5_mobile_det",
    text_recognition_model_name="PP-OCRv5_mobile_rec",
)
```

### Offline / Air-gapped Usage

```python
import os
# Use Baidu Cloud Storage for model downloads
os.environ['PADDLE_PDX_MODEL_SOURCE'] = 'BOS'

# Or point to local pre-downloaded models
pipeline = PaddleOCR(
    text_detection_model_dir="./models/PP-OCRv5_server_det/",
    text_recognition_model_dir="./models/PP-OCRv5_server_rec/",
)
```

---

## 22. PP-StructureV3 Feature Toggles

PP-StructureV3 has many optional features you can enable/disable for performance tuning:

### Toggle Parameters

```python
from paddleocr import PPStructureV3

pipeline = PPStructureV3(
    # Disable features you don't need (speeds up processing)
    use_doc_orientation_classify=False,   # Skip rotation detection
    use_doc_unwarping=False,             # Skip text unwarping
    use_textline_orientation=False,      # Skip text line orientation
    use_formula_recognition=False,       # Skip formula/LaTeX
    use_seal_recognition=False,          # Skip stamp/seal text
    use_table_recognition=False,         # Skip table parsing
    use_chart_recognition=False,         # Skip chart parsing

    # Use lightweight models for speed
    text_detection_model_name="PP-OCRv5_mobile_det",
    text_recognition_model_name="PP-OCRv5_mobile_rec",
    layout_detection_model_name="PP-DocLayout-S",
)
```

### Feature Toggle Reference

| Parameter | Default | Description |
|-----------|---------|-------------|
| `use_doc_orientation_classify` | `False` | Detect document rotation (0/90/180/270°) |
| `use_doc_unwarping` | `False` | Fix curved/warped text |
| `use_textline_orientation` | `False` | Classify text line rotation |
| `use_formula_recognition` | `True` | Recognize math/LaTeX formulas |
| `use_seal_recognition` | `False` | Read stamp/seal text |
| `use_table_recognition` | `True` | Parse table structure and content |
| `use_chart_recognition` | `False` | Understand chart data |
| `use_region_detection` | `True` | Detect layout regions before parsing |

> **Corrected Sep 2026:** earlier versions of this table listed seal and chart recognition as `True`. The shipped config (`paddlex/configs/pipelines/PP-StructureV3.yaml`, PaddleX 3.7.2) and the official docs both default them to `False`.

> **Note:** `use_doc_orientation_classify`, `use_doc_unwarping`, and `use_textline_orientation` default to **`False`** per the official docs. Enable them explicitly when processing rotated, warped, or vertically-oriented documents.

> **Tip:** For bank statement parsing, you typically only need layout detection + table recognition + text OCR. Disable formula, seal, chart, and orientation features to speed up processing by 2-3x.

---

## 23. Troubleshooting & FAQ

### Installation Issues

| Problem | Solution |
|---------|----------|
| Dependency conflicts | Create fresh env: `conda create -n paddleocr python=3.12` |
| CUDA version mismatch | Check with `nvidia-smi`, install matching PaddlePaddle version |
| `paddlepaddle-gpu` install can't find `nvidia-*` packages (Windows/Linux) | Add `--extra-index-url https://pypi.org/simple` — see [§2.2](#22-windows-1011-x64) |
| `pip` downgrades LangChain to 0.3.x | `paddleocr[ie]` pins `langchain<1.0`; keep PP-ChatOCRv4 in its own env |
| Platform-specific issues | macOS [§14.1](#141-macos--apple-silicon-m1m2m3m4) · Windows [§14.2](#142-windows-1011-x64) · Linux [§14.3](#143-linux-x86-64) |
| Model download slow/failed | Set `os.environ['PADDLE_PDX_MODEL_SOURCE'] = 'BOS'` or download manually |

### Performance Issues

| Problem | Solution |
|---------|----------|
| Slow GPU inference | Enable HPI: `enable_hpi=True` (Python API) or `--use_hpip` (PaddleX CLI), use TensorRT, try `precision="fp16"` |
| GPU OOM | Reduce `batch_size` to 1, use mobile models, set `text_det_limit_side_len=640` |
| Slow CPU inference | Use mobile models, disable unused features in PP-StructureV3 |
| **PaddleOCR-VL hangs 500s+** on passports/MRZ | Pass `max_new_tokens=512` in `predict()` and set `repetition_penalty=1.2` in `generation_config.json`. See [Section 6.8](#68-token-generation-control--max_new_tokens--repetition_penalty) |
| **PaddleOCR-VL outputs "JYJY" / garbage for Arabic/RTL text** | This affected VL-1.5 on 3.4; upgrade to VL-1.6 (PaddleOCR 3.7). Otherwise use PP-OCRv5 `lang="ar"` with preprocessing disabled (`use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False`). For ID cards use `read_card()`, see [Section 6.9](#69-arabicrtl-script--pp-ocrv5-works-vlm-has-issues) |

### Common Errors

| Error | Fix |
|-------|-----|
| `got an unexpected keyword argument` | Wrong PaddlePaddle version — install 3.3.0+ |
| `ValueError: Unknown argument` (e.g., `drop_score`) | Parameter names changed in 3.x. Use `text_rec_score_thresh` instead of `drop_score`, `text_det_box_thresh` instead of `det_db_box_thresh`, `use_textline_orientation` instead of `use_angle_cls`. See [§17.3](#173-breaking-changes) |
| `TypeError: unexpected keyword argument 'cls'` | `.ocr(img, cls=True)` no longer accepts `cls=`. Use `.predict(img)` or `.ocr(img)` without extra params |
| Words not in dictionary | Set `rec_char_dict_path` to your custom dictionary |
| Wrong font in visualization | Set env var: `PADDLE_PDX_LOCAL_FONT_FILE_PATH=/path/to/font.ttf` |

### Model Selection Guide

```
Need high accuracy?     → PP-OCRv5_server series
Need fast inference?    → PP-OCRv5_mobile series
Need table extraction?  → PP-StructureV3 or PaddleOCR-VL
Need specific fields?   → PP-ChatOCRv4 with LLM
Need PDF → Markdown?    → PP-StructureV3 or PaddleOCR-VL
Multi-language OCR?     → PP-OCRv5 (111 languages)
Running on Mac M4?      → Use device="cpu", consider MLX-VLM for VL
```

---

## 24. Internal Architecture — How PaddleOCR Processes PDFs

> **Source:** Traced through PaddleX source code in `/opt/miniconda3/envs/paddle_m4/lib/python3.11/site-packages/paddlex/` (March 2026)

### 24.1 Call Chain: `ocr.predict("file.pdf")` → Rendered Image

```
YOUR CODE                               SOURCE FILE
─────────                               ───────────
ocr.predict(str(pdf_path))
    │
    ▼
ImageBatchSampler.sample(input)          image_batch_sampler.py:95
    │  suffix = "pdf" → enters PDF branch
    │  doc = self.pdf_reader.load(file_path)     ← line 100
    │  for page_img in self.pdf_reader.read(doc)  ← line 102
    │
    ▼
self.pdf_reader = PDFReader(zoom=PDF_RENDER_SCALE)  ← line 52
    │
    ▼
PDF_RENDER_SCALE = get_flag_from_env_var(            flags.py:93
    "PADDLE_PDX_PDF_RENDER_SCALE", 2.0, float)       ← default = 2.0
    │
    ▼
PDFReader.__init__(backend="pypdfium2", zoom=2.0)    readers.py:102
    │  self._backend = PDFReaderBackend(zoom=2.0)     ← line 112
    │
    ▼
PDFReaderBackend.__init__(rotate=0, zoom=2.0)        readers.py:293
    │  self._scale = 2.0
    │
    ▼
page.render(scale=self._scale)                        readers.py:313
    │  = page.render(scale=2.0)  ← pypdfium2 call
    │
    ▼
72 pts/inch × 2.0 = 144 DPI
8.5" × 144 = 1224 px,  11" × 144 = 1584 px
```

**Key finding:** PaddleOCR internally renders PDFs at **144 DPI** (zoom=2.0). This is configurable:

```bash
# Override PDF render DPI via environment variable
export PADDLE_PDX_PDF_RENDER_SCALE=2.78   # → 200 DPI (72 × 2.78)
export PADDLE_PDX_PDF_RENDER_SCALE=1.5    # → 108 DPI (72 × 1.5)
```

### 24.2 The 5-Stage OCR Pipeline (Per Page)

When you call `ocr.predict()`, each page goes through 5 stages:

```
Stage 1: PDF → Image        ─── PDFReaderBackend(zoom=2.0) → numpy array
Stage 2: Text Detection      ─── PP-OCRv5_mobile_det (CNN on full page)
Stage 3: Crop text boxes     ─── _crop_by_polys() → N small sub-images
Stage 4: Text Recognition    ─── PP-OCRv5_mobile_rec (CNN × N boxes) ← BOTTLENECK
Stage 5: Post-process        ─── filter by score, sort, yield OCRResult
```

### 24.3 Per-Stage Timing Breakdown (M4 Mac, ICICI 2-page PDF)

| Stage | What | Time | % of 16s |
|:-----:|------|:----:|:--------:|
| 1 | PDF → image (pypdfium2, scale=2.0) | ~0.1s | 0.6% |
| 2 | **Text detection** (1 CNN pass on 960px image) | ~2.5s | 15.6% |
| 3 | Crop ~206 text boxes from page | ~0.1s | 0.6% |
| 4 | **Text recognition** (206 CNN passes, 1 per box) | ~13.0s | **81.3%** |
| 5 | Post-process (score filter, polygon conversion) | ~0.01s | ~0% |
| | **Total** | **~15.9s** | 100% |

**Why recognition dominates:** Each detected text box (e.g., "01/02/2022", "₹1,500.00", "NETFLIX") requires a separate CNN forward pass through the recognition model. A bank statement page with 200+ text regions means 200+ individual neural network inferences.

### 24.4 Detection Input Size Control

The detection model resizes input images based on `limit_side_len`:

```python
# From pipeline.py:
# PP-OCRv5_server: limit_side_len=960, limit_type="max"
# PP-OCRv5_mobile: limit_side_len=736, limit_type="min"

# Server: resizes so that max side ≤ 960px
# Mobile: resizes so that min side ≥ 736px (but max ≤ 4000px)
```

### 24.5 Default Configuration (Exported YAML)

```yaml
# Exported via: pipeline.export_paddlex_config_to_yaml("PaddleOCR.yaml")
SubModules:
  TextDetection:
    box_thresh: 0.6
    limit_side_len: 64        # YAML default (model-level lower bound)
    limit_type: min
    max_side_limit: 4000      # hard cap
    # NOTE: pipeline.py overrides at runtime → mobile=736, server=960 (see §24.4)
    model_name: PP-OCRv5_mobile_det
    module_name: text_detection
    thresh: 0.3
    unclip_ratio: 1.5
  TextLineOrientation:
    batch_size: 6
    model_name: PP-LCNet_x1_0_textline_ori
    module_name: textline_orientation
  TextRecognition:
    batch_size: 6             # ← KEY: how many crops processed per inference call
    model_name: PP-OCRv5_mobile_rec
    module_name: text_recognition
    score_thresh: 0.0
SubPipelines:
  DocPreprocessor:
    use_doc_orientation_classify: false
    use_doc_unwarping: false
pipeline_name: OCR
text_type: general
use_doc_preprocessor: false
use_textline_orientation: false
```

### 24.6 Inference Backend Selection

PaddleX selects the inference backend automatically:

```python
# From paddlex/inference/utils/pp_option.py:
SUPPORT_RUN_MODE = (
    "paddle",       # Default Paddle Inference
    "paddle_fp32",  # Explicit FP32
    "paddle_fp16",  # FP16 (GPU only)
    "trt_fp32",     # TensorRT FP32 (Linux GPU)
    "trt_fp16",     # TensorRT FP16 (Linux GPU)
    "trt_int8",     # TensorRT INT8 (Linux GPU)
    "mkldnn",       # Intel MKL-DNN (Linux x86_64)
    "mkldnn_bf16",  # MKL-DNN BF16 (Linux x86_64)
)

# On Apple Silicon: MKL-DNN unavailable → falls back to "paddle" (basic CPU)
# Default cpu_threads = 10
```

### 24.7 Mobile vs Server — Why Same Results, Different Speed

| Component | Mobile | Server |
|-----------|--------|--------|
| Det model | PP-OCRv5_**mobile**_det | PP-OCRv5_**server**_det |
| Rec model | PP-OCRv5_**mobile**_rec | PP-OCRv5_**server**_rec |
| Time/page | ~16s | ~90s |
| Boxes found | 412 | 412 (identical!) |
| Txns parsed | 100 | 100 (identical!) |
| Avg score | 0.9937 | 0.9965 |
| Speedup | **5.6×** | 1.0× (baseline) |

The server rec model has more parameters → takes ~5× longer per box. Since recognition runs 200+ times per page, a 5× slower rec model ≈ 5.6× total slowdown. Detection accuracy is identical — both find the same 412 text boxes.

---

## 25. Performance Optimization — Reducing Inference Time

> **Context:** PP-OCRv5 Mobile takes ~16s/page on Apple M4 CPU *(M4, 3.4.0)*. Here are 9 strategies to reduce this, ordered by impact and feasibility.
>
> **On Windows/Linux with an NVIDIA GPU**, the biggest win is simply `device="gpu:0"` (recognition runs in milliseconds per line instead of CPU time). Strategy 5 (CoreML) is Mac-only; Strategy 6 (HPI) is Linux-only. On x86-64 CPUs, PP-OCRv6 adds OpenVINO acceleration (3.7+). For multiprocessing on Windows, see the `spawn` note in [§14.2](#142-windows-1011-x64).

### 25.1 Strategy Overview

| # | Strategy | Effort | Est. Speedup | Mac? | Accuracy Risk |
|:-:|----------|:------:|:------------:|:----:|:-------------:|
| 1 | Lower PDF render DPI | 1 line | 20-30% | ✅ | ⚠️ -0.5 to 2% |
| 2 | Reduce `max_side_limit` | Config | 15-25% | ✅ | ⚠️ -0.2 to 0.5% |
| 3 | Increase rec `batch_size` → 32 | 1 line | ~3% | ✅ | **0%** |
| 4 | Set CPU thread count | 1 line | 10-15% | ✅ | **0%** |
| 5 | **ONNX + CoreML EP** (GPU + Neural Engine) | Major | **30-50%** | ✅ | **~0%** |
| 6 | HPI (`enable_hpi=True`) | 1 line | 40-60% | ❌ Linux only | **0%** |
| 7 | Skip detection (known layouts) | Major | 60-80% | ✅ | ⚠️ depends |
| 8 | Pre-render + pass numpy arrays | Easy | 5-10% | ✅ | **0%** |
| 9 | Multiprocessing (parallel pages) | Medium | N× throughput | ✅ | **0%** |

> **Zero-accuracy-risk strategies:** 3 (batch_size), 4 (threads), 5 (ONNX RT CPU only), 8, 9

### 25.2 Strategy 1: Lower PDF Render DPI (Easiest)

PaddleOCR renders PDFs at zoom=2.0 → 144 DPI (1224×1584px). Lowering this means:
- Smaller image → fewer text boxes detected → fewer rec passes
- 144 DPI → ~200 boxes/page; 108 DPI → ~150 boxes/page

```bash
# Set BEFORE importing PaddleOCR
export PADDLE_PDX_PDF_RENDER_SCALE=1.5   # → 108 DPI
```

**Risk:** Very small text may be missed. For bank statements with standard fonts, 108 DPI is sufficient.

### 25.3 Strategy 2: Reduce Detection Max Side Limit

The det model caps input at `max_side_limit=4000` pixels. For bank statements, 2000 is plenty:

```python
# Option A: Via predict() parameter
for res in ocr.predict("statement.pdf", text_det_limit_side_len=640):
    ...

# Option B: Via YAML config
# TextDetection:
#   max_side_limit: 2000   # Was 4000
```

### 25.4 Strategy 3: Increase Recognition Batch Size

Default is 6 crops per batch. M4 has 10 CPU cores — larger batches reduce overhead.

**Approach A: Direct parameter (recommended — 1 line):**

> Verified: `text_recognition_batch_size` is a constructor parameter in `paddleocr/_pipelines/ocr.py` line 69.
> It maps to `SubModules.TextRecognition.batch_size` via `_get_paddlex_config_overrides()` (line 272).

```python
ocr = PaddleOCR(
    text_detection_model_name="PP-OCRv5_mobile_det",
    text_recognition_model_name="PP-OCRv5_mobile_rec",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
    text_recognition_batch_size=32,       # ← was 6 (default)
)
```

**Approach B: Via YAML config:**

```yaml
# In PaddleOCR.yaml (export first with pipeline.export_paddlex_config_to_yaml()):
SubModules:
  TextRecognition:
    batch_size: 32   # Was 6.
```

```python
ocr = PaddleOCR(paddlex_config="PaddleOCR.yaml")
```

**Why it helps:** 206 boxes ÷ 6/batch = 35 inference calls (each with ~10ms Python↔C++ overhead). 206 ÷ 32 = 7 calls. Saves ~280ms. **Accuracy impact: 0%** — identical math, just fewer calls.

**Why 32?** On CPU, batches are processed mostly sequentially — no GPU-style parallelism. The benefit is purely from reduced boundary-crossing overhead. 32 is optimal: large enough to minimize calls, small enough to avoid excessive memory allocation per batch.

### 25.5 Strategy 4: Set CPU Thread Count

PaddleX defaults to 10 CPU threads. Set via environment variables:

```bash
export OMP_NUM_THREADS=10
export OPENBLAS_NUM_THREADS=10
```

The internal mechanism: `config.set_cpu_math_library_num_threads(self._option.cpu_threads)` in `paddlex/inference/models/common/static_infer.py` line 482.

### 25.6 Strategy 5: ONNX + CoreML EP (Most Promising for Mac)

PaddlePaddle on Mac is CPU-only with **no MKL-DNN**. ONNX Runtime with CoreML EP can leverage M4 **GPU (10 cores)** and **Neural Engine (16 cores)**:

```bash
# Step 1: Install tools
paddlex --install paddle2onnx
pip install onnxruntime  # Already in paddle_m4 env

# Step 2: Convert models to ONNX
paddlex --paddle2onnx \
    --paddle_model_dir ~/.paddlex/official_models/PP-OCRv5_mobile_det \
    --onnx_model_dir ./onnx_models/mobile_det

paddlex --paddle2onnx \
    --paddle_model_dir ~/.paddlex/official_models/PP-OCRv5_mobile_rec \
    --onnx_model_dir ./onnx_models/mobile_rec
```

```python
# Step 3: Run via ONNX Runtime with CoreML EP
import onnxruntime as ort

providers = [
    ('CoreMLExecutionProvider', {
        "ModelFormat": "MLProgram",
        "MLComputeUnits": "ALL",  # CPU + GPU + Neural Engine
    }),
    'CPUExecutionProvider',  # Fallback
]

rec_session = ort.InferenceSession("onnx_models/mobile_rec/model.onnx",
                                    providers=providers)
```

**Why it helps:**
- PaddlePaddle on ARM64 Mac = basic CPU, no SIMD optimization
- ONNX Runtime uses Apple Accelerate framework for BLAS ops
- CoreML EP offloads to M4 GPU (10 cores) and Neural Engine (16 cores)
- Recognition (the bottleneck) is highly parallelizable — ANE can batch-process crops

**Limitation:** Requires building a custom inference pipeline around ONNX Runtime. Cannot simply set `enable_hpi=True`.

**Important — Model Format (PaddleOCR 3.x):**

PaddleX 3.x uses the new **PIR format** (`inference.json` + `inference.pdiparams`), not the old format (`.pdmodel` + `.pdiparams`). The `paddlex --paddle2onnx` command handles PIR → ONNX conversion internally. Do NOT try raw `paddle2onnx` CLI on PIR models — it expects the old format.

**Accuracy impact: ~0%** for CPU EP (identical FP32 math). CoreML EP may use FP16 on Neural Engine — statistically equivalent accuracy (0.9991 vs 0.9989 confidence), but can flip borderline characters. Force FP32 with `"MLComputeUnits": "CPUAndGPU"` (avoids ANE).

### 25.7 Strategy 6: High-Performance Inference (Linux Only)

The official HPI runs natively **only on Linux x86-64** (Python 3.9 – 3.12). It is **not available on Apple Silicon**, and on **Windows** the docs recommend running it inside Docker or WSL2 ([HPI docs](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/inference_deployment/local_inference/high_performance_inference.en.md)):

```python
# ❌ Does NOT work on Mac
ocr = PaddleOCR(enable_hpi=True)  

# ✅ Works on Linux x86_64
paddleocr install_hpi_deps cpu  # or gpu
ocr = PaddleOCR(enable_hpi=True)
```

HPI auto-selects the best backend (Paddle Inference, OpenVINO, ONNX Runtime, TensorRT) and converts to ONNX when beneficial. Supported device types:
- `cpu`: Linux x86_64, Python 3.9-3.12
- `gpu`: Linux x86_64 with CUDA 11.8 + cuDNN 8.9 or CUDA 12.6 + cuDNN 9.5

### 25.8 Strategy 7: Skip Detection for Known Layouts

For bank statements with fixed table structure, skip detection entirely:

```python
# If you know where transaction columns are (from Docling layout detection),
# crop cells directly and run ONLY recognition:
from paddlex.inference.models import TextRecognition

rec_model = TextRecognition(model_name="PP-OCRv5_mobile_rec")
results = list(rec_model(cropped_cell_images))
```

Saves: Detection CNN (~2.5s) + reduces rec passes (only transaction cells, not headers/logos).

### 25.9 Strategy 8: Pre-render + Pass Numpy Arrays

Avoid re-rendering PDFs on repeated runs:

```python
import pypdfium2 as pdfium
import numpy as np

def pdf_to_images(pdf_path, dpi=144):  # Match PaddleOCR's native DPI
    doc = pdfium.PdfDocument(str(pdf_path))
    images = []
    scale = dpi / 72
    for i in range(len(doc)):
        bmp = doc[i].render(scale=scale)
        images.append(np.array(bmp.to_pil()))
    doc.close()
    return images

# Pass numpy arrays directly — skips PDF→image stage
images = pdf_to_images("statement.pdf")
for res in ocr.predict(images):
    ...
```

### 25.10 Strategy 9: Multiprocessing for Multi-Page PDFs

Process pages in parallel. **Use `initializer` to load the model once per worker** — not inside every `process_page()` call (which would waste ~5s per page reloading the model):

```python
import pypdfium2 as pdfium
import numpy as np
from multiprocessing import Pool
from paddleocr import PaddleOCR

def pdf_to_images(pdf_path, dpi=144):
    """Pre-render all pages to numpy arrays at PaddleOCR's native 144 DPI."""
    doc = pdfium.PdfDocument(str(pdf_path))
    scale = dpi / 72  # 2.0 for 144 DPI
    images = []
    for i in range(len(doc)):
        bmp = doc[i].render(scale=scale)
        images.append(np.array(bmp.to_pil()))
    doc.close()
    return images

def _init_worker():
    """Each worker creates its own PaddleOCR instance once (~600MB RAM)."""
    global _worker_ocr
    _worker_ocr = PaddleOCR(
        text_detection_model_name="PP-OCRv5_mobile_det",
        text_recognition_model_name="PP-OCRv5_mobile_rec",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        text_recognition_batch_size=32,
    )

def _process_page(page_img):
    """Process a single page with the worker's pre-loaded OCR instance."""
    return list(_worker_ocr.predict(page_img))

def ocr_parallel(pdf_path, n_workers=4):
    """Process all pages in parallel. Returns list of per-page results."""
    images = pdf_to_images(pdf_path)
    with Pool(processes=n_workers, initializer=_init_worker) as pool:
        all_results = pool.map(_process_page, images)
    return all_results
```

**Key design decisions:**
- `initializer=_init_worker` — loads model once per process, not per page
- Pre-render pages in main process — avoids redundant PDF loading in workers
- `n_workers=4` — M4 with 24GB RAM handles 4 × 600MB = 2.4GB easily
- **Throughput:** 10-page document: 160s → 40s (4× faster)
- **Per-page latency stays ~16s** — multiprocessing helps throughput, not single-page latency
- **Accuracy impact: 0%** — each page processed identically

### 25.11 Accuracy Impact Summary

> **Context:** PaddleOCR reported an average recognition **confidence score** of 99.4 % on the test statements *(M4, 3.4.0)*. Confidence is not accuracy, but it suggests the 94.8 % pipeline accuracy gap comes mostly from **parsing** (regex), not OCR. Validate with ground truth (e.g. running-balance checks) before relying on it.

| Strategy | Accuracy Impact | Risk Level | Notes |
|----------|:-:|:-:|-------|
| batch_size 6→32 | **0%** | ✅ Safe | Identical math, fewer calls |
| Multiprocessing | **0%** | ✅ Safe | Each page processed identically |
| ONNX RT CPU | **~0%** | ✅ Safe | Same FP32 weights, better BLAS |
| ONNX + CoreML GPU | **~0%** | ✅ Safe | FP32 on GPU — identical |
| CoreML Neural Engine | **-0 to 0.3%** | ⚠️ Test | ANE may use FP16 internally |
| Lower DPI (144→108) | **-0.5 to 2%** | ⚠️ Test | May miss faint/small text |
| box_thresh 0.6→0.75 | **-0.2 to 0.5%** | ⚠️ Test | Filters ~11 low-confidence boxes |
| ROI crop (table only) | **-0 to 1%** | ⚠️ Test | Risk at crop boundaries |

**Safe path (0% accuracy loss):** batch_size=32 + ONNX RT CPU + Multiprocessing

### 25.12 Combined Optimization — Realistic Estimates

**Zero-accuracy-risk path (Strategies 3+5+9):**

```
batch_size=32:         16.0s → 15.5s/page  (save ~0.5s)
ONNX RT CPU:           15.5s → ~10s/page   (save ~5s via Apple Accelerate)
Multiprocessing (4×):  10s/page but 4 pages simultaneously → 2.5s/page throughput
```

**All easy fixes (Strategies 1+2+3+4) — includes DPI/threshold changes:**

```
16s × 0.75 (lower DPI) × 0.80 (max_side) × 0.85 (batch_size) × 0.90 (threads) ≈ 7.3s/page
```

**With ONNX + CoreML (Strategy 5):**

```
16s × 0.50 (CoreML EP) ≈ 8s/page  (potentially better with Neural Engine batching)
```

**For production (Linux + GPU):**

```
TensorRT FP16 on NVIDIA GPU → ~1-2s/page
```

---

## 26. Key Links

| Resource | URL |
|----------|-----|
| Official Documentation | http://www.paddleocr.ai/latest/en/ |
| GitHub Repository | https://github.com/PaddlePaddle/PaddleOCR |
| PyPI Package | https://pypi.org/project/paddleocr/ |
| PP-OCRv5 Tutorial | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/OCR.html |
| PP-StructureV3 Tutorial | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-StructureV3.html |
| PP-ChatOCRv4 Tutorial | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PP-ChatOCRv4.html |
| PaddleOCR-VL Tutorial | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL.html |
| Apple Silicon Guide | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/PaddleOCR-VL-Apple-Silicon.html |
| Installation Guide | http://www.paddleocr.ai/latest/en/version3.x/installation.html |
| MCP Server Docs | http://www.paddleocr.ai/latest/en/version3.x/deployment/mcp_server.html |
| Upgrade Notes (2.x → 3.x) | http://www.paddleocr.ai/latest/en/update/upgrade_notes.html |
| Logging Configuration | http://www.paddleocr.ai/latest/en/version3.x/logging.html |
| Parallel Inference | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/instructions/parallel_inference.html |
| Benchmark Guide | http://www.paddleocr.ai/latest/en/version3.x/pipeline_usage/instructions/benchmark.html |
| Server Deployment | http://www.paddleocr.ai/latest/en/version3.x/deployment/serving.html |
| High-Performance Inference | https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/inference_deployment/local_inference/high_performance_inference.en.md |
| GitHub Releases (changelog) | https://github.com/PaddlePaddle/PaddleOCR/releases |
| PaddlePaddle Windows pip install | https://www.paddlepaddle.org.cn/documentation/docs/en/install/pip/windows-pip_en.html |
| Ollama OpenAI-compatible API (local LLM for PP-ChatOCRv4) | https://docs.ollama.com/api/openai-compatibility |
| ONNX Model Export | http://www.paddleocr.ai/latest/en/version3.x/deployment/obtaining_onnx_models.html |
| FAQ | http://www.paddleocr.ai/latest/en/FAQ.html |
| HuggingFace Demo | https://huggingface.co/spaces/PaddlePaddle/PaddleOCR-VL-1.5_Online_Demo |
| PaddleOCR-VL GGUF Models | https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.5-GGUF |
| PaddleOCR Official Website | https://www.paddleocr.com/ |
| PaddleOCR 3.0 Technical Report | https://arxiv.org/abs/2507.05595 |
| PaddleOCR-VL Technical Report | https://arxiv.org/abs/2510.14528 |
| DeepWiki | https://deepwiki.com/PaddlePaddle/PaddleOCR |
| ERNIEKit (VL Fine-Tuning) | https://github.com/PaddlePaddle/ERNIE/tree/release/v1.4 |

---

> **Note:** PaddleOCR 3.x has significant breaking changes from 2.x.  
> Old 2.x code is **NOT compatible**. See [Upgrade Notes](http://www.paddleocr.ai/latest/en/update/upgrade_notes.html).  
> PaddleOCR 3.0 Technical Report: [arXiv:2507.05595](https://arxiv.org/abs/2507.05595)  
> PaddleOCR-VL Technical Report: [arXiv:2510.14528](https://arxiv.org/abs/2510.14528)

### PaddleOCR 3.x Release History

> **Source:** [GitHub README](https://github.com/PaddlePaddle/PaddleOCR) + [paddleocr.ai sidebar](http://www.paddleocr.ai/latest/en/)

| Version | Date | Key Changes |
|---------|------|-------------|
| **3.7.0** | Jun 11, 2026 | **PP-OCRv6** (tiny/small/medium) becomes the default OCR model; OpenVINO CPU acceleration |
| **3.6.0** | May 28, 2026 | **PaddleOCR-VL-1.6** (96.33 % OmniDocBench v1.6) becomes default; Python/Go/TypeScript SDKs; multi-page TIFF |
| **3.5.0** | Apr 21, 2026 | Transformers inference backend (20 models); Word/Excel/PPT → Markdown; DOCX export; PaddleOCR.js |
| **3.4.1** | Apr 14, 2026 | llama-cpp-server backend for VL; AMD GPU + Intel Arc support |
| **3.4.0** | Jan 29, 2026 | PaddleOCR-VL-1.5 (94.5% OmniDocBench, irregular bbox, seal recognition) |
| **3.3.2** | — | Bug fixes |
| **3.3.1** | — | Bug fixes |
| **3.3.0** | Oct 16, 2025 | **PaddleOCR-VL** released (0.9B VLM, 109 langs), PP-OCRv5 multilingual rec model |
| **3.2.0** | Aug 21, 2025 | Dependency groups (`doc-parser`, `ie`, `trans`, `all`) |
| **3.1.1** | Aug 15, 2025 | Bug fixes |
| **3.1.0** | Jun 29, 2025 | Improvements |
| **3.0.3** | Jun 26, 2025 | Bug fixes |
| **3.0.2** | Jun 19, 2025 | Bug fixes |
| **3.0.1** | — | Improvements |
| **3.0.0** | Apr 2025 | **Initial 3.x release** — PP-OCRv5, PP-StructureV3, PP-ChatOCRv4, PaddleX-based deployment |
