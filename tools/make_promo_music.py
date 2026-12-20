"""Build-time helper: an original, procedural ambient score for the promo film.

No samples, voices or third-party recordings are used. Numpy and the standard
library are build-time helpers only; they are not X Studio runtime dependencies.
"""
from __future__ import annotations

import argparse
import math
import wave
from pathlib import Path

import numpy as np


SR = 44100
DURATION = 89.3


def hz(note: int) -> float:
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def smooth(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def add_pad(left, right, start, duration, notes, gain=0.04) -> None:
    i0 = max(0, int(start * SR))
    i1 = min(len(left), int((start + duration) * SR))
    n = i1 - i0
    if n <= 0:
        return
    tt = np.arange(n, dtype=np.float64) / SR
    attack = smooth(tt / 1.8)
    release = smooth((duration - tt) / 2.2)
    env = attack * release
    for j, midi in enumerate(notes):
        f = hz(midi)
        # Warm, slow evolving pad. Detune left/right for a gentle stereo width.
        for side, sign in ((left, -1.0), (right, 1.0)):
            f_det = f * (1.0 + sign * 0.0007)
            drift = 1.0 + 0.0012 * np.sin(2 * math.pi * (0.07 + j * 0.013) * tt + j)
            phase = 2 * math.pi * f_det * np.cumsum(drift) / SR
            tone = (
                np.sin(phase)
                + 0.32 * np.sin(2.0 * phase + 0.4 * j)
                + 0.10 * np.sin(3.0 * phase + 0.2 * j)
            )
            lfo = 0.78 + 0.22 * np.sin(2 * math.pi * (0.09 + j * 0.017) * tt + j * 1.7)
            weight = gain * (0.78 if j == 0 else 0.58)
            side[i0:i1] += tone * env * lfo * weight


def add_bell(left, right, start, duration, midi, gain=0.035, pan=0.0) -> None:
    i0 = max(0, int(start * SR))
    if i0 >= len(left):
        return
    n = min(int(duration * SR), len(left) - i0)
    tt = np.arange(n, dtype=np.float64) / SR
    f = hz(midi)
    env = (1.0 - np.exp(-tt / 0.012)) * np.exp(-tt / 0.52)
    tone = np.sin(2 * math.pi * f * tt) + 0.28 * np.sin(2 * math.pi * 2.0 * f * tt)
    tone += 0.10 * np.sin(2 * math.pi * 3.01 * f * tt)
    l_gain = gain * math.sqrt((1.0 - pan) / 2.0)
    r_gain = gain * math.sqrt((1.0 + pan) / 2.0)
    left[i0:i0 + n] += tone * env * l_gain
    right[i0:i0 + n] += tone * env * r_gain


def add_bass(left, right, start, duration, midi, gain=0.075) -> None:
    i0 = max(0, int(start * SR))
    i1 = min(len(left), int((start + duration) * SR))
    n = i1 - i0
    if n <= 0:
        return
    tt = np.arange(n, dtype=np.float64) / SR
    env = smooth(tt / 1.1) * smooth((duration - tt) / 1.4)
    f = hz(midi)
    tone = np.sin(2 * math.pi * f * tt) + 0.18 * np.sin(2 * math.pi * 2 * f * tt)
    left[i0:i1] += tone * env * gain
    right[i0:i1] += tone * env * gain


def build() -> tuple[np.ndarray, np.ndarray]:
    n = int(DURATION * SR)
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    # One chord per scene, composed for this film. MIDI notes; the root also
    # anchors the bass. The final D-add9 is the quiet, open ending.
    scenes = [
        (0.0, 6.5, [45, 52, 57, 60, 64, 71], 45),
        (6.5, 11.0, [41, 48, 52, 57, 60, 67], 41),
        (17.5, 12.0, [38, 45, 53, 57, 60, 64, 69], 38),
        (29.5, 14.0, [43, 50, 55, 59, 62, 66, 69], 43),
        (43.5, 8.5, [45, 52, 57, 60, 64, 67, 72], 45),
        (52.0, 15.0, [50, 57, 62, 66, 69, 76], 50),
        (67.0, 13.0, [43, 50, 57, 59, 62, 66, 69], 43),
        (80.0, 9.3, [38, 45, 50, 54, 57, 64, 69], 38),
    ]
    for start, duration, chord, root in scenes:
        add_pad(left, right, start, duration, chord)
        add_bass(left, right, start, duration, root)
    # Sparse music-box-like signals over the pads. Original sequence, not a
    # quotation of any existing melody.
    motif = [
        (1.1, 76), (2.6, 72), (4.1, 69),
        (7.5, 72), (9.0, 76), (10.5, 79), (12.0, 76), (14.0, 72), (15.7, 67),
        (19.0, 74), (20.8, 77), (22.6, 76), (24.4, 72), (26.3, 69), (28.0, 72),
        (31.1, 74), (32.9, 79), (34.8, 78), (36.7, 74), (38.6, 71), (40.5, 74), (42.0, 78),
        (45.0, 76), (46.8, 72), (48.6, 79), (50.2, 76),
        (53.4, 74), (55.1, 78), (56.8, 81), (58.5, 78), (60.2, 74), (61.9, 69),
        (63.6, 74), (65.3, 78),
        (68.5, 79), (70.2, 74), (71.9, 71), (73.6, 74), (75.3, 79), (77.0, 83), (78.4, 79),
        (81.0, 78), (82.7, 74), (84.4, 69), (86.1, 74), (87.8, 78),
    ]
    for k, (start, midi) in enumerate(motif):
        add_bell(left, right, start, 3.8, midi, gain=0.031, pan=(-0.32 if k % 2 else 0.32))
    # Gentle global fades.
    tt = np.arange(n, dtype=np.float64) / SR
    master_in = smooth(tt / 1.2)
    master_out = smooth((DURATION - tt) / 2.8)
    left *= master_in * master_out
    right *= master_in * master_out
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-9)
    left *= 0.76 / peak
    right *= 0.76 / peak
    return left, right


def write_wav(path: Path) -> None:
    left, right = build()
    stereo = np.empty(len(left) * 2, dtype=np.int16)
    stereo[0::2] = np.clip(left * 32767.0, -32768, 32767).astype(np.int16)
    stereo[1::2] = np.clip(right * 32767.0, -32768, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(stereo.tobytes())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=r"D:\office\X\.tmp\promo\music.wav")
    args = ap.parse_args()
    write_wav(Path(args.out))
    print(f"score: {DURATION:.1f}s, 44100 Hz stereo PCM, {Path(args.out).stat().st_size} bytes")
