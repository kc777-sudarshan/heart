# Viva Questions & Answers

## Project Concept

**Q1. What problem does this project solve?**
Heart disease is one of the leading causes of death worldwide, and many risk
factors are silent until a serious event occurs. This system takes 13 common
clinical parameters and uses a trained Machine Learning model to estimate a
person's risk of heart disease, encouraging early consultation with a doctor.
It is explicitly an **awareness tool**, not a diagnostic replacement.

**Q2. Who are the intended users?**
General users who want a quick risk-awareness check, and — in an extended
version — clinics or health camps that want a lightweight, low-cost
pre-screening tool before a full clinical work-up.

**Q3. Why Machine Learning instead of a simple rule-based system (e.g. if
cholesterol > 240 then high risk)?**
Heart disease risk depends on complex, non-linear interactions between many
variables simultaneously (age + cholesterol + ECG + angina, etc.). A rule
engine would need thousands of hand-written rules and still miss
interactions; ML learns these patterns directly from historical patient data.

## Dataset

**Q4. Which dataset did you use and why?**
The UCI/Cleveland Heart Disease dataset schema — the most widely used
benchmark in heart-disease ML research, with 13 well-documented clinical
features and a binary target (presence/absence of heart disease).

**Q5. What are the 13 features?**
age, sex, chest pain type (cp), resting blood pressure (trestbps),
cholesterol (chol), fasting blood sugar (fbs), resting ECG (restecg),
maximum heart rate achieved (thalach), exercise-induced angina (exang),
ST depression induced by exercise (oldpeak), slope of peak exercise ST
segment (slope), number of major vessels colored by fluoroscopy (ca), and
thalassemia (thal).

**Q6. How did you handle missing values?**
Columns `ca` and `thal` (the two columns known to have missing values in the
real UCI data) are imputed using the column **mode**, since they are
categorical/ordinal counts rather than continuous measurements.

**Q7. Why did you use StandardScaler and not MinMaxScaler?**
StandardScaler centers data to mean 0 / std 1, which works well for
distance- and margin-based algorithms used here (SVM, KNN, Logistic
Regression) that are sensitive to feature scale. It's also more robust to
outliers than min-max scaling, which compresses everything into a fixed
range.

**Q8. Why an 80/20 train-test split, and why "stratified"?**
80/20 gives the model enough data to learn while keeping a meaningful test
set for evaluation. Stratifying on the target ensures both the train and
test sets preserve the same disease/no-disease ratio as the full dataset —
important because the classes are not perfectly balanced.

## Model Development

**Q9. Why compare 5 algorithms instead of picking one?**
No single algorithm is best for every dataset (the "No Free Lunch" theorem).
Comparing linear (Logistic Regression), tree-based (Decision Tree, Random
Forest), margin-based (SVM), and distance-based (KNN) models lets us pick
the one that genuinely performs best on *this* data, backed by evidence.

**Q10. Why did you select the best model using F1-score rather than
Accuracy?**
Accuracy can be misleading on medical data because missing a true "high
risk" patient (a false negative) is far costlier than a false alarm. F1-score
balances Precision and Recall, giving a fairer single metric when the cost
of false negatives and false positives both matter.

**Q11. Explain Precision and Recall in this specific medical context.**
- **Precision** = of all patients the model flagged as "high risk", how many
  actually have heart disease? High precision means fewer false alarms.
- **Recall (Sensitivity)** = of all patients who actually have heart disease,
  how many did the model correctly flag? High recall means fewer missed
  cases — critical in healthcare, since missing a real case can be
  dangerous.

**Q12. What does the Confusion Matrix tell you?**
It breaks predictions into four outcomes: True Positive (correctly flagged
high risk), True Negative (correctly flagged low risk), False Positive
(false alarm), and False Negative (missed a real high-risk case) — showing
exactly *what kind* of mistakes a model makes, not just how many.

**Q13. How does a Decision Tree differ from Random Forest?**
A Decision Tree is a single tree of if/else splits that can overfit the
training data. Random Forest trains many decision trees on random subsets
of data/features and averages their votes, which reduces overfitting and
usually generalizes better.

**Q14. How does SVM work at a high level?**
SVM finds the hyperplane (or, with an RBF kernel, a non-linear boundary)
that best separates the two classes with the maximum margin between the
closest points of each class ("support vectors").

