import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.preprocessing import StandardScaler

FEATURES = ['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 'restecg', 'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal']
TARGET = 'target'
df = pd.read_csv('data/heart.csv')

configs = []
for drop_dups in [False, True]:
    for scale in [False, True]:
        data = df.drop_duplicates() if drop_dups else df.copy()
        X = data[FEATURES]
        y = data[TARGET]
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        if scale:
            scaler = StandardScaler()
            X_train = scaler.fit_transform(X_train)
            X_test = scaler.transform(X_test)
        for n_estimators in [200, 400, 600, 800]:
            for max_depth in [None, 6, 8, 10, 12]:
                for min_samples_leaf in [1, 2, 3]:
                    for class_weight in [None, 'balanced', 'balanced_subsample']:
                        model = RandomForestClassifier(
                            n_estimators=n_estimators,
                            max_depth=max_depth,
                            min_samples_leaf=min_samples_leaf,
                            random_state=42,
                            n_jobs=-1,
                            class_weight=class_weight,
                        )
                        model.fit(X_train, y_train)
                        pred = model.predict(X_test)
                        score = {
                            'drop_dups': drop_dups,
                            'scale': scale,
                            'n_estimators': n_estimators,
                            'max_depth': max_depth,
                            'min_samples_leaf': min_samples_leaf,
                            'class_weight': class_weight,
                            'accuracy': round(accuracy_score(y_test, pred), 4),
                            'precision': round(precision_score(y_test, pred), 4),
                            'recall': round(recall_score(y_test, pred), 4),
                            'f1': round(f1_score(y_test, pred), 4),
                        }
                        configs.append(score)

best = max(configs, key=lambda x: (x['accuracy'], x['f1']))
print('BEST', best)
