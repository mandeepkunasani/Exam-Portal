import pandas as pd
import streamlit as st

from .. import analytics
from ..ui import header


def render():
    header("Admin overview", "Live figures from the exam database.")
    s = analytics.platform_stats()
    c = st.columns(6)
    c[0].metric("Students", s["students"])
    c[1].metric("Subjects", s["subjects"])
    c[2].metric("Questions", s["questions"])
    c[3].metric("Exams submitted", s["attempts"])
    c[4].metric("Average score", f"{s['avg_pct']:.0f}%" if s["avg_pct"] is not None else "—")
    c[5].metric("Pass rate", f"{s['pass_rate']:.0f}%" if s["pass_rate"] is not None else "—")

    left, right = st.columns([1.3, 1.2])
    with left, st.container(border=True):
        st.markdown("**Exams submitted, last 30 days**")
        daily = pd.DataFrame(analytics.attempts_per_day())
        if daily.empty:
            st.caption("No exams in the last 30 days.")
        else:
            st.bar_chart(daily, x="day", y="attempts", x_label="", y_label="Exams", height=260, color="#2B4C9B")
    with right, st.container(border=True):
        st.markdown("**By subject**")
        perf = pd.DataFrame(analytics.subject_performance())
        st.dataframe(perf, hide_index=True, width="stretch", column_config={
            "subject": "Subject", "attempts": "Exams", "students": "Students",
            "avg_pct": st.column_config.NumberColumn("Avg", format="%.0f%%"),
            "pass_rate": st.column_config.NumberColumn("Pass rate", format="%.0f%%")})

    with st.container(border=True):
        st.markdown("**Questions students miss most** (answered at least 3 times)")
        hard = pd.DataFrame(analytics.hardest_questions())
        if hard.empty:
            st.caption("Not enough answers yet.")
        else:
            st.dataframe(hard, hide_index=True, width="stretch", column_config={
                "subject": "Subject", "question": st.column_config.TextColumn("Question", width="large"), "answered": "Answered",
                "correct_rate": st.column_config.ProgressColumn("Answered correctly", format="%.0f%%", min_value=0, max_value=100)})
