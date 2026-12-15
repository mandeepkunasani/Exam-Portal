import streamlit as st

from .. import certificates, db, exam
from ..ui import current_user, fmt_duration, header, pill


def _answers_key(attempt_id):
    return f"answers_{attempt_id}"


def _on_pick(attempt_id, qid):
    letter = st.session_state.get(f"q_{attempt_id}_{qid}")
    st.session_state[_answers_key(attempt_id)][qid] = letter
    exam.save_answer(attempt_id, qid, letter)


def _finish(attempt, auto):
    answers = st.session_state.get(_answers_key(attempt["id"]), {})
    result = exam.submit_attempt(attempt, answers, auto=auto)
    st.session_state.pop("attempt", None)
    st.session_state.pop(_answers_key(attempt["id"]), None)
    st.session_state.last_result = result["id"]


@st.fragment(run_every=1)
def _clock(attempt):
    left = exam.seconds_left(attempt["deadline"])
    total = attempt["subject"]["duration_minutes"] * 60
    cls = "exam-clock low" if left <= 60 else "exam-clock"
    st.markdown(f"<div class='muted'>Time left</div><div class='{cls}'>{exam.fmt_clock(left)}</div>", unsafe_allow_html=True)
    st.progress(left / total if total else 0)
    if left == 0:
        st.session_state.time_up = True
        st.rerun(scope="app")


@st.dialog("Submit exam?")
def _confirm_submit(attempt, unanswered):
    st.write(f"You have **{unanswered}** unanswered question{'s' if unanswered != 1 else ''}. "
             "Unanswered questions score zero. You can't change answers after submitting.")
    c1, c2 = st.columns(2)
    if c1.button("Keep answering", width="stretch"):
        st.rerun()
    if c2.button("Submit now", type="primary", width="stretch"):
        _finish(attempt, auto=False)
        st.rerun()


def _render_exam(attempt):
    key = _answers_key(attempt["id"])
    answers = st.session_state.setdefault(key, {})

    if st.session_state.pop("time_up", False) or exam.seconds_left(attempt["deadline"]) == 0:
        _finish(attempt, auto=True)
        st.session_state.auto_note = True
        st.rerun()

    header(attempt["subject"]["name"], f"{len(attempt['questions'])} questions · pass mark "
           f"{attempt['subject']['pass_percent']}% · answers save automatically")
    # The clock lives in the sidebar so it stays visible while scrolling through questions
    with st.sidebar, st.container(border=True):
        _clock(attempt)

    answered = sum(1 for q in attempt["questions"] if answers.get(q["id"]))
    st.caption(f"{answered} of {len(attempt['questions'])} answered")

    for i, q in enumerate(attempt["questions"], start=1):
        letters = [l for l, _ in q["display"]]
        texts = dict(q["display"])
        saved = answers.get(q["id"])
        with st.container(border=True):
            st.markdown(f"**Question {i}.** {q['question']}")
            st.radio(
                f"Answer for question {i}", letters, key=f"q_{attempt['id']}_{q['id']}",
                index=letters.index(saved) if saved in letters else None,
                format_func=lambda l, t=texts: t[l], label_visibility="collapsed",
                on_change=_on_pick, args=(attempt["id"], q["id"]),
            )

    unanswered = len(attempt["questions"]) - answered
    if st.button("Submit exam", type="primary"):
        if unanswered:
            _confirm_submit(attempt, unanswered)
        else:
            _finish(attempt, auto=False)
            st.rerun()


def _render_result(attempt_id):
    r = exam.result_summary(attempt_id)
    if st.session_state.pop("auto_note", False):
        st.warning("Time ran out, so your exam was submitted automatically with the answers you had chosen.")
    header(f"{r['subject']}: result")
    st.markdown(pill(r["passed"]), unsafe_allow_html=True)
    c = st.columns(4)
    c[0].metric("Score", f"{r['score']} / {r['total']}")
    c[1].metric("Percentage", f"{r['percentage']:.0f}%")
    c[2].metric("Pass mark", f"{r['pass_percent']}%")
    c[3].metric("Time taken", fmt_duration(r["time_taken_sec"]))
    b1, b2, b3, _ = st.columns([1, 1, 1, 2])
    if r["passed"]:
        b3.download_button("Download certificate", file_name=f"{r['certificate_code']}.pdf", mime="application/pdf",
                           data=certificates.certificate_pdf(r["student"], r["subject"], float(r["percentage"]), r["score"],
                                                             r["total"], r["submitted_at"], r["certificate_code"]))
    if b1.button("Review answers", type="primary"):
        st.session_state.review_attempt = attempt_id
        st.switch_page(st.session_state.pages["results"])
    if b2.button("Take another exam"):
        st.session_state.pop("last_result", None)
        st.rerun()


def render():
    user = current_user()
    exam.close_stale_attempts(user["id"])

    if "attempt" not in st.session_state:
        resumed, saved = exam.resume_open_attempt(user["id"])
        if resumed:
            st.session_state.attempt = resumed
            st.session_state[_answers_key(resumed["id"])] = {k: v for k, v in saved.items() if v}
            st.toast("Resumed your unfinished exam. Your saved answers are restored.")

    if "attempt" in st.session_state:
        _render_exam(st.session_state.attempt)
        return
    if "last_result" in st.session_state:
        _render_result(st.session_state.last_result)
        return

    header("Take an exam", "Choose a subject. The timer starts as soon as you begin.")
    subjects = exam.available_subjects()
    if not subjects:
        st.info("No exams are available yet. An administrator needs to add subjects and questions.")
        return
    best = {r["subject_id"]: r["best"] for r in db.fetch_all(
        "SELECT subject_id, MAX(percentage) AS best FROM attempts WHERE user_id=%s AND submitted_at IS NOT NULL GROUP BY subject_id",
        (user["id"],))}
    cols = st.columns(3)
    for i, s in enumerate(subjects):
        n = min(s["num_questions"], s["question_count"])
        with cols[i % 3], st.container(border=True):
            st.subheader(s["name"])
            if s["description"]:
                st.caption(s["description"])
            st.markdown(f"{n} questions · {s['duration_minutes']} min · pass {s['pass_percent']}%")
            best_text = f"{best[s['id']]:.0f}%" if s["id"] in best else "not attempted"
            st.markdown(f"<span class='muted'>Your best: {best_text}</span>", unsafe_allow_html=True)
            if st.button("Start exam", key=f"start_{s['id']}", type="primary", width="stretch"):
                attempt = exam.start_attempt(user["id"], s)
                st.session_state.attempt = attempt
                st.session_state[_answers_key(attempt["id"])] = {}
                st.rerun()
