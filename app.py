"""Step 3 - AI Sign Language Translation Application"""

import cv2
import json
import joblib
import os
import time
from collections import deque

from common import (
    MODEL_DIR,
    HandTracker,
    draw_hands,
    hands_to_features,
    load_tile,
    put_text
)

# ---------------------------------------------------------
# Load trained MLP model
# ---------------------------------------------------------

MODEL_PATH = os.path.join(MODEL_DIR, "sign_mlp.joblib")
META_PATH = os.path.join(MODEL_DIR, "meta.json")

model = joblib.load(MODEL_PATH)

with open(META_PATH, "r", encoding="utf-8") as f:
    meta = json.load(f)

CLASSES = meta["classes"]


# ---------------------------------------------------------
# Settings
# ---------------------------------------------------------

CONFIDENCE_THRESHOLD = 0.85
SMOOTHING_FRAMES = 8

PANEL_W = 300


# ---------------------------------------------------------
# Main application
# ---------------------------------------------------------

def main():

    tracker = HandTracker()

    cap = cv2.VideoCapture(0)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not cap.isOpened():
        print("Camera not available.")
        return

    prediction_history = deque(maxlen=SMOOTHING_FRAMES)

    text = ""

    last_added = ""
    last_add_time = 0

    fps = 0
    previous_time = time.time()

    print("AI Sign Language Translation started.")
    print()
    print("Controls:")
    print("SPACE      Add detected letter")
    print("BACKSPACE  Delete last letter")
    print("C          Clear text")
    print("S          Speak text")
    print("Q / ESC    Quit")

    while True:

        success, frame = cap.read()

        if not success:
            print("Camera frame could not be read.")
            break

        # Mirror camera
        frame = cv2.flip(frame, 1)

        h, w = frame.shape[:2]

        # -------------------------------------------------
        # MediaPipe hand detection
        # -------------------------------------------------

        hands = tracker.process(frame)

        # -------------------------------------------------
        # Convert hand landmarks to features
        # -------------------------------------------------

        features = hands_to_features(hands, w / h)

        prediction = None
        confidence = 0.0

        if features is not None:

            # -------------------------------------------------
            # MLP prediction
            # -------------------------------------------------

            probabilities = model.predict_proba([features])[0]

            index = probabilities.argmax()

            prediction = CLASSES[index]

            confidence = float(probabilities[index])

            # Add prediction to smoothing buffer
            if confidence >= CONFIDENCE_THRESHOLD:
                prediction_history.append(prediction)

        else:

            prediction_history.clear()

        # -------------------------------------------------
        # Smooth prediction
        # -------------------------------------------------

        stable_prediction = None

        if prediction_history:

            stable_prediction = max(
                set(prediction_history),
                key=prediction_history.count
            )

        # -------------------------------------------------
        # Calculate FPS
        # -------------------------------------------------

        current_time = time.time()

        fps = 0.9 * fps + 0.1 / max(
            current_time - previous_time,
            0.0001
        )

        previous_time = current_time

        # -------------------------------------------------
        # Draw hand landmarks
        # -------------------------------------------------

        view = frame.copy()

        draw_hands(view, hands)

        # -------------------------------------------------
        # Create UI
        # -------------------------------------------------

        canvas = view.copy()

        panel = cv2.resize(
            load_tile(
                stable_prediction if stable_prediction else "A",
                PANEL_W - 20,
                220
            ),
            (PANEL_W - 20, 220)
        )

        canvas = cv2.copyMakeBorder(
            canvas,
            0,
            0,
            0,
            PANEL_W,
            cv2.BORDER_CONSTANT,
            value=(35, 35, 35)
        )

        # Right panel
        x = w + 15

        put_text(
            canvas,
            "AI SIGN LANGUAGE",
            (x, 30),
            0.55,
            (0, 255, 255),
            2
        )

        put_text(
            canvas,
            "Detected Sign",
            (x, 65),
            0.55,
            (200, 200, 200)
        )

        # Detected letter
        if stable_prediction:

            put_text(
                canvas,
                stable_prediction,
                (x, 125),
                2.5,
                (0, 255, 0),
                4
            )

            put_text(
                canvas,
                f"{confidence * 100:.1f}%",
                (x + 100, 120),
                0.7,
                (255, 255, 255),
                2
            )

        else:

            put_text(
                canvas,
                "-",
                (x, 125),
                2.5,
                (120, 120, 120),
                4
            )

        # Reference image
        canvas[
            150:370,
            x:x + PANEL_W - 20
        ] = panel

        # Text
        put_text(
            canvas,
            "TEXT",
            (x, 405),
            0.55,
            (200, 200, 200)
        )

        display_text = text if text else "_"

        put_text(
            canvas,
            display_text[-20:],
            (x, 440),
            0.8,
            (255, 255, 255),
            2
        )

        # FPS
        put_text(
            canvas,
            f"FPS: {fps:.1f}",
            (x, 470),
            0.5,
            (150, 150, 150)
        )

        # Instructions
        put_text(
            canvas,
            "SPACE = add letter",
            (10, h - 65),
            0.5,
            (0, 255, 255)
        )

        put_text(
            canvas,
            "C = clear   S = speak   Q = quit",
            (10, h - 40),
            0.5,
            (0, 255, 255)
        )

        # -------------------------------------------------
        # Show application
        # -------------------------------------------------

        cv2.imshow(
            "AI Sign Language Translation",
            canvas
        )

        # -------------------------------------------------
        # Keyboard controls
        # -------------------------------------------------

        key = cv2.waitKey(1) & 0xFF

        # Quit
        if key == 27 or key == ord("q"):
            break

        # Add letter
        elif key == 32:

            if stable_prediction:

                # Prevent accidental duplicate addition
                if (
                    stable_prediction != last_added
                    or current_time - last_add_time > 1.0
                ):

                    text += stable_prediction

                    last_added = stable_prediction
                    last_add_time = current_time

                    print(
                        "Added:",
                        stable_prediction,
                        "->",
                        text
                    )

        # Backspace
        elif key == 8 or key == 127:

            text = text[:-1]

        # Clear
        elif key == ord("c"):

            text = ""
            print("Text cleared.")

        # Speak
        elif key == ord("s"):

            if text:

                try:

                    import pyttsx3

                    engine = pyttsx3.init()

                    engine.say(text)

                    engine.runAndWait()

                except Exception as e:

                    print(
                        "Text-to-speech error:",
                        e
                    )

    # -----------------------------------------------------
    # Cleanup
    # -----------------------------------------------------

    cap.release()

    tracker.close()

    cv2.destroyAllWindows()

    print()
    print("Final text:", text)
    print("Application closed.")


if __name__ == "__main__":
    main()