"""Multilingual OCR test lab: PaddleOCR-VL-1.6 vs PP-OCRv5 (PaddleOCR 3.7) on Windows.

Used by multilang_ocr_test.ipynb. Run in the paddle-env conda env (kernel "PaddleOCR-Env").
"""
from __future__ import annotations

import html
import io
import os
import re
import subprocess
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

# Model cache: the author's machine keeps models on G:. Elsewhere PaddleX's own default (~/.paddlex) is used,
# unless PADDLE_PDX_CACHE_HOME is already set.
if os.name == "nt" and os.path.isdir(r"G:\program_file"):
    os.environ.setdefault("PADDLE_PDX_CACHE_HOME", r"G:\program_file\paddle_cache\paddlex")
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------------------------------------
# Test documents: ID-card style text. Each language has a single-script card and a bilingual
# card (like Aadhaar / passports). PP-OCR `lang` codes: en, hi, te, ar. Bengali has no PP-OCR model.
# ---------------------------------------------------------------------------------------------
LANGS = {
    "en": dict(name="English", ppocr_lang="en", rtl=False),
    "hi": dict(name="Hindi", ppocr_lang="hi", rtl=False),
    "te": dict(name="Telugu", ppocr_lang="te", rtl=False),
    "bn": dict(name="Bengali", ppocr_lang=None, rtl=False),
    "ar": dict(name="Arabic", ppocr_lang="ar", rtl=True),
}

DOCS = {
    "en": ["GOVERNMENT OF INDIA", "Name: Rahul Sharma", "Date of Birth: 15/08/1990",
           "Address: 12 MG Road, Bengaluru 560001"],
    "hi": ["भारत सरकार", "नाम: राहुल शर्मा", "जन्म तिथि: 15/08/1990", "पता: करोल बाग, नई दिल्ली"],
    "te": ["భారత ప్రభుత్వం", "పేరు: రాహుల్ శర్మ", "పుట్టిన తేదీ: 15/08/1990", "చిరునామా: హైదరాబాద్, తెలంగాణ"],
    "bn": ["ভারত সরকার", "নাম: রাহুল শর্মা", "জন্ম তারিখ: 15/08/1990", "ঠিকানা: কলকাতা, পশ্চিমবঙ্গ"],
    "ar": ["الجمهورية اللبنانية", "الاسم: وليم طانيوس", "تاريخ الولادة: 15/08/1990", "مكان الولادة: بيروت"],
    # bilingual cards: native line + English line, as on Aadhaar cards and passports
    "hi+en": ["भारत सरकार", "Government of India", "नाम / Name: राहुल शर्मा / Rahul Sharma",
              "जन्म तिथि / DOB: 15/08/1990"],
    "te+en": ["భారత ప్రభుత్వం", "Government of India", "పేరు / Name: రాహుల్ శర్మ / Rahul Sharma",
              "పుట్టిన తేదీ / DOB: 15/08/1990"],
    "bn+en": ["ভারত সরকার", "Government of India", "নাম / Name: রাহুল শর্মা / Rahul Sharma",
              "জন্ম তারিখ / DOB: 15/08/1990"],
    "ar+en": ["الجمهورية اللبنانية", "Republic of Lebanon", "الاسم / Name: وليم / William",
              "تاريخ الولادة / Date of birth: 15/08/1990"],
}

CONDITIONS = ["clean", "blur", "low-res", "noise", "photo"]

# ---------------------------------------------------------------------------------------------
# Rendering: headless Edge (or Chrome/Chromium) shapes every script correctly (Pillow here has no raqm,
# so it would draw Indic conjuncts and Arabic joining wrong). Only needed to regenerate test images.
# ---------------------------------------------------------------------------------------------
EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
BROWSER_NAMES = ["msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser", "chrome"]
FONT_STACK = "'Segoe UI','Nirmala UI','Arial',sans-serif"


def _edge() -> str:
    """Path of a Chromium-based browser for headless screenshots (Edge first, then Chrome/Chromium on PATH)."""
    import shutil
    for p in EDGE_CANDIDATES:
        if os.path.exists(p):
            return p
    for name in BROWSER_NAMES:
        p = shutil.which(name)
        if p:
            return p
    raise FileNotFoundError("No Edge, Chrome or Chromium found; one is needed to render test images.")


def _line_is_rtl(line: str) -> bool:
    return sum(1 for c in line if "\u0600" <= c <= "\u06FF") > len(line) / 3


