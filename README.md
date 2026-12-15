# SRM Exam Portal

An online examination system built with **Streamlit** and **MySQL**. Students take timed exams with a live countdown, get instant results with answer explanations, and download PDF certificates. Admins manage subjects and the question bank and see analytics for every exam.

## Features

**For students**
- Sign up and sign in. Passwords are hashed with bcrypt, and the account locks for 10 minutes after 5 wrong attempts.
- **Timed exams with a live countdown** in the sidebar. The exam **submits itself when time runs out**.
- **Autosave and resume:** each answer is saved the moment it's chosen. After a refresh or lost connection, sign in again and the exam continues where you left off, with the same questions and option order.
- Questions are drawn at random from the subject's bank, and the options are shuffled for each attempt.
- Instant results, then a **full answer review** with correct answers and explanations, plus a "show only wrong answers" filter.
- **PDF certificate** for every passed exam, with a certificate ID anyone can **verify** on the sign-in page.
- Dashboard with score trend and best score per subject.
- **Leaderboard** per subject (each student's best attempt; faster time breaks ties).
- Profile editing and password change.

**For admins**
- Overview: students, exams, average score and pass rate; exams per day; per-subject performance; **the questions students miss most**.
- Subjects: exam length, questions per exam, pass mark, open/closed.
- Question bank: add, edit, delete and search. **CSV import** with row-by-row validation, a CSV template, and export.
- All results: filter by subject, outcome, student and date; review any student's answers; export to CSV.
- Users: activate or deactivate accounts, switch roles, and reset passwords (generates a temporary password).

## Tech stack

Python 3.11+ · Streamlit · MySQL 8 (or MariaDB 10.5+) · mysql-connector-python · bcrypt · fpdf2 · pandas · pytest

```
Exam-Portal/
├── app.py                    # entry point and role-based navigation
├── exam_portal/
│   ├── config.py             # reads MySQL settings from .streamlit/secrets.toml or MYSQL_* env vars
│   ├── db.py                 # connection pool and parameterised query helpers
│   ├── auth.py               # hashing, login lockout, signup, password change
│   ├── exam.py               # exam engine: start, autosave, resume, grading, auto-submit
│   ├── analytics.py          # dashboard and leaderboard queries
│   ├── certificates.py       # PDF certificates
│   ├── ui.py                 # shared styling
│   └── views/                # one module per page (student and admin)
├── database/schema.sql       # tables, keys and constraints
├── scripts/setup_db.py       # creates the database and loads starter data
├── data/sample_questions.csv # 60 questions across 5 CSE subjects
├── tests/                    # unit tests + database integration tests
└── .streamlit/               # theme and secrets template
```

## Run it locally (Mac)

1. **Install and start MySQL** (skip if you already have it):
   ```bash
   brew install mysql
   brew services start mysql
   ```
2. **Get the code and install packages:**
   ```bash
   git clone https://github.com/mandeepkunasani/Exam-Portal.git
   cd Exam-Portal
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Add your MySQL password:**
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
   Open `.streamlit/secrets.toml` and set `password` to your MySQL root password. If your root user has no password, leave it as `""`.
4. **Create the database and starter data:**
   ```bash
   python scripts/setup_db.py --demo-results
   ```
   `--demo-results` adds 8 demo students with exam history so the charts and leaderboard aren't empty. Leave it off for a clean start.
5. **Start the app:**
   ```bash
   streamlit run app.py
   ```
   Open http://localhost:8501.

**Logins created by the setup script:**

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@123` |
| Student | `student` | `Student@123` |
| Demo students (with `--demo-results`) | `aarav`, `diya`, `rohit`, `sneha`, `karthik`, `priya`, `vikram`, `ananya` | `Student@123` |

Change the admin password from **Profile** after your first sign-in.

## Tests

```bash
pytest
```

The integration tests create and use a separate `srm_exam_portal_test` database, so your real data is never touched. If MySQL isn't reachable they are skipped and only the unit tests run.

They cover: grading, option shuffling, timers, password rules, CSV validation, certificates, signup and lockout, the full exam flow with certificate verification, double-submit protection, resuming with saved answers, grading abandoned exams from autosaved answers, rejecting answers after the deadline, and leaderboard ranking.

## Importing questions from CSV

Columns: `question, option_a, option_b, option_c, option_d, correct_option, explanation, difficulty`

- `correct_option` is `A`, `B`, `C` or `D`.
- `explanation` and `difficulty` (Easy / Medium / Hard) are optional.

Download the template from **Question bank → Import / export CSV**. Invalid rows are listed by line number and skipped.

## How the exam timer stays fair

- The deadline is stored in the database when the exam starts, so reloading the page or editing the browser clock can't add time.
- Answers are only saved until the deadline (plus 5 seconds of network slack).
- If a student closes the tab, their exam is graded from the autosaved answers once the deadline passes.
