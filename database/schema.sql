-- SRM Exam Portal schema (MySQL 8+ / MariaDB 10.5+)
-- scripts/setup_db.py runs this automatically; you can also run it by hand:
--   mysql -u root -p < database/schema.sql

CREATE DATABASE IF NOT EXISTS srm_exam_portal CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE srm_exam_portal;

CREATE TABLE IF NOT EXISTS users (
  id             INT AUTO_INCREMENT PRIMARY KEY,
  username       VARCHAR(30)  NOT NULL UNIQUE,
  password_hash  VARCHAR(100) NOT NULL,
  role           ENUM('student','admin') NOT NULL DEFAULT 'student',
  name           VARCHAR(100) NOT NULL,
  email          VARCHAR(150),
  mobile         VARCHAR(15),
  college        VARCHAR(150),
  year           VARCHAR(5),
  semester       VARCHAR(2),
  is_active      BOOLEAN NOT NULL DEFAULT TRUE,
  failed_logins  INT NOT NULL DEFAULT 0,
  locked_until   DATETIME NULL,
  last_login     DATETIME NULL,
  created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS subjects (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  name              VARCHAR(100) NOT NULL UNIQUE,
  description       VARCHAR(300),
  duration_minutes  INT NOT NULL DEFAULT 20,
  num_questions     INT NOT NULL DEFAULT 10,
  pass_percent      INT NOT NULL DEFAULT 40,
  is_active         BOOLEAN NOT NULL DEFAULT TRUE,
  created_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS questions (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  subject_id      INT NOT NULL,
  question        TEXT NOT NULL,
  option_a        VARCHAR(300) NOT NULL,
  option_b        VARCHAR(300) NOT NULL,
  option_c        VARCHAR(300) NOT NULL,
  option_d        VARCHAR(300) NOT NULL,
  correct_option  CHAR(1) NOT NULL,
  explanation     TEXT,
  difficulty      ENUM('Easy','Medium','Hard') NOT NULL DEFAULT 'Medium',
  created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_q_subject FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
  CONSTRAINT chk_correct CHECK (correct_option IN ('A','B','C','D'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attempts (
  id                INT AUTO_INCREMENT PRIMARY KEY,
  user_id           INT NOT NULL,
  subject_id        INT NOT NULL,
  started_at        DATETIME NOT NULL,
  deadline          DATETIME NOT NULL,
  submitted_at      DATETIME NULL,
  score             INT NULL,
  total             INT NOT NULL,
  percentage        DECIMAL(5,2) NULL,
  passed            BOOLEAN NULL,
  auto_submitted    BOOLEAN NOT NULL DEFAULT FALSE,
  time_taken_sec    INT NULL,
  certificate_code  VARCHAR(20) NULL UNIQUE,
  CONSTRAINT fk_a_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_a_subject FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
  INDEX idx_attempt_user (user_id, submitted_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attempt_answers (
  id               INT AUTO_INCREMENT PRIMARY KEY,
  attempt_id       INT NOT NULL,
  question_id      INT NOT NULL,
  position         INT NOT NULL,
  selected_option  CHAR(1) NULL,
  is_correct       BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT fk_aa_attempt FOREIGN KEY (attempt_id) REFERENCES attempts(id) ON DELETE CASCADE,
  CONSTRAINT fk_aa_question FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
  UNIQUE KEY uq_attempt_question (attempt_id, question_id)
) ENGINE=InnoDB;
