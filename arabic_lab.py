"""Arabic-script OCR validation: PaddleOCR-VL-1.6 vs PP-OCRv5 vs PP-OCRv3 (PaddleOCR 3.7, Windows).

Used by arabic_ocr_validation.ipynb (kernel "PaddleOCR-Env"). Reuses ocr_lab.Engines.
"""
from __future__ import annotations

import html
import re
import subprocess
import time
import unicodedata
from pathlib import Path

from PIL import Image

from ocr_lab import _edge, clean_text, degrade, _lev

# ---------------------------------------------------------------------------------------------
# Fonts. Local Windows fonts + Google Fonts loaded by Edge at render time (needs internet once).
# ---------------------------------------------------------------------------------------------
GOOGLE_FONTS = ["Amiri", "Noto Naskh Arabic", "Cairo", "Reem Kufi", "Noto Nastaliq Urdu"]
FONT_STYLE = {
    "Arial": "sans (Windows)",
    "Times New Roman": "Naskh-like serif (Windows)",
    "Tahoma": "sans (Windows)",
    "Amiri": "classical Naskh (books, official)",
    "Noto Naskh Arabic": "standard Naskh",
    "Cairo": "modern geometric sans",
    "Reem Kufi": "Kufi display",
    "Noto Nastaliq Urdu": "Nastaliq (Urdu)",
}
AR_FONTS = ["Arial", "Times New Roman", "Amiri", "Cairo", "Reem Kufi"]
OTHER_FONTS = ["Noto Naskh Arabic", "Tahoma"]

# ---------------------------------------------------------------------------------------------
# Documents: (language, PP-OCR lang code, fonts, lines)
# ---------------------------------------------------------------------------------------------
DOCS = {
    "ar_id": ("Arabic", "ar", AR_FONTS,
              ["الجمهورية اللبنانية", "الاسم: وليم طانيوس", "تاريخ الولادة: 15/08/1990", "مكان الولادة: بيروت"]),
    "ar_eastern_digits": ("Arabic", "ar", AR_FONTS,
              ["جمهورية مصر العربية", "بطاقة تحقيق الشخصية", "الرقم القومي: ٢٩٠٠٨١٥٠١٢٣٤٥٦", "تاريخ الميلاد: ١٥/٠٨/١٩٩٠"]),
    "ar_diacritics": ("Arabic", "ar", AR_FONTS,
              ["بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ", "الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ"]),
    "ar_prose": ("Arabic", "ar", AR_FONTS,
              ["أعلنت وزارة المالية اليوم عن ميزانية جديدة", "تتضمن زيادة الإنفاق على التعليم والصحة"]),
    "ar_en_mixed": ("Arabic+English", "ar", AR_FONTS,
              ["الجمهورية اللبنانية", "Republic of Lebanon", "الاسم / Name: وليم / William",
               "تاريخ الولادة / Date of birth: 15/08/1990"]),
    "ar_fr_passport": ("Arabic+French", "ar", AR_FONTS,
              ["جواز سفر - PASSEPORT", "الشهرة / Nom: منصور / MANSOUR", "رقم الجواز / N° du passeport: RL1234567",
               "P<LBNMANSOUR<<WILLIAM<<<<<<<<<<<<<<<<<<<<<<"]),
    "fa": ("Persian", "fa", OTHER_FONTS,
           ["جمهوری اسلامی ایران", "گذرنامه", "نام: محمد رضایی", "تاریخ تولد: ۱۳۶۹/۰۵/۲۴"]),
    "ur": ("Urdu", "ur", ["Noto Nastaliq Urdu", "Noto Naskh Arabic"],
           ["اسلامی جمہوریہ پاکستان", "قومی شناختی کارڈ", "نام: محمد علی خان", "پتہ: لاہور، پنجاب"]),
    "ps": ("Pashto", "ps", OTHER_FONTS,
           ["د افغانستان اسلامي جمهوریت", "تذکره", "نوم: احمد ښاغلی", "د زیږیدو نیټه: ۱۳۷۰/۰۳/۱۵"]),
    "ckb": ("Kurdish (Sorani)", "ar", OTHER_FONTS,   # NOTE: lang="ku" routes to Latin models, see notebook
            ["هەرێمی کوردستانی عێراق", "ناسنامە", "ناو: ئازاد ڕەشید", "شوێنی لەدایکبوون: هەولێر"]),
    "ug": ("Uyghur", "ug", OTHER_FONTS,
           ["جۇڭخۇا خەلق جۇمھۇرىيىتى", "كىملىك", "ئىسمى: ئەخمەت", "تۇغۇلغان ۋاقتى: 15/08/1990"]),
    "sd": ("Sindhi", "sd", OTHER_FONTS,
           ["سنڌ حڪومت", "قومي شناختي ڪارڊ", "نالو: علي ڀٽو", "پتو: ڪراچي"]),
}
CONDITIONS = ["clean", "blur", "low-res", "photo"]

_ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
_LATIN = re.compile(r"[A-Za-zÀ-ÿ]")
_MRZ_LINE = re.compile(r"^[A-Z0-9<]{30,44}$")


def _line_is_rtl(line: str) -> bool:
    return len(_ARABIC.findall(line)) >= len(_LATIN.findall(line))


def _div(line: str, mono_mrz: bool) -> str:
    style = ' style="font-family:\'Courier New\',monospace;font-size:30px"' if mono_mrz and _MRZ_LINE.match(line) else ""
    return f'<div dir="{"rtl" if _line_is_rtl(line) else "ltr"}"{style}>{html.escape(line)}</div>'


def render(doc_id: str, font: str, out_dir: Path, lines: list[str] | None = None, mono_mrz: bool = False) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = font.replace(" ", "")
    png = out_dir / f"{doc_id}__{slug}__clean.png"
    if png.exists():
        return png
    lines = lines or DOCS[doc_id][3]
    link = ""
    if font in GOOGLE_FONTS:
        fam = font.replace(" ", "+")
        link = f'<link href="https://fonts.googleapis.com/css2?family={fam}&display=block" rel="stylesheet">'
    body = "".join(_div(l, mono_mrz) for l in lines)
    size, lh = (30, 2.3) if "Nastaliq" in font else (34, 1.7)
    page = out_dir / f"{doc_id}__{slug}.html"
    page.write_text(f"""<!doctype html><html><head><meta charset="utf-8">{link}<style>
html,body{{margin:0;background:#fff}}
.card{{width:1000px;padding:30px 40px;font:{size}px '{font}',serif;color:#111;line-height:{lh}}}
.card div{{white-space:nowrap}}</style></head><body><div class="card">{body}</div></body></html>""", encoding="utf-8")
    height = 70 + int(size * lh) * len(lines)
    subprocess.run([_edge(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--virtual-time-budget=15000", f"--screenshot={png}", f"--window-size=1080,{height}", page.as_uri()],
                   check=True, capture_output=True, timeout=120)
    return png


def build_dataset(out_dir: str | Path = "test_data/arabic") -> list[dict]:
    out_dir = Path(out_dir).resolve()
    items = []
    for i, (doc_id, (language, lang, fonts, lines)) in enumerate(DOCS.items()):
        for font in fonts:
            clean = Image.open(render(doc_id, font, out_dir)).convert("RGB")
            for cond in CONDITIONS:
                p = out_dir / f"{doc_id}__{font.replace(' ', '')}__{cond}.png"
                if not p.exists():
                    degrade(clean, cond, seed=i).save(p)
                items.append(dict(doc=doc_id, language=language, lang=lang, font=font, cond=cond,
                                  path=str(p), gt="\n".join(lines)))
    return items


# ---------------------------------------------------------------------------------------------
# Arabic-aware normalisation and metrics
# ---------------------------------------------------------------------------------------------
_TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_PUNCT = re.compile(r"[\s:/\\.,،؛;|\-–—()\[\]\"'«»؟?!<]+")
_MAP = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",      # alef variants
    "ة": "ه",                                  # ta marbuta -> ha (common OCR/typing variation)
    "ى": "ي", "ی": "ي", "ې": "ي",              # alef maqsura, Farsi yeh
    "ک": "ك", "ڪ": "ك",                         # Farsi/Sindhi kaf
    "ۀ": "ه", "ہ": "ه", "ھ": "ه",               # heh variants (Urdu/Persian)
    "ـ": "",                                   # tatweel
    **{chr(0x0660 + d): str(d) for d in range(10)},   # Arabic-Indic digits
    **{chr(0x06F0 + d): str(d) for d in range(10)},   # Persian/Urdu digits
})