def render_doc(doc_id: str, out_dir: Path) -> Path:
    """Render one ID-card style document to PNG (cached)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    png = out_dir / f"{doc_id}_clean.png"
    if png.exists():
        return png
    lines = DOCS[doc_id]
    body = "".join(
        f'<div dir="{"rtl" if _line_is_rtl(l) else "ltr"}">{html.escape(l)}</div>' for l in lines
    )
    page = out_dir / f"{doc_id}.html"
    page.write_text(
        f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;background:#fff}}
.card{{width:1000px;padding:36px 40px;font:34px {FONT_STACK};color:#111;line-height:1.6}}
.card div{{white-space:nowrap}}</style></head>
<body><div class="card">{body}</div></body></html>""",
        encoding="utf-8",
    )
    height = 80 + 56 * len(lines)
    subprocess.run(
        [_edge(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
         f"--screenshot={png}", f"--window-size=1080,{height}", page.as_uri()],
        check=True, capture_output=True, timeout=60,
    )
    return png


def degrade(img: Image.Image, cond: str, seed: int = 0) -> Image.Image:
    rng = np.random.default_rng(seed)
    if cond == "clean":
        return img
    if cond == "blur":
        return img.filter(ImageFilter.GaussianBlur(1.6))
    if cond == "low-res":  # ~half resolution, like a small phone crop
        return img.resize((img.width // 2, img.height // 2), Image.BILINEAR)
    if cond == "noise":
        a = np.asarray(img).astype(np.int16) + rng.normal(0, 22, (img.height, img.width, 1)).astype(np.int16)
        return _jpeg(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 30)
    if cond == "photo":  # tilt + uneven lighting + JPEG, like a phone photo of a card
        im = img.rotate(3.5, resample=Image.BICUBIC, expand=True, fillcolor=(235, 235, 230))
        a = np.asarray(im).astype(np.float32)
        grad = np.linspace(0.78, 1.05, a.shape[1])[None, :, None]
        return _jpeg(Image.fromarray(np.clip(a * grad, 0, 255).astype(np.uint8)), 50)
    raise ValueError(cond)


def _jpeg(im: Image.Image, q: int) -> Image.Image:
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    b.seek(0)
    return Image.open(b).convert("RGB")


def build_dataset(out_dir: str | Path = "test_data/multilang") -> list[dict]:
    """Render every document in every condition. Returns [{doc, cond, path, gt}]."""
    out_dir = Path(out_dir).resolve()
    items = []
    for i, doc_id in enumerate(DOCS):
        clean = Image.open(render_doc(doc_id, out_dir)).convert("RGB")
        for cond in CONDITIONS:
            p = out_dir / f"{doc_id}_{cond}.png"
            if not p.exists():
                degrade(clean, cond, seed=i).save(p)
            items.append(dict(doc=doc_id, cond=cond, path=str(p), gt="\n".join(DOCS[doc_id])))
    return items


# ---------------------------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------------------------
_MD = re.compile(r"(^#+\s*)|(\*\*|__|`)|(^\s*[-*]\s+)|(\|)", re.M)


def clean_text(s: str) -> str:
    """NFC-normalise, strip markdown, collapse whitespace (keeps line breaks)."""
    s = unicodedata.normalize("NFC", _MD.sub(" ", s))
    lines = [" ".join(l.split()) for l in s.splitlines()]
    return "\n".join(l for l in lines if l)


def _lev(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(pred: str, gt: str) -> float:
    """Character error rate (0 = perfect), ignoring spaces/line breaks. Can exceed 1 for garbage."""
    p = re.sub(r"\s+", "", clean_text(pred))
    g = re.sub(r"\s+", "", clean_text(gt))
    return _lev(p, g) / max(len(g), 1)


def word_recall(pred: str, gt: str) -> float:
    """Share of ground-truth words found (order-free; punctuation stripped)."""
    def toks(s):
        return [t.strip(".,:;/()|") for t in clean_text(s).split() if t.strip(".,:;/()|")]
    pool: dict[str, int] = {}
    for t in toks(pred):
        pool[t] = pool.get(t, 0) + 1
    gt_t = toks(gt)
    hit = 0
    for t in gt_t:
        if pool.get(t, 0):
            pool[t] -= 1
            hit += 1
    return hit / max(len(gt_t), 1)


# ---------------------------------------------------------------------------------------------
# Engines
# ---------------------------------------------------------------------------------------------
NO_PREPROC = dict(use_doc_orientation_classify=False, use_doc_unwarping=False)


def group_lines(texts, boxes) -> str:
    """Rebuild reading order from PP-OCR boxes: cluster by Y, then order words left→right,
    or right→left for Arabic-majority lines (PP-OCR returns RTL words as separate boxes)."""
    if not texts:
        return ""
    items = sorted(zip(texts, boxes), key=lambda tb: (tb[1][1] + tb[1][3]) / 2)
    heights = sorted(b[3] - b[1] for _, b in items)
    tol = max(heights[len(heights) // 2] * 0.5, 4)
    lines, cur, cur_y = [], [], None
    for t, b in items:
        cy = (b[1] + b[3]) / 2
        if cur and abs(cy - cur_y) > tol:
            lines.append(cur)
            cur = []
        cur.append((t, b))
        cur_y = cy if len(cur) == 1 else (cur_y * (len(cur) - 1) + cy) / len(cur)
    lines.append(cur)
    out = []
    for line in lines:
        rtl = _line_is_rtl(" ".join(t for t, _ in line))
        line.sort(key=lambda tb: tb[1][0], reverse=rtl)
        out.append(" ".join(t for t, _ in line))
    return "\n".join(out)


@dataclass
class OcrResult:
    text: str
    seconds: float
    confidence: float | None = None  # PP-OCR mean rec score; VL has none
    engine: str = ""


class _VlDtype:
    """Force PaddleOCR-VL's weight dtype while it is built. PaddleX picks bfloat16, or float32 on GPUs without
    bfloat16 (RTX 20xx): float32 holds 3.7 GB and spikes to 8.1 GB while loading. float16 holds 2.8 GB, spikes to
    6.1 GB, and gave identical results on 28 Test C cards (Sep 26 2026)."""

    def __init__(self, dtype: str | None):
        self.dtype = dtype

    def __enter__(self):
        if self.dtype:
            from paddlex.inference.models.doc_vlm import predictor as P
            self._cls, self._orig, dtype = P.DocVLMLocalPredictor, P.DocVLMLocalPredictor._build, self.dtype

            def _build(pred, **kw):
                pred.dtype = dtype
                return self._orig(pred, **kw)

            self._cls._build = _build

    def __exit__(self, *exc):
        if self.dtype:
            self._cls._build = self._orig


@dataclass
class Engines:
    """Lazy engine pool: each model loads on its first call, never at construction.
    GPU memory measured on an RTX 2060 SUPER 8 GB (Sep 26 2026):
      PP-OCRv5 (det + rec)  load 2.7 s, holds ~0.1 GB, peaks 0.6 GB per read
      PP-StructureV3        load 18 s + 8 s warm-up, holds ~1.0 GB, peaks 5.4 GB on a 300 dpi page
      PaddleOCR-VL-1.6      load 2 s + 7 s warm-up, holds 2.8 GB (float16) / 3.7 GB (float32)
    unload()/unload_idle() free a model completely (0.2 s); release() returns Paddle's cached blocks to the GPU."""
    device: str = "gpu:0"
    vl_max_new_tokens: int = 512
    vl_dtype: str | None = "auto"  # "auto": float16 on GPUs without bfloat16, else PaddleX's choice; None: PaddleX's
    structure_rec: str = "arabic_PP-OCRv5_mobile_rec"  # PP-StructureV3's recognition model (lang="ar" isn't mapped)
    _vl: object = None
    _pp: dict = field(default_factory=dict)  # keyed by (det, rec) model names: ar/fa/ps/ug share one instance
    _ppsv3: object = None
    _last_used: dict = field(default_factory=dict)

    # --- memory management ---
    def release(self) -> None:
        """Give Paddle's cached GPU blocks back. Without this, one load spike keeps ~10 GB reserved on an 8 GB card
        and every later call spills into system RAM (Windows sysmem fallback): 6.6 s median per card vs 3.0 s."""
        if self.device.startswith("gpu"):
            import paddle
            paddle.device.cuda.empty_cache()

    def unload(self, which: str = "all") -> None:
        """Drop a model from memory: 'vl', 'ppsv3', 'pp' or 'all'. It reloads on its next call."""
        import gc
        if which in ("vl", "all"):
            self._vl = None
        if which in ("ppsv3", "all"):
            self._ppsv3 = None
        if which in ("pp", "all"):
            self._pp.clear()
        for k in (["vl", "ppsv3", "pp"] if which == "all" else [which]):
            self._last_used.pop(k, None)
        gc.collect()
        self.release()

    def unload_idle(self, max_idle_seconds: float) -> list[str]:
        """Unload every model not used for max_idle_seconds; returns what was unloaded."""
        now = time.time()
        idle = [k for k, t in self._last_used.items() if now - t > max_idle_seconds]
        for k in idle:
            self.unload(k)
        return idle

    def status(self) -> dict:
        """Which models are loaded, and GPU memory held/reserved by Paddle in MB."""
        out = dict(vl=self._vl is not None, ppsv3=self._ppsv3 is not None, pp_instances=len(self._pp))
        if self.device.startswith("gpu"):
            import paddle
            out.update(held_mb=round(paddle.device.cuda.memory_allocated() / 2**20),
                       reserved_mb=round(paddle.device.cuda.memory_reserved() / 2**20))
        return out

    def _resolved_vl_dtype(self) -> str | None:
        if self.vl_dtype != "auto":
            return self.vl_dtype
        if not self.device.startswith("gpu"):
            return None
        from paddlex.inference.utils.misc import is_bfloat16_available
        return None if is_bfloat16_available(self.device) else "float16"

    # --- PaddleOCR-VL-1.6: one model, all scripts, no language parameter ---
    def vl(self, path) -> OcrResult:
        if self._vl is None:
            from paddleocr import PaddleOCRVL
            self.release()  # the load spike needs the whole free pool
            with _VlDtype(self._resolved_vl_dtype()):
                self._vl = PaddleOCRVL(device=self.device, use_layout_detection=False, **NO_PREPROC)
            self.release()
        t = time.time()
        out = list(self._vl.predict(path, prompt_label="ocr", max_new_tokens=self.vl_max_new_tokens))
        text = "\n".join(r.markdown["markdown_texts"] for r in out)
        self.release()
        self._last_used["vl"] = time.time()
        return OcrResult(clean_text(text), time.time() - t, None, "VL-1.6")

    # --- PP-OCR with the language's own recognition model (PP-OCRv5 by default) ---
    def ppocr(self, path, lang: str, version: str = "PP-OCRv5") -> OcrResult:
        names = tuple(self.ppocr_models(lang, version))
        key = names if all(names) else (lang, version)  # same models -> one instance (notebook cell 1: ar/fa/ps/ug/ur)
        if key not in self._pp:
            from paddleocr import PaddleOCR
            extra = {} if self.device.startswith("gpu") else {"enable_mkldnn": False}
            self._pp[key] = PaddleOCR(device=self.device, lang=lang, ocr_version=version,
                                      use_textline_orientation=False, **NO_PREPROC, **extra)
        t = time.time()
        r = list(self._pp[key].predict(path))[0]
        texts, scores = list(r["rec_texts"]), list(r["rec_scores"])
        conf = float(np.mean(scores)) if scores else 0.0
        self._last_used["pp"] = time.time()
        return OcrResult(group_lines(texts, r["rec_boxes"]), time.time() - t, conf, f"{version}[{lang}]")

    # --- PP-StructureV3: layout + tables, text read by PP-OCRv5 ---
    def structure(self, path) -> OcrResult:
        """Markdown of one page (tables as HTML). Feed 300 dpi renders: 150/200 dpi dropped digits."""
        if self._ppsv3 is None:
            from paddleocr import PPStructureV3
            self._ppsv3 = PPStructureV3(device=self.device, text_detection_model_name="PP-OCRv5_server_det",
                                        text_recognition_model_name=self.structure_rec, use_textline_orientation=False,
                                        use_seal_recognition=False, use_formula_recognition=False,
                                        use_chart_recognition=False, **NO_PREPROC)
        t = time.time()
        out = list(self._ppsv3.predict(path))
        md = "\n\n".join(r.markdown["markdown_texts"] for r in out)
        self.release()
        self._last_used["ppsv3"] = time.time()
        return OcrResult(md, time.time() - t, None, "PP-StructureV3")

    def ppocr_models(self, lang: str, version: str = "PP-OCRv5") -> tuple[str, str]:
        """Which det/rec models PaddleOCR picks for this lang/version (useful for spotting mis-routing)."""
        from paddleocr import PaddleOCR
        return PaddleOCR._get_ocr_model_names(None, lang, version)


def ppocr_lang_for(doc_id: str) -> str | None:
    """PP-OCR model for a document: the native script's model (it also reads Latin)."""
    return LANGS[doc_id.split("+")[0]]["ppocr_lang"]
