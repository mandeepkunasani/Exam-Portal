"""SRM Exam Portal — run with:  streamlit run app.py"""
import streamlit as st

from exam_portal import db
from exam_portal.ui import setup_page
from exam_portal.views import (admin_dashboard, admin_questions, admin_results, admin_subjects, admin_users, dashboard,
                               leaderboard, login, profile, results, take_exam)

st.set_page_config(page_title="SRM Exam Portal", page_icon="🎓", layout="wide")
setup_page()

ok, err = db.ping()
if not ok:
    st.error("Can't connect to MySQL. Check that MySQL is running and that `.streamlit/secrets.toml` has the right "
             f"user, password and database (see README).\n\nDetails: {err}")
    st.stop()


def logout():
    st.session_state.clear()
    st.rerun()


user = st.session_state.get("user")
if not user:
    st.navigation([st.Page(login.render, title="Sign in", icon="🔐", url_path="login")], position="hidden").run()
    st.stop()

pages = {
    "home": st.Page(dashboard.render, title="Dashboard", icon="📊", url_path="dashboard", default=user["role"] == "student"),
    "take": st.Page(take_exam.render, title="Take exam", icon="📝", url_path="exam"),
    "results": st.Page(results.render, title="My results", icon="✅", url_path="results"),
    "leaderboard": st.Page(leaderboard.render, title="Leaderboard", icon="🏆", url_path="leaderboard"),
    "profile": st.Page(profile.render, title="Profile", icon="👤", url_path="profile"),
    "logout": st.Page(logout, title="Sign out", icon="🚪", url_path="logout"),
}
st.session_state.pages = pages
sections = {"Student": [pages["home"], pages["take"], pages["results"], pages["leaderboard"]],
            "Account": [pages["profile"], pages["logout"]]}
if user["role"] == "admin":
    sections = {"Admin": [
        st.Page(admin_dashboard.render, title="Overview", icon="📈", url_path="admin", default=True),
        st.Page(admin_subjects.render, title="Subjects", icon="📚", url_path="admin-subjects"),
        st.Page(admin_questions.render, title="Question bank", icon="❓", url_path="admin-questions"),
        st.Page(admin_results.render, title="All results", icon="🗂️", url_path="admin-results"),
        st.Page(admin_users.render, title="Users", icon="👥", url_path="admin-users"),
    ], **sections}

with st.sidebar:
    st.markdown(f"**{user['name']}**  \n<span class='muted'>@{user['username']} · {user['role']}</span>", unsafe_allow_html=True)

st.navigation(sections).run()
