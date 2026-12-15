"""Reporting queries for dashboards and leaderboards."""
from . import db


def student_stats(user_id: int):
    return db.fetch_one("""
        SELECT COUNT(*) AS exams, ROUND(AVG(percentage),1) AS avg_pct, MAX(percentage) AS best_pct,
               COALESCE(SUM(passed),0) AS passed
        FROM attempts WHERE user_id=%s AND submitted_at IS NOT NULL""", (user_id,))


def student_trend(user_id: int):
    return db.fetch_all("""
        SELECT a.submitted_at, a.percentage, s.name AS subject FROM attempts a JOIN subjects s ON s.id=a.subject_id
        WHERE a.user_id=%s AND a.submitted_at IS NOT NULL ORDER BY a.submitted_at""", (user_id,))


def student_by_subject(user_id: int):
    return db.fetch_all("""
        SELECT s.name AS subject, COUNT(*) AS attempts, MAX(a.percentage) AS best, ROUND(AVG(a.percentage),1) AS average
        FROM attempts a JOIN subjects s ON s.id=a.subject_id
        WHERE a.user_id=%s AND a.submitted_at IS NOT NULL GROUP BY s.id ORDER BY s.name""", (user_id,))


def leaderboard(subject_id: int, limit: int = 50):
    """Best attempt per student; ties broken by faster time. RANK() needs MySQL 8+ / MariaDB 10.2+."""
    return db.fetch_all("""
        WITH best AS (
          SELECT a.user_id, a.percentage, a.time_taken_sec, a.submitted_at,
                 ROW_NUMBER() OVER (PARTITION BY a.user_id ORDER BY a.percentage DESC, a.time_taken_sec ASC) AS rn
          FROM attempts a WHERE a.subject_id=%s AND a.submitted_at IS NOT NULL
        )
        SELECT RANK() OVER (ORDER BY b.percentage DESC, b.time_taken_sec ASC) AS `rank`,
               u.id AS user_id, u.name, u.college, b.percentage, b.time_taken_sec, b.submitted_at
        FROM best b JOIN users u ON u.id=b.user_id
        WHERE b.rn=1 AND u.is_active ORDER BY `rank` LIMIT %s""", (subject_id, limit))


def platform_stats():
    return db.fetch_one("""
        SELECT (SELECT COUNT(*) FROM users WHERE role='student') AS students,
               (SELECT COUNT(*) FROM subjects) AS subjects,
               (SELECT COUNT(*) FROM questions) AS questions,
               (SELECT COUNT(*) FROM attempts WHERE submitted_at IS NOT NULL) AS attempts,
               (SELECT ROUND(AVG(percentage),1) FROM attempts WHERE submitted_at IS NOT NULL) AS avg_pct,
               (SELECT ROUND(100*AVG(passed),1) FROM attempts WHERE submitted_at IS NOT NULL) AS pass_rate""")


def attempts_per_day(days: int = 30):
    return db.fetch_all("""
        SELECT DATE(submitted_at) AS day, COUNT(*) AS attempts, ROUND(AVG(percentage),1) AS avg_pct
        FROM attempts WHERE submitted_at >= CURDATE() - INTERVAL %s DAY GROUP BY DATE(submitted_at) ORDER BY day""", (days,))


def subject_performance():
    return db.fetch_all("""
        SELECT s.name AS subject, COUNT(a.id) AS attempts, ROUND(AVG(a.percentage),1) AS avg_pct,
               ROUND(100*AVG(a.passed),1) AS pass_rate, COUNT(DISTINCT a.user_id) AS students
        FROM subjects s LEFT JOIN attempts a ON a.subject_id=s.id AND a.submitted_at IS NOT NULL
        GROUP BY s.id ORDER BY s.name""")


def hardest_questions(limit: int = 10):
    return db.fetch_all("""
        SELECT s.name AS subject, q.question, COUNT(*) AS answered, ROUND(100*AVG(aa.is_correct),1) AS correct_rate
        FROM attempt_answers aa JOIN attempts a ON a.id=aa.attempt_id AND a.submitted_at IS NOT NULL
        JOIN questions q ON q.id=aa.question_id JOIN subjects s ON s.id=q.subject_id
        GROUP BY q.id HAVING answered >= 3 ORDER BY correct_rate ASC, answered DESC LIMIT %s""", (limit,))
