"""
generate_dataset.py
--------------------
Generates a synthetic heart-disease dataset that follows the EXACT column
structure, value ranges and encodings of the well-known UCI / Cleveland
Heart Disease dataset (303 rows, 13 features + target) that is used in
almost every heart-disease-prediction tutorial/project.

WHY A GENERATED FILE?
This sandbox has no internet access to archive.ics.uci.edu / Kaggle / GitHub,
so the real file cannot be downloaded here. This script builds a dataset with
the same schema and realistic, medically-informed correlations (e.g. higher
age + high cholesterol + low max-heart-rate + exercise angina => higher risk)
so every downstream step (EDA, training, Flask app) works end-to-end exactly
as it would with the real file.

TO USE THE REAL DATASET INSTEAD (recommended for your final submission):
1. Download from Kaggle: https://www.kaggle.com/datasets/redwankarimsony/heart-disease-data
   or UCI: https://archive.ics.uci.edu/dataset/45/heart+disease
2. Save it as data/heart.csv with these exact 14 columns (see README dataset
   section for descriptions):
   age,sex,cp,trestbps,chol,fbs,restecg,thalach,exang,oldpeak,slope,ca,thal,target
3. Re-run ml/train_model.py — no other code changes needed.
"""

import numpy as np
import pandas as pd

np.random.seed(42)
N = 1000  # number of synthetic patients (UCI original has 303; we use more for a more robust model)

age = np.random.randint(29, 78, N)
sex = np.random.binomial(1, 0.68, N)  # dataset is ~68% male, matches UCI skew

# chest pain type: 0 typical angina,1 atypical,2 non-anginal,3 asymptomatic
cp = np.random.choice([0, 1, 2, 3], N, p=[0.47, 0.16, 0.28, 0.09])

trestbps = np.clip(np.random.normal(131, 17, N), 94, 200).astype(int)
chol = np.clip(np.random.normal(246, 51, N), 126, 564).astype(int)
fbs = np.random.binomial(1, 0.15, N)
restecg = np.random.choice([0, 1, 2], N, p=[0.50, 0.48, 0.02])
thalach = np.clip(np.random.normal(149, 23, N) - (age - 50) * 0.4, 71, 202).astype(int)
exang = np.random.binomial(1, 0.33, N)
oldpeak = np.clip(np.random.exponential(1.0, N), 0, 6.2).round(1)
slope = np.random.choice([0, 1, 2], N, p=[0.07, 0.46, 0.47])
ca = np.random.choice([0, 1, 2, 3, 4], N, p=[0.58, 0.22, 0.12, 0.06, 0.02])
thal = np.random.choice([0, 1, 2, 3], N, p=[0.02, 0.06, 0.55, 0.37])

# ---- build a risk score from known clinical risk factors, then convert to a
# probability of heart disease using a logistic function; this creates
# realistic, learnable relationships between features and the target ----
risk_score = (
    0.035 * (age - 50)
    + 0.9 * sex
    + 0.55 * (cp == 0).astype(int) * -1  # typical angina alone is less predictive than "asymptomatic"
    + 0.5 * (cp == 3).astype(int)
    + 0.015 * (trestbps - 130)
    + 0.006 * (chol - 240)
    + 0.3 * fbs
    - 0.02 * (thalach - 150)
    + 0.9 * exang
    + 0.45 * oldpeak
    + 0.5 * (slope == 0).astype(int)
    + 0.4 * ca
    + 0.5 * (thal == 3).astype(int)
    + np.random.normal(0, 1.1, N)  # noise so it isn't perfectly separable
    - 2.55  # intercept, calibrated so the class balance resembles the real UCI dataset (~55%/45%)
)
prob = 1 / (1 + np.exp(-risk_score))
target = np.random.binomial(1, prob)

df = pd.DataFrame({
    "age": age, "sex": sex, "cp": cp, "trestbps": trestbps, "chol": chol,
    "fbs": fbs, "restecg": restecg, "thalach": thalach, "exang": exang,
    "oldpeak": oldpeak, "slope": slope, "ca": ca, "thal": thal, "target": target
})

# introduce a few realistic missing values (like the real UCI data has in 'ca' and 'thal')
for col, frac in [("ca", 0.015), ("thal", 0.01)]:
    idx = df.sample(frac=frac, random_state=1).index
    df.loc[idx, col] = np.nan

df.to_csv("data/heart.csv", index=False)
print(f"Generated data/heart.csv with {len(df)} rows and target balance:\n{df['target'].value_counts(normalize=True)}")
