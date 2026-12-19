-- CourseLens / MySQL 8.4. Schema only. Existing records are preserved.
-- Run System/setup_db.py afterwards to provision the local application account.
CREATE DATABASE IF NOT EXISTS it14_analytics CHARACTER SET utf8mb4;
USE it14_analytics;

CREATE TABLE IF NOT EXISTS runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source VARCHAR(255) NOT NULL,
    n_records INT NOT NULL,
    algorithm VARCHAR(20) NOT NULL,
    results JSON NOT NULL,
    archived BOOLEAN NOT NULL DEFAULT FALSE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(254) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('student','admin') NOT NULL DEFAULT 'student'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS assessments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    run_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    course_period VARCHAR(120) NOT NULL,
    answers JSON NOT NULL,
    report JSON NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (run_id) REFERENCES runs(id)
) ENGINE=InnoDB;
