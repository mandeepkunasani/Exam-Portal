import streamlit as st

from .. import auth, exam
from ..ui import header


def render():
    left, _, right = st.columns([1.1, 0.1, 1])
    with left:
        header("SRM Exam Portal", "Timed online exams with instant results, answer review and certificates.")
        tab_in, tab_up, tab_verify = st.tabs(["Sign in", "Create account", "Verify a certificate"])

        with tab_in:
            with st.form("login"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign in", type="primary", width="stretch"):
                    user, err = auth.login(username, password)
                    if user:
                        st.session_state.user = {k: user[k] for k in ("id", "username", "name", "role")}
                        st.rerun()
                    st.error(err)

        with tab_up:
            with st.form("signup", clear_on_submit=False):
                name = st.text_input("Full name")
                username = st.text_input("Choose a username")
                email = st.text_input("Email")
                password = st.text_input("Password", type="password", help="At least 8 characters with a letter and a number.")
                confirm = st.text_input("Confirm password", type="password")
                if st.form_submit_button("Create account", type="primary", width="stretch"):
                    if password != confirm:
                        st.error("The passwords don't match.")
                    else:
                        err = auth.signup(name, username, email, password)
                        if err:
                            st.error(err)
                        else:
                            st.success("Account created. Sign in from the first tab.")

        with tab_verify:
            code = st.text_input("Certificate ID", placeholder="SRM-1A2B3C4D")
            if st.button("Verify", disabled=not code):
                cert = exam.verify_certificate(code)
                if cert:
                    st.success(f"Valid certificate: **{cert['student']}** passed **{cert['subject']}** with "
                               f"{cert['score']}/{cert['total']} ({cert['percentage']:.0f}%) on {cert['submitted_at']:%d %b %Y}.")
                else:
                    st.error("No passed exam matches this certificate ID.")

    with right:
        st.markdown("<div style='height:5.5rem'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown("**How exams work**")
            st.markdown(
                "- Pick a subject and start when you're ready. The timer runs on the server.\n"
                "- Your answers save as you go. If you lose connection, sign in again to resume.\n"
                "- When time runs out, the exam submits itself.\n"
                "- Review every answer afterwards and download a certificate when you pass."
            )
