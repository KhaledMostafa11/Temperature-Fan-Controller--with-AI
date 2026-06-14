"""
============================================================
 Medical Temperature AI - Live Demo
 Course : SBES162 - Embedded Systems in Medical Equipment
 Model  : SVM (88.5% accuracy)
============================================================
 Run this to demonstrate the AI module live.
 Simulates what the ATmega32 would send via UART.
============================================================
"""

import pickle
import numpy as np
from collections import deque

# ── Load trained model ────────────────────────────────────
model  = pickle.load(open('best_model.pkl', 'rb'))
scaler = pickle.load(open('scaler.pkl',     'rb'))

LABELS = {
    0: ('NORMAL',     '✓ Patient temperature is normal'),
    1: ('MONITOR',    '⚠ Temperature rising - monitor closely'),
    2: ('FEVER',      '! Fever detected - action required'),
    3: ('HIGH FEVER', '!! CRITICAL - Immediate intervention needed'),
}

# Keep last 5 readings for moving average (like ATmega does)
history = deque([36.5] * 5, maxlen=5)

def extract_features(readings):
    current    = readings[-1]
    moving_avg = np.mean(readings)
    variance   = np.var(readings)
    x          = np.arange(len(readings))
    slope      = np.polyfit(x, readings, 1)[0]
    if   slope >  0.15: trend =  1
    elif slope < -0.15: trend = -1
    else:               trend =  0
    return [current, trend, moving_avg, variance]

def predict(temp):
    history.append(temp)
    feats        = extract_features(list(history))
    feats_scaled = scaler.transform([feats])
    pred         = model.predict(feats_scaled)[0]
    proba        = model.predict_proba(feats_scaled)[0]
    confidence   = int(max(proba) * 100)
    return pred, confidence, np.mean(history)

# ── Banner ────────────────────────────────────────────────
print("=" * 55)
print("  Medical Temperature AI Monitor")
print("  SVM Model | 88.5% Accuracy | SBES162 Project")
print("=" * 55)
print("  Type a temperature (e.g. 38.5) and press Enter")
print("  Type 'demo' for automatic demonstration")
print("  Type 'quit' to exit")
print("=" * 55)

while True:
    try:
        user_input = input("\n  Enter temperature (°C): ").strip().lower()

        if user_input == 'quit':
            print("\n  Session ended.")
            break

        elif user_input == 'demo':
            print("\n  Running automatic demo sequence...")
            print("  " + "-" * 50)
            demo_cases = [
                (36.5, "Normal healthy adult"),
                (36.8, "Normal healthy adult"),
                (37.1, "Slightly elevated"),
                (37.5, "Rising temperature"),
                (37.9, "Approaching fever"),
                (38.3, "Fever confirmed"),
                (38.8, "Fever increasing"),
                (39.5, "High fever"),
                (40.2, "Critical high fever"),
                (38.0, "Temperature dropping"),
                (37.2, "Recovering"),
                (36.6, "Back to normal"),
            ]
            history.clear()
            history.extend([36.5] * 5)

            for temp, desc in demo_cases:
                pred, conf, avg = predict(temp)
                label, message  = LABELS[pred]
                print(f"\n  Input : {temp}°C  ({desc})")
                print(f"  Avg   : {avg:.1f}°C")
                print(f"  AI    : {label} ({conf}% confidence)")
                print(f"  LCD   : {message}")

            print("\n  " + "-" * 50)
            print("  Demo complete!")
            history.clear()
            history.extend([36.5] * 5)

        else:
            temp = float(user_input)

            if temp < 30 or temp > 45:
                print("  Please enter a temperature between 30 and 45°C")
                continue

            pred, conf, avg = predict(temp)
            label, message  = LABELS[pred]

            print("\n  " + "─" * 40)
            print(f"  Current temp : {temp}°C")
            print(f"  Moving avg   : {avg:.1f}°C")
            print(f"  AI diagnosis : {label}")
            print(f"  Confidence   : {conf}%")
            print(f"  Action       : {message}")
            print("  " + "─" * 40)

            # Show what LCD would display
            print(f"\n  LCD Line 1: Temp:{temp:5.1f} C")
            print(f"  LCD Line 2: AI: {label:<12}")

    except ValueError:
        print("  Invalid input. Please enter a number like 37.5")
    except KeyboardInterrupt:
        print("\n\n  Session ended.")
        break
