"""Did the voice really say these words? A speech recogniser writes down what it hears, and the two texts are compared."""
import difflib
import functools
import re

import numpy as np

NUMBERS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}


@functools.lru_cache(1)
def _ears():
    from faster_whisper import WhisperModel

    return WhisperModel("small.en", device="cpu", compute_type="int8")


def _plain(text):
    words = re.sub(r"[^a-z0-9 ]", "", text.lower().replace("-", " ").replace("...", " ")).split()
    return "".join(NUMBERS.get(w, w) for w in words)      # (without spaces: "good night" = "goodnight", "Gah-poo" ~ "Gapu")


def _16k(wav, sr):
    import librosa

    return librosa.resample(np.asarray(wav, dtype="float32").squeeze(), orig_sr=sr, target_sr=16000)


def match(wav, sr, text):
    """(0..1, what was heard)"""
    heard = " ".join(s.text.strip() for s in _ears().transcribe(_16k(wav, sr), beam_size=5, condition_on_previous_text=False)[0])
    return difflib.SequenceMatcher(None, _plain(text), _plain(heard), autojunk=False).ratio(), heard


def pitch(wav, sr):
    import librosa

    f0, on, _ = librosa.pyin(_16k(wav, sr), fmin=80, fmax=700, sr=16000)
    f0 = f0[on & ~np.isnan(f0)]
    return round(float(np.median(f0))) if len(f0) else 0
