import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # --- Database engine switch -------------------------------------
    # "sqlite" (default, zero-config, works out of the box for local
    # demos/viva) or "mysql" (pip install mysql-connector-python, then
    # fill in the credentials below and adapt database.py placeholders).
    DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite")

    SQLITE_PATH = os.path.join(BASE_DIR, "database", "heart_disease.db")

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DB = os.environ.get("MYSQL_DB", "heart_disease_db")

    # --- ML model artifact paths --------------------------------------
    MODEL_PATH = os.path.join(BASE_DIR, "models", "best_model.pkl")
    SCALER_PATH = os.path.join(BASE_DIR, "models", "scaler.pkl")
    FEATURES_PATH = os.path.join(BASE_DIR, "models", "feature_names.json")
    METRICS_PATH = os.path.join(BASE_DIR, "models", "metrics.json")

    REPORTS_DIR = os.path.join(BASE_DIR, "backend", "static", "reports")