def norm_ar(s: str) -> str:
    """Lenient form for field matching: no diacritics, unified letter variants, Western digits."""
    s = unicodedata.normalize("NFKC", clean_text(s))
    return _TASHKEEL.sub("", s).translate(_MAP)


def _chars(s: str) -> str:
    return _PUNCT.sub("", s)


def cer_strict(pred: str, gt: str) -> float:
    """Exact characters (NFC), in output order, ignoring whitespace/punctuation."""
    p = _chars(unicodedata.normalize("NFC", clean_text(pred)))
    g = _chars(unicodedata.normalize("NFC", clean_text(gt)))
    return _lev(p, g) / max(len(g), 1)


def cer_norm(pred: str, gt: str) -> float:
    """Same, after Arabic normalisation (diacritics removed, ة=ه, ى=ي, digits unified)."""
    return _lev(_chars(norm_ar(pred)), _chars(norm_ar(gt))) / max(len(_chars(norm_ar(gt))), 1)


def _words(s: str) -> list[str]:
    return [w for w in _PUNCT.split(norm_ar(s)) if w]


def word_scores(pred: str, gt: str) -> tuple[float, float]:
    """(recall, precision) on normalised words, order-free. Low precision = hallucinated/extra words."""
    pw, gw = _words(pred), _words(gt)
    pool = {}
    for w in pw:
        pool[w] = pool.get(w, 0) + 1
    hit = 0
    for w in gw:
        if pool.get(w, 0):
            pool[w] -= 1
            hit += 1
    return hit / max(len(gw), 1), hit / max(len(pw), 1)


def wer(pred: str, gt: str) -> float:
    """Standard word error rate on normalised words, in output order (comparable with KITAB-Bench / QARI)."""
    return _lev(_words(pred), _words(gt)) / max(len(_words(gt)), 1)


def added_tashkeel(pred: str, gt: str) -> bool | None:
    """VLM 'guessing' check: vowel marks in the output when the source has none. None for vowelled sources."""
    if _TASHKEEL.search(gt):
        return None
    return bool(_TASHKEEL.search(clean_text(pred)))


def numbers_ok(pred: str, gt: str) -> float | None:
    """Share of GT numbers (>= 4 digits after joining separators, e.g. dates/IDs) found exactly."""
    def nums(s):
        return re.findall(r"\d{4,}", re.sub(r"(?<=\d)[/.\-](?=\d)", "", norm_ar(s)))
    g = nums(gt)
    if not g:
        return None
    p = set(nums(pred))
    return sum(n in p for n in g) / len(g)


def digit_script_kept(pred: str, gt: str) -> bool | None:
    """Did the output keep Eastern/Persian digits when the source used them?"""
    east = re.compile(r"[\u0660-\u0669\u06F0-\u06F9]")
    if not east.search(gt):
        return None
    return bool(east.search(pred))


def fix_mixed_rtl_line(line: str) -> str:
    """PP-OCR's Arabic model returns a mixed Arabic/Latin line in right-to-left run order
    (e.g. 'William /وليم:Name/ الاسم'). Reverse the order of script runs to restore reading order."""
    if not (_ARABIC.search(line) and _LATIN.search(line)):
        return line
    runs = re.findall(r"[\u0600-\u06FF][\u0600-\u06FF\s]*|[^\u0600-\u06FF]+", line)
    runs = [r.strip() for r in runs if r.strip()]
    return " ".join(reversed(runs))


