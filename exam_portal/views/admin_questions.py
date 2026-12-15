import io

import pandas as pd
import streamlit as st

from .. import db
from ..exam import LETTERS
from ..ui import header

CSV_COLUMNS = ["question", "option_a", "option_b", "option_c", "option_d", "correct_option", "explanation", "difficulty"]
DIFFICULTIES = ["Easy", "Medium", "Hard"]


def validate_rows(df: pd.DataFrame) -> tuple[list[tuple], list[str]]:
    """Check an uploaded question CSV. Returns (clean rows, error messages)."""
    missing = [c for c in CSV_COLUMNS[:6] if c not in df.columns]
    if missing:
        return [], [f"Missing column(s): {', '.join(missing)}"]
    rows, errors = [], []
    for i, r in df.fillna("").iterrows():
        line = i + 2  # header is line 1
        fields = [str(r[c]).strip() for c in CSV_COLUMNS[:5]]
        correct = str(r["correct_option"]).strip().upper()
        diff = str(r.get("difficulty", "") or "Medium").strip().title() or "Medium"
        if not all(fields):
            errors.append(f"Line {line}: question and all four options are required.")
        elif correct not in LETTERS:
            errors.append(f"Line {line}: correct_option must be A, B, C or D (got '{r['correct_option']}').")
        elif diff not in DIFFICULTIES:
            errors.append(f"Line {line}: difficulty must be Easy, Medium or Hard.")
        else:
            rows.append((*fields, correct, str(r.get("explanation", "")).strip() or None, diff))
    return rows, errors


def _question_form(key, subject_id, q=None):
    q = q or {}
    with st.form(key, clear_on_submit=not q):
        text = st.text_area("Question", q.get("question", ""), height=90)
        c1, c2 = st.columns(2)
        opts = {l: (c1 if l in "AC" else c2).text_input(f"Option {l}", q.get(f"option_{l.lower()}", "")) for l in LETTERS}
        c3, c4 = st.columns(2)
        correct = c3.selectbox("Correct option", LETTERS, index=LETTERS.index(q["correct_option"]) if q else 0)
        diff = c4.selectbox("Difficulty", DIFFICULTIES, index=DIFFICULTIES.index(q.get("difficulty", "Medium")))
        expl = st.text_area("Explanation shown after the exam (optional)", q.get("explanation") or "", height=70)
        if st.form_submit_button("Save question" if q else "Add question", type="primary"):
            if not text.strip() or not all(v.strip() for v in opts.values()):
                st.error("Fill in the question and all four options.")
                return
            vals = (text.strip(), *[opts[l].strip() for l in LETTERS], correct, expl.strip() or None, diff)
            if q:
                db.execute("""UPDATE questions SET question=%s, option_a=%s, option_b=%s, option_c=%s, option_d=%s,
                              correct_option=%s, explanation=%s, difficulty=%s WHERE id=%s""", (*vals, q["id"]))
            else:
                db.execute("""INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty, subject_id)
                              VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", (*vals, subject_id))
            st.success("Question saved.")
            st.rerun()


def render():
    header("Question bank", "Add questions one at a time or import a CSV.")
    subjects = db.fetch_all("SELECT id, name FROM subjects ORDER BY name")
    if not subjects:
        st.info("Create a subject first, then add its questions.")
        return
    names = {s["id"]: s["name"] for s in subjects}
    sid = st.selectbox("Subject", list(names), format_func=names.get)
    search = st.text_input("Search questions", placeholder="Type part of a question")
    qs = db.fetch_all("SELECT * FROM questions WHERE subject_id=%s AND question LIKE %s ORDER BY id DESC", (sid, f"%{search}%"))
    st.caption(f"{len(qs)} question(s)")
    if qs:
        st.dataframe(qs, hide_index=True, width="stretch", height=300,
                     column_order=["id", "question", "correct_option", "difficulty"],
                     column_config={"id": "ID", "question": st.column_config.TextColumn("Question", width="large"),
                                    "correct_option": "Answer", "difficulty": "Difficulty"})

    t_add, t_edit, t_import = st.tabs(["Add question", "Edit or delete", "Import / export CSV"])
    with t_add:
        _question_form(f"add_q_{sid}", sid)
    with t_edit:
        if not qs:
            st.caption("No questions to edit.")
        else:
            by_id = {q["id"]: q for q in qs}
            qid = st.selectbox("Question", list(by_id), format_func=lambda i: f"#{i} · {by_id[i]['question'][:80]}")
            _question_form(f"edit_q_{qid}", sid, by_id[qid])
            if st.button("Delete this question"):
                db.execute("DELETE FROM questions WHERE id=%s", (qid,))
                st.toast("Question deleted.")
                st.rerun()
    with t_import:
        st.markdown(f"Columns: `{', '.join(CSV_COLUMNS)}`. `correct_option` is A–D; `explanation` and `difficulty` are optional.")
        template = pd.DataFrame([["What does CPU stand for?", "Central Processing Unit", "Computer Personal Unit",
                                  "Central Program Utility", "Core Processing Unit", "A", "CPU = Central Processing Unit.", "Easy"]], columns=CSV_COLUMNS)
        c1, c2 = st.columns(2)
        c1.download_button("Download CSV template", template.to_csv(index=False), "questions_template.csv", "text/csv")
        if qs:
            c2.download_button(f"Export {names[sid]} questions", pd.DataFrame(qs)[CSV_COLUMNS].to_csv(index=False),
                               f"{names[sid].lower().replace(' ', '_')}_questions.csv", "text/csv")
        up = st.file_uploader("Upload questions CSV", type=["csv"])
        if up:
            try:
                df = pd.read_csv(io.BytesIO(up.getvalue()))
            except Exception as e:  # malformed file
                st.error(f"Couldn't read that CSV: {e}")
                return
            rows, errors = validate_rows(df)
            st.write(f"{len(rows)} valid row(s), {len(errors)} problem(s).")
            for e in errors[:15]:
                st.error(e)
            if rows and st.button(f"Import {len(rows)} question(s) into {names[sid]}", type="primary"):
                db.execute_many("""INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty, subject_id)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""", [(*r, sid) for r in rows])
                st.success(f"Imported {len(rows)} question(s).")
