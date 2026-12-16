"""Unit tests for the text checks behind read_card() and the benchmarks.

They cover only pure functions, so they run without PaddlePaddle, models or a GPU.
MRZ examples use the ICAO Doc 9303 specimen passport (fictional "Utopia", UTO).
"""
from __future__ import annotations

import sys

import pytest

import arabic_lab as A
import ocr_lab as O

# ICAO 9303 specimen, TD3 passport, line 2: document number L898902C3 (check 6),
# born 1974-08-12 (check 2), expires 2012-04-15 (check 9), composite check 0.
SPECIMEN = "L898902C36UTO7408122F1204159ZE184226B<<<<<10"


def test_importing_modules_does_not_load_ocr_engines():
    """The modules must stay importable without Paddle; CI relies on it."""
    heavy = {"paddle", "paddleocr", "paddlex", "cv2"}
    assert not [m for m in sys.modules if m.split(".")[0] in heavy]


# --- MRZ (ICAO 9303) -------------------------------------------------------------------------

@pytest.mark.parametrize(("field", "digit"), [("L898902C3", "6"), ("740812", "2"), ("120415", "9"), ("<<<", "0")])
def test_mrz_check_digit_matches_icao_specimen(field, digit):
    assert A.mrz_check_digit(field) == digit


def test_read_mrz_accepts_valid_line():
    mrz = A.read_mrz(SPECIMEN)
    assert mrz == {"line": SPECIMEN, "doc_no": "L898902C3", "dob": "740812", "expiry": "120415", "valid": True}


def test_read_mrz_rebuilds_line_when_ocr_drops_filler():
    dropped = "L898902C36UTO7408122F1204159 ZE184226B<<10"  # 3 '<' lost and a stray space, as OCR often does
    mrz = A.read_mrz(dropped)
    assert mrz["line"] == SPECIMEN
    assert mrz["valid"]


def test_read_mrz_rejects_single_wrong_digit():
    misread = SPECIMEN.replace("7408122", "7408132")  # birth day 12 read as 13
    assert A.read_mrz(misread)["valid"] is False


def test_read_mrz_skips_name_line_and_plain_text():
    assert A.read_mrz("P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<") is None
    assert A.read_mrz("Name: Anna Maria Eriksson") is None


def test_valid_mrz_confirms_document_number_and_birth_date():
    confirmed = A._mrz_confirmed(A.read_mrz(SPECIMEN))
    assert {"12081974", "8989023"} <= confirmed  # DDMMYYYY as printed; digits of the document number


def test_invalid_mrz_confirms_nothing():
    assert A._mrz_confirmed(A.read_mrz(SPECIMEN.replace("7408122", "7408132"))) == set()


# --- Arabic-script normalisation -------------------------------------------------------------

@pytest.mark.parametrize(("raw", "normalised"), [
    ("تاريخ الميلاد: ١٥/٠٨/١٩٩٠", "تاريخ الميلاد: 15/08/1990"),  # Arabic-Indic digits
    ("۱۲۳۴", "1234"),                                              # Persian digits
    ("مُحَمَّد", "محمد"),                                              # diacritics removed
    ("مدرسة", "مدرسه"),                                            # teh marbuta unified
    ("علی", "علي"),                                                # Farsi yeh unified
])
def test_norm_ar(raw, normalised):
    assert A.norm_ar(raw) == normalised


def test_numbers_in_joins_dates_reads_eastern_digits_and_skips_mrz():
    text = "Date: 15/08/1990\nID ١٢٣٤٥٦٧٨٩\nRoom 12\n" + SPECIMEN
    assert A.numbers_in(text) == {"15081990", "123456789"}


def test_fix_mixed_rtl_line_restores_run_order():
    assert A.fix_mixed_rtl_line("William /وليم:Name/ الاسم") == "الاسم :Name/ وليم William /"
    assert A.fix_mixed_rtl_line("Name: William") == "Name: William"   # Latin only: unchanged
    assert A.fix_mixed_rtl_line("الاسم وليم") == "الاسم وليم"         # Arabic only: unchanged


# --- Benchmark metrics -----------------------------------------------------------------------

def test_cer():
    assert O.cer("ABCD", "ABCD") == 0.0
    assert O.cer("AB CD\n", "ABCD") == 0.0   # whitespace ignored
    assert O.cer("ABXD", "ABCD") == 0.25     # 1 substitution in 4 characters


def test_word_recall_is_order_free():
    assert O.word_recall("Smith, William Name:", "Name William Smith") == 1.0
    assert O.word_recall("Name: William Smith", "Name William Jones") == pytest.approx(2 / 3)
