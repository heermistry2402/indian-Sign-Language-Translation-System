
import os
import cv2
import numpy as np
import mediapipe as mp

# =========================
# Project paths
# =========================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(BASE_DIR, "dataset")
DATA_FILE = os.path.join(DATA_DIR, "sign_data.csv")

# Folder where trained models will be saved
MODEL_DIR = os.path.join(BASE_DIR, "models")

ASSETS_DIR = os.path.join(BASE_DIR, "assets")
LETTERS_DIR = os.path.join(ASSETS_DIR, "letters")

# ISL English alphabet
LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

# =========================
# Feature configuration
# =========================

# MediaPipe:
# 21 landmarks per hand
# Each landmark = x, y, z
# 21 × 3 = 63 features per hand
# 2 hands = 126 features

N_POINTS = 42
N_FEATURES = 126


# =========================
# Hand Tracker
# =========================

class HandTracker:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

    def process(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        result = self.hands.process(rgb)

        if result.multi_hand_landmarks is None:
            return []

        return result.multi_hand_landmarks

    def close(self):
        self.hands.close()


# =========================
# Convert landmarks to features
# =========================

def hands_to_features(hands, aspect_ratio=1.0):

    if not hands:
        return None

    all_features = []

    # Maximum two hands
    for hand in hands[:2]:

        points = []

        # Get 21 landmarks
        for landmark in hand.landmark:
            points.extend([
                landmark.x,
                landmark.y,
                landmark.z
            ])

        # Convert to NumPy array
        points = np.array(points, dtype=np.float32)

        # -------------------------
        # Normalize relative to wrist
        # -------------------------

        wrist = points[:3]

        for i in range(0, len(points), 3):
            points[i:i + 3] -= wrist

        # -------------------------
        # Scale normalization
        # -------------------------

        max_value = np.max(np.abs(points))

        if max_value > 0:
            points = points / max_value

        all_features.extend(points.tolist())

    # -------------------------
    # If only one hand detected
    # add zeros for second hand
    # -------------------------

    while len(all_features) < N_FEATURES:
        all_features.append(0.0)

    # Make sure exactly 126 features
    return np.array(
        all_features[:N_FEATURES],
        dtype=np.float32
    )


# =========================
# Draw hand landmarks
# =========================

def draw_hands(frame, hands):

    if not hands:
        return frame

    mp_draw = mp.solutions.drawing_utils
    mp_hands = mp.solutions.hands

    for hand in hands:

        mp_draw.draw_landmarks(
            frame,
            hand,
            mp_hands.HAND_CONNECTIONS
        )

    return frame


# =========================
# Load alphabet reference image
# =========================

def load_tile(letter, width, height):

    path = os.path.join(
        LETTERS_DIR,
        f"{letter}.png"
    )

    if os.path.exists(path):

        image = cv2.imread(path)

        if image is not None:

            image = cv2.resize(
                image,
                (width, height)
            )

            return image

    # -------------------------
    # Placeholder
    # -------------------------

    tile = np.full(
        (height, width, 3),
        60,
        dtype=np.uint8
    )

    text = f"ISL {letter}"

    cv2.putText(
        tile,
        text,
        (20, height // 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.5,
        (255, 255, 255),
        2,
        cv2.LINE_AA
    )

    return tile


# =========================
# Text drawing helper
# =========================

def put_text(
    image,
    text,
    position,
    scale=0.6,
    color=(255, 255, 255),
    thickness=1
):

    cv2.putText(
        image,
        str(text),
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA
    )

