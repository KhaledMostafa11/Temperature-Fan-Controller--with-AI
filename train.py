"""
============================================================
 Medical Temperature AI - Data Generation + Model Training
 Course : SBES162 - Embedded Systems in Medical Equipment
 Models : SVM + Random Forest
============================================================

Features used per sample:
  - current temperature (°C)
  - temperature trend    (-1 falling, 0 stable, +1 rising)
  - moving average       (last 5 readings)
  - variance             (stability measure)

Labels:
  0 = Normal      (< 37.0°C, stable)
  1 = Monitor     (37.0 - 37.9°C or rising fast)
  2 = Fever       (38.0 - 38.9°C)
  3 = High Fever  (>= 39.0°C or rapid rise)
"""

import numpy as np
import pandas as pd
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, accuracy_score
import pickle
import os

np.random.seed(42)

# ── Helper: generate a temperature sequence ──────────────
def make_sequence(base, trend_slope, noise, length=10):
    seq = []
    for i in range(length):
        val = base + trend_slope * i + np.random.normal(0, noise)
        seq.append(round(val, 1))
    return seq

# ── Feature extraction from a window of readings ─────────
def extract_features(readings):
    """
    readings: list of last 5 temperature values (most recent last)
    returns: [current, trend, moving_avg, variance]
    """
    current    = readings[-1]
    moving_avg = np.mean(readings)
    variance   = np.var(readings)

    # Trend: slope of linear fit over last 5 readings
    x     = np.arange(len(readings))
    slope = np.polyfit(x, readings, 1)[0]

    if   slope >  0.15: trend =  1   # rising
    elif slope < -0.15: trend = -1   # falling
    else:               trend =  0   # stable

    return [current, trend, moving_avg, variance]

# ── Generate dataset ──────────────────────────────────────
X = []
y = []

# Class 0: Normal (temp 35.5 - 36.9, stable)
for _ in range(300):
    base  = np.random.uniform(35.5, 36.9)
    seq   = make_sequence(base, trend_slope=np.random.uniform(-0.05, 0.05), noise=0.1)
    feats = extract_features(seq[-5:])
    X.append(feats)
    y.append(0)

# Class 1: Monitor (temp 37.0-37.9 OR rising toward fever)
for _ in range(250):
    base  = np.random.uniform(36.5, 37.9)
    seq   = make_sequence(base, trend_slope=np.random.uniform(0.05, 0.2), noise=0.15)
    feats = extract_features(seq[-5:])
    X.append(feats)
    y.append(1)

# Class 2: Fever (temp 38.0 - 38.9)
for _ in range(250):
    base  = np.random.uniform(38.0, 38.9)
    seq   = make_sequence(base, trend_slope=np.random.uniform(-0.1, 0.15), noise=0.2)
    feats = extract_features(seq[-5:])
    X.append(feats)
    y.append(2)

# Class 3: High Fever (>= 39.0 or rapid rise)
for _ in range(200):
    base  = np.random.uniform(39.0, 41.0)
    seq   = make_sequence(base, trend_slope=np.random.uniform(0.0, 0.3), noise=0.2)
    feats = extract_features(seq[-5:])
    X.append(feats)
    y.append(3)

X = np.array(X)
y = np.array(y)

print(f"Dataset: {len(X)} samples, {X.shape[1]} features")
print(f"Class distribution: {np.bincount(y)}")

# ── Train / test split ────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ── Scale features (important for SVM) ───────────────────
scaler  = StandardScaler()
X_train = scaler.fit_transform(X_train)
X_test  = scaler.transform(X_test)

# ════════════════════════════════════════════════════════
#  MODEL 1: SVM
# ════════════════════════════════════════════════════════
print("\n--- SVM ---")
svm_model = SVC(kernel='rbf', C=10, gamma='scale', probability=True)
svm_model.fit(X_train, y_train)
svm_pred  = svm_model.predict(X_test)
svm_acc   = accuracy_score(y_test, svm_pred)
print(f"Accuracy: {svm_acc*100:.1f}%")
print(classification_report(y_test, svm_pred,
      target_names=['Normal','Monitor','Fever','High Fever']))

# ════════════════════════════════════════════════════════
#  MODEL 2: Random Forest
# ════════════════════════════════════════════════════════
print("\n--- Random Forest ---")
rf_model = RandomForestClassifier(n_estimators=100, random_state=42)
rf_model.fit(X_train, y_train)
rf_pred  = rf_model.predict(X_test)
rf_acc   = accuracy_score(y_test, rf_pred)
print(f"Accuracy: {rf_acc*100:.1f}%")
print(classification_report(y_test, rf_pred,
      target_names=['Normal','Monitor','Fever','High Fever']))

# ── Pick the best model ───────────────────────────────────
best_model = svm_model if svm_acc >= rf_acc else rf_model
best_name  = "SVM" if svm_acc >= rf_acc else "RandomForest"
print(f"\nBest model: {best_name} ({max(svm_acc,rf_acc)*100:.1f}% accuracy)")

# ── Save models ───────────────────────────────────────────


with open('./best_model.pkl', 'wb') as f:
    pickle.dump(best_model, f)

with open('./svm_model.pkl', 'wb') as f:
    pickle.dump(svm_model, f)

with open('./rf_model.pkl', 'wb') as f:
    pickle.dump(rf_model, f)

with open('./scaler.pkl', 'wb') as f:
    pickle.dump(scaler, f)

print("Models saved!")

# ── Feature importance (Random Forest) ───────────────────
print("\nFeature importance (Random Forest):")
features = ['Current Temp', 'Trend', 'Moving Avg', 'Variance']
for name, imp in zip(features, rf_model.feature_importances_):
    bar = '█' * int(imp * 40)
    print(f"  {name:15s}: {imp:.3f}  {bar}")

# ── Quick prediction demo ─────────────────────────────────
print("\n--- Live prediction demo ---")
labels = ['NORMAL', 'MONITOR', 'FEVER', 'HIGH FEVER']

test_cases = [
    ([36.5, 36.6, 36.5, 36.4, 36.6], "Healthy person"),
    ([37.0, 37.2, 37.4, 37.6, 37.8], "Rising toward fever"),
    ([38.2, 38.3, 38.1, 38.4, 38.2], "Fever"),
    ([39.5, 39.8, 40.0, 40.2, 40.1], "High fever"),
]

for readings, description in test_cases:
    feats = extract_features(readings)
    feats_scaled = scaler.transform([feats])
    pred  = best_model.predict(feats_scaled)[0]
    proba = best_model.predict_proba(feats_scaled)[0]
    print(f"  {description:25s} → {labels[pred]:12s} "
          f"(confidence: {max(proba)*100:.0f}%)")