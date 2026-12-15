"""Accounts: bcrypt password hashing, login with lockout, signup and password changes."""
from datetime import datetime, timedelta

import bcrypt

from . import db

MAX_FAILED = 5
LOCK_MINUTES = 10


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def password_problems(password: str) -> list[str]:
    problems = []
    if len(password) < 8:
        problems.append("at least 8 characters")
    if not any(c.isdigit() for c in password):
        problems.append("a number")
    if not any(c.isalpha() for c in password):
        problems.append("a letter")
    return problems


def login(username: str, password: str) -> tuple[dict | None, str]:
    """Returns (user, error_message)."""
    user = db.fetch_one("SELECT * FROM users WHERE username=%s", (username.strip().lower(),))
    if not user:
        return None, "Incorrect username or password."
    if user["locked_until"] and user["locked_until"] > datetime.now():
        mins = int((user["locked_until"] - datetime.now()).total_seconds() // 60) + 1
        return None, f"Too many failed attempts. Try again in {mins} minute(s)."
    if not verify_password(password, user["password_hash"]):
        failed = user["failed_logins"] + 1
        locked = datetime.now() + timedelta(minutes=LOCK_MINUTES) if failed >= MAX_FAILED else None
        db.execute("UPDATE users SET failed_logins=%s, locked_until=%s WHERE id=%s",
                   (0 if locked else failed, locked, user["id"]))
        return None, "Incorrect username or password."
    if not user["is_active"]:
        return None, "This account has been deactivated. Contact the exam administrator."
    db.execute("UPDATE users SET failed_logins=0, locked_until=NULL, last_login=%s WHERE id=%s", (datetime.now(), user["id"]))
    return user, ""


def signup(name: str, username: str, email: str, password: str) -> str:
    """Creates a student account. Returns an error message, or '' on success."""
    username = username.strip().lower()
    if len(name.strip()) < 2:
        return "Enter your full name."
    if not username.replace("_", "").replace(".", "").isalnum() or not 3 <= len(username) <= 30:
        return "Username must be 3–30 letters, numbers, dots or underscores."
    if "@" not in email:
        return "Enter a valid email address."
    problems = password_problems(password)
    if problems:
        return "Password needs " + ", ".join(problems) + "."
    if db.fetch_one("SELECT id FROM users WHERE username=%s", (username,)):
        return "That username is taken."
    db.execute(
        "INSERT INTO users (username, password_hash, role, name, email) VALUES (%s,%s,'student',%s,%s)",
        (username, hash_password(password), name.strip(), email.strip().lower()),
    )
    return ""


def change_password(user_id: int, old: str, new: str) -> str:
    user = db.fetch_one("SELECT password_hash FROM users WHERE id=%s", (user_id,))
    if not verify_password(old, user["password_hash"]):
        return "Your current password is incorrect."
    problems = password_problems(new)
    if problems:
        return "New password needs " + ", ".join(problems) + "."
    db.execute("UPDATE users SET password_hash=%s WHERE id=%s", (hash_password(new), user_id))
    return ""
