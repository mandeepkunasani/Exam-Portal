import pandas as pd
import streamlit as st

from .. import analytics, exam
from ..ui import current_user, header


def render():
    user = current_user()
    exam.close_stale_attempts(user["id"])
    header(f"Welcome, {user['name'].split()[0]}", "Your progress across every subject.")
    s = analytics.student_stats(user["id"])
    c = st.columns(4)
    c[0].metric("Exams taken", s["exams"])
    c[1].metric("Average score", f"{s['avg_pct']:.0f}%" if s["avg_pct"] is not None else "—")
    c[2].metric("Best score", f"{s['best_pct']:.0f}%" if s["best_pct"] is not None else "—")
    c[3].metric("Certificates earned", int(s["passed"]))

    if not s["exams"]:
        st.info("You haven't taken an exam yet. Your score trend and subject breakdown will show here.")
        if st.button("Take your first exam", type="primary"):
            st.switch_page(st.session_state.pages["take"])
        return

    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        st.markdown("**Score trend**")
        trend = pd.DataFrame(analytics.student_trend(user["id"]))
        trend["percentage"] = trend["percentage"].astype(float)
        st.line_chart(trend, x="submitted_at", y="percentage", x_label="Submitted", y_label="Score %", height=280)
    with right, st.container(border=True):
        st.markdown("**Best score by subject**")
        by = pd.DataFrame(analytics.student_by_subject(user["id"]))
        by["best"] = by["best"].astype(float)
        st.bar_chart(by, x="subject", y="best", x_label="", y_label="Best %", height=280, color="#2B4C9B")

    st.markdown("**Recent exams**")
    recent = exam.user_attempts(user["id"])[:5]
    st.dataframe(pd.DataFrame(recent)[["submitted_at", "subject", "score", "total", "percentage", "passed"]], hide_index=True, width="stretch",
                 column_config={"submitted_at": st.column_config.DatetimeColumn("Submitted", format="D MMM, h:mm a"),
                                "subject": "Subject", "score": "Score", "total": "Out of",
                                "percentage": st.column_config.NumberColumn("Percentage", format="%.0f%%"),
                                "passed": st.column_config.CheckboxColumn("Passed")})
