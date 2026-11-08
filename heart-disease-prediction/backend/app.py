"""
app.py
-------
Heart Disease Prediction System - Flask backend.

Routes:
  GET  /                     Home page
  GET  /about                About / project info page
  GET  /register  POST       Register a new user            (CREATE - users)
  GET  /login     POST        Login                            (READ - users)
  GET  /logout                 Logout
  GET  /predict               Prediction form page (login required)
  POST /api/predict            REST API: run the ML model, returns JSON,
                                also stores the record                 (CREATE - predictions)
  GET  /dashboard              Charts + summary of the user's prediction history (login required)
  GET  /history                 Full prediction history table            (READ - predictions)
  POST /history/<id>/delete     Delete one prediction record             (DELETE - predictions)
  GET  /history/<id>/report      Download that prediction as a PDF report
  GET  /profile   POST           View/update profile                     (READ/UPDATE - users)
  POST /profile/delete            Delete account                          (DELETE - users)
  GET  /api/metrics                Model comparison metrics as JSON (used by dashboard charts)
"""

import io
import os
import re
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                    session, flash, jsonify, send_file, abort)
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                 TableStyle)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

import database as db
import ml_service
import notification
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

db.init_db()

# Register admin blueprint (admin CRUD APIs). Requires ADMIN_EMAIL env var to be set
try:
    from admin_panel import admin_bp
    app.register_blueprint(admin_bp)
except Exception:
    # if the admin blueprint cannot be imported (e.g., during packaging), skip silently
    pass