def fix_mixed_rtl(text: str) -> str:
    return "\n".join(fix_mixed_rtl_line(l) for l in text.splitlines())


def set_rec_width(stretch: float | None = 2.0, lo: int = 320, hi: int = 1280) -> None:
    """Work-around for PaddleOCR issue #18349: stock PP-OCR recognition resizes each line crop to
    48 px high at its native width, which gives dense Arabic too few CTC steps. This stretches each crop
    to clamp(stretch * 48 * w / h, lo, hi) px wide instead. Process-wide (all PP-OCR rec models);
    stretch=None restores the stock resize."""
    import cv2
    from paddlex.inference.models.text_recognition.processors import OCRReisizeNormImg as R
    if not hasattr(R, "_stock_resize"):
        R._stock_resize = R.resize
    if stretch is None:
        R.resize = R._stock_resize
        return

    def resize(self, img):
        img_h = self.rec_image_shape[1]
        h, w = img.shape[:2]
        width = int(min(max(round(stretch * img_h * w / h), lo), hi))
        x = cv2.resize(img, (width, img_h)).astype("float32").transpose((2, 0, 1)) / 255
        return (x - 0.5) / 0.5

    R.resize = resize


# ---------------------------------------------------------------------------------------------
# Production-style card reader: routing + two-pass number check + MRZ check digits
# ---------------------------------------------------------------------------------------------
_EAST = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_PERS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _is_mrz(line: str) -> bool:
    s = re.sub(r"\s+", "", line)
    return len(s) >= 25 and s.count("<") >= 2


def numbers_in(text: str) -> set[str]:
    """Numbers of >= 4 digits (separators inside dates joined), any digit script, MRZ lines excluded."""
    body = "\n".join(l for l in str(text).splitlines() if not _is_mrz(l))
    return set(re.findall(r"\d{4,}", re.sub(r"(?<=\d)[/.\-](?=\d)", "", norm_ar(body))))


def mrz_check_digit(s: str) -> str:
    val = lambda c: int(c) if c.isdigit() else (ord(c) - 55 if c.isalpha() else 0)
    return str(sum(val(c) * (7, 3, 1)[i % 3] for i, c in enumerate(s)) % 10)


def read_mrz(text: str) -> dict | None:
    """Find a passport (TD3) MRZ line 2 and verify its ICAO 9303 check digits."""
    for line in str(text).splitlines():
        l = re.sub(r"\s+", "", line).upper()
        if not _is_mrz(l) or l.startswith("P<") or len(l) < 30:
            continue
        if len(l) != 44:                      # OCR often drops filler '<': rebuild the fixed layout
            l = l[:28] + l[28:-2].ljust(14, "<")[:14] + l[-2:]
        checks = [mrz_check_digit(l[0:9]) == l[9], mrz_check_digit(l[13:19]) == l[19],
                  mrz_check_digit(l[21:27]) == l[27],
                  mrz_check_digit(l[0:10] + l[13:20] + l[21:43]) == l[43]]
        return dict(line=l, doc_no=l[0:9].rstrip("<"), dob=l[13:19], expiry=l[21:27], valid=all(checks))
    return None


def _mrz_confirmed(mrz: dict | None) -> set[str]:
    """Visual-zone numbers that a check-digit-valid MRZ independently confirms (doc number, DOB)."""
    if not mrz or not mrz["valid"]:
        return set()
    yy, mm, dd = mrz["dob"][:2], mrz["dob"][2:4], mrz["dob"][4:]
    out = {re.sub(r"\D", "", mrz["doc_no"])}
    out |= {f"{dd}{mm}{c}{yy}" for c in ("19", "20")}
    return {n for n in out if len(n) >= 4}


