import os
import json
import time
import threading
from collections import deque
from difflib import get_close_matches

import cv2
import numpy as np
import joblib
from flask import Flask, jsonify, request, send_from_directory

from common import (
    MODEL_DIR,
    HandTracker,
    hands_to_features
)

# =========================================================
# PATHS
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

MODEL_PATH = os.path.join(MODEL_DIR, "sign_mlp.joblib")
META_PATH = os.path.join(MODEL_DIR, "meta.json")
REPORT_PATH = os.path.join(MODEL_DIR, "report.txt")


# =========================================================
# FLASK
# =========================================================

app = Flask(
    __name__,
    static_folder=FRONTEND_DIR,
    static_url_path=""
)


# =========================================================
# LOAD MODEL
# =========================================================

print("Loading AI model...")

model = joblib.load(MODEL_PATH)

with open(META_PATH, "r", encoding="utf-8") as f:
    meta = json.load(f)

CLASSES = meta.get("classes", list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))

print("Model loaded successfully.")
print("Classes:", CLASSES)


# =========================================================
# MEDIA PIPE
# =========================================================

tracker = HandTracker()


# =========================================================
# SETTINGS
# =========================================================

CONFIDENCE_THRESHOLD = 0.68
HOLD_TIME = 1.2
AUTO_SPACE_TIME = 2.2


# =========================================================
# TRANSLATION STATE
# =========================================================

state = {
    "raw": [],
    "text": "",
    "autocorrect": True,
    "hold_time": HOLD_TIME,

    "last_sign": None,
    "stable_sign": None,
    "last_added_sign": None,
    "sign_start": 0,

    "last_hand_time": time.time(),
    "last_added_time": 0,
    "last_confident_time": 0,

    "needs_space": False,
    "auto_spaced": False,

    "confidence": 0.0,
    "progress": 0.0,
}

prediction_history = deque(maxlen=6)
state_lock = threading.Lock()
state_version = 0


# =========================================================
# SIMPLE WORD LIST
# =========================================================

WORDS = [
    "HELLO",
    "HI",
    "NAMASTE",
    "NAMASKAR",
    "DHANYAWAD",
    "SHUKRIYA",
    "INDIA",
    "BHARAT",
    "HOW",
    "ARE",
    "YOU",
    "GOOD",
    "BAD",
    "YES",
    "NO",
    "THANK",
    "THANKS",
    "WELCOME",
    "PLEASE",
    "SORRY",
    "HELP",
    "STOP",
    "START",
    "HOME",
    "SCHOOL",
    "COLLEGE",
    "TEACHER",
    "STUDENT",
    "FRIEND",
    "DOST",
    "FAMILY",
    "MOTHER",
    "FATHER",
    "BROTHER",
    "SISTER",
    "WATER",
    "PAANI",
    "FOOD",
    "BOOK",
    "NAME",
    "WHAT",
    "WHERE",
    "WHEN",
    "WHY",
    "LOVE",
    "HAPPY",
    "SAD",
]


# =========================================================
# HELPERS
# =========================================================

def current_word():

    text = state["text"]

    if not text:
        return ""

    return text.split(" ")[-1].upper()


def suggestions():

    word = current_word()

    if not word:
        return []

    matches = get_close_matches(
        word,
        WORDS,
        n=3,
        cutoff=0.35
    )

    return matches


def fix_word(word):

    if not state["autocorrect"]:
        return word

    if not word:
        return word

    matches = get_close_matches(
        word.upper(),
        WORDS,
        n=1,
        cutoff=0.65
    )

    if matches:
        return matches[0]

    return word


def build_response():

    return {
        "text": state["text"],
        "sentence": state["text"],
        "raw": state["raw"],
        "suggestions": suggestions(),
        "autocorrect": state["autocorrect"],
        "hold_time": state["hold_time"],
    }


def add_letter(letter):

    if not letter:
        return

    state["text"] += letter
    state["raw"] = list(state["text"])
    state["needs_space"] = True
    state["auto_spaced"] = False
    state["last_added_sign"] = letter


