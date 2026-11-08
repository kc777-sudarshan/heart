"""
ml_service.py
--------------
Loads the trained model + scaler once at app startup and exposes a single
`predict(input_dict)` function used by the Flask routes / REST API.
"""

import json
import pickle

import pandas as pd

from config import Config

with open(Config.MODEL_PATH, "rb") as f:
    _model = pickle.load(f)

with open(Config.SCALER_PATH, "rb") as f:
    _scaler = pickle.load(f)

with open(Config.FEATURES_PATH, "r") as f:
    FEATURE_ORDER = json.load(f)

with open(Config.METRICS_PATH, "r") as f:
    METRICS = json.load(f)

BEST_MODEL_NAME = METRICS.get("best_model", "Unknown")


def validate_and_cast(data: dict) -> dict:
    """Casts incoming form/JSON strings to the correct numeric types and
    performs basic medical-range validation. Raises ValueError with a
    human-readable message on bad input."""
    ranges = {
        "age": (1, 120), "sex": (0, 1), "cp": (0, 3), "trestbps": (60, 250),
        "chol": (50, 700), "fbs": (0, 1), "restecg": (0, 2), "thalach": (50, 250),
        "exang": (0, 1), "oldpeak": (0, 10), "slope": (0, 2), "ca": (0, 4), "thal": (0, 3),
    }
    cleaned = {}
    for field in FEATURE_ORDER:
        if field not in data or data[field] in (None, ""):
            raise ValueError(f"Missing value for '{field}'")
        try:
            value = float(data[field])
        except (TypeError, ValueError):
            raise ValueError(f"'{field}' must be numeric")
        lo, hi = ranges[field]
        if not (lo <= value <= hi):
            raise ValueError(f"'{field}' must be between {lo} and {hi}")
        cleaned[field] = value
    return cleaned


def predict(data: dict):
    """
    data: dict with the 13 raw feature values (already validated/cast).
    Returns: (label:int, label_text:str, confidence:float 0-100, risk_class:str)
    """
    ordered = pd.DataFrame([[data[f] for f in FEATURE_ORDER]], columns=FEATURE_ORDER)
    scaled = _scaler.transform(ordered)

    label = int(_model.predict(scaled)[0])
    proba = _model.predict_proba(scaled)[0]
    confidence = round(float(proba[label]) * 100, 2)

    label_text = "High Risk" if label == 1 else "Low Risk"
    risk_class = "danger" if label == 1 else "success"
    return label, label_text, confidence, risk_class


def recommendation_message(label: int, data: dict) -> str:
    if label == 1:
        msg = ("Based on the entered health parameters, our model indicates an "
               "elevated risk of heart disease. This is NOT a medical diagnosis. "
               "Please consult a cardiologist for a thorough clinical evaluation "
               "(ECG, echocardiogram, blood tests) as soon as possible.")
    else:
        msg = ("Based on the entered health parameters, our model indicates a "
               "lower likelihood of heart disease. Keep maintaining a healthy "
               "lifestyle - balanced diet, regular exercise, and routine checkups "
               "- and consult a doctor if you experience any symptoms.")

    tips = []
    if data.get("chol", 0) > 240:
        tips.append("Your cholesterol level is high; consider a low-fat, high-fiber diet.")
    if data.get("trestbps", 0) > 140:
        tips.append("Your resting blood pressure is elevated; reduce salt intake and monitor it regularly.")
    if data.get("fbs", 0) == 1:
        tips.append("Your fasting blood sugar is above 120 mg/dl; discuss diabetes screening with your doctor.")
    if data.get("exang", 0) == 1:
        tips.append("You reported exercise-induced angina; avoid strenuous exertion until cleared by a doctor.")

    if tips:
        msg += " Additional notes: " + " ".join(tips)
    return msg
