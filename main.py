import streamlit as st
import mysql.connector
import time
import matplotlib.pyplot as plt

st.set_page_config(page_title="SRM Exam Portal", layout="wide")

# ---------- DATABASE ----------
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root123",
        database="srm_exam_final"
    )

def run_query(q, params=None, fetch=False):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(q, params or ())
    data = cur.fetchall() if fetch else None
    conn.commit()
    conn.close()
    return data

# ---------- SESSION ----------
defaults = {
    "logged_in": False,
    "exam_active": False,
    "answers": {},
    "result_data": None,
    "last_score": None
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------- LOGIN ----------
if not st.session_state.logged_in:

    st.title("🎓 SRM Exam Portal")

    option = st.radio("Select", ["Login", "Signup"])

    if option == "Login":
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")

        if st.button("Login"):
            user = run_query(
                "SELECT * FROM users WHERE username=%s AND password=%s",
                (u, p), True
            )
            if user:
                st.session_state.logged_in = True
                st.session_state.user = u
                st.session_state.role = user[0][3]
                st.rerun()
            else:
                st.error("Invalid login")

    else:
        st.subheader("Signup")

        name = st.text_input("Name")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        if st.button("Signup"):
            run_query(
                "INSERT INTO users(username,password,role,name) VALUES(%s,%s,'student',%s)",
                (username, password, name)
            )
            st.success("Account Created")

# ---------- MAIN ----------
else:

    menu = st.sidebar.radio("Menu", [
        "Dashboard", "Take Exam", "Results", "Profile",
        "Leaderboard", "My Scores", "Logout"
    ])

    # ---------- LOGOUT ----------
    if menu == "Logout":
        st.session_state.clear()
        st.rerun()

    # ---------- DASHBOARD ----------
    if menu == "Dashboard":
        st.title("📊 Dashboard")
        st.write(f"Welcome {st.session_state.user}")

    # ---------- EXAM ----------
    if menu == "Take Exam":

        subjects = run_query("SELECT * FROM subjects", fetch=True)
        sub_dict = {s[1]: s[0] for s in subjects}

        subject = st.selectbox("Choose Subject", list(sub_dict.keys()))

        if st.button("Start Exam"):
            st.session_state.subject = sub_dict[subject]
            st.session_state.start = time.time()
            st.session_state.exam_active = True
            st.session_state.answers = {}

        if st.session_state.exam_active:

            st.subheader("📝 Exam")

            time_left = 1200 - int(time.time() - st.session_state.start)
            st.write(f"⏳ Time Left: {time_left} sec")

            questions = run_query(
                "SELECT * FROM questions WHERE subject_id=%s LIMIT 20",
                (st.session_state.subject,), True
            )

            for i, q in enumerate(questions):
                options = [q[3], q[4], q[5], q[6]]

                selected = st.radio(
                    f"Q{i+1}: {q[2]}",
                    options,
                    key=f"q_{q[0]}"
                )

                st.session_state.answers[q[0]] = selected

            if st.button("Submit Exam"):

                score = 0
                result_data = []

                for q in questions:
                    user_ans = st.session_state.answers.get(q[0])
                    correct = q[7]

                    if user_ans == correct:
                        score += 1

                    result_data.append((q[2], user_ans, correct))

                run_query(
                    "INSERT INTO results(username,subject_id,score) VALUES(%s,%s,%s)",
                    (st.session_state.user, st.session_state.subject, score)
                )

                st.session_state.last_score = score
                st.session_state.result_data = result_data
                st.session_state.exam_active = False

                st.success(f"✅ Exam Submitted! Score: {score}")

    # ---------- RESULTS ----------
    if menu == "Results":
        st.title("📊 Results")

        if st.session_state.result_data:
            for q, u, c in st.session_state.result_data:
                if u == c:
                    st.success(f"{q} | Your: {u}")
                else:
                    st.error(f"{q} | Your: {u} | Correct: {c}")

            st.write(f"🏆 Final Score: {st.session_state.last_score}")
        else:
            st.info("No results yet")

    # ---------- PROFILE ----------
    if menu == "Profile":
        st.title("👤 Profile")

        user = run_query(
            "SELECT * FROM users WHERE username=%s",
            (st.session_state.user,), True
        )[0]

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Details")
            st.write(f"Name: {user[4]}")
            st.write(f"Username: {user[1]}")
            st.write(f"Role: {user[3]}")
            st.write(f"Mobile: {user[5]}")
            st.write(f"College: {user[6]}")
            st.write(f"Year: {user[7]}")
            st.write(f"Semester: {user[8]}")

        with col2:
            st.subheader("Edit Profile")

            name = st.text_input("Name", value=user[4])
            mobile = st.text_input("Mobile", value=user[5] or "")
            college = st.text_input("College", value=user[6] or "")
            year = st.selectbox("Year", ["1st","2nd","3rd","4th"])
            sem = st.selectbox("Semester", ["1","2","3","4","5","6","7","8"])

            if st.button("Update Profile"):
                run_query("""
                UPDATE users SET 
                name=%s, mobile=%s, college=%s, year=%s, semester=%s 
                WHERE username=%s
                """,(name,mobile,college,year,sem,st.session_state.user))

                st.success("Updated")
                st.rerun()

            st.subheader("Change Password")

            old_pass = st.text_input("Old Password", type="password")
            new_pass = st.text_input("New Password", type="password")

            if st.button("Change Password"):
                check = run_query(
                    "SELECT * FROM users WHERE username=%s AND password=%s",
                    (st.session_state.user, old_pass), True
                )

                if check:
                    run_query(
                        "UPDATE users SET password=%s WHERE username=%s",
                        (new_pass, st.session_state.user)
                    )
                    st.success("Password Changed")
                else:
                    st.error("Wrong Password")

    # ---------- LEADERBOARD ----------
    if menu == "Leaderboard":
        st.title("🏆 Leaderboard")

        data = run_query("""
        SELECT r.username, s.name, r.score
        FROM results r
        JOIN subjects s ON r.subject_id = s.id
        ORDER BY r.score DESC
        """, fetch=True)

        for d in data:
            st.write(f"{d[0]} | {d[1]} | {d[2]}")

    # ---------- GRAPH ----------
    if menu == "My Scores":
        st.title("📈 Performance")

        data = run_query("""
        SELECT s.name, r.score
        FROM results r
        JOIN subjects s ON r.subject_id = s.id
        WHERE r.username=%s
        """,(st.session_state.user,), True)

        if data:
            subs = [d[0] for d in data]
            scores = [d[1] for d in data]

            plt.figure()
            plt.bar(subs, scores)
            st.pyplot(plt)
        else:
            st.info("No data")