def finish_word(auto=False):

    if not state["text"]:
        state["needs_space"] = False
        state["auto_spaced"] = False
        return

    parts = state["text"].split(" ")

    if parts:

        last = parts[-1]

        if last:

            corrected = fix_word(last)

            parts[-1] = corrected

    state["text"] = " ".join(parts).strip()

    if state["text"]:
        state["text"] += " "

    state["raw"] = list(state["text"])
    state["needs_space"] = False
    state["auto_spaced"] = auto
    state["last_added_sign"] = None


# =========================================================
# CAMERA FRAME API
# =========================================================

@app.route("/api/frame", methods=["POST"])
def process_frame():

    global prediction_history

    try:

        data = request.get_data()

        if not data:
            return jsonify({
                "error": "No image received"
            }), 400

        image_array = np.frombuffer(
            data,
            dtype=np.uint8
        )

        frame = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        if frame is None:

            return jsonify({
                "error": "Invalid image"
            }), 400

        with state_lock:
            frame_version = state_version

        # -------------------------------------------------
        # MediaPipe
        # -------------------------------------------------

        hands = tracker.process(frame)

        hand_points = []

        for hand in hands:

            points = []

            for landmark in hand.landmark:

                points.append([
                    float(landmark.x),
                    float(landmark.y)
                ])

            hand_points.append(points)

        # -------------------------------------------------
        # No hand
        # -------------------------------------------------

        if not hands:

            with state_lock:
                if state_version == frame_version:
                    prediction_history.clear()

                    state["stable_sign"] = None
                    state["last_sign"] = None
                    state["last_added_sign"] = None
                    state["progress"] = 0.0

                    # Auto space once after a word is signed and hand leaves
                    if (
                        state["text"]
                        and state["needs_space"]
                        and AUTO_SPACE_TIME > 0
                        and time.time() - state["last_hand_time"] > AUTO_SPACE_TIME
                        and not state["text"].endswith(" ")
                    ):

                        finish_word(auto=True)

                return jsonify({
                    "hand": False,
                    "sign": None,
                    "confidence": 0,
                    "progress": 0,
                    "hands": [],
                    "top3": [],
                    **build_response()
                })

        # -------------------------------------------------
        # Hand found
        # -------------------------------------------------

        now = time.time()

        features = hands_to_features(
            hands,
            frame.shape[1] / frame.shape[0]
        )

        if features is None:

            with state_lock:
                if state_version == frame_version:
                    state["last_hand_time"] = now
                return jsonify({
                    "hand": True,
                    "sign": None,
                    "confidence": 0,
                    "progress": 0,
                    "hands": hand_points,
                    "top3": [],
                    **build_response()
                })

        # -------------------------------------------------
        # AI prediction (try swapped 2-hand order if uncertain)
        # -------------------------------------------------

        probabilities = model.predict_proba(
            [features]
        )[0]

        if len(hands) == 2 and float(np.max(probabilities)) < 0.78:
            swapped = hands_to_features(
                [hands[1], hands[0]],
                frame.shape[1] / frame.shape[0]
            )
            if swapped is not None:
                swapped_probs = model.predict_proba([swapped])[0]
                if float(np.max(swapped_probs)) > float(np.max(probabilities)):
                    probabilities = swapped_probs

        top_indices = np.argsort(probabilities)[::-1][:3]
        top3 = [
            {
                "sign": str(CLASSES[int(i)]),
                "confidence": float(probabilities[int(i)]),
            }
            for i in top_indices
        ]

        index = int(top_indices[0])

        sign = str(CLASSES[index])

        confidence = float(probabilities[index])

        with state_lock:
            if state_version != frame_version:
                return jsonify({
                    "hand": True,
                    "sign": None,
                    "confidence": confidence,
                    "progress": state["progress"],
                    "hands": hand_points,
                    "top3": top3,
                    "accepted": False,
                    **build_response()
                })

            state["last_hand_time"] = now
            state["confidence"] = confidence

            # -------------------------------------------------
            # Confidence check (with brief flicker grace period)
            # -------------------------------------------------

            if confidence < CONFIDENCE_THRESHOLD:

                if state["stable_sign"] and now - state["last_confident_time"] < 0.35:
                    return jsonify({
                        "hand": True,
                        "sign": state["stable_sign"],
                        "confidence": confidence,
                        "progress": state["progress"],
                        "hands": hand_points,
                        "top3": top3,
                        "accepted": False,
                        **build_response()
                    })

                prediction_history.clear()
                state["stable_sign"] = None
                state["last_sign"] = None
                state["progress"] = 0.0

                return jsonify({
                    "hand": True,
                    "sign": None,
                    "confidence": confidence,
                    "progress": 0,
                    "hands": hand_points,
                    "top3": top3,
                    "accepted": False,
                    **build_response()
                })

            state["last_confident_time"] = now

            # -------------------------------------------------
            # Prediction smoothing
            # -------------------------------------------------

            prediction_history.append(sign)

            stable_sign = max(
                set(prediction_history),
                key=prediction_history.count
            )

            state["stable_sign"] = stable_sign

            # -------------------------------------------------
            # Start holding timer
            # -------------------------------------------------

            hold_needed = state["hold_time"]
            if stable_sign == state["last_added_sign"]:
                hold_needed = max(hold_needed * 2.0, 2.0)

            accepted_now = False

            if state["last_sign"] != stable_sign:

                state["last_sign"] = stable_sign
                state["sign_start"] = now
                state["progress"] = 0.0

            elif now - state["last_added_time"] < 0.55:

                # Brief cooldown right after locking a letter so the next hold doesn't rush
                state["sign_start"] = now
                state["progress"] = 0.0

            else:

                elapsed = now - state["sign_start"]

                state["progress"] = min(
                    elapsed / hold_needed,
                    1.0
                )

                # -------------------------------------------------
                # Add letter after holding
                # -------------------------------------------------

                if elapsed >= hold_needed:

                    add_letter(stable_sign)

                    state["last_added_time"] = now
                    state["sign_start"] = now
                    state["progress"] = 0.0
                    accepted_now = True

            return jsonify({
                "hand": True,
                "sign": stable_sign,
                "confidence": confidence,
                "progress": state["progress"],
                "hands": hand_points,
                "top3": top3,
                "accepted": accepted_now or (now - state["last_added_time"] < 0.15),
                **build_response()
            })

    except Exception as exc:

        print("Frame processing error:", exc)

        return jsonify({
            "error": str(exc)
        }), 500


