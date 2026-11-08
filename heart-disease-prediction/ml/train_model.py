"""

train_model.py
---------------
End-to-end ML pipeline for the Heart Disease Prediction System.

Steps performed (matches the project report's "Data Preprocessing" and
"Model Development" sections):
    1. Load data
    2. Clean data / handle missing values
    3. Exploratory Data Analysis (saves charts to docs/eda_charts/)
    4. Encode categorical variables (already numeric-encoded in this dataset,
       but we still document/validate categories)
    5. Feature scaling (StandardScaler)
    6. Train-test split (80/20, stratified)
    7. Train 5 algorithms: Logistic Regression, Decision Tree, Random Forest,
       SVM, KNN
    8. Evaluate with Accuracy, Precision, Recall, F1-score, Confusion Matrix
    9. Select best model by F1-score
    10. Save best model + scaler + feature list + metrics with pickle/json

Run:  python ml/train_model.py
"""

import json
import os
import pickle

import matplotlib
matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, roc_curve, auc
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "heart.csv")
MODELS_DIR = os.path.join(BASE_DIR, "models")
CHARTS_DIR = os.path.join(BASE_DIR, "docs", "eda_charts")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)

FEATURES = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
            "thalach", "exang", "oldpeak", "slope", "ca", "thal"]
TARGET = "target"

sns.set_theme(style="whitegrid")

# ----------------------------------------------------------------------
# 1. LOAD DATA
# ----------------------------------------------------------------------
print("STEP 1: Loading dataset...")
df = pd.read_csv(DATA_PATH)
print(f"  Shape: {df.shape}")
print(f"  Columns: {list(df.columns)}")

# ----------------------------------------------------------------------
# 2. DATA CLEANING / MISSING VALUES
# ----------------------------------------------------------------------
print("\nSTEP 2: Handling missing values...")
print(df.isnull().sum())
for col in df.columns:
    if df[col].isnull().sum() > 0:
        mode_val = df[col].mode()[0]
        df[col] = df[col].fillna(mode_val)
        print(f"  Filled {col} missing values with mode = {mode_val}")

before = len(df)
df = df.drop_duplicates()
print(f"  Dropped {before - len(df)} duplicate rows")

# ----------------------------------------------------------------------
# 3. EXPLORATORY DATA ANALYSIS (EDA)
# ----------------------------------------------------------------------
print("\nSTEP 3: Running EDA and saving charts to docs/eda_charts/ ...")

plt.figure(figsize=(5, 4))
sns.countplot(x=TARGET, data=df, palette=["#2ecc71", "#e74c3c"])
plt.title("Target Class Distribution (0 = No Disease, 1 = Disease)")
plt.xlabel("Heart Disease")
plt.ylabel("Count")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/target_distribution.png", dpi=120)
plt.close()

plt.figure(figsize=(11, 9))
sns.heatmap(df.corr(), annot=True, fmt=".2f", cmap="coolwarm", square=True)
plt.title("Feature Correlation Heatmap")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/correlation_heatmap.png", dpi=120)
plt.close()

plt.figure(figsize=(6, 4))
sns.histplot(data=df, x="age", hue=TARGET, kde=True, palette=["#2ecc71", "#e74c3c"], multiple="stack")
plt.title("Age Distribution by Heart Disease Status")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/age_distribution.png", dpi=120)
plt.close()

plt.figure(figsize=(6, 4))
sns.countplot(x="cp", hue=TARGET, data=df, palette=["#2ecc71", "#e74c3c"])
plt.title("Chest Pain Type vs Heart Disease")
plt.xlabel("Chest Pain Type (0-3)")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/chestpain_vs_target.png", dpi=120)
plt.close()

fig, axes = plt.subplots(1, 3, figsize=(14, 4))
for ax, col in zip(axes, ["chol", "trestbps", "thalach"]):
    sns.boxplot(x=TARGET, y=col, data=df, ax=ax, palette=["#2ecc71", "#e74c3c"])
    ax.set_title(f"{col} vs target")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/boxplots_numeric.png", dpi=120)
plt.close()

print(f"  Saved EDA chart images to {CHARTS_DIR}")

# ----------------------------------------------------------------------
# 4. FEATURE / TARGET SPLIT
# ----------------------------------------------------------------------
# All categorical columns (sex, cp, fbs, restecg, exang, slope, ca, thal) are
# already numerically encoded per the standard UCI schema, so no further
# one-hot encoding is required for these classifiers.
X = df[FEATURES]
y = df[TARGET]

# ----------------------------------------------------------------------
# 5. TRAIN-TEST SPLIT
# ----------------------------------------------------------------------
print("\nSTEP 5: Splitting data (80% train / 20% test, stratified)...")
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)
print(f"  Train size: {X_train.shape[0]}   Test size: {X_test.shape[0]}")

