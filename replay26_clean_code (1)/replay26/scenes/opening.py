"""0:00-0:12  "You pressed play" and the minutes record."""
from __future__ import annotations

from functools import lru_cache
import math

import content as C
from easing import blend, clamp, ease_back, ease_in, ease_in_out, ease_out, mix, prog, rgb, rgba, smooth
from engine import Tile, TEX
from typography import INK, PAPER, Overlay
from .common import backdrop, front, motes, orbit, span

GLYPHS = {
    '0': ('01110', '11011', '11011', '11011', '11011', '11011', '01110'),
    '1': ('00110', '01110', '00110', '00110', '00110', '00110', '01111'),
    '2': ('01110', '11011', '00011', '00110', '01100', '11000', '11111'),
    '3': ('11110', '00011', '00011', '01110', '00011', '00011', '11110'),
    '4': ('00111', '01111', '11011', '11011', '11111', '00011', '00011'),
    '5': ('11111', '11000', '11110', '00011', '00011', '11011', '01110'),
    '6': ('01110', '11000', '11000', '11110', '11011', '11011', '01110'),
    '7': ('11111', '00011', '00110', '00110', '01100', '01100', '01100'),
    '8': ('01110', '11011', '11011', '01110', '11011', '11011', '01110'),
    '9': ('01110', '11011', '11011', '01111', '00011', '00011', '01110'),
}


@lru_cache(maxsize=1)
def _year_cells():
    """Tile positions spelling the year as two rows of two big digits."""
    cells = []
    step = .415                                   # each glyph cell is 2 x 2 tiles
    for g, digit in enumerate(C.YEAR[:4]):
        cx, cy = (-2.45 if g % 2 == 0 else 2.45), (2.0 if g < 2 else -4.25)
        for row, line in enumerate(GLYPHS[digit]):
            for col, bit in enumerate(line):
                if bit != '1':
                    continue
                for dy in (0, 1):
                    for dx in (0, 1):
                        cells.append((cx + (col * 2 + dx - 4.5) * step,
                                      cy + (6.5 - row * 2 - dy) * step, g))
    cells.sort(key=lambda c: (c[0] * .55 - c[1]))     # diagonal build order
    return tuple(cells)


