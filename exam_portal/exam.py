"""Exam engine: starting attempts, server-side deadlines, scoring and review."""
import random
import secrets
from datetime import datetime, timedelta

from . import db

LETTERS = ("A", "B", "C", "D")
GRACE_SECONDS = 5  # network/rerun slack after the deadline


# ---------- pure helpers (unit-tested) ----------
def shuffled_options(question: dict, rng: random.Random) -> list[tuple[str, str]]:
    """Return [(original_letter, text), ...] in a random display order."""
    opts = [(l, question[f"option_{l.lower()}"]) for l in LETTERS]
    rng.shuffle(opts)
    return opts


def grade(questions: list[dict], answers: dict[int, str | None]) -> tuple[int, list[dict]]:
    """answers maps question id -> selected original letter (or None)."""
    score, rows = 0, []
    for pos, q in enumerate(questions, start=1):
        sel = answers.get(q["id"])
        ok = sel == q["correct_option"]
        score += ok
        rows.append({"question_id": q["id"], "position": pos, "selected": sel, "correct": ok})
    return score, rows


def percentage(score: int, total: int) -> float:
    return round(score * 100 / total, 2) if total else 0.0


def seconds_left(deadline: datetime, now: datetime | None = None) -> int:
    return max(0, int((deadline - (now or datetime.now())).total_seconds()))


def fmt_clock(seconds: int) -> str:
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


# ---------- database operations ----------
def available_subjects():
    return db.fetch_all("""
        SELECT s.*, COUNT(q.id) AS question_count
        FROM subjects s LEFT JOIN questions q ON q.subject_id = s.id
        WHERE s.is_active GROUP BY s.id HAVING question_count > 0 ORDER BY s.name""")


def start_attempt(user_id: int, subject: dict) -> dict:
    """Create an attempt with a random question set; the deadline lives in the database."""
    n = min(subject["num_questions"], subject["question_count"])
    questions = db.fetch_all("SELECT * FROM questions WHERE subject_id=%s ORDER BY RAND() LIMIT %s", (subject["id"], n))
    now = datetime.now().replace(microsecond=0)
    deadline = now + timedelta(minutes=subject["duration_minutes"])
    attempt_id = db.execute(
        "INSERT INTO attempts (user_id, subject_id, started_at, deadline, total) VALUES (%s,%s,%s,%s,%s)",
        (user_id, subject["id"], now, deadline, len(questions)),
    )
    db.execute_many(
        "INSERT INTO attempt_answers (attempt_id, question_id, position) VALUES (%s,%s,%s)",
        [(attempt_id, q["id"], i) for i, q in enumerate(questions, start=1)],
    )
    rng = random.Random(attempt_id)
    return {
        "id": attempt_id, "subject": subject, "deadline": deadline, "started_at": now,
        "questions": [{**q, "display": shuffled_options(q, rng)} for q in questions],
    }


def submit_attempt(attempt: dict, answers: dict[int, str | None], auto: bool = False) -> dict:
    row = db.fetch_one("SELECT submitted_at, deadline FROM attempts WHERE id=%s", (attempt["id"],))
    if row["submitted_at"]:
        return result_summary(attempt["id"])  # already submitted (double click / timer race)
    now = datetime.now()
    late = (now - row["deadline"]).total_seconds() > GRACE_SECONDS
    # After the deadline, still grade what was answered — it was captured before time ran out.
    score, rows = grade(attempt["questions"], answers)
    total = len(attempt["questions"])
    pct = percentage(score, total)
    passed = pct >= attempt["subject"]["pass_percent"]
    code = f"SRM-{secrets.token_hex(4).upper()}" if passed else None
    with db.connection() as conn:
        cur = conn.cursor()
        cur.executemany(
            "UPDATE attempt_answers SET selected_option=%s, is_correct=%s WHERE attempt_id=%s AND question_id=%s",
            [(r["selected"], r["correct"], attempt["id"], r["question_id"]) for r in rows],
        )
        cur.execute(
            """UPDATE attempts SET submitted_at=%s, score=%s, percentage=%s, passed=%s, auto_submitted=%s,
               time_taken_sec=%s, certificate_code=%s WHERE id=%s AND submitted_at IS NULL""",
            (now, score, pct, passed, auto or late, min(int((now - attempt["started_at"]).total_seconds()),
             attempt["subject"]["duration_minutes"] * 60), code, attempt["id"]),
        )
    return result_summary(attempt["id"])


def save_answer(attempt_id: int, question_id: int, letter: str | None):
    """Autosave each choice so a refresh or lost connection doesn't lose answers."""
    db.execute("""UPDATE attempt_answers aa JOIN attempts a ON a.id = aa.attempt_id
                  SET aa.selected_option=%s
                  WHERE aa.attempt_id=%s AND aa.question_id=%s AND a.submitted_at IS NULL
                    AND a.deadline + INTERVAL %s SECOND > %s""",
               (letter, attempt_id, question_id, GRACE_SECONDS, datetime.now()))


