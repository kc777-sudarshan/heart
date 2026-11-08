# Future Improvements

## Machine Learning
- Hyperparameter tuning with `GridSearchCV` / `RandomizedSearchCV` for every model
- Try ensemble/boosting methods: XGBoost, LightGBM, CatBoost, Gradient Boosting
- Cross-validation (k-fold) instead of a single train/test split for more robust metrics
- Explainability: integrate SHAP or LIME so each individual prediction shows
  *which* features drove it for that specific patient
- Handle class imbalance explicitly with SMOTE/class-weighting if a larger,
  real-world dataset turns out to be skewed
- Continual learning / periodic retraining pipeline as more (consented) data
  becomes available, with model versioning

## Backend / Data
- Migrate from SQLite to MySQL/PostgreSQL with connection pooling for
  multi-user production traffic
- Add role-based access (patient vs. doctor/admin dashboard)
- Add rate limiting and API keys for the `/api/predict` endpoint
- Add audit logging for compliance (who accessed what, when)
- Containerize with Docker + docker-compose (Flask + MySQL in one command)
- Move from Flask's dev server to Gunicorn/uWSGI behind Nginx for production

## Frontend / UX
- Add multi-language support (i18n) for wider accessibility
- Add data visualizations comparing a user's own values against healthy
  reference ranges (already shown per-parameter, could be graphed)
- Progressive Web App (PWA) support for offline access and mobile install
- Accessibility audit (screen reader labels, color-contrast checks)
- Email verification and password-reset flow

## Security & Compliance
- HTTPS enforcement and secure cookie flags in production
- HIPAA/GDPR-style data handling review if deployed for real patient data
- Two-factor authentication (2FA) for accounts
- Encrypt sensitive fields at rest, not just hash passwords

## Product Extensions
- Doctor-facing dashboard to review multiple patients' risk trends
- Integration with wearable devices (heart rate, blood pressure monitors) for
  live data instead of manual entry
- Appointment booking / referral integration with local clinics once a
  "High Risk" result is shown
- Push/email reminders for periodic re-checks