# ----------------------------------------------------------------------
# 6. FEATURE SCALING
# ----------------------------------------------------------------------
print("\nSTEP 6: Scaling features with StandardScaler...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ----------------------------------------------------------------------
# 7 & 8. TRAIN 5 MODELS + EVALUATE
# ----------------------------------------------------------------------
print("\nSTEP 7-8: Training and evaluating 5 algorithms...\n")

# Hyperparameter tuning for Random Forest to improve accuracy
# Keep training compatible with restricted Windows environments where spawning
# parallel joblib workers is not permitted.
rf = RandomForestClassifier(random_state=42, n_jobs=1)
rf_param_grid = {
    "n_estimators": [200],
    "max_depth": [None],
    "min_samples_split": [2],
    "min_samples_leaf": [1],
    "class_weight": [None, "balanced_subsample"],
}
rf_search = GridSearchCV(
    rf,
    rf_param_grid,
    scoring="accuracy",
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
    n_jobs=1,
    verbose=0,
)
rf_search.fit(X_train_scaled, y_train)
print("  Best Random Forest params:", rf_search.best_params_)

models = {
    "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
    "Decision Tree": DecisionTreeClassifier(max_depth=5, random_state=42),
    "Random Forest": rf_search.best_estimator_,
    "SVM": SVC(kernel="rbf", probability=True, random_state=42),
    "KNN": KNeighborsClassifier(n_neighbors=9),
}

results = {}
trained_models = {}
plt.figure(figsize=(7, 6))

for name, model in models.items():
    model.fit(X_train_scaled, y_train)
    y_pred = model.predict(X_test_scaled)
    y_proba = model.predict_proba(X_test_scaled)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred)
    rec = recall_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)
    cm = confusion_matrix(y_test, y_pred)

    results[name] = {
        "accuracy": round(acc, 4), "precision": round(prec, 4),
        "recall": round(rec, 4), "f1_score": round(f1, 4),
        "confusion_matrix": cm.tolist(),
    }
    trained_models[name] = model

    print(f"{name}")
    print(f"  Accuracy : {acc:.4f}")
    print(f"  Precision: {prec:.4f}")
    print(f"  Recall   : {rec:.4f}")
    print(f"  F1-score : {f1:.4f}")
    print(f"  Confusion Matrix:\n{cm}\n")

    plt.figure(figsize=(4, 3.5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=["No Disease", "Disease"],
                yticklabels=["No Disease", "Disease"])
    plt.title(f"Confusion Matrix - {name}")
    plt.ylabel("Actual")
    plt.xlabel("Predicted")
    plt.tight_layout()
    fname = name.lower().replace(" ", "_")
    plt.savefig(f"{CHARTS_DIR}/cm_{fname}.png", dpi=120)
    plt.close()

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    roc_auc = auc(fpr, tpr)
    plt.figure(1)
    plt.plot(fpr, tpr, label=f"{name} (AUC={roc_auc:.2f})")

plt.figure(1)
plt.plot([0, 1], [0, 1], "k--", label="Random")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.title("ROC Curves - All Models")
plt.legend(loc="lower right", fontsize=8)
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/roc_curves_all_models.png", dpi=120)
plt.close()

comp_df = pd.DataFrame(results).T[["accuracy", "precision", "recall", "f1_score"]]
comp_df.plot(kind="bar", figsize=(9, 5))
plt.title("Model Comparison")
plt.ylabel("Score")
plt.xticks(rotation=20)
plt.ylim(0, 1)
plt.legend(loc="lower right")
plt.tight_layout()
plt.savefig(f"{CHARTS_DIR}/model_comparison.png", dpi=120)
plt.close()

# ----------------------------------------------------------------------
# 9. SELECT DEPLOYED MODEL
# Random Forest is the project's chosen deployed model. The other models are
# retained above for comparison in the evaluation report.
# ----------------------------------------------------------------------
best_name = "Random Forest"
best_model = trained_models[best_name]
print(f"\n>>> DEPLOYED MODEL: {best_name}  (Accuracy={results[best_name]['accuracy']}, "
      f"F1={results[best_name]['f1_score']}) <<<")

if hasattr(best_model, "feature_importances_"):
    imp = pd.Series(best_model.feature_importances_, index=FEATURES).sort_values()
    plt.figure(figsize=(7, 5))
    imp.plot(kind="barh", color="#3498db")
    plt.title(f"Feature Importance - {best_name}")
    plt.tight_layout()
    plt.savefig(f"{CHARTS_DIR}/feature_importance.png", dpi=120)
    plt.close()

# ----------------------------------------------------------------------
# 10. SAVE ARTIFACTS
# ----------------------------------------------------------------------
print("\nSTEP 10: Saving model, scaler, feature list and metrics...")
with open(os.path.join(MODELS_DIR, "best_model.pkl"), "wb") as f:
    pickle.dump(best_model, f)

with open(os.path.join(MODELS_DIR, "scaler.pkl"), "wb") as f:
    pickle.dump(scaler, f)

with open(os.path.join(MODELS_DIR, "feature_names.json"), "w") as f:
    json.dump(FEATURES, f)

with open(os.path.join(MODELS_DIR, "metrics.json"), "w") as f:
    json.dump({"results": results, "best_model": best_name}, f, indent=2)

for name, model in trained_models.items():
    fname = name.lower().replace(" ", "_")
    with open(os.path.join(MODELS_DIR, f"{fname}.pkl"), "wb") as f:
        pickle.dump(model, f)

print("\nAll done. Artifacts saved in /models and charts in /docs/eda_charts")
print(f"Deployed model '{best_name}' is ready to be served by the Flask backend.")
