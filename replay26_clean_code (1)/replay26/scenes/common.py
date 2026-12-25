"""Helpers shared by every scene.

Layout convention: a "front" camera maps the z=0 plane so that 100 px of the
1080 x 1920 frame equals one world unit. ``at(px, py)`` converts a layout pixel
into a world position, so 3D objects and 2D text line up exactly.
"""
from __future__ import annotations

from functools import lru_cache
import math

from artwork import load_textures
from engine import Camera, Look, Tile, TEX
from easing import clamp, mix, rgb, shade

def at(px, py, z=0.0):
    return ((px - 540) / 100, (960 - py) / 100, z)


def front(fov=30, yaw=0.0, pitch=0.0, zoom=1.0):
    d = 9.6 / math.tan(math.radians(fov) / 2) / zoom
    return Camera(eye=(d * math.sin(yaw) * math.cos(pitch), d * math.sin(pitch),
                       d * math.cos(yaw) * math.cos(pitch)), fov=fov)


def orbit(target, distance, yaw, pitch, fov=30, shift=(0, 0)):
    x, y, z = target
    return Camera(eye=(x + distance * math.sin(yaw) * math.cos(pitch), y + distance * math.sin(pitch),
                       z + distance * math.cos(yaw) * math.cos(pitch)),
                  target=target, fov=fov, shift=shift)


def backdrop(colour, **kw):
    """A gentle vertical gradient built from one colour."""
    colour = rgb(colour) if isinstance(colour, str) else colour
    return Look(top=shade(colour, .08), bottom=shade(colour, -.14), **kw)


def rnd(index, salt=0):
    """Stable 0..1 noise. Independent of time and of draw order."""
    v = math.sin(index * 12.9898 + salt * 78.233 + .5) * 43758.5453
    return v - math.floor(v)


def span(index, salt, low, high):
    return mix(low, high, rnd(index, salt))


def confetti(t, start, origin, colours, n=120, seed=3, power=1.0, life=2.6):
    """A ballistic burst of small glossy chips."""
    age = t - start
    if age <= 0 or age > life:
        return []
    out = []
    drag = (1 - math.exp(-2.2 * age)) / 2.2
    fade = clamp((life - age) / .5)
    for i in range(n):
        a, lift = span(i, seed, 0, math.tau), span(i, seed + 1, -.2, 1.0)
        speed = span(i, seed + 2, 7, 19) * power
        x = origin[0] + math.cos(a) * speed * drag
        y = origin[1] + (math.sin(a) * .6 + lift) * speed * drag - 2.4 * age * age
        z = origin[2] + span(i, seed + 3, -.4, .9) * speed * drag
        s = span(i, seed + 4, .13, .27) * fade
        out.append(Tile((x, y, z), (s, s * 1.7, .045),
                        (age * span(i, seed + 5, -9, 9), age * span(i, seed + 6, -9, 9), a),
                        tint=rgb(colours[i % len(colours)]), radius=.02, gloss=.6))
    return out


def motes(t, colour, n=40, seed=9, glow=1.0, size=(.03, .09), depth=(-8, -2), area=(8, 12)):
    """Slowly rising bokeh / stars behind the action."""
    out = []
    for i in range(n):
        x = span(i, seed, -area[0], area[0]) + math.sin(t * .4 + i) * .25
        y = (span(i, seed + 1, -area[1], area[1]) + t * span(i, seed + 2, .15, .6) + area[1]) % (2 * area[1]) - area[1]
        s = span(i, seed + 3, *size) * (.75 + .25 * math.sin(t * 3 + i * 1.7))
        out.append(Tile((x, y, span(i, seed + 4, *depth)), (s, s, s), tint=colour,
                        mesh='sphere', glow=glow))
    return out


@lru_cache(maxsize=1)
def _textures():
    return load_textures(verbose=False)


@lru_cache(maxsize=None)
def art_image(name):
    return _textures()[TEX[name]].convert('RGBA')
