"""Simple NLP layer: word suggestions, spelling correction and sentence formatting."""
import difflib
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))


class WordModel:
    def __init__(self, path=os.path.join(BASE, "words.txt")):
        words = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                words = [w.strip().lower() for w in f if w.strip() and not w.startswith("#")]
        self.words = list(dict.fromkeys(words))
        self._set = set(self.words)

    def suggest(self, prefix, n=3):
        """Words that start with what has been spelled so far."""
        prefix = prefix.lower()
        if not prefix:
            return []
        return [w for w in self.words if w.startswith(prefix) and w != prefix][:n]

    def correct(self, word, cutoff=0.8):
        """Fix a slightly wrong spelling (e.g. from a mis-recognised letter)."""
        w = word.lower()
        if len(w) < 3 or w in self._set:
            return w
        match = difflib.get_close_matches(w, self.words, n=1, cutoff=cutoff)
        return match[0] if match else w


def to_sentence(text, model=None, autocorrect=True):
    """Clean up spelled text into a proper sentence (used for display and speech)."""
    words = text.lower().split()
    if model is not None and autocorrect:
        words = [model.correct(w) for w in words]
    sentence = " ".join(words)
    if not sentence:
        return ""
    sentence = re.sub(r"\bi\b", "I", sentence)
    sentence = sentence[0].upper() + sentence[1:]
    if sentence[-1] not in ".!?":
        sentence += "."
    return sentence
