import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import joblib

# =========================
# LOAD DATASET
# =========================

df = pd.read_csv("dataset.csv")

# Example columns:
# wpm, accuracy, dwell, flight, label

X = df[["wpm", "accuracy", "dwell", "flight"]]
y = df["label"]  # 1 = legit, 0 = intruder

# =========================
# TRAIN MODEL
# =========================

model = RandomForestClassifier(n_estimators=100)
model.fit(X, y)

# =========================
# SAVE MODEL
# =========================

joblib.dump(model, "model.pkl")

print("Model trained and saved!")