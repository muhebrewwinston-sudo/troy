"""Original, deterministic backing beat used when no soundtrack is supplied.

Hits are placed on the same timeline as the pictures: scene changes get a
whoosh, reveals get an impact and counters get ticks.
"""
from __future__ import annotations

from pathlib import Path
import wave

import numpy as np

RATE = 44100
LENGTH = 72.0
BEAT = 6.5 / 12                      # one month card per beat
OFFSET = 53.75 % BEAT


def _t(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def _add(mix, at, sound, gain=1.0):
    i = max(0, int(at * RATE))
    n = min(len(sound), len(mix) - i)
    if n > 0:
        mix[i:i + n] += sound[:n] * gain


def _kick():
    t = _t(.35)
    return np.sin(2 * np.pi * (48 * t + 90 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 11)


def _noise(rng, seconds, decay, bright=True):
    n = rng.standard_normal(int(seconds * RATE))
    if bright:
        n = np.diff(n, prepend=0)
    return n * np.exp(-_t(seconds) * decay)


def _tone(freq, seconds, decay, attack=.005):
    t = _t(seconds)
    wave_ = np.sin(2 * np.pi * freq * t) + .3 * np.sin(4 * np.pi * freq * t) + .12 * np.sin(6 * np.pi * freq * t)
    return wave_ * np.minimum(1, t / attack) * np.exp(-t * decay)


def _whoosh(rng, seconds=.55):
    n = rng.standard_normal(int(seconds * RATE))
    kernel = np.ones(12) / 12
    env = np.sin(np.linspace(0, np.pi, len(n))) ** 3
    return np.convolve(n, kernel, 'same') * env


def build():
    rng = np.random.default_rng(26)
    mix = np.zeros(int(LENGTH * RATE))
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [(57, 60, 64), (53, 57, 60), (48, 55, 64), (55, 59, 62)]      # Am F C G
    bar = BEAT * 4
    k = 0
    t = OFFSET
    while t < LENGTH:
        chord = chords[int((t - OFFSET) // bar) % 4]
        quiet = 41.75 <= t < 44.0                       # hold back before the #1 song
        if not quiet and t >= 1.0:
            _add(mix, t, _kick(), .75)
            _add(mix, t + BEAT / 2, _noise(rng, .08, 60), .10)
            _add(mix, t + BEAT / 2, _tone(hz(chord[0] - 12), .26, 9), .20)
            if k % 2:
                _add(mix, t, _noise(rng, .2, 24), .16)
        for step, note in enumerate((chord[0], chord[2], chord[1], chord[2])):
            _add(mix, t + step * BEAT / 4, _tone(hz(note + 12), .3, 12), .045 if not quiet else .07)
        if k % 4 == 0:
            for note in chord:
                _add(mix, t, _tone(hz(note), bar, .7, .25), .045)
        t += BEAT
        k += 1
    for cut in (6.0, 12.35, 18.8, 25.75, 31.95, 41.75, 48.65, 53.75, 60.25, 64.0):
        _add(mix, cut - .3, _whoosh(rng), .5)
    for hit in (.05, 14.3, 23.55, 38.0, 44.25, 65.0):     # reveals
        _add(mix, hit, _kick(), .9)
        _add(mix, hit, _noise(rng, 1.3, 3.2), .14)
    for riser_end in (38.0, 44.0):
        n = rng.standard_normal(int(1.6 * RATE))
        _add(mix, riser_end - 1.6, np.diff(n, prepend=0) * np.linspace(0, 1, len(n)) ** 3, .16)
    for start, dur in ((8.3, 1.7), (16.2, 1.0), (60.45, .95), (61.25, .95), (62.05, .95), (64.83, 1.2)):
        for x in np.arange(0, dur, .07):
            _add(mix, start + x, _tone(1900, .03, 120), .05)
    mix = np.tanh(mix * 1.1)
    fade = int(.6 * RATE)
    mix[-fade:] *= np.linspace(1, 0, fade)
    return mix * .89 / max(1e-6, np.abs(mix).max())


def write(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((build() * 32767).astype('<i2').tobytes())
    return path


if __name__ == '__main__':
    print(write(Path(__file__).resolve().parent / 'output' / 'soundtrack_generated.wav'))
