"""
database.py
------------
Thin data-access layer implementing full CRUD for two tables:
  - users        (Create on register, Read on login/profile, Update profile, Delete account)
  - predictions  (Create on each prediction, Read for history/dashboard,
                   Delete to remove a record)

Uses SQLite by default (zero setup - perfect for running the project
locally / during a viva). To use MySQL instead:
  1. pip install mysql-connector-python
  2. Set DB_ENGINE=mysql env var (see config.py) and fill MYSQL_* env vars
  3. Run the MySQL section of database/schema.sql against your server
  4. Swap sqlite3.connect(...) below for mysql.connector.connect(...) and
     change "?" placeholders to "%s"
"""

import os
import sqlite3

from config import Config

os.makedirs(os.path.dirname(Config.SQLITE_PATH), exist_ok=True)


def get_connection():
    conn = sqlite3.connect(Config.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    schema_path = os.path.join(Config.BASE_DIR, "database", "schema.sql")
    conn = get_connection()
    with open(schema_path, "r") as f:
        conn.executescript(f.read())
    conn.commit()
    # Add additive schema changes here (safe to run repeatedly)
    cur = conn.execute("PRAGMA table_info(users)")
    cols = [r[1] for r in cur.fetchall()]
    if "login_count" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN login_count INTEGER DEFAULT 0")
        conn.commit()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            link TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )"""
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------- USERS (CRUD)
def create_user(full_name, email, password_hash, age=None, gender=None):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO users (full_name, email, password_hash, age, gender) "
        "VALUES (?,?,?,?,?)",
        (full_name, email, password_hash, age, gender),
    )
    conn.commit()
    user_id = cur.lastrowid
    conn.close()
    return user_id


def get_user_by_email(email):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    return row


def update_password_by_email(email, password_hash):
    conn = get_connection()
    conn.execute("UPDATE users SET password_hash = ? WHERE email = ?", (password_hash, email))
    conn.commit()
    conn.close()


def get_user_by_id(user_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return row


def update_user(user_id, full_name=None, age=None, gender=None):
    conn = get_connection()
    conn.execute(
        "UPDATE users SET full_name = COALESCE(?, full_name), age = COALESCE(?, age), "
        "gender = COALESCE(?, gender) WHERE id = ?",
        (full_name, age, gender, user_id),
    )
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


# ----------------------------------------------------------- PREDICTIONS (CRUD)
def create_prediction(user_id, payload, prediction, confidence, model_used):
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO predictions
           (user_id, age, sex, cp, trestbps, chol, fbs, restecg, thalach,
            exang, oldpeak, slope, ca, thal, prediction, confidence, model_used)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            user_id, payload["age"], payload["sex"], payload["cp"], payload["trestbps"],
            payload["chol"], payload["fbs"], payload["restecg"], payload["thalach"],
            payload["exang"], payload["oldpeak"], payload["slope"], payload["ca"],
            payload["thal"], prediction, confidence, model_used,
        ),
    )
    conn.commit()
    pred_id = cur.lastrowid
    conn.close()
    return pred_id


def get_predictions_for_user(user_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY created_at DESC", (user_id,)
    ).fetchall()
    conn.close()
    return rows


def get_prediction_by_id(pred_id, user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM predictions WHERE id = ? AND user_id = ?", (pred_id, user_id)
    ).fetchone()
    conn.close()
    return row


def delete_prediction(pred_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM predictions WHERE id = ? AND user_id = ?", (pred_id, user_id))
    conn.commit()
    conn.close()


# -------------------------------------------------------------- NOTIFICATIONS
def create_notification(user_id, title, message, link):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?,?,?,?)",
        (user_id, title, message, link),
    )
    conn.commit()
    notification_id = cur.lastrowid
    conn.close()
    return notification_id


def get_notifications_for_user(user_id, limit=8):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return rows


def get_notification_for_user(notification_id, user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM notifications WHERE id = ? AND user_id = ?",
        (notification_id, user_id),
    ).fetchone()
    conn.close()
    return row


def get_unread_notification_count(user_id):
    conn = get_connection()
    row = conn.execute(
        "SELECT COUNT(*) AS count FROM notifications WHERE user_id = ? AND is_read = 0",
        (user_id,),
    ).fetchone()
    conn.close()
    return row["count"]


def mark_notification_read(notification_id, user_id):
    conn = get_connection()
    conn.execute(
        "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
        (notification_id, user_id),
    )
    conn.commit()
    conn.close()


def delete_notification(notification_id, user_id):
    conn = get_connection()
    conn.execute(
        "DELETE FROM notifications WHERE id = ? AND user_id = ?",
        (notification_id, user_id),
    )
    conn.commit()
    conn.close()


# ------------------------------ ADMIN / GLOBAL PREDICTIONS -------------------
def get_all_predictions():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM predictions ORDER BY created_at DESC").fetchall()
    conn.close()
    return rows


def get_prediction_by_id_admin(pred_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM predictions WHERE id = ?", (pred_id,)).fetchone()
    conn.close()
    return row


def update_prediction(pred_id, payload=None, prediction=None, confidence=None, model_used=None):
    """Update a prediction row by id. Only fields provided will be updated."""
    if payload is None and prediction is None and confidence is None and model_used is None:
        return
    conn = get_connection()
    # Build a dynamic SET clause based on provided values
    parts = []
    params = []
    if payload is not None:
        # update core feature columns if present
        for col in ("age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"):
            if col in payload:
                parts.append(f"{col} = ?")
                params.append(payload[col])
    if prediction is not None:
        parts.append("prediction = ?")
        params.append(prediction)
    if confidence is not None:
        parts.append("confidence = ?")
        params.append(confidence)
    if model_used is not None:
        parts.append("model_used = ?")
        params.append(model_used)

    if not parts:
        conn.close()
        return

    params.append(pred_id)
    sql = "UPDATE predictions SET " + ", ".join(parts) + " WHERE id = ?"
    conn.execute(sql, tuple(params))
    conn.commit()
    conn.close()


def delete_prediction_admin(pred_id):
    conn = get_connection()
    conn.execute("DELETE FROM predictions WHERE id = ?", (pred_id,))
    conn.commit()
    conn.close()


def increment_login_count(user_id):
    conn = get_connection()
    conn.execute("UPDATE users SET login_count = COALESCE(login_count, 0) + 1 WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


def get_login_stats():
    conn = get_connection()
    cur = conn.execute(
        "SELECT COUNT(*) as total_users, SUM(CASE WHEN COALESCE(login_count,0)>0 THEN 1 ELSE 0 END) as users_with_logins, SUM(COALESCE(login_count,0)) as total_logins FROM users"
    )
    row = cur.fetchone()
    conn.close()
    return {
        "total_users": int(row["total_users"] or 0),
        "users_with_logins": int(row["users_with_logins"] or 0),
        "total_logins": int(row["total_logins"] or 0),
    }
