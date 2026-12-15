import secrets

import streamlit as st

from .. import auth, db
from ..ui import current_user, header


def render():
    header("Users", "Activate or deactivate accounts, change roles and reset passwords.")
    c1, c2 = st.columns([2, 1])
    search = c1.text_input("Search name, username or email")
    role = c2.selectbox("Role", ["All", "student", "admin"])
    sql = """SELECT u.id, u.name, u.username, u.email, u.college, u.role, u.is_active, u.last_login, u.created_at,
                    (SELECT COUNT(*) FROM attempts a WHERE a.user_id=u.id AND a.submitted_at IS NOT NULL) AS exams
             FROM users u WHERE (u.name LIKE %s OR u.username LIKE %s OR COALESCE(u.email,'') LIKE %s)"""
    params = [f"%{search}%"] * 3
    if role != "All":
        sql += " AND u.role=%s"; params.append(role)
    users = db.fetch_all(sql + " ORDER BY u.created_at DESC", params)
    st.dataframe(users, hide_index=True, width="stretch",
                 column_order=["name", "username", "email", "college", "role", "exams", "is_active", "last_login"],
                 column_config={"name": "Name", "username": "Username", "email": "Email", "college": "College", "role": "Role",
                                "exams": "Exams", "is_active": st.column_config.CheckboxColumn("Active"),
                                "last_login": st.column_config.DatetimeColumn("Last sign-in", format="D MMM YYYY, h:mm a")})
    if not users:
        return

    st.subheader("Manage an account")
    by_id = {u["id"]: u for u in users}
    uid = st.selectbox("Account", list(by_id), format_func=lambda i: f"{by_id[i]['name']} (@{by_id[i]['username']})")
    u = by_id[uid]
    if uid == current_user()["id"]:
        st.caption("This is your own account. Change your password from Profile.")
        return
    b1, b2, b3 = st.columns(3)
    if b1.button("Deactivate account" if u["is_active"] else "Reactivate account"):
        db.execute("UPDATE users SET is_active=%s WHERE id=%s", (not u["is_active"], uid))
        st.rerun()
    new_role = "student" if u["role"] == "admin" else "admin"
    if b2.button(f"Make {new_role}"):
        db.execute("UPDATE users SET role=%s WHERE id=%s", (new_role, uid))
        st.rerun()
    if b3.button("Reset password"):
        temp = "Tmp-" + secrets.token_urlsafe(6)
        db.execute("UPDATE users SET password_hash=%s, failed_logins=0, locked_until=NULL WHERE id=%s", (auth.hash_password(temp), uid))
        st.success(f"Temporary password for @{u['username']}: `{temp}`. Share it privately; they should change it from Profile.")
