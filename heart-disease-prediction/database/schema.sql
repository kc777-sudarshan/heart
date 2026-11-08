-- ============================================================
-- Heart Disease Prediction System - Database Schema (SQLite)
-- ------------------------------------------------------------
-- This is the schema actually used by backend/database.py at
-- runtime (auto-created on first launch). It is written in
-- portable SQL that is ~99% identical for MySQL - see the MySQL
-- version of every statement commented alongside it.
-- ============================================================

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,      -- MySQL: INT AUTO_INCREMENT PRIMARY KEY
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    age INTEGER,
    gender TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    age INTEGER, sex INTEGER, cp INTEGER, trestbps INTEGER, chol INTEGER,
    fbs INTEGER, restecg INTEGER, thalach INTEGER, exang INTEGER,
    oldpeak REAL, slope INTEGER, ca INTEGER, thal INTEGER,
    prediction INTEGER NOT NULL,          -- 0 = Low Risk, 1 = High Risk
    confidence REAL NOT NULL,             -- model probability, 0-100 (%)
    model_used TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    link TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- ============================================================
-- MySQL equivalent (use this file instead if MYSQL is selected
-- as DB_ENGINE in backend/config.py):
--
-- CREATE TABLE users (
--   id INT AUTO_INCREMENT PRIMARY KEY,
--   full_name VARCHAR(120) NOT NULL,
--   email VARCHAR(120) NOT NULL UNIQUE,
--   password_hash VARCHAR(255) NOT NULL,
--   age INT,
--   gender VARCHAR(10),
--   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
-- ) ENGINE=InnoDB;
--
-- CREATE TABLE predictions (
--   id INT AUTO_INCREMENT PRIMARY KEY,
--   user_id INT NOT NULL,
--   age INT, sex INT, cp INT, trestbps INT, chol INT,
--   fbs INT, restecg INT, thalach INT, exang INT,
--   oldpeak FLOAT, slope INT, ca INT, thal INT,
--   prediction INT NOT NULL,
--   confidence FLOAT NOT NULL,
--   model_used VARCHAR(50),
--   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
--   FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
-- ) ENGINE=InnoDB;
-- ============================================================
