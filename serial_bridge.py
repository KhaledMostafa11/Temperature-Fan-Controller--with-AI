"""
============================================================
 Medical Temperature AI - Serial Bridge
 Course : SBES162 - Embedded Systems in Medical Equipment
============================================================
 Run this on your PC while Proteus simulation is running.
 ATmega32 sends temperature via UART → this script
 runs the SVM model → sends prediction back to ATmega.

 Protocol:
   ATmega → PC  : "T:27.3\n"  (temperature)
   PC → ATmega  : "0\n"       (0=Normal 1=Monitor 2=Fever 3=HighFever)
============================================================
"""

import serial
import pickle
import numpy as np
from collections import deque
import time

# ── Load trained models ───────────────────────────────────
with open('best_model.pkl', 'rb') as f:
    model = pickle.load(f)

with open('scaler.pkl', 'rb') as f:
    scaler = pickle.load(f)

LABELS = ['NORMAL', 'MONITOR', 'FEVER ', 'HI-FVR']

# ── Feature extraction ────────────────────────────────────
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

# ── Main serial loop ──────────────────────────────────────
PORT     = 'COM3'    # change to your Proteus virtual COM port
BAUDRATE = 9600

print(f"Connecting to {PORT} at {BAUDRATE} baud...")
print("Waiting for temperature data from ATmega32...\n")

# Keep last 5 readings for moving average
history = deque([36.5] * 5, maxlen=5)

try:
    ser = serial.Serial(PORT, BAUDRATE, timeout=2)
    time.sleep(2)   # wait for connection

    while True:
        line = ser.readline().decode('utf-8').strip()

        if line.startswith('T:'):
            try:
                temp = float(line[2:])
                history.append(temp)

                # Extract features and predict
                feats        = extract_features(list(history))
                feats_scaled = scaler.transform([feats])
                pred         = model.predict(feats_scaled)[0]
                proba        = model.predict_proba(feats_scaled)[0]
                confidence   = int(max(proba) * 100)

                # Send prediction back to ATmega
                ser.write(f"{pred}\n".encode())

                # Log to console
                print(f"Temp: {temp:5.1f}°C  |  "
                      f"Avg: {np.mean(history):5.1f}°C  |  "
                      f"AI: {LABELS[pred]}  |  "
                      f"Confidence: {confidence}%")

            except ValueError:
                pass

except serial.SerialException as e:
    print(f"Serial error: {e}")
    print("Make sure Proteus COMPIM port matches PORT variable!")

except KeyboardInterrupt:
    print("\nStopped by user.")
    ser.close()