# ---------------------------------------------------------------- AUTH HELPERS
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def admin_only(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        user = db.get_user_by_id(session["user_id"])
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com").strip().lower()
        if user is None or user["email"].lower() != admin_email:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_user():
    user = None
    if "user_id" in session:
        row = db.get_user_by_id(session["user_id"])
        if row:
            user = dict(row)
            admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
            user["is_admin"] = user.get("email") == admin_email
            if user["is_admin"]:
                user["full_name"] = "Administrator"
    notifications = []
    unread_notifications = 0
    if user:
        notifications = db.get_notifications_for_user(user["id"])
        unread_notifications = db.get_unread_notification_count(user["id"])
    return {
        "current_user": user,
        "notifications": notifications,
        "unread_notifications": unread_notifications,
    }


# --------------------------------------------------------------------- PAGES
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/about")
@admin_only
def about():
    return render_template("about.html", metrics=ml_service.METRICS,
                            best_model=ml_service.BEST_MODEL_NAME)


@app.route("/register", methods=["GET", "POST"])
def register():
    next_url = request.args.get("next") or request.form.get("next")
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        age = request.form.get("age") or None
        gender = request.form.get("gender") or None

        if not full_name or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com").strip().lower()
        if email.endswith("@example.com") and email != admin_email:
            flash("Only the configured administrator may use an example.com address.", "danger")
            return redirect(url_for("register"))
        if email != admin_email and not email.endswith("@gmail.com"):
            flash("Regular users must register with a Gmail address.", "danger")
            return redirect(url_for("register"))

        if db.get_user_by_email(email):
            flash("An account with this email already exists.", "danger")
            return redirect(url_for("register"))

        db.create_user(full_name, email, generate_password_hash(password),
                       age=age, gender=gender)
        flash("Account created successfully. Please log in.", "success")
        return redirect(url_for("login", next=next_url) if next_url else url_for("login"))

    return render_template("register.html", next_url=next_url)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        # Special hard-coded admin shortcut: if credentials match the
        # ADMIN_EMAIL + password '123admin', ensure an admin user exists
        # and log them in, redirecting to the admin panel.
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
        if email == admin_email and password == "123admin":
            user = db.get_user_by_email(email)
            if user is None:
                # create a default admin user record
                uid = db.create_user("Administrator", email, generate_password_hash(password))
                user = db.get_user_by_id(uid)
            session["user_id"] = user["id"]
            try:
                db.increment_login_count(user["id"])
            except Exception:
                pass
            flash("Logged in as admin.", "success")
            return render_template('admin/open_admin_tab.html')

        user = db.get_user_by_email(email)
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return redirect(url_for("login"))
        session["user_id"] = user["id"]
        try:
            db.increment_login_count(user["id"])
        except Exception:
            pass
        flash(f"Welcome back, {user['full_name']}!", "success")
        if email == admin_email:
            return render_template('admin/open_admin_tab.html')
        return redirect(request.args.get("next") or url_for("predict"))

    return render_template("login.html")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        new_password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        user = db.get_user_by_email(email)
        if user is None:
            flash("No account was found for that email.", "danger")
            return redirect(url_for("forgot_password"))
        if new_password != confirm or len(new_password) < 6:
            flash("Passwords must match and be at least 6 characters.", "danger")
            return redirect(url_for("forgot_password"))
        db.update_password_by_email(email, generate_password_hash(new_password))
        flash("Your password has been reset. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("forgot_password.html")


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    email = request.args.get("email", "").strip().lower()
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        new_password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        user = db.get_user_by_email(email)
        if user is None:
            flash("No account was found for that email.", "danger")
            return redirect(url_for("forgot_password"))
        if new_password != confirm or len(new_password) < 6:
            flash("Passwords must match and be at least 6 characters.", "danger")
            return redirect(url_for("reset_password", email=email))
        db.update_password_by_email(email, generate_password_hash(new_password))
        flash("Your password has been reset. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("reset_password.html", email=email)


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/predict")
@login_required
def predict():
    return render_template("predict.html")


# ------------------------------------------------------------------ REST API
@app.route("/api/predict", methods=["POST"])
@login_required
def api_predict():
    """REST endpoint: accepts JSON or form data with the 13 health features,
    returns prediction label, confidence % and a recommendation message.
    Also persists the record to the predictions table (CREATE)."""
    data = request.get_json(silent=True) or request.form.to_dict()
    try:
        cleaned = ml_service.validate_and_cast(data)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    label, label_text, confidence, risk_class = ml_service.predict(cleaned)
    message = ml_service.recommendation_message(label, cleaned)

    pred_id = db.create_prediction(session["user_id"], cleaned, label, confidence,
                                    ml_service.BEST_MODEL_NAME)
    result_notification = notification.prediction_completed(
        db, session["user_id"], pred_id
    )
    # Give the browser a Flask-generated URL rather than relying on a
    # hard-coded path. This keeps the toast link valid if the app is mounted
    # under a URL prefix.
    result_notification["open_url"] = url_for(
        "open_notification", notification_id=result_notification["id"]
    )

    return jsonify({
        "prediction_id": pred_id,
        "prediction": label,
        "result": label_text,
        "risk_class": risk_class,
        "confidence": confidence,
        "model_used": ml_service.BEST_MODEL_NAME,
        "message": message,
        "notification": result_notification,
    })


@app.route("/api/metrics")
@admin_only
def api_metrics():
    return jsonify(ml_service.METRICS)


# --------------------------------------------------------------- HISTORY/CRUD
@app.route("/history")
@login_required
def history():
    rows = db.get_predictions_for_user(session["user_id"])
    return render_template("history.html", predictions=rows)


@app.route("/prediction-results")
@login_required
def prediction_results():
    rows = db.get_predictions_for_user(session["user_id"])
    return render_template("result_of_prediction/index.html", predictions=rows)


@app.route("/prediction/<int:pred_id>")
@login_required
def prediction_result(pred_id):
    prediction = db.get_prediction_by_id(pred_id, session["user_id"])
    if prediction is None:
        return render_template("prediction/not_found.html"), 404
    return render_template("prediction/result.html", prediction=prediction)


@app.route("/notifications/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_notification_read(notification_id):
    notification = db.get_notification_for_user(notification_id, session["user_id"])
    if notification is None:
        abort(404)
    db.mark_notification_read(notification_id, session["user_id"])
    link = notification["link"]
    old_link = re.fullmatch(r"/history#prediction-(\d+)", link or "")
    if old_link:
        link = url_for("prediction_result", pred_id=int(old_link.group(1)))
    return redirect(link or url_for("prediction_results"))


@app.route("/notifications/<int:notification_id>/open")
@login_required
def open_notification(notification_id):
    notification = db.get_notification_for_user(notification_id, session["user_id"])
    if notification is None:
        abort(404)
    db.mark_notification_read(notification_id, session["user_id"])
    link = notification["link"]
    prediction_link = re.fullmatch(r"/prediction/(\d+)", link or "")
    old_link = re.fullmatch(r"/history#prediction-(\d+)", link or "")
    prediction_id = None
    if prediction_link:
        prediction_id = int(prediction_link.group(1))
    elif old_link:
        prediction_id = int(old_link.group(1))
    if prediction_id is None:
        return render_template("prediction/not_found.html"), 404
    if db.get_prediction_by_id(prediction_id, session["user_id"]) is None:
        return render_template("prediction/not_found.html"), 404
    return redirect(url_for("prediction_result", pred_id=prediction_id))


@app.route("/notifications/<int:notification_id>/delete", methods=["POST"])
@login_required
def delete_notification(notification_id):
    db.delete_notification(notification_id, session["user_id"])
    return redirect(request.form.get("next") or request.referrer or url_for("history"))


@app.route("/history/<int:pred_id>/delete", methods=["POST"])
@login_required
def delete_history(pred_id):
    db.delete_prediction(pred_id, session["user_id"])
    flash("Prediction record deleted.", "info")
    return redirect(url_for("history"))


@app.route("/history/<int:pred_id>/report")
@login_required
def download_report(pred_id):
    row = db.get_prediction_by_id(pred_id, session["user_id"])
    if row is None:
        abort(404)
    user = db.get_user_by_id(session["user_id"])
    pdf_buffer = build_pdf_report(user, row)
    return send_file(pdf_buffer, mimetype="application/pdf", as_attachment=True,
                      download_name=f"heart_report_{pred_id}.pdf")


@app.route("/dashboard")
@login_required
def dashboard():
    rows = db.get_predictions_for_user(session["user_id"])
    total = len(rows)
    high_risk = sum(1 for r in rows if r["prediction"] == 1)
    low_risk = total - high_risk
    avg_conf = round(sum(r["confidence"] for r in rows) / total, 2) if total else 0
    return render_template("dashboard.html", predictions=rows, total=total,
                            high_risk=high_risk, low_risk=low_risk, avg_conf=avg_conf,
                            metrics=ml_service.METRICS, best_model=ml_service.BEST_MODEL_NAME)


# --------------------------------------------------------------------- PROFILE
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        db.update_user(session["user_id"],
                        full_name=request.form.get("full_name"),
                        age=request.form.get("age") or None,
                        gender=request.form.get("gender") or None)
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))
    user = db.get_user_by_id(session["user_id"])
    return render_template("profile.html", user=user)


@app.route("/profile/delete", methods=["POST"])
@login_required
def delete_profile():
    db.delete_user(session["user_id"])
    session.clear()
    flash("Your account and all associated data were deleted.", "info")
    return redirect(url_for("home"))


# --------------------------------------------------------------------- PDF
def build_pdf_report(user, row):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], textColor=colors.HexColor("#c0392b"))
    elements = [
        Paragraph("Heart Disease Risk Prediction Report", title_style),
        Spacer(1, 6),
        Paragraph(f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p')}", styles["Normal"]),
        Paragraph(f"Patient: {user['full_name']}  |  Email: {user['email']}", styles["Normal"]),
        Spacer(1, 16),
    ]

    result_text = "HIGH RISK" if row["prediction"] == 1 else "LOW RISK"
    result_color = colors.HexColor("#c0392b") if row["prediction"] == 1 else colors.HexColor("#27ae60")
    result_style = ParagraphStyle("Result", parent=styles["Heading2"], textColor=result_color)
    elements.append(Paragraph(f"Prediction Result: {result_text}", result_style))
    elements.append(Paragraph(f"Model Confidence: {row['confidence']}%", styles["Normal"]))
    elements.append(Paragraph(f"Model Used: {row['model_used']}", styles["Normal"]))
    elements.append(Spacer(1, 16))

    field_labels = [
        ("Age", row["age"]), ("Sex", "Male" if row["sex"] == 1 else "Female"),
        ("Chest Pain Type", row["cp"]), ("Resting Blood Pressure (mm Hg)", row["trestbps"]),
        ("Cholesterol (mg/dl)", row["chol"]),
        ("Fasting Blood Sugar > 120 mg/dl", "Yes" if row["fbs"] == 1 else "No"),
        ("Resting ECG", row["restecg"]), ("Max Heart Rate Achieved", row["thalach"]),
        ("Exercise-Induced Angina", "Yes" if row["exang"] == 1 else "No"),
        ("Oldpeak (ST depression)", row["oldpeak"]), ("Slope", row["slope"]),
        ("Number of Major Vessels", row["ca"]), ("Thalassemia", row["thal"]),
    ]
    table_data = [["Parameter", "Value"]] + [[k, str(v)] for k, v in field_labels]
    table = Table(table_data, colWidths=[9 * cm, 6 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 16))

    disclaimer = ("Disclaimer: This report is generated by a Machine Learning model for "
                   "awareness and educational purposes only. It is NOT a medical diagnosis. "
                   "Please consult a certified cardiologist for professional medical advice.")
    elements.append(Paragraph(disclaimer, styles["Italic"]))

    doc.build(elements)
    buffer.seek(0)
    return buffer


if __name__ == "__main__":
    app.run(debug=True, port=5000)
