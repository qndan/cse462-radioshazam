from typing import Any, DefaultDict
import math
from collections import defaultdict
from .fingerprint import fingerprint_audio
from .datamodel import FingerprintInfo
from . import db

import numpy as np


BIN_SIZE = 0.5 # in seconds
MIN_SCORE = 15


def get_score(times: np.ndarray) -> float:
    # add a bit of padding to the bins for narrow ranges
    histogram, _ =  np.histogram(times, np.arange(min(times), max(times) + BIN_SIZE + 1, BIN_SIZE))
    return np.max(histogram)


def recognize_audio(audio: np.ndarray) -> str | None:
    fingerprints = fingerprint_audio(audio)

    song_matches: DefaultDict[str, list[float]] = defaultdict(lambda: [])

    for (hash, info) in fingerprints:
        matched = db.search(hash)
        if matched:
            for got in matched:
                song_matches[got.song_name].append(float(got.time - info.time))

    best_score = -math.inf
    best = None
    for song_name, times in song_matches.items():
        score = get_score(np.array(times))
        print(song_name, score)
        if score > best_score and score > MIN_SCORE:
            best_score = score
            best = song_name

    if best:
        return best
    else:
        return None