**Q15. How does KNN work, and what does "k=9" mean?**
KNN classifies a new point by looking at its `k` nearest neighbors (by
distance) in the training data and taking a majority vote. `k=9` means it
looks at the 9 closest training examples; odd values avoid tie votes in
binary classification.

**Q16. How do you prevent data leakage?**
The scaler is `fit()` only on the training set and then only `transform()`-ed
on the test set (and on new user input at prediction time) — the model
never "sees" test-set statistics during training.

**Q17. Why did you save the model with pickle instead of retraining every
time?**
Retraining on every web request would be slow and wasteful. Pickle
serializes the already-trained model object to disk once; the Flask app
simply loads it into memory at startup and reuses it for every prediction —
this is standard practice for deploying ML models.

## Backend / Web Development

**Q18. Why Flask instead of Django for this project?**
Flask is lightweight and unopinionated, which suits a project centered on a
small number of API endpoints and pages. It integrates simply with
scikit-learn/pickle without the overhead of Django's full ORM/admin stack.

**Q19. Walk me through what happens when I click "Predict My Risk".**
See `docs/WORKFLOW.md` — briefly: JS collects form values → POST JSON to
`/api/predict` → Flask validates/casts values → scales them with the saved
scaler → the saved best model predicts a label + probability → the result
and the input record are saved to the database → JSON is returned and the
page updates the result panel without reloading.

**Q20. How is user authentication handled?**
Passwords are never stored in plain text — `werkzeug.security.generate_password_hash`
hashes them (using a salted algorithm) before saving, and
`check_password_hash` verifies login attempts. A signed Flask session cookie
tracks the logged-in user's id.

**Q21. Why did you choose SQLite by default instead of MySQL?**
SQLite requires zero setup (no server, no credentials) which is ideal for
running the project locally or during a viva demo. The schema and queries
are written to be portable; `config.py` has a `DB_ENGINE` switch and
`database/schema.sql` includes the equivalent MySQL `CREATE TABLE`
statements for anyone who wants to point the app at a real MySQL server.

**Q22. How does the REST API separate concerns from the web pages?**
`/api/predict` and `/api/metrics` return JSON and contain no HTML —
they can be called by the current Bootstrap frontend, a future mobile app,
or a third-party integration exactly the same way, since they don't assume
anything about how the caller renders the response.

**Q23. How do you generate the PDF report?**
`reportlab` builds a PDF in memory (title, patient info, result, a styled
table of the 13 inputs, and a disclaimer) and it's streamed back to the
browser via Flask's `send_file` — no PDF is left on disk.

## Validation, Ethics & Limitations

**Q24. What input validation do you perform?**
Every field is checked for presence, numeric type, and a clinically
plausible range (e.g., age 1–120, cholesterol 50–700 mg/dl) before it ever
reaches the model — see `ml_service.validate_and_cast`.

**Q25. Is this system safe to use as a real diagnostic tool?**
No — and the UI states this explicitly. It's trained on a schema mirroring a
specific historical dataset, so predictions could be biased or inaccurate
for populations not well represented in that data. It's an awareness/
screening aid meant to prompt a real clinical consultation, not a replacement
for one.

**Q26. What are the limitations of your model?**
- Sample size and diversity of the underlying dataset limit generalization
- The model only sees the 13 defined features - it can't account for family
  history, lifestyle detail, medications, or other symptoms
- It doesn't explain *why* it made a prediction beyond feature importance
  (no per-patient explainability like SHAP is included yet)

## Future / Extension Questions

**Q27. How would you improve model performance further?**
Hyperparameter tuning (GridSearchCV/RandomizedSearchCV), trying gradient
boosting models (XGBoost/LightGBM), collecting more/real patient data, and
handling class imbalance explicitly (e.g. SMOTE) if needed.

**Q28. How would you make this production-ready?**
Add HTTPS, environment-based secrets (not hardcoded), a real WSGI server
(e.g. Gunicorn behind Nginx), rate-limiting on the API, input sanitization
hardening, a managed MySQL/PostgreSQL database, and model monitoring for
data drift.

**Q29. How would you explain a single prediction to a doctor or patient?**
Add an explainability layer such as SHAP or LIME to show which of the 13
features pushed the prediction toward high/low risk for that specific
person, rather than only a global feature-importance chart.