def scene_day(t):
    cells = _year_cells()
    tiles = []
    n = len(cells)
    burst = ease_in(prog(t, 5.3, .7))
    for i, (x, y, g) in enumerate(cells):
        order = i / n
        p = prog(t, -1.05 + order * 3.8, .75)
        if p <= 0:
            continue
        k = ease_out(p)
        swirl = (1 - k) * 4.5
        sx = x * k + math.cos(order * 14 + swirl) * 7 * (1 - k)
        sy = y * k + math.sin(order * 14 + swirl) * 9 * (1 - k)
        sz = (1 - k) * span(i, 1, 5, 16)
        ripple = math.sin(t * 3.6 - (x + y) * .55) * .16 * smooth(prog(t, 3.4, .6))
        sz += ripple + burst * span(i, 2, 4, 30)
        sx += burst * x * span(i, 3, .6, 2.2)
        sy += burst * y * span(i, 4, .4, 1.6)
        rx = (1 - k) * span(i, 5, -4, 4) + burst * span(i, 6, -5, 5)
        ry = (1 - k) * span(i, 7, -4, 4) + burst * span(i, 8, -5, 5)
        size = .385 * ease_back(min(1, p * 1.6))
        tiles.append(Tile((sx, sy, sz), (size, size, .30), (rx, ry, 0),
                          (g * 3 + i // 3 % 3) % 12, radius=.05))
    tiles += motes(t, rgb('#f0a202'), 26, 2, 0, (.08, .24), (-7, -3))

    warm = smooth(prog(t, 4.7, .9))
    look = backdrop(blend(rgb('#f4efe1'), rgb('#ffc61a'), warm), ambient=.72, vignette=.14,
                    shadow_extent=13)
    cam = front(30, yaw=mix(-.30, .10, ease_in_out(prog(t, 0, 5.4))), pitch=.04,
                zoom=mix(1.08, .98, ease_out(prog(t, 0, 4))))

    o = Overlay()
    o.brand(INK)
    o.headline(['Every single day', 'you pressed play.'], t, -1.2, INK, 112, 195,
               accent=('play', rgba('#ff3d2e'), PAPER), out=5.55)
    day = 1 + int(364 * clamp(t / 3.4))
    o.rect((300, 1560, 780, 1690), INK, 65)
    o.text((540, 1596), f'DAY {day}', 66, PAPER, 'display', 'm')
    return tiles, cam, look, o


def scene_minutes(t):
    tiles = []
    drop = ease_back(prog(t, 6.0, .9), 1.2)
    leave = ease_in(prog(t, 11.85, .5))
    reveal = ease_in_out(prog(t, 6.1, 2.6))
    spin = -t * 2.3
    # The record lies flat (facing +Y) and fills the frame before pulling back.
    tiles.append(Tile((0, .25 + (1 - drop) * 9 + leave * 9, 0), (8.2, 8.2, .22),
                      (-math.pi / 2, spin, 0), TEX['album_00'], (.055, .05, .07),
                      mesh='vinyl', gloss=.55))
    tiles.append(Tile((0, .40 + (1 - drop) * 9 + leave * 9, 0), (.16, .34, .16),
                      tint=(.86, .86, .9), radius=.08, gloss=1))
    # Halo of equaliser bars.
    n = 72
    for i in range(n):
        a = i / n * math.tau
        arrive = ease_back(prog(t, 6.45 + i * .011, .5))
        if arrive <= 0:
            continue
        wave = (.55 + .45 * math.sin(i * .7 + t * 9.0)) * (.55 + .45 * math.sin(i * .23 - t * 4.1))
        beat = math.exp(-((t * 1.846) % 1) * 4)
        h = (.25 + 2.0 * wave ** 2 * (.55 + .45 * beat)) * arrive * (1 - leave)
        r = 4.75 + leave * 6
        colour = blend(rgb('#ff2e63'), rgb('#2439ed'), .5 + .5 * math.sin(a + t * .6))
        tiles.append(Tile((math.sin(a) * r, h / 2, math.cos(a) * r), (.25, max(.05, h), .25),
                          (0, a, 0), tint=colour, radius=.10, gloss=.55))
    tiles.append(Tile((0, -.05, 0), (60, 1, 60), mesh='floor'))

    look = backdrop('#ffc61a', ambient=.62, vignette=.18, shadow_extent=10, shadow_strength=.85)
    cam = orbit((0, 0, mix(2.6, 0, reveal)), mix(21, 39, reveal), mix(-.9, .12, reveal) + (t - 8) * .025,
                mix(.62, .92, reveal), 32, shift=(0, mix(0, -.03, reveal)))
    o = Overlay()
    o.brand(INK)
    if t < 10.2:
        o.headline(['One minute', 'led to another.'], t, 6.25, INK, 118, 195, out=10.02)
    else:
        o.headline([f"That's {_days()} days", 'without a pause.'], t, 10.2, INK, 118, 195,
                   accent=('days', INK, PAPER), out=12.05)
    if 8.2 <= t:
        rise = ease_back(prog(t, 8.2, .5))
        y = mix(2000, 1420, rise)
        o.rect((100, y - 45, 980, y + 285), INK, 56)
        o.odometer((540, y + 2), C.MINUTES, 172, t, 8.3, 1.7, PAPER)
        o.text((540, y + 205), 'MINUTES OF MUSIC', 34, rgba('#ffc61a'), 'black', 'm')
    return tiles, cam, look, o


def _days():
    whole, frac = divmod(C.DAYS_NONSTOP, 1)
    half = frac >= .25 and frac < .75
    if half:
        return f'{int(whole)}½' if whole else '½'
    return str(round(C.DAYS_NONSTOP))
