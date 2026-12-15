import streamlit as st
from mysql.connector import IntegrityError

from .. import db
from ..ui import header


def _form(key, s=None):
    s = s or {}
    with st.form(key, clear_on_submit=s == {}):
        name = st.text_input("Subject name", s.get("name", ""))
        desc = st.text_input("Short description", s.get("description") or "")
        c1, c2, c3 = st.columns(3)
        dur = c1.number_input("Duration (minutes)", 1, 300, s.get("duration_minutes", 20))
        num = c2.number_input("Questions per exam", 1, 200, s.get("num_questions", 10))
        pas = c3.number_input("Pass mark (%)", 1, 100, s.get("pass_percent", 40))
        active = st.checkbox("Open for students", s.get("is_active", True))
        ok = st.form_submit_button("Save subject" if s else "Add subject", type="primary")
    if ok:
        if len(name.strip()) < 2:
            st.error("Enter a subject name.")
            return
        try:
            if s:
                db.execute("UPDATE subjects SET name=%s, description=%s, duration_minutes=%s, num_questions=%s, pass_percent=%s, is_active=%s WHERE id=%s",
                           (name.strip(), desc.strip() or None, dur, num, pas, active, s["id"]))
            else:
                db.execute("INSERT INTO subjects (name, description, duration_minutes, num_questions, pass_percent, is_active) VALUES (%s,%s,%s,%s,%s,%s)",
                           (name.strip(), desc.strip() or None, dur, num, pas, active))
            st.success(f"Saved {name.strip()}.")
            st.rerun()
        except IntegrityError:
            st.error("A subject with that name already exists.")


@st.dialog("Delete subject")
def _delete(s):
    st.write(f"Delete **{s['name']}** with its {s['qcount']} questions and {s['acount']} exam results? This can't be undone.")
    if st.button("Delete permanently", type="primary"):
        db.execute("DELETE FROM subjects WHERE id=%s", (s["id"],))
        st.rerun()


def render():
    header("Subjects", "Set each exam's length, number of questions and pass mark.")
    subjects = db.fetch_all("""SELECT s.*, (SELECT COUNT(*) FROM questions q WHERE q.subject_id=s.id) AS qcount,
                               (SELECT COUNT(*) FROM attempts a WHERE a.subject_id=s.id) AS acount FROM subjects s ORDER BY s.name""")
    if subjects:
        st.dataframe(subjects, hide_index=True, width="stretch",
                     column_order=["name", "duration_minutes", "num_questions", "qcount", "pass_percent", "acount", "is_active"],
                     column_config={"name": "Subject", "duration_minutes": "Minutes", "num_questions": "Per exam", "qcount": "In bank",
                                    "pass_percent": "Pass %", "acount": "Exams taken", "is_active": st.column_config.CheckboxColumn("Open")})
        short = [s for s in subjects if s["qcount"] < s["num_questions"]]
        for s in short:
            st.warning(f"{s['name']} asks {s['num_questions']} questions but the bank has {s['qcount']}. Exams will use all {s['qcount']}.")
    tab_add, tab_edit = st.tabs(["Add subject", "Edit or delete"])
    with tab_add:
        _form("add_subject")
    with tab_edit:
        if not subjects:
            st.caption("No subjects yet.")
        else:
            by_id = {s["id"]: s for s in subjects}
            sid = st.selectbox("Subject", list(by_id), format_func=lambda i: by_id[i]["name"])
            _form(f"edit_subject_{sid}", by_id[sid])
            if st.button("Delete this subject"):
                _delete(by_id[sid])
