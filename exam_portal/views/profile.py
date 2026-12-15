import streamlit as st

from .. import auth, db
from ..ui import current_user, header

YEARS = ["1st", "2nd", "3rd", "4th"]
SEMS = [str(i) for i in range(1, 9)]


def render():
    user = db.fetch_one("SELECT * FROM users WHERE id=%s", (current_user()["id"],))
    header("Profile", f"@{user['username']} · {user['role'].title()} · joined {user['created_at']:%b %Y}")
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.markdown("**Your details**")
        with st.form("profile"):
            name = st.text_input("Full name", user["name"])
            email = st.text_input("Email", user["email"] or "")
            mobile = st.text_input("Mobile", user["mobile"] or "", max_chars=15)
            college = st.text_input("College", user["college"] or "")
            c1, c2 = st.columns(2)
            year = c1.selectbox("Year", YEARS, index=YEARS.index(user["year"]) if user["year"] in YEARS else 0)
            sem = c2.selectbox("Semester", SEMS, index=SEMS.index(user["semester"]) if user["semester"] in SEMS else 0)
            if st.form_submit_button("Save details", type="primary"):
                if len(name.strip()) < 2:
                    st.error("Enter your full name.")
                elif mobile and not (mobile.isdigit() and 10 <= len(mobile) <= 15):
                    st.error("Mobile number should be 10–15 digits.")
                else:
                    db.execute("UPDATE users SET name=%s, email=%s, mobile=%s, college=%s, year=%s, semester=%s WHERE id=%s",
                               (name.strip(), email.strip() or None, mobile or None, college.strip() or None, year, sem, user["id"]))
                    st.session_state.user["name"] = name.strip()
                    st.success("Details saved.")
    with right, st.container(border=True):
        st.markdown("**Change password**")
        with st.form("password", clear_on_submit=True):
            old = st.text_input("Current password", type="password")
            new = st.text_input("New password", type="password", help="At least 8 characters with a letter and a number.")
            confirm = st.text_input("Confirm new password", type="password")
            if st.form_submit_button("Change password"):
                if new != confirm:
                    st.error("The new passwords don't match.")
                else:
                    err = auth.change_password(user["id"], old, new)
                    st.error(err) if err else st.success("Password changed.")
