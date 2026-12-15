from datetime import datetime, timedelta

import pytest

from exam_portal import analytics, auth, exam


@pytest.fixture
def student(database):
    import secrets
    name = "t_" + secrets.token_hex(3)
    assert auth.signup("Test Student", name, f"{name}@test.dev", "Passw0rd!") == ""
    user, err = auth.login(name, "Passw0rd!")
    assert user and not err
    return user


def subject(name="Data Structures"):
    return next(s for s in exam.available_subjects() if s["name"] == name)


def test_signup_rejects_duplicates_and_weak_passwords(database, student):
    assert "taken" in auth.signup("Someone", student["username"], "x@y.z", "Passw0rd!")
    assert "Password needs" in auth.signup("Someone", "newname1", "x@y.z", "weak")


def test_lockout_after_repeated_failures(database, student):
    for _ in range(auth.MAX_FAILED):
        assert auth.login(student["username"], "wrong-pass")[0] is None
    user, err = auth.login(student["username"], "Passw0rd!")
    assert user is None and "Too many failed attempts" in err


def test_full_exam_flow_with_certificate(database, student):
    s = subject()
    attempt = exam.start_attempt(student["id"], s)
    assert len(attempt["questions"]) == s["num_questions"]
    correct = {q["id"]: q["correct_option"] for q in attempt["questions"]}
    for qid, letter in correct.items():
        exam.save_answer(attempt["id"], qid, letter)
    result = exam.submit_attempt(attempt, correct)
    assert result["score"] == result["total"] and result["passed"] and result["certificate_code"].startswith("SRM-")
    # A second submit (double click / timer race) changes nothing
    again = exam.submit_attempt(attempt, {})
    assert again["score"] == result["score"]
    cert = exam.verify_certificate(result["certificate_code"].lower())
    assert cert and cert["student"] == "Test Student"
    review = exam.review(attempt["id"])
    assert all(r["is_correct"] for r in review)


def test_failed_attempt_gets_no_certificate(database, student):
    attempt = exam.start_attempt(student["id"], subject())
    result = exam.submit_attempt(attempt, {})
    assert result["score"] == 0 and not result["passed"] and result["certificate_code"] is None


def test_resume_restores_saved_answers_and_option_order(database, student):
    attempt = exam.start_attempt(student["id"], subject("Operating Systems"))
    q = attempt["questions"][0]
    exam.save_answer(attempt["id"], q["id"], "B")
    resumed, saved = exam.resume_open_attempt(student["id"])
    assert resumed["id"] == attempt["id"]
    assert saved[q["id"]] == "B"
    assert resumed["questions"][0]["display"] == q["display"]
    exam.submit_attempt(resumed, saved)


def test_abandoned_attempt_is_graded_from_autosave(database, student):
    attempt = exam.start_attempt(student["id"], subject("Computer Networks"))
    for q in attempt["questions"][:5]:
        exam.save_answer(attempt["id"], q["id"], q["correct_option"])
    # Simulate the student closing the tab and the deadline passing
    database.execute("UPDATE attempts SET started_at=%s, deadline=%s WHERE id=%s",
                     (datetime.now() - timedelta(minutes=30), datetime.now() - timedelta(minutes=5), attempt["id"]))
    exam.close_stale_attempts(student["id"])
    r = exam.result_summary(attempt["id"])
    assert r["submitted_at"] and r["auto_submitted"] and r["score"] == 5 and r["passed"]


def test_answers_after_deadline_are_not_saved(database, student):
    attempt = exam.start_attempt(student["id"], subject("Python Programming"))
    database.execute("UPDATE attempts SET deadline=%s WHERE id=%s", (datetime.now() - timedelta(minutes=1), attempt["id"]))
    q = attempt["questions"][0]
    exam.save_answer(attempt["id"], q["id"], "A")
    assert database.fetch_one("SELECT selected_option FROM attempt_answers WHERE attempt_id=%s AND question_id=%s",
                              (attempt["id"], q["id"]))["selected_option"] is None


def test_leaderboard_ranks_best_attempt(database, student):
    s = subject()
    good = exam.start_attempt(student["id"], s)
    exam.submit_attempt(good, {q["id"]: q["correct_option"] for q in good["questions"]})
    exam.submit_attempt(exam.start_attempt(student["id"], s), {})
    rows = analytics.leaderboard(s["id"])
    me = [r for r in rows if r["user_id"] == student["id"]]
    assert len(me) == 1 and float(me[0]["percentage"]) == 100.0  # best of the full-marks and zero attempts
    ranks = [r["rank"] for r in rows]
    assert ranks == sorted(ranks)
