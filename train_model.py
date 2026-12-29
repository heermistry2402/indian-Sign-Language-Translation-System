"""Step 2 - train the sign classifier from the collected landmarks.

Uses a 1-D CNN (Keras) when TensorFlow is installed, otherwise a neural-network
(MLP) classifier from scikit-learn. An accuracy report is written to models/report.txt
so you can copy the numbers into the Results section of your paper.
"""
import argparse
import csv
import json
import os

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from common import DATA_FILE, MODEL_DIR, N_FEATURES, N_POINTS


def load_dataset(path):
    X, y = [], []
    with open(path, newline="") as f:
        for row in csv.reader(f):
            if len(row) == N_FEATURES + 1:
                y.append(row[0])
                X.append(np.array(row[1:], dtype=np.float32))
    return np.array(X, dtype=np.float32), np.array(y)


def augment(X, y, copies, rng):
    """Small random rotation, scale and jitter so the model copes with real-world variation."""
    parts_X, parts_y = [X], [y]
    for _ in range(copies):
        pts = X.reshape(-1, N_POINTS, 3).copy()
        present = (pts != 0).any(axis=2, keepdims=True)      # keep an absent 2nd hand at zero
        theta = rng.normal(0, np.deg2rad(6), size=(len(X), 1))
        c, s = np.cos(theta), np.sin(theta)
        px, py = pts[:, :, 0].copy(), pts[:, :, 1].copy()
        pts[:, :, 0] = c * px - s * py
        pts[:, :, 1] = s * px + c * py
        pts *= rng.normal(1.0, 0.05, size=(len(X), 1, 1))
        pts += rng.normal(0, 0.01, pts.shape) * present
        parts_X.append(pts.reshape(len(X), -1).astype(np.float32))
        parts_y.append(y)
    return np.concatenate(parts_X), np.concatenate(parts_y)


def train_cnn(Xtr, ytr, Xte, classes, out_dir, epochs):
    from tensorflow import keras
    from tensorflow.keras import layers

    inp = keras.Input((N_POINTS, 3))
    x = layers.Conv1D(64, 3, padding="same", activation="relu")(inp)
    x = layers.BatchNormalization()(x)
    x = layers.Conv1D(128, 3, padding="same", activation="relu")(x)
    x = layers.BatchNormalization()(x)
    x = layers.Flatten()(x)
    x = layers.Dense(128, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    out = layers.Dense(len(classes), activation="softmax")(x)
    model = keras.Model(inp, out)
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(
        Xtr.reshape(-1, N_POINTS, 3), ytr, validation_split=0.1, epochs=epochs, batch_size=64,
        callbacks=[keras.callbacks.EarlyStopping(patience=8, restore_best_weights=True)], verbose=2,
    )
    model.save(os.path.join(out_dir, "sign_cnn.keras"))
    pred = np.argmax(model.predict(Xte.reshape(-1, N_POINTS, 3), verbose=0), axis=1)
    return "cnn", "sign_cnn.keras", pred


def train_mlp(Xtr, ytr, Xte, classes, out_dir, epochs):
    import joblib
    from sklearn.neural_network import MLPClassifier

    model = MLPClassifier(hidden_layer_sizes=(256, 128), max_iter=max(epochs * 5, 300),
                          early_stopping=True, random_state=0, verbose=False)
    model.fit(Xtr, ytr)
    joblib.dump(model, os.path.join(out_dir, "sign_mlp.joblib"))
    return "mlp", "sign_mlp.joblib", model.predict(Xte)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["auto", "cnn", "mlp"], default="auto")
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--data", default=DATA_FILE)
    ap.add_argument("--out", default=MODEL_DIR)
    args = ap.parse_args()

    if not os.path.exists(args.data):
        raise SystemExit("No data found. Run collect_data.py first.")
    X, y_text = load_dataset(args.data)
    classes = sorted(set(y_text))
    counts = {c: int((y_text == c).sum()) for c in classes}
    print(f"{len(X)} samples, {len(classes)} letters: {counts}")
    if len(classes) < 2:
        raise SystemExit("Record at least two different letters before training.")
    few = [c for c, n in counts.items() if n < 50]
    if few:
        print(f"Warning: fewer than 50 samples for {few} - accuracy will be poor for these.")

    y = np.array([classes.index(c) for c in y_text])
    stratify = y if min(counts.values()) >= 5 else None
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=0, stratify=stratify)
    Xtr, ytr = augment(Xtr, ytr, copies=3, rng=np.random.default_rng(0))

    os.makedirs(args.out, exist_ok=True)
    kind = args.model
    if kind == "auto":
        try:
            import tensorflow  # noqa: F401
            kind = "cnn"
        except ImportError:
            print("TensorFlow not installed -> using the MLP classifier (pip install tensorflow for the CNN).")
            kind = "mlp"
    trainer = train_cnn if kind == "cnn" else train_mlp
    kind, filename, pred = trainer(Xtr, ytr, Xte, classes, args.out, args.epochs)

    acc = accuracy_score(yte, pred)
    report = classification_report(yte, pred, labels=range(len(classes)), target_names=classes, zero_division=0)
    text = f"Model: {kind}\nTest accuracy: {acc * 100:.2f}%\n\n{report}"
    print(text)
    with open(os.path.join(args.out, "report.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(args.out, "meta.json"), "w", encoding="utf-8") as f:
        json.dump({"kind": kind, "file": filename, "classes": classes}, f)

    try:  # optional confusion-matrix picture for the paper
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        cm = confusion_matrix(yte, pred, labels=range(len(classes)))
        fig, ax = plt.subplots(figsize=(9, 8))
        ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(len(classes)), classes)
        ax.set_yticks(range(len(classes)), classes)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
        ax.set_title(f"Confusion matrix ({kind}, accuracy {acc * 100:.1f}%)")
        fig.tight_layout()
        fig.savefig(os.path.join(args.out, "confusion_matrix.png"), dpi=150)
    except ImportError:
        pass
    print(f"\nSaved model to {args.out}")


if __name__ == "__main__":
    main()