def resume_open_attempt(user_id: int):
    """Return the student's unfinished, still-running attempt (with saved answers), if any."""
    a = db.fetch_one("""
        SELECT a.*, s.name, s.duration_minutes, s.pass_percent, s.num_questions
        FROM attempts a JOIN subjects s ON s.id=a.subject_id
        WHERE a.user_id=%s AND a.submitted_at IS NULL AND a.deadline > %s
        ORDER BY a.started_at DESC LIMIT 1""", (user_id, datetime.now()))
    if not a:
        return None, {}
    rows = db.fetch_all("""
        SELECT q.*, aa.selected_option FROM attempt_answers aa JOIN questions q ON q.id=aa.question_id
        WHERE aa.attempt_id=%s ORDER BY aa.position""", (a["id"],))
    rng = random.Random(a["id"])
    subject = {"id": a["subject_id"], "name": a["name"], "duration_minutes": a["duration_minutes"], "pass_percent": a["pass_percent"]}
    attempt = {"id": a["id"], "subject": subject, "deadline": a["deadline"], "started_at": a["started_at"],
               "questions": [{**q, "display": shuffled_options(q, rng)} for q in rows]}
    return attempt, {q["id"]: q["selected_option"] for q in rows}


def close_stale_attempts(user_id: int | None = None):
    """Finalise attempts whose deadline passed without a submit (tab closed), grading the autosaved answers."""
    # All exam timing uses the app's clock (never MySQL's NOW()), so a server in another timezone can't skew deadlines.
    where = "a.submitted_at IS NULL AND a.deadline < %s" + (" AND a.user_id=%s" if user_id else "")
    params = (datetime.now() - timedelta(minutes=1),) + ((user_id,) if user_id else ())
    stale = db.fetch_all(f"SELECT a.id FROM attempts a WHERE {where}", params)
    for row in stale:
        aid = row["id"]
        with db.connection() as conn:
            cur = conn.cursor(dictionary=True)
            cur.execute("""UPDATE attempt_answers aa JOIN questions q ON q.id=aa.question_id
                           SET aa.is_correct = (aa.selected_option IS NOT NULL AND aa.selected_option = q.correct_option)
                           WHERE aa.attempt_id=%s""", (aid,))
            cur.execute("""SELECT a.total, s.pass_percent, COALESCE(SUM(aa.is_correct),0) AS score
                           FROM attempts a JOIN subjects s ON s.id=a.subject_id
                           LEFT JOIN attempt_answers aa ON aa.attempt_id=a.id WHERE a.id=%s GROUP BY a.id""", (aid,))
            r = cur.fetchone()
            pct = percentage(int(r["score"]), r["total"])
            passed = pct >= r["pass_percent"]
            cur.execute("""UPDATE attempts SET submitted_at=deadline, score=%s, percentage=%s, passed=%s, auto_submitted=TRUE,
                           time_taken_sec=TIMESTAMPDIFF(SECOND, started_at, deadline), certificate_code=%s
                           WHERE id=%s AND submitted_at IS NULL""",
                        (int(r["score"]), pct, passed, f"SRM-{secrets.token_hex(4).upper()}" if passed else None, aid))


def result_summary(attempt_id: int):
    return db.fetch_one("""
        SELECT a.*, s.name AS subject, s.pass_percent, u.name AS student, u.username
        FROM attempts a JOIN subjects s ON s.id = a.subject_id JOIN users u ON u.id = a.user_id
        WHERE a.id=%s""", (attempt_id,))


def review(attempt_id: int):
    return db.fetch_all("""
        SELECT aa.position, aa.selected_option, aa.is_correct, q.*
        FROM attempt_answers aa JOIN questions q ON q.id = aa.question_id
        WHERE aa.attempt_id=%s ORDER BY aa.position""", (attempt_id,))


def user_attempts(user_id: int):
    return db.fetch_all("""
        SELECT a.id, s.name AS subject, a.submitted_at, a.score, a.total, a.percentage, a.passed,
               a.auto_submitted, a.time_taken_sec, a.certificate_code
        FROM attempts a JOIN subjects s ON s.id = a.subject_id
        WHERE a.user_id=%s AND a.submitted_at IS NOT NULL ORDER BY a.submitted_at DESC""", (user_id,))


def verify_certificate(code: str):
    return db.fetch_one("""
        SELECT a.certificate_code, a.percentage, a.score, a.total, a.submitted_at, s.name AS subject, u.name AS student
        FROM attempts a JOIN subjects s ON s.id=a.subject_id JOIN users u ON u.id=a.user_id
        WHERE a.certificate_code=%s AND a.passed""", (code.strip().upper(),))
