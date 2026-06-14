# Temperature-Based Fan Speed Controller

Embedded systems project for an ATmega32 running at 16 MHz, with an optional
Python AI module for medical temperature classification.

## Overview

This project controls a DC fan based on temperature measured from an LM35 sensor.
It uses ADC sampling, Timer0 PWM motor control, Timer1 periodic sampling, an LCD
status display, and an INT0 emergency overheat interrupt.

## Files

- `Embeded.pdsprj` - Proteus simulation project.
- `Embeded11.txt` - AVR C source code for the controller.
- `uart_ai_additions.c` - UART additions for connecting the MCU to the AI module.
- `serial_bridge.py` - Serial bridge between the MCU/Proteus COMPIM and Python.
- `train.py` - Model training script.
- `demo.py` - Local live demo for the trained model.
- `best_model.pkl`, `rf_model.pkl`, `svm_model.pkl`, `scaler.pkl` - Trained model artifacts.

## Hardware Connections

- LM35 VOUT -> PA0 / ADC0
- LCD RS -> PD0
- LCD EN -> PD1
- LCD D4-D7 -> PC4-PC7
- L293D ENA -> PB3 / OC0
- L293D IN1 -> PB2
- L293D IN2 -> PB1
- Emergency button -> PD2 / INT0

## Main Features

- Automatic fan speed control based on temperature thresholds.
- Emergency overheat alert using external interrupt INT0.
- PWM motor speed control using Timer0.
- Periodic temperature sampling using Timer1.
- LCD display for temperature and fan state.
- Optional UART-connected AI diagnosis workflow.

## Python AI Demo

Install the required Python packages, then run:

```bash
python demo.py
```

The demo accepts temperature readings and predicts the patient temperature state
using the trained model artifacts in this repository.
