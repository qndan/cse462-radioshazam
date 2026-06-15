import sys
import hashlib
from typing import cast

import librosa
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from scipy.ndimage import maximum_filter

from .datamodel import FingerprintInfo


SAMPLE_RATE = 44100
FRAME_SIZE = 2048
HOP_LENGTH = 1028

PEAK_PERCENT = 0.8
PEAK_BOX_SIZE = 40

TARGET_ZONE_T_OFFSET = 0.05
TARGET_ZONE_WIDTH = 1.8 # time range
TARGET_ZONE_HEIGHT = 4000 # freq range


def load_audio(file_path: str) -> tuple[np.ndarray, int]:
    audio, sr = librosa.load(file_path, sr=SAMPLE_RATE)

    print(f"Data type: {type(audio)}")
    print(f"Array shape: {audio.shape}")
    print(f"Sampling rate: {sr} Hz")

    return audio, SAMPLE_RATE


def calc_stft(audio: np.ndarray, sr: int) -> np.ndarray:
    hanning = np.hanning(FRAME_SIZE)
    num_frames = int((len(audio) - FRAME_SIZE) / HOP_LENGTH) + 1

    stft = []

    for i in range(num_frames):
        start = i * HOP_LENGTH
        end = start + FRAME_SIZE

        frame = audio[start:end]
        if end >= len(audio):
            frame = np.pad(frame, (0, end - len(audio)), mode="constant")

        frame_with_hanning = frame * hanning
        fft = np.fft.fft(frame_with_hanning) 
        fft_positive = fft[:len(fft) // 2 + 1]

        stft.append(fft_positive)

    stft = np.array(stft).T
    
    stft = librosa.amplitude_to_db(np.abs(stft), ref=np.max)

    return stft


def calc_peaks(stft: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    stft_max = maximum_filter(stft, size=(PEAK_BOX_SIZE, PEAK_BOX_SIZE), mode="constant")

    peak_freqs, peak_times = ((stft == stft_max) & (stft > -60)).nonzero()
    
    # filter out the top strongest peaks
    peak_values = stft[peak_freqs, peak_times]
    sorted_peaks = peak_values.argsort()[::-1]
    total_possible_peaks = stft.shape[0] * stft.shape[1]
    target_num_peaks = int(total_possible_peaks / PEAK_BOX_SIZE**2 * PEAK_PERCENT)

    peak_freqs = peak_freqs[sorted_peaks[:target_num_peaks]]
    peak_times= peak_times[sorted_peaks[:target_num_peaks]]

    peak_times = librosa.frames_to_time(peak_times, sr=sr, hop_length=HOP_LENGTH)
    peak_freqs = librosa.fft_frequencies(sr=sr, n_fft=FRAME_SIZE)[peak_freqs]

    return peak_freqs, peak_times


def target_zones_of(anchor_freq, anchor_time, freqs: np.ndarray, times: np.ndarray):
    x_min = anchor_time + TARGET_ZONE_T_OFFSET
    x_max = x_min + TARGET_ZONE_WIDTH
    y_min = anchor_freq + -0.5 * (TARGET_ZONE_HEIGHT / 2)
    y_max = y_min + TARGET_ZONE_HEIGHT

    in_zone = ((y_min <= freqs) & (freqs <= y_max) &
              (x_min <= times) & (times <= x_max)).nonzero()[0]

    # TODO: need to implement getting the top K if there are too many

    return in_zone


def hash_pair(anchor_freq, anchor_time, target_freq, target_time):
    s = f"{round(anchor_freq)},{round((target_time - anchor_time) * 512) / 512},{round(target_freq)}"
    return hashlib.md5(s.encode()).hexdigest()


def get_hashes(song_name: str, peak_freqs: np.ndarray, peak_times: np.ndarray):
    hashes = []

    for anchor_freq, anchor_time in np.nditer([peak_freqs, peak_times]):
        anchor_freq = float(anchor_freq)
        anchor_time = float(anchor_time)
        for target_idx in target_zones_of(anchor_freq, anchor_time, peak_freqs, peak_times):
            target_freq, target_time = peak_freqs[target_idx], peak_times[target_idx]
            hashes.append([hash_pair(anchor_freq, anchor_time, target_freq, target_time),
                           FingerprintInfo(cast(float, anchor_time), song_name)])

    return hashes


def fingerprint_file(file_path: str):
    audio, sr = load_audio(file_path)
    stft = calc_stft(audio, sr)
    peak_freqs, peak_times = calc_peaks(stft, sr)
    # librosa.display.specshow(stft_max, sr=sr, x_axis='time', y_axis='hz', hop_length=HOP_LENGTH, n_fft=FRAME_SIZE)
    # plt.colorbar()

    # plt.scatter(
    #     peak_times,
    #     peak_freqs,
    #     color="blue",
    #     s=3,
    #     marker="x",
    # )

    # plt.savefig("test_spectrogram_constellation.png")
    return get_hashes(file_path, peak_freqs, peak_times)


def fingerprint_audio(audio: np.ndarray):
    """
    Make sure it has 20,5000 sample rate.
    """

    stft = calc_stft(audio, SAMPLE_RATE)
    peak_freqs, peak_times = calc_peaks(stft, SAMPLE_RATE)

    return get_hashes("in_memory", peak_freqs, peak_times)



if __name__ == "__main__":
    fingerprint_file(sys.argv[1])