_EAST_DIGIT = re.compile(r"[٠-٩۰-۹]")


def read_card(path: str, lang: str, eng, vl_max_new_tokens: int = 256) -> dict:
    """Recommended card pipeline (all models < 1B params). Revised after the held-out test (Sep 26 2026):
    1. VL-1.6 reads the text/fields on every card (far better word recall than PP-OCRv5, also Arabic-only).
       Output capped at 256 tokens: the longest card needs ~112; VL loops on MRZ '<' fillers otherwise.
    2. PP-OCRv5 stock reads the MRZ (VL never produced a valid one; its MRZ lines are replaced by PP's)
       and gives a fast fallback text.
    3. PP-OCRv5 with lines x2.0 wider re-reads numbers. A number is accepted only when VL and the x2.0 pass
       agree (two different models), or a check-digit-valid MRZ confirms it. Two PP passes agreeing is NOT
       enough: they repeat the same mistakes.
    4. Cards written in Eastern/Persian digits: numbers go to review unless the MRZ confirms them
       (٥/٠, ۴/۳ and ۶/۴ confusions and reordered Persian dates slipped through agreement)."""
    t = time.time()
    pp = eng.ppocr(path, lang)
    pp_text = fix_mixed_rtl(pp.text)
    set_rec_width(2.0)
    try:
        pp2_text = fix_mixed_rtl(eng.ppocr(path, lang).text)
    finally:
        set_rec_width(None)
    old_cap, eng.vl_max_new_tokens = eng.vl_max_new_tokens, vl_max_new_tokens
    try:
        vl_text = eng.vl(path).text
    finally:
        eng.vl_max_new_tokens = old_cap
    # VL garbles MRZ lines (0/40 valid, often trailing CJK junk like 涓涓涓): swap in PP-OCRv5's MRZ lines
    text = "\n".join([l for l in vl_text.splitlines() if not _is_mrz(l)] +
                     [l for l in pp_text.splitlines() if _is_mrz(l)])
    vl, x2 = numbers_in(text), numbers_in(pp2_text)
    mrz = read_mrz(pp_text) or read_mrz(pp2_text)
    confirmed = (vl | x2 | numbers_in(pp_text)) & _mrz_confirmed(mrz)
    eastern = bool(_EAST_DIGIT.search(pp_text + pp2_text))
    accepted = confirmed if eastern else (vl & x2) | confirmed
    candidates = vl | x2 | numbers_in(pp_text)
    return dict(text=text, vl_text=vl_text, pp_text=pp_text, pp_x2_text=pp2_text, accepted=sorted(accepted),
                review=sorted(candidates - accepted), eastern_digits=eastern, mrz=mrz, seconds=time.time() - t)


# ---------------------------------------------------------------------------------------------
# Held-out set: fresh random numbers on every card (the pipeline was designed on DOCS above)
# ---------------------------------------------------------------------------------------------
_NAMES = [("وليم", "William", "طانيوس", "TANIOS"), ("أحمد", "Ahmad", "منصور", "MANSOUR"),
          ("محمد", "Mohamed", "حداد", "HADDAD"), ("سارة", "Sara", "خوري", "KHOURY"),
          ("ليلى", "Layla", "نصر", "NASR"), ("كريم", "Karim", "سليمان", "SLEIMAN"),
          ("رامي", "Rami", "عيسى", "ISSA"), ("هدى", "Houda", "فرح", "FARAH")]


def _digits(rng, n: int) -> str:
    return str(rng.integers(1, 10)) + "".join(str(rng.integers(0, 10)) for _ in range(n - 1))


