"""Step 1 - record training samples for each ISL letter using your webcam.

Controls
  A-Z     choose the letter you are about to record
  SPACE   start / stop recording (auto-stops when the target is reached)
  ESC     quit

Tips: record every letter in different positions, distances and lighting, and with
more than one person if possible. 150-300 samples per letter is a good start.
"""
import argparse
import csv
import os
import time
from collections import Counter

import cv2
import numpy as np

from common import (DATA_DIR, DATA_FILE, LETTERS, N_FEATURES, HandTracker, draw_hands,
                    hands_to_features, load_tile, put_text)


def load_counts():
    counts = Counter()
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, newline="") as f:
            for row in csv.reader(f):
                if len(row) == N_FEATURES + 1:
                    counts[row[0]] += 1
    return counts


def clear_letter(letter):
    if not os.path.exists(DATA_FILE):
        return
    with open(DATA_FILE, newline="") as f:
        rows = [r for r in csv.reader(f) if r and r[0] != letter]
    with open(DATA_FILE, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    print(f"Removed all samples of {letter}.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--samples", type=int, default=200, help="target samples per letter")
    ap.add_argument("--clear", metavar="LETTER", help="delete saved samples of one letter and exit")
    args = ap.parse_args()

    if args.clear:
        clear_letter(args.clear.upper())
        return

    os.makedirs(DATA_DIR, exist_ok=True)
    counts = load_counts()
    cap = cv2.VideoCapture(args.camera)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    tracker = HandTracker()
    out = open(DATA_FILE, "a", newline="")
    writer = csv.writer(out)

    current, recording, last_save = "A", False, 0.0
    panel_w = 280
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera not available.")
            break
        frame = cv2.flip(frame, 1)                      # mirror view, like a selfie
        h, w = frame.shape[:2]
        hands = tracker.process(frame)
        feat = hands_to_features(hands, w / h)

        now = time.time()
        if recording and feat is not None and now - last_save > 0.08:
            writer.writerow([current] + [f"{v:.5f}" for v in feat])
            counts[current] += 1
            last_save = now
            if counts[current] >= args.samples:
                recording = False
                out.flush()

        draw_hands(frame, hands)
        canvas = np.full((h, w + panel_w, 3), 35, np.uint8)
        canvas[:, :w] = frame
        canvas[10:10 + 250, w + 10:w + panel_w - 10] = load_tile(current, panel_w - 20, 250)
        put_text(canvas, f"Letter: {current}", (w + 15, 290), 1.0, (255, 255, 255), 2)
        put_text(canvas, f"Saved: {counts[current]} / {args.samples}", (w + 15, 325), 0.7)
        status, colour = ("RECORDING", (0, 0, 255)) if recording else ("paused", (0, 200, 255))
        put_text(canvas, status, (w + 15, 360), 0.8, colour, 2)
        put_text(canvas, "hand found" if feat is not None else "no hand", (w + 15, 390), 0.6,
                 (0, 255, 0) if feat is not None else (0, 0, 255))
        put_text(canvas, "A-Z: choose letter", (w + 15, 430), 0.5)
        put_text(canvas, "SPACE: start/stop", (w + 15, 452), 0.5)
        put_text(canvas, "ESC: quit", (w + 15, 474), 0.5)
        done = sum(1 for L in LETTERS if counts[L] >= args.samples)
        put_text(canvas, f"Letters done: {done}/26", (10, 25), 0.6, (0, 255, 255))
        cv2.imshow("Collect ISL data", canvas)

        key = cv2.waitKey(1) & 0xFF
        if key == 27:
            break
        if key == 32:
            recording = not recording
            out.flush()
        elif 65 <= key <= 90 or 97 <= key <= 122:
            current = chr(key).upper()
            recording = False
            out.flush()

    out.close()
    cap.release()
    tracker.close()
    cv2.destroyAllWindows()
    print("Samples per letter:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
