import random
from datetime import datetime, timedelta

import pandas as pd

from exam_portal import auth, exam
from exam_portal.certificates import certificate_pdf
from exam_portal.views.admin_questions import validate_rows

Q = [{"id": 1, "correct_option": "A", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d"},
     {"id": 2, "correct_option": "C", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d"},
     {"id": 3, "correct_option": "D", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d"}]


def test_grade_counts_only_correct_answers():
    score, rows = exam.grade(Q, {1: "A", 2: "B", 3: None})
    assert score == 1
    assert [r["correct"] for r in rows] == [True, False, False]
    assert rows[2]["selected"] is None


def test_percentage_and_clock():
    assert exam.percentage(7, 10) == 70.0
    assert exam.percentage(0, 0) == 0.0
    assert exam.fmt_clock(125) == "02:05"
    assert exam.seconds_left(datetime.now() - timedelta(seconds=5)) == 0
    assert 58 <= exam.seconds_left(datetime.now() + timedelta(seconds=60)) <= 60


def test_shuffled_options_keep_original_letters():
    opts = exam.shuffled_options(Q[0], random.Random(1))
    assert sorted(opts) == [("A", "a"), ("B", "b"), ("C", "c"), ("D", "d")]
    # Same seed -> same order, so a resumed exam shows options in the same place
    assert opts == exam.shuffled_options(Q[0], random.Random(1))


def test_password_policy():
    assert auth.password_problems("short1") == ["at least 8 characters"]
    assert "a number" in auth.password_problems("abcdefgh")
    assert auth.password_problems("goodpass1") == []
    h = auth.hash_password("goodpass1")
    assert h != "goodpass1" and auth.verify_password("goodpass1", h) and not auth.verify_password("nope", h)


def test_csv_validation_reports_bad_rows():
    df = pd.DataFrame([
        {"question": "Q1", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d", "correct_option": "b", "explanation": "", "difficulty": "easy"},
        {"question": "Q2", "option_a": "a", "option_b": "", "option_c": "c", "option_d": "d", "correct_option": "A", "explanation": "", "difficulty": ""},
        {"question": "Q3", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d", "correct_option": "E", "explanation": "", "difficulty": ""},
    ])
    rows, errors = validate_rows(df)
    assert len(rows) == 1 and rows[0][5] == "B" and rows[0][7] == "Easy"
    assert len(errors) == 2 and "Line 3" in errors[0] and "Line 4" in errors[1]
    assert validate_rows(pd.DataFrame([{"question": "x"}]))[1][0].startswith("Missing column")


def test_certificate_pdf_handles_non_latin_names():
    pdf = certificate_pdf("Mandeep Kunasani ✓", "Data Structures", 80.0, 8, 10, datetime(2026, 12, 15), "SRM-ABCD1234")
    assert pdf[:4] == b"%PDF" and len(pdf) > 1000