def _holdout_lines(doc: str, rng) -> list[str]:
    fa, fe, la, le = _NAMES[rng.integers(len(_NAMES))]
    d, m, y = int(rng.integers(1, 29)), int(rng.integers(1, 13)), int(rng.integers(1950, 2006))
    date = f"{d:02d}/{m:02d}/{y}"
    sol = f"{int(rng.integers(1330, 1385))}/{int(rng.integers(1, 13)):02d}/{int(rng.integers(1, 30)):02d}"
    if doc == "ar_id":
        return ["الجمهورية اللبنانية", f"الاسم: {fa} {la}", f"تاريخ الولادة: {date}", f"رقم الهوية: {_digits(rng, 9)}"]
    if doc == "ar_eastern_digits":
        return ["جمهورية مصر العربية", "بطاقة تحقيق الشخصية", f"الرقم القومي: {_digits(rng, 14).translate(_EAST)}",
                f"تاريخ الميلاد: {date.translate(_EAST)}"]
    if doc == "ar_en_mixed":
        return ["الجمهورية اللبنانية", "Republic of Lebanon", f"الاسم / Name: {fa} / {fe}",
                f"تاريخ الولادة / Date of birth: {date}", f"رقم البطاقة / Card No: {_digits(rng, 9)}"]
    if doc == "ar_fr_passport":
        doc_no = "RL" + _digits(rng, 7)
        dob6 = f"{y % 100:02d}{m:02d}{d:02d}"
        exp6 = f"{int(rng.integers(27, 36))}{int(rng.integers(1, 13)):02d}{int(rng.integers(1, 29)):02d}"
        l2 = doc_no + mrz_check_digit(doc_no) + "LBN" + dob6 + mrz_check_digit(dob6) + "M" + exp6 + mrz_check_digit(exp6) + "<" * 15
        l2 = l2 + mrz_check_digit(l2[0:10] + l2[13:20] + l2[21:43])
        return ["جواز سفر - PASSEPORT", f"الشهرة / Nom: {la} / {le}", f"رقم الجواز / N° du passeport: {doc_no}",
                f"تاريخ الولادة / Date de naissance: {date}", f"P<LBN{le}<<{fe.upper()}".ljust(44, "<"), l2]
    if doc == "fa":
        return ["جمهوری اسلامی ایران", "گذرنامه", "نام: محمد رضایی", f"تاریخ تولد: {sol.translate(_PERS)}",
                f"شماره ملی: {_digits(rng, 10).translate(_PERS)}"]
    if doc == "ps":
        return ["د افغانستان اسلامي جمهوریت", "تذکره", "نوم: احمد ښاغلی", f"د زیږیدو نیټه: {sol.translate(_PERS)}",
                f"د تذکرې شمېره: {_digits(rng, 9).translate(_PERS)}"]
    if doc == "ug":
        return ["جۇڭخۇا خەلق جۇمھۇرىيىتى", "كىملىك", "ئىسمى: ئەخمەت", f"تۇغۇلغان ۋاقتى: {date}",
                f"كىملىك نومۇرى: {_digits(rng, 18)}"]
    raise ValueError(doc)


HOLDOUT_DOCS = ["ar_id", "ar_eastern_digits", "ar_en_mixed", "ar_fr_passport", "fa", "ps", "ug"]


def build_holdout(out_dir: str | Path = "test_data/arabic/holdout", variants: int = 2, seed: int = 2026) -> list[dict]:
    import numpy as np
    out_dir, rng, items = Path(out_dir).resolve(), np.random.default_rng(seed), []
    for doc in HOLDOUT_DOCS:
        language, lang, fonts, _ = DOCS[doc]
        for font in fonts:
            for v in range(variants):
                lines = _holdout_lines(doc, rng)
                key = f"{doc}-v{v}"
                clean = Image.open(render(key, font, out_dir, lines, mono_mrz=True)).convert("RGB")
                for cond in CONDITIONS:
                    p = out_dir / f"{key}__{font.replace(' ', '')}__{cond}.png"
                    if not p.exists():
                        degrade(clean, cond, seed=len(items)).save(p)
                    items.append(dict(doc=doc, variant=v, language=language, lang=lang, font=font, cond=cond,
                                      path=str(p), gt="\n".join(lines)))
    return items
