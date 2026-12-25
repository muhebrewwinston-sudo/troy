"""Shared easing curves and colour helpers."""
from __future__ import annotations

import math


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def mix(a, b, p):
    return a + (b - a) * p


def prog(t, start, duration):
    """Linear 0..1 progress of ``t`` through a time window."""
    return clamp((t - start) / duration)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_in(x):
    return clamp(x) ** 3


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_in_out(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_back(x, overshoot=1.7):
    x = clamp(x)
    return 1 + (overshoot + 1) * (x - 1) ** 3 + overshoot * (x - 1) ** 2


def spring(x):
    """Settles at 1 with a couple of soft bounces."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-6 * x) * math.cos(11 * x) * (1 - x)


def rgb(value):
    """'#rrggbb' -> floats in 0..1 (for the 3D renderer)."""
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgba(value, alpha=1.0):
    """'#rrggbb' -> 8-bit RGBA (for the 2D overlay)."""
    return tuple(int(c * 255 + .5) for c in rgb(value)) + (int(255 * clamp(alpha)),)


def blend(a, b, p):
    p = clamp(p)
    return tuple(mix(x, y, p) for x, y in zip(a, b))


def shade(colour, k):
    """k > 0 lightens towards white, k < 0 darkens towards black."""
    target = 1.0 if k > 0 else 0.0
    return tuple(mix(c, target, abs(k)) for c in colour)


def luminance(colour):
    return .2126 * colour[0] + .7152 * colour[1] + .0722 * colour[2]
