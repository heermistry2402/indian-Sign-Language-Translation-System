"""Turns a stream of per-frame predictions into stable letters, words and text."""
from nlp import WordModel


class SignTextBuilder:
    def __init__(self, words=None, hold=0.6, repeat=1.6, conf_threshold=0.85,
                 auto_space=2.0, autocorrect=True):
        self.words = words or WordModel()
        self.hold = hold                    # seconds a sign must be held to be accepted
        self.repeat = repeat                # seconds to hold the same letter again (e.g. LL)
        self.conf_threshold = conf_threshold
        self.auto_space = auto_space        # seconds without a hand -> add a space (0 = off)
        self.autocorrect = autocorrect
        self.text = ""
        self.progress = 0.0                 # 0..1 hold progress, for the on-screen bar
        self._cand = None
        self._cand_since = 0.0
        self._last = None
        self._last_seen = None
        self._needs_space = False

    # ---- called once per camera frame -------------------------------------
    def update(self, pred, conf, hand_present, now):
        """Returns the letter that was just accepted, or None."""
        if not hand_present:
            self._cand = None
            self._last = None               # lets the same letter be signed again
            self.progress = 0.0
            if (self.auto_space and self._last_seen is not None and self._needs_space
                    and now - self._last_seen >= self.auto_space):
                self.add_space()
            return None

        self._last_seen = now
        if pred is None or conf < self.conf_threshold:
            self._cand = None
            self.progress = 0.0
            return None

        if pred != self._cand:
            self._cand = pred
            self._cand_since = now
        need = self.repeat if pred == self._last else self.hold
        held = now - self._cand_since
        self.progress = min(held / need, 1.0)
        if held >= need:
            self.text += pred.lower()
            self._last = pred
            self._cand_since = now
            self._needs_space = True
            return pred
        return None

    # ---- text editing -----------------------------------------------------
    def current_word(self):
        return self.text.split(" ")[-1] if self.text else ""

    def suggestions(self, n=3):
        return self.words.suggest(self.current_word(), n)

    def _replace_current_word(self, new_word):
        head = self.text[: len(self.text) - len(self.current_word())]
        self.text = head + new_word

    def add_space(self):
        if self.text and not self.text.endswith(" "):
            if self.autocorrect:
                self._replace_current_word(self.words.correct(self.current_word()))
            self.text += " "
        self._needs_space = False
        self._last = None

    def accept_suggestion(self, index):
        options = self.suggestions()
        if index < len(options):
            self._replace_current_word(options[index])
            self.text += " "
            self._needs_space = False
            self._last = None

    def backspace(self):
        self.text = self.text[:-1]

    def clear(self):
        self.text = ""
        self._needs_space = False
        self._last = None
