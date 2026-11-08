from flask import Blueprint, request, jsonify, session, abort, render_template, redirect, url_for
import os
from functools import wraps

import database as db

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        user = db.get_user_by_id(session["user_id"])
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
        if user is None or user["email"] != admin_email:
            return jsonify({"error": "Admin access required"}), 403
        return view(*args, **kwargs)
    return wrapped


@admin_bp.route("/predictions", methods=["GET"])
@admin_required
def list_predictions():
    rows = db.get_all_predictions()
    return jsonify([dict(r) for r in rows])


@admin_bp.route("/", methods=["GET"])
@admin_required
def index_ui():
    return render_template("admin/index.html")


@admin_bp.route("/new", methods=["GET"])
@admin_required
def new_prediction_ui():
    return render_template("admin/new.html")


@admin_bp.route("/predictions/<int:pred_id>/edit", methods=["GET"])
@admin_required
def edit_prediction_ui(pred_id):
    return render_template("admin/edit.html", pred_id=pred_id)



@admin_bp.route('/stats', methods=['GET'])
@admin_required
def stats_api():
    stats = db.get_login_stats()
    return jsonify(stats)


@admin_bp.route("/predictions", methods=["POST"])
@admin_required
def create_prediction():
    data = request.get_json(silent=True) or request.form.to_dict()
    # Require user_id and minimal fields
    try:
        user_id = int(data.get("user_id"))
    except Exception:
        return jsonify({"error": "user_id is required and must be an integer"}), 400

    required = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal", "prediction", "confidence"]
    payload = {}
    for k in required:
        if k in data:
            payload[k] = data[k]
    # ensure prediction and confidence present
    if "prediction" not in data or "confidence" not in data:
        return jsonify({"error": "prediction and confidence required"}), 400

    pred_id = db.create_prediction(user_id, payload, int(data["prediction"]), float(data["confidence"]), data.get("model_used"))
    return jsonify({"id": pred_id}), 201


@admin_bp.route("/predictions/<int:pred_id>", methods=["GET"])
@admin_required
def get_prediction(pred_id):
    row = db.get_prediction_by_id_admin(pred_id)
    if row is None:
        return jsonify({"error": "Not found"}), 404
    return jsonify(dict(row))


@admin_bp.route("/predictions/<int:pred_id>", methods=["PUT", "PATCH"])
@admin_required
def edit_prediction(pred_id):
    data = request.get_json(silent=True) or request.form.to_dict()
    # Accept payload fields to update and prediction/confidence/model_used
    payload = {}
    for col in ("age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"):
        if col in data:
            # attempt cast to appropriate numeric type
            try:
                payload[col] = int(data[col]) if col not in ("oldpeak",) else float(data[col])
            except Exception:
                payload[col] = data[col]
    prediction = int(data["prediction"]) if "prediction" in data else None
    confidence = float(data["confidence"]) if "confidence" in data else None
    model_used = data.get("model_used") if "model_used" in data else None

    db.update_prediction(pred_id, payload=payload or None, prediction=prediction,
                         confidence=confidence, model_used=model_used)
    return jsonify({"status": "updated"})


@admin_bp.route("/predictions/<int:pred_id>", methods=["DELETE"])
@admin_required
def remove_prediction(pred_id):
    db.delete_prediction_admin(pred_id)
    return jsonify({"status": "deleted"})
