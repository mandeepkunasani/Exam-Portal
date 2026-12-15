import pandas as pd
import streamlit as st

from .. import certificates, exam
from ..ui import current_user, fmt_duration, header, pill


def render_review(attempt_id: int, owner_id: int | None = None):
    r = exam.result_summary(attempt_id)
    if not r or (owner_id is not None and r["user_id"] != owner_id):
        st.error("Result not found.")
        return
    st.subheader(f"{r['subject']} · {r['submitted_at']:%d %b %Y, %I:%M %p}")
    st.markdown(pill(r["passed"]) + (" <span class='muted'>· submitted automatically when time ran out</span>" if r["auto_submitted"] else ""),
                unsafe_allow_html=True)
    c = st.columns(3)
    c[0].metric("Score", f"{r['score']} / {r['total']}")
    c[1].metric("Percentage", f"{r['percentage']:.0f}%")
    c[2].metric("Time taken", fmt_duration(r["time_taken_sec"]))
    if r["passed"]:
        st.download_button("Download certificate", file_name=f"{r['certificate_code']}.pdf", mime="application/pdf",
                           data=certificates.certificate_pdf(r["student"], r["subject"], float(r["percentage"]), r["score"],
                                                             r["total"], r["submitted_at"], r["certificate_code"]))
    only_wrong = st.toggle("Show only questions I got wrong")
    for q in exam.review(attempt_id):
        if only_wrong and q["is_correct"]:
            continue
        sel, cor = q["selected_option"], q["correct_option"]
        with st.container(border=True):
            st.markdown(f"**{q['position']}. {q['question']}**")
            for l in exam.LETTERS:
                text = q[f"option_{l.lower()}"]
                if l == cor:
                    st.markdown(f":green[**✓ {text}**]" + (" (your answer)" if sel == l else ""))
                elif l == sel:
                    st.markdown(f":red[✗ {text} (your answer)]")
                else:
                    st.markdown(f"<span class='muted'>{text}</span>", unsafe_allow_html=True)
            if not sel:
                st.caption("Not answered")
            if q["explanation"]:
                st.info(q["explanation"])


def render():
    user = current_user()
    exam.close_stale_attempts(user["id"])
    header("My results", "Every exam you've submitted. Pick one to review answers and explanations.")
    attempts = exam.user_attempts(user["id"])
    if not attempts:
        st.info("You haven't completed an exam yet. Results appear here after you submit one.")
        if st.button("Take an exam", type="primary"):
            st.switch_page(st.session_state.pages["take"])
        return

    df = pd.DataFrame(attempts)
    df["Result"] = df["passed"].map({1: "Passed", 0: "Not passed", True: "Passed", False: "Not passed"})
    df["Time"] = df["time_taken_sec"].map(fmt_duration)
    df["Score"] = df["score"].astype(str) + " / " + df["total"].astype(str)
    st.dataframe(
        df[["submitted_at", "subject", "Score", "percentage", "Result", "Time", "certificate_code"]],
        hide_index=True, width="stretch",
        column_config={
            "submitted_at": st.column_config.DatetimeColumn("Submitted", format="D MMM YYYY, h:mm a"),
            "subject": "Subject",
            "percentage": st.column_config.ProgressColumn("Percentage", format="%.0f%%", min_value=0, max_value=100),
            "certificate_code": "Certificate ID",
        },
    )

    labels = {a["id"]: f"{a['subject']} · {a['submitted_at']:%d %b %Y %I:%M %p} · {a['percentage']:.0f}%" for a in attempts}
    ids = list(labels)
    preselect = st.session_state.pop("review_attempt", None)
    choice = st.selectbox("Review an attempt", ids, format_func=labels.get, index=ids.index(preselect) if preselect in ids else 0)
    st.divider()
    render_review(choice, owner_id=user["id"])
