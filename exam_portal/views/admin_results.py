from datetime import date, timedelta

import pandas as pd
import streamlit as st

from .. import db, exam
from ..ui import fmt_duration, header
from .results import render_review


def render():
    header("All results", "Every submitted exam. Filter, review a student's answers, or export to CSV.")
    exam.close_stale_attempts()
    subjects = db.fetch_all("SELECT id, name FROM subjects ORDER BY name")
    c1, c2, c3, c4 = st.columns([1.2, 1, 1.4, 1.2])
    names = {0: "All subjects", **{s["id"]: s["name"] for s in subjects}}
    sid = c1.selectbox("Subject", list(names), format_func=names.get)
    outcome = c2.selectbox("Outcome", ["All", "Passed", "Not passed"])
    search = c3.text_input("Student name or username")
    since = c4.date_input("From", date.today() - timedelta(days=90))

    sql = """SELECT a.id, a.submitted_at, u.name AS student, u.username, u.college, s.name AS subject, a.score, a.total,
                    a.percentage, a.passed, a.auto_submitted, a.time_taken_sec, a.certificate_code
             FROM attempts a JOIN users u ON u.id=a.user_id JOIN subjects s ON s.id=a.subject_id
             WHERE a.submitted_at IS NOT NULL AND a.submitted_at >= %s"""
    params = [since]
    if sid:
        sql += " AND a.subject_id=%s"; params.append(sid)
    if outcome != "All":
        sql += " AND a.passed=%s"; params.append(outcome == "Passed")
    if search:
        sql += " AND (u.name LIKE %s OR u.username LIKE %s)"; params += [f"%{search}%"] * 2
    rows = db.fetch_all(sql + " ORDER BY a.submitted_at DESC LIMIT 1000", params)

    if not rows:
        st.info("No results match these filters.")
        return
    df = pd.DataFrame(rows)
    df["time"] = df["time_taken_sec"].map(fmt_duration)
    m = st.columns(3)
    m[0].metric("Exams", len(df))
    m[1].metric("Average", f"{df['percentage'].astype(float).mean():.0f}%")
    m[2].metric("Pass rate", f"{100 * df['passed'].astype(int).mean():.0f}%")
    st.dataframe(df, hide_index=True, width="stretch",
                 column_order=["submitted_at", "student", "username", "subject", "score", "total", "percentage", "passed", "auto_submitted", "time"],
                 column_config={"submitted_at": st.column_config.DatetimeColumn("Submitted", format="D MMM YYYY, h:mm a"),
                                "student": "Student", "username": "Username", "subject": "Subject", "score": "Score", "total": "Of",
                                "percentage": st.column_config.NumberColumn("%", format="%.0f"),
                                "passed": st.column_config.CheckboxColumn("Passed"),
                                "auto_submitted": st.column_config.CheckboxColumn("Timed out"), "time": "Time"})
    st.download_button("Download CSV", df.drop(columns=["id"]).to_csv(index=False), "exam_results.csv", "text/csv")

    with st.expander("Review a student's answers"):
        labels = {r["id"]: f"{r['student']} · {r['subject']} · {r['submitted_at']:%d %b %H:%M} · {r['percentage']:.0f}%" for r in rows[:200]}
        aid = st.selectbox("Attempt", list(labels), format_func=labels.get)
        render_review(aid)