# =========================================================
# STATE API
# =========================================================

@app.route("/api/state", methods=["GET"])
def get_state():

    with state_lock:
        return jsonify(build_response())


# =========================================================
# ACTION API
# =========================================================

@app.route("/api/action", methods=["POST"])
def action():

    global state_version

    try:

        data = request.get_json(silent=True) or {}

        action_name = data.get("action")

        with state_lock:

            state_version += 1
            now = time.time()

            # -------------------------------------------------
            # Finish word
            # -------------------------------------------------

            if action_name == "space":

                finish_word(auto=False)

            # -------------------------------------------------
            # Backspace
            # -------------------------------------------------

            elif action_name == "backspace":

                if state["text"]:
                    if state["text"].endswith(" "):
                        state["text"] = state["text"].rstrip(" ")
                    if state["text"]:
                        state["text"] = state["text"][:-1]

                state["raw"] = list(state["text"])
                state["needs_space"] = bool(state["text"] and not state["text"].endswith(" "))
                state["auto_spaced"] = False
                state["last_sign"] = None
                state["stable_sign"] = None
                state["last_added_sign"] = None
                state["last_added_time"] = now
                state["last_hand_time"] = now
                state["sign_start"] = now
                state["progress"] = 0.0
                prediction_history.clear()

            # -------------------------------------------------
            # Clear
            # -------------------------------------------------

            elif action_name == "clear":

                state["raw"] = []
                state["text"] = ""

                state["last_sign"] = None
                state["stable_sign"] = None
                state["last_added_sign"] = None
                state["needs_space"] = False
                state["auto_spaced"] = False
                state["last_added_time"] = now
                state["last_hand_time"] = now
                state["sign_start"] = now
                state["progress"] = 0.0

                prediction_history.clear()

            # -------------------------------------------------
            # Suggestion
            # -------------------------------------------------

            elif action_name == "suggest":

                index = int(data.get("index", 0))

                words = suggestions()

                if 0 <= index < len(words):

                    selected = words[index]

                    parts = state["text"].split(" ")

                    if parts:

                        parts[-1] = selected

                        state["text"] = " ".join(parts)
                        state["raw"] = list(state["text"])
                        state["needs_space"] = True
                        state["auto_spaced"] = False

            # -------------------------------------------------
            # Autocorrect
            # -------------------------------------------------

            elif action_name == "autocorrect":

                state["autocorrect"] = bool(
                    data.get("value", True)
                )

            # -------------------------------------------------
            # Hold time setting
            # -------------------------------------------------

            elif action_name == "settings":

                if "hold" in data:
                    hold_val = float(data["hold"])
                    state["hold_time"] = max(0.5, min(3.0, hold_val))

            return jsonify(build_response())

    except Exception as exc:

        return jsonify({
            "error": str(exc)
        }), 500


