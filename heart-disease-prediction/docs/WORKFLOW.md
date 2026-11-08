# Complete Project Workflow

This document explains, step by step, exactly what happens from the moment a
user opens the app to the moment they see (and can download) a result — the
kind of walkthrough expected in a viva or presentation.

## A. Offline phase — building the "brain" (done once, by the developer)

1. **Data Collection** — `data/heart.csv` follows the standard UCI/Cleveland
   Heart Disease schema (13 clinical attributes + target). See
   `ml/generate_dataset.py` for how the sample file was produced and how to
   substitute the real UCI/Kaggle file.
2. **Data Preprocessing** (`ml/train_model.py`):
   - Load CSV with pandas
   - Check and impute missing values (`ca`, `thal` use column mode)
   - Drop exact duplicate rows
   - Run EDA: class balance, correlation heatmap, age/cholesterol/blood
     pressure distributions, chest-pain-type breakdown — all saved as PNGs in
     `docs/eda_charts/`
   - Split features (`X`) and target (`y`)
3. **Train/Test Split** — 80% training, 20% testing, stratified on the target
   so both sets keep the same disease/no-disease ratio.
4. **Feature Scaling** — `StandardScaler` fitted on the training set only
   (to avoid data leakage), then applied to both sets.
5. **Model Training** — Logistic Regression, Decision Tree, Random Forest,
   SVM (RBF kernel), and KNN (k=9) are each trained on the same scaled
   training data.
6. **Evaluation** — every model is scored on the untouched test set using
   Accuracy, Precision, Recall, F1-score, and a Confusion Matrix; ROC curves
   and a comparison bar chart are also saved to `docs/eda_charts/`.
7. **Model Selection** — the model with the highest F1-score (tie-broken by
   accuracy) is chosen as `best_model`.
8. **Serialization** — the winning model, the fitted scaler, the ordered
   feature list, and the full metrics table are saved with `pickle`/`json`
   into `models/`, ready for the web app to load.

## B. Online phase — a real user's request (every time, at runtime)

```
User enters health details on the Predict page
        |
        v
Frontend (JavaScript) collects the 13 form values into a JSON object
        |  fetch('/api/predict', { method: 'POST', body: JSON })
        v
Flask receives the POST request at /api/predict
        |
        v
ml_service.validate_and_cast() checks every field is present, numeric,
and inside a clinically sane range (e.g. age 1-120, cholesterol 50-700)
        |
        v
The 13 values are ordered exactly as during training and passed through
the SAME StandardScaler that was fit during training
        |
        v
The saved best-performing model (e.g. SVM) predicts:
   - a class label: 0 (Low Risk) or 1 (High Risk)
   - a probability (confidence %) for that label
        |
        v
ml_service.recommendation_message() builds a plain-language message,
adding specific notes if cholesterol/blood pressure/blood sugar/angina
values are individually elevated
        |
        v
database.create_prediction() stores the full record (inputs + result +
confidence + model name + timestamp) linked to the logged-in user's id
        |
        v
Flask returns a JSON response: { result, confidence, message, prediction_id }
        |
        v
Frontend JavaScript updates the result panel (color-coded green/red,
confidence bar, message) WITHOUT a page reload
        |
        v
User can click "Download PDF Report" -> GET /history/<id>/report
   -> Flask (ReportLab) builds a formatted PDF on the fly and returns it
        |
        v
User can also visit /history (all past checks) or /dashboard
   (aggregated charts built from their own prediction history)
```

## C. CRUD summary (mapped to the two tables)

| Entity      | Create                          | Read                                  | Update             | Delete                     |
|-------------|----------------------------------|-----------------------------------------|---------------------|------------------------------|
| Users       | `/register`                     | `/login`, `/profile`, navbar greeting    | `/profile` (POST)   | `/profile/delete`            |
| Predictions | `/api/predict` (auto on submit) | `/history`, `/dashboard`                 | *(not applicable — a prediction is immutable once made)* | `/history/<id>/delete` |
