"""Render the optional non-diegetic response for the listening comparison."""
from pathlib import Path
import sys

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
from build_audio import RATE, pluck, encode


def bloom(midi, length, rng):
    # Sample a decaying fragment of the record's original physical model.
    # Two offset grains keep its harmonic fingerprint and lose the pick attack.
    sound = pluck(midi, 1, -.12, rng)
    n = round(length * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    width = round(.31 * RATE)
    for offset in range(-width // 2, n, width // 2):
        start = rng.integers(round(.11 * RATE), round(.25 * RATE))
        grain = sound[start:start+width] * np.hanning(width)
        a = max(0, offset)
        b = min(n, offset + width)
        out[a:b] += grain[a-offset:b-offset]
    out *= np.sin(np.pi * t / length) ** 1.6
    return out


def layer(stereo, at, note, length, level, pan, rng):
    wave = bloom(note, length, rng)
    i = round(at * RATE)
    stereo[i:i+len(wave)] += level * wave[:,None] * np.sqrt([(1-pan)/2,(1+pan)/2])


if __name__ == "__main__":
    dst = Path(sys.argv[1])
    dst.mkdir(parents=True, exist_ok=True)
    stereo = np.zeros((RATE*17,2))
    rng = np.random.default_rng(27)
    # The tune approached the common A through B. Here the two shadow voices
    # remember it at different speeds before reaching that same pitch.
    for time, note, dur, level in [(0,62,3.8,.23),(3.7,69,3,.17),(6.8,71,2.7,.19),(10,69,5.1,.15)]:
        layer(stereo,time,note,dur,level,-.19,rng)
    for time, note, dur, level in [(2.2,50,3.7,.24),(5.0,59,3.1,.27),(8.5,64,3.4,.21),(11,57,5.5,.18)]:
        layer(stereo,time,note,dur,level,.26,rng)
    stereo = signal.sosfilt(signal.butter(2, 1750, fs=RATE, output='sos'), stereo, axis=0)
    encode("afterimage", stereo, dst)