# =========================================================
# MODEL INFORMATION
# =========================================================

@app.route("/api/info", methods=["GET"])
def info():

    accuracy = None

    if os.path.exists(REPORT_PATH):

        try:

            with open(
                REPORT_PATH,
                "r",
                encoding="utf-8"
            ) as f:

                report = f.read()

            for line in report.splitlines():

                if line.startswith("Test accuracy:"):

                    accuracy = line.split(
                        ":",
                        1
                    )[1].strip()

                    accuracy = accuracy.replace(
                        "%",
                        ""
                    )

                    break

        except Exception:
            accuracy = None

    return jsonify({
        "model": "mlp",
        "letters": len(CLASSES),
        "accuracy": accuracy,
        "hold": state["hold_time"],
        "threshold": CONFIDENCE_THRESHOLD,
        "has_confusion_matrix": os.path.isfile(os.path.join(MODEL_DIR, "confusion_matrix.png"))
    })


@app.route("/api/confusion-matrix", methods=["GET"])
def confusion_matrix():

    path = os.path.join(MODEL_DIR, "confusion_matrix.png")

    if os.path.isfile(path):
        return send_from_directory(MODEL_DIR, "confusion_matrix.png")

    return "Confusion matrix not found", 404


# =========================================================
# FRONTEND
# =========================================================

@app.route("/")
def index():

    return send_from_directory(
        FRONTEND_DIR,
        "index.html"
    )


# Frontend CSS / JS / other files
@app.route("/<path:path>")
def frontend_files(path):

    file_path = os.path.join(
        FRONTEND_DIR,
        path
    )

    if os.path.isfile(file_path):

        return send_from_directory(
            FRONTEND_DIR,
            path
        )

    return "File not found", 404


# =========================================================
# ASSETS
# =========================================================

@app.route("/assets/<path:path>")
def assets(path):

    return send_from_directory(
        ASSETS_DIR,
        path
    )


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    print()
    print("=" * 55)
    print(" AI SIGN LANGUAGE TRANSLATION SYSTEM")
    print("=" * 55)
    print()
    print("Model       : MLP")
    print("Letters     :", len(CLASSES))
    print("Confidence  :", CONFIDENCE_THRESHOLD)
    print("Hold time   :", HOLD_TIME, "seconds")
    print()
    print("Open browser:")
    print("http://127.0.0.1:5000")
    print()
    print("Press CTRL+C to stop the server.")
    print()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )