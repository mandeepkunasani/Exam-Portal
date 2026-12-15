"""Create the database, tables and starter data.

    python scripts/setup_db.py                  # schema + admin + demo student + sample subjects/questions
    python scripts/setup_db.py --demo-results   # also adds demo students with exam history (for charts)
    python scripts/setup_db.py --reset          # DROP the database first (deletes everything!)

Safe to run again: existing rows are kept.
"""
import argparse
import random
import secrets
import sys
from datetime import datetime, timedelta
from pathlib import Path

import mysql.connector
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from exam_portal.auth import hash_password  # noqa: E402
from exam_portal.config import mysql_settings  # noqa: E402

SUBJECTS = {
    "Python Programming": ("Core Python: types, functions, OOP and generators.", 15, 10, 40),
    "Database Management Systems": ("SQL, normalisation, transactions and indexing.", 15, 10, 40),
    "Computer Networks": ("OSI/TCP-IP, addressing, protocols and devices.", 15, 10, 40),
    "Operating Systems": ("Scheduling, memory management and deadlocks.", 15, 10, 40),
    "Data Structures": ("Stacks, queues, trees, graphs, sorting and complexity.", 15, 10, 40),
}
ADMIN = ("admin", "Admin@123", "Exam Administrator")
STUDENT = ("student", "Student@123", "Demo Student")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--demo-results", action="store_true")
    args = ap.parse_args()

    cfg = mysql_settings()
    dbname = cfg.pop("database")
    try:
        conn = mysql.connector.connect(**cfg)
    except mysql.connector.Error as e:
        sys.exit(f"Could not connect to MySQL as {cfg['user']}@{cfg['host']}: {e}\n"
                 "Check that MySQL is running and the password in .streamlit/secrets.toml is right.")
    cur = conn.cursor()
    if args.reset:
        cur.execute(f"DROP DATABASE IF EXISTS `{dbname}`")
        print(f"Dropped database {dbname}")

    schema = (ROOT / "database" / "schema.sql").read_text().replace("srm_exam_portal", dbname)
    schema = "\n".join(l for l in schema.splitlines() if not l.strip().startswith("--"))  # drop comments first
    for stmt in (s.strip() for s in schema.split(";")):
        if stmt:
            cur.execute(stmt)
    conn.database = dbname
    print(f"Schema ready in database '{dbname}'")

    for username, pw, name in (ADMIN, STUDENT):
        role = "admin" if username == "admin" else "student"
        cur.execute("INSERT IGNORE INTO users (username, password_hash, role, name, college, year, semester) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (username, hash_password(pw), role, name, "SRM Institute of Science and Technology", "3rd", "5"))

    for name, (desc, dur, num, pas) in SUBJECTS.items():
        cur.execute("INSERT IGNORE INTO subjects (name, description, duration_minutes, num_questions, pass_percent) VALUES (%s,%s,%s,%s,%s)",
                    (name, desc, dur, num, pas))
    cur.execute("SELECT name, id FROM subjects")
    ids = dict(cur.fetchall())

    df = pd.read_csv(ROOT / "data" / "sample_questions.csv").fillna("")
    added = 0
    for r in df.itertuples():
        cur.execute("SELECT 1 FROM questions WHERE subject_id=%s AND question=%s", (ids[r.subject], r.question))
        if cur.fetchone():
            continue
        cur.execute("""INSERT INTO questions (subject_id, question, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (ids[r.subject], r.question, r.option_a, r.option_b, r.option_c, r.option_d, r.correct_option, r.explanation or None, r.difficulty))
        added += 1
    print(f"Sample questions: {added} added ({len(df)} in file)")

    if args.demo_results:
        add_demo_results(cur, ids)
    conn.commit()
    conn.close()
    print("\nDone. Start the app with:  streamlit run app.py")
    print(f"  Admin login:   {ADMIN[0]} / {ADMIN[1]}")
    print(f"  Student login: {STUDENT[0]} / {STUDENT[1]}")


def add_demo_results(cur, subject_ids):
    """Demo students with realistic exam history, so dashboards and leaderboards have data."""
    rng = random.Random(42)
    people = ["Aarav Kumar", "Diya Sharma", "Rohit Reddy", "Sneha Iyer", "Karthik Nair", "Priya Menon", "Vikram Rao", "Ananya Das"]
    cur.execute("SELECT id, subject_id, correct_option FROM questions")
    bank = {}
    for qid, sid, cor in cur.fetchall():
        bank.setdefault(sid, []).append((qid, cor))
    for i, full in enumerate(people):
        uname = full.split()[0].lower()
        cur.execute("INSERT IGNORE INTO users (username, password_hash, role, name, college, year, semester) VALUES (%s,%s,'student',%s,%s,%s,%s)",
                    (uname, hash_password("Student@123"), full, "SRM Institute of Science and Technology", rng.choice(["2nd", "3rd"]), str(rng.randint(3, 6))))
        cur.execute("SELECT id FROM users WHERE username=%s", (uname,))
        uid = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM attempts WHERE user_id=%s", (uid,))
        if cur.fetchone()[0]:
            continue
        skill = 0.45 + i * 0.06
        for sid in rng.sample(list(subject_ids.values()), 3):
            for _ in range(rng.randint(1, 2)):
                qs = rng.sample(bank[sid], 10)
                start = datetime.now() - timedelta(days=rng.randint(0, 25), minutes=rng.randint(0, 600))
                taken = rng.randint(240, 850)
                answers = [(qid, cor if rng.random() < skill else rng.choice([l for l in "ABCD" if l != cor])) for qid, cor in qs]
                score = sum(sel == cor for (qid, cor), (_, sel) in zip(qs, answers))
                pct = score * 10.0
                passed = pct >= 40
                cur.execute("""INSERT INTO attempts (user_id, subject_id, started_at, deadline, submitted_at, score, total, percentage, passed, time_taken_sec, certificate_code)
                               VALUES (%s,%s,%s,%s,%s,%s,10,%s,%s,%s,%s)""",
                            (uid, sid, start, start + timedelta(minutes=15), start + timedelta(seconds=taken), score, pct, passed, taken,
                             f"SRM-{secrets.token_hex(4).upper()}" if passed else None))
                aid = cur.lastrowid
                cur.executemany("INSERT INTO attempt_answers (attempt_id, question_id, position, selected_option, is_correct) VALUES (%s,%s,%s,%s,%s)",
                                [(aid, qid, n, sel, sel == cor) for n, ((qid, cor), (_, sel)) in enumerate(zip(qs, answers), start=1)])
    print(f"Demo results added for {len(people)} students (password Student@123)")


if __name__ == "__main__":
    main()
