<div align="center">

<img src="assets/isl-hero-bg.jpg" alt="Indian Sign Language Translation System Banner" width="100%" />

# AI Indian Sign Language (ISL) Translation System

**Real-time dual-hand Indian Sign Language alphabet recognition powered by MediaPipe, Deep/Machine Learning, NLP auto-correction, and Indian English speech synthesis.**

![Python](https://img.shields.io/badge/Python-3.9%20--%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Dual--Hand%20Tracking-0097A7?style=for-the-badge&logo=google&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-MLP%20Classifier-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Studio-000000?style=for-the-badge&logo=flask&logoColor=white)
![Accuracy](https://img.shields.io/badge/Test%20Accuracy-99.71%25-10B981?style=for-the-badge)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Model Performance](#model-performance)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Controls & Settings](#controls--settings)
- [Future Enhancements](#future-enhancements)
- [Author](#author)

---

## Overview

The **AI Indian Sign Language (ISL) Translation System** bridges the communication gap between the Deaf/Hard-of-Hearing community and non-signers by translating **all 26 English alphabet signs (A–Z) in Indian Sign Language** into live text and spoken audio.

Unlike single-hand ASL translators, ISL includes **both one-hand and two-hand gestures** (20 two-hand + 6 one-hand signs). This system uses **42-point dual-hand 3D landmark tracking** (126 normalized features) to accurately classify every gesture in real time — through both a **modern browser-based Web Studio** and a **native OpenCV desktop application**.

---

## Key Features

- **Dual-Hand Real-Time Recognition** — Tracks up to 2 hands simultaneously using MediaPipe (21 landmarks × 3 coordinates per hand = **126 normalized features**), supporting both one-hand and two-hand ISL alphabet signs (`A`–`Z`).
- **High-Accuracy ML/DL Pipeline** — Trained MLP Neural Network (`256 → 128`) achieving **99.71% test accuracy** on 1,051 test samples, with optional **1-D CNN (TensorFlow/Keras)** support in `train_model.py`.
- **Modern Web Studio (`server.py` + `frontend/`)** — Clean browser interface featuring:
  - Live webcam feed with landmark overlay and sign hold-progress feedback
  - **Bilingual UI toggle (`EN / हिं`)** for English and Hindi interface labels
  - **Dark / Light theme** toggle
  - Configurable hold-time slider, auto-space, and live confidence readout
  - Built-in reference guide with example photos (`assets/letters/A.jpg`–`Z.jpg`)
- **Desktop Application (`app.py`)** — Standalone OpenCV GUI with frame smoothing, side reference panel, and offline speech support.
- **Smart NLP Word Formation** — Real-time prefix word suggestions, fuzzy spelling autocorrection, and sentence formatting — including both English and Indian greetings/words (e.g., `NAMASTE`, `NAMASKAR`, `DHANYAWAD`, `SHUKRIYA`, `INDIA`, `BHARAT`).
- **Text-to-Speech Output** — Browser Indian English (`en-IN`) voice synthesis in the Web Studio and `pyttsx3` offline speech engine for desktop usage.
- **End-to-End Training Toolkit** — Includes scripts to test your camera (`camera_test.py`), collect custom webcam samples (`collect_data.py`), and retrain/evaluate models with auto-generated confusion matrix and classification reports (`train_model.py`).

---

## System Architecture

```mermaid
flowchart LR
    A["Webcam Input<br/>(Browser / OpenCV)"] --> B["MediaPipe Hands<br/>(Max 2 Hands, 42 Points)"]
    B --> C["Feature Extraction<br/>(Wrist-Relative & Scale-Normalized<br/>126 Features)"]
    C --> D["Classifier<br/>(MLP / Optional 1-D CNN)"]
    D --> E["Temporal Smoothing<br/>& Hold Timer"]
    E --> F["NLP Layer<br/>(Suggestions & Autocorrect)"]
    F --> G["Live Text Display<br/>(Web / Desktop UI)"]
    F --> H["Text-to-Speech<br/>(en-IN Voice / pyttsx3)"]
```

---

## Project Structure

```text
indian-Sign-Language-Translation-System/
├── assets/
│   ├── isl-hero-bg.jpg           # Hero / banner visual
│   └── letters/                  # ISL reference alphabet charts (A.jpg – Z.jpg)
├── dataset/
│   └── sign_data.csv             # 5,255 labeled dual-hand landmark samples (126 features + label)
├── frontend/
│   ├── index.html                # Web Studio UI (Home, Translate, About views)
│   ├── style.css                 # Responsive styling with Dark / Light themes
│   └── script.js                 # Camera capture, API client, EN/HI i18n, en-IN TTS
├── models/
│   ├── sign_mlp.joblib           # Trained scikit-learn MLP model (99.71% accuracy)
│   ├── meta.json                 # Model metadata and class labels (A–Z)
│   ├── report.txt                # Full precision / recall / F1 classification report
│   └── confusion_matrix.png      # Visual evaluation matrix
├── app.py                        # Standalone OpenCV desktop application
├── camera_test.py                # Quick webcam diagnostic utility
├── collect_data.py               # Interactive webcam dataset collector (A–Z)
├── common.py                     # Shared MediaPipe tracker & 126-feature normalizer
├── nlp.py                        # Word suggestions, fuzzy autocorrect & sentence formatting
├── server.py                     # Flask REST API serving predictions & frontend
├── text_builder.py               # Frame-to-letter stabilization & word builder logic
├── train_model.py                # Model trainer (MLP default / optional Keras 1-D CNN)
├── requirements.txt              # Python dependencies
└── .gitignore                    # Excludes venv, cache, and local artifacts
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Language** | Python 3.9 – 3.12, HTML5, CSS3, JavaScript |
| **Computer Vision** | OpenCV, MediaPipe Hands (`0.10.14`) |
| **Machine Learning** | scikit-learn (`MLPClassifier`), NumPy, Joblib, TensorFlow/Keras *(optional 1-D CNN)* |
| **Backend** | Flask (threaded REST API) |
| **Frontend** | Vanilla JS, Responsive CSS (Dark/Light themes, EN/हिं toggle) |
| **NLP & Speech** | Custom prefix/fuzzy word model (`difflib`), Web Speech API (`en-IN`), `pyttsx3` |

---

## Model Performance

The included model (`models/sign_mlp.joblib`) is trained on **`dataset/sign_data.csv`** (**5,255 rows** across 26 ISL alphabet classes `A`–`Z`) with an **80 / 20 stratified train-test split** and **3× landmark data augmentation** (random small rotation, scaling, and Gaussian jitter while preserving absent second hands as zeros).

| Metric | Value |
| :--- | :--- |
| **Architecture** | MLP Neural Network — Hidden layers `(256, 128)`, Early Stopping |
| **Input Features** | 126 (2 hands × 21 landmarks × 3 coordinates, normalized) |
| **Classes** | 26 ISL Alphabet Letters (`A`–`Z`) |
| **Test Samples** | 1,051 |
| **Test Accuracy** | **99.71%** |
| **Macro Avg F1-Score** | **1.00** |
| **Weighted Avg F1-Score** | **1.00** |

> Full per-class precision, recall, and F1 scores are available in [`models/report.txt`](models/report.txt).

<div align="center">
  <img src="models/confusion_matrix.png" alt="ISL Model Confusion Matrix" width="600" />
</div>

---

## Getting Started

### Prerequisites

- **Python 3.9 – 3.12** *(Python 3.9–3.11 recommended for `mediapipe==0.10.14`)*
- A working **webcam**
- Modern browser (Chrome / Edge recommended for webcam & `en-IN` Web Speech API)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/heermistry2402/indian-Sign-Language-Translation-System.git
cd indian-Sign-Language-Translation-System

# 2. Create and activate a virtual environment
python -m venv venv
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# On macOS / Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# (Optional) Install TensorFlow to enable 1-D CNN training
pip install tensorflow
```

---

## Usage

### 1. Run the Web Studio *(Recommended)*

```bash
python server.py
```

Open your browser and go to:

```text
http://127.0.0.1:5000
```

Click **Start translating**, allow webcam access, and hold an ISL letter sign to build words and hear them spoken aloud.

### 2. Run the Desktop OpenCV App

```bash
python app.py
```

| Key | Action |
| :--- | :--- |
| `SPACE` | Add the currently detected letter |
| `BACKSPACE` | Delete the last letter |
| `C` | Clear text |
| `S` | Speak text |
| `Q` / `ESC` | Quit application |

### 3. Test Camera Connectivity

```bash
python camera_test.py
```

### 4. Collect Custom Dataset Samples *(Optional)*

```bash
# Collect ~200 samples per letter
python collect_data.py

# Re-record a specific letter (e.g., K)
python collect_data.py --clear K
```

- Press `A`–`Z` to select a letter, match the reference photo on screen, and press `SPACE` to start/stop recording.
- Vary distance, angle, and lighting for stronger real-world accuracy.

### 5. Retrain the Model *(Optional)*

```bash
# Auto-selects CNN if TensorFlow is installed, otherwise MLP
python train_model.py

# Force a specific model type
python train_model.py --model mlp
python train_model.py --model cnn --epochs 60
```

Training automatically updates `models/meta.json`, `models/report.txt`, the saved model file, and `models/confusion_matrix.png` (when `matplotlib` is installed).

---

## API Reference

The Flask backend (`server.py`) exposes the following endpoints:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/frame` | Accepts a webcam frame, detects hand landmarks, classifies the ISL letter, and returns prediction, confidence, progress, suggestions, and current text. |
| `GET` | `/api/state` | Returns the current translation state and settings. |
| `POST` | `/api/action` | Performs text/setting actions: `space`, `backspace`, `clear`, `suggest`, `autocorrect`, `settings`. |
| `GET` | `/api/info` | Returns model type, number of classes, test accuracy, hold time, confidence threshold, and confusion matrix availability. |
| `GET` | `/api/confusion-matrix` | Serves `models/confusion_matrix.png`. |

---

## Controls & Settings

Default Web Studio parameters in `server.py`:

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `CONFIDENCE_THRESHOLD` | `0.68` | Minimum prediction confidence required to register a frame |
| `HOLD_TIME` | `1.2 s` | Time a sign must be held to append a letter (adjustable `0.5 s` – `3.0 s` in UI) |
| `AUTO_SPACE_TIME` | `2.2 s` | Idle duration without hands before automatically inserting a space |
| `autocorrect` | `True` | Automatically corrects misspelled words on space/completion |

---

## Future Enhancements

- [ ] Word-level & dynamic phrase recognition (LSTM / Transformer on landmark sequences)
- [ ] Digits (`0`–`9`) and common ISL conversational signs
- [ ] Multi-language speech output (Hindi & regional Indian languages)
- [ ] Live deployment guide (Docker / cloud GPU or ONNX client-side inference via browser)
- [ ] Mobile-friendly PWA support

---

## Author

**Heer Mistry** — [@heermistry2402](https://github.com/heermistry2402)

> Built to make communication more inclusive and accessible through AI and Computer Vision.
> If you find this project helpful, feel free to star the repository!
