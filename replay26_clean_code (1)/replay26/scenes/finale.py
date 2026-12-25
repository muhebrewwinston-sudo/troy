"""0:54-1:12  Month run, library totals and the shareable summary card."""
from __future__ import annotations

import math
import random

import content as C
from easing import (clamp, ease_back, ease_in, ease_out, mix, prog, rgb, rgba, shade, smooth, luminance)
from engine import Tile, TEX
from typography import INK, PAPER, Overlay
from .common import art_image, at, backdrop, confetti, front, span

MONTHS_START, MONTHS_END = 53.75, 60.25
MONTH_LEN = (MONTHS_END - MONTHS_START) / 12


def scene_months(t):
    mi = int(clamp((t - MONTHS_START) / MONTH_LEN, 0, 11.999))
    local = t - MONTHS_START - mi * MONTH_LEN
    abbr, full, song, colour = C.MONTHS[mi]
    bg = rgb(colour)
    ink = INK if luminance(bg) > .42 else PAPER
    tiles = []
    # Endless tunnel of square frames rushing at the viewer.
    travel = (t - MONTHS_START) / MONTH_LEN * 3.4
    for k in range(9):
        z = -28 + ((k * 3.4 + travel) % 30.6)
        half_w, half_h = 6.4, 10.4
        twist = (z + 28) * .018 * (1 if mi % 2 else -1)
        frame = shade(bg, .28 if k % 2 else -.30)
        ct, st = math.cos(twist), math.sin(twist)
        pieces = [(0, half_h, 2 * half_w, .42), (0, -half_h, 2 * half_w, .42),
                  (half_w, 0, .42, 2 * half_h), (-half_w, 0, .42, 2 * half_h)]
        for x, y, w, h in pieces:
            tiles.append(Tile((x * ct - y * st, x * st + y * ct, z), (w, h, .5), (0, 0, twist),
                              tint=frame, radius=.2, gloss=.35))
        for j, (x, y) in enumerate(((half_w, half_h), (-half_w, half_h), (half_w, -half_h), (-half_w, -half_h))):
            tiles.append(Tile((x * ct - y * st, x * st + y * ct, z + .2), (1.25, 1.25, .6),
                              (0, 0, twist + t * 1.5), (mi + j + k) % 12, radius=.1))
    hit = math.exp(-local * 13)
    k = ease_back(prog(local, 0, .28), 2.2)
    card = TEX[f'album_{mi % 12:02d}']
    named = {s[0]: f'cover_{s[3]}' for s in C.SONGS}
    if song in named:
        card = TEX[named[song]]
    cx, cy, _ = at(540, 940)
    tiles.append(Tile((cx, cy, 0), (5.4 * k, 5.4 * k, .5), (0, (1 - ease_out(prog(local, 0, .3))) * 1.1 + .1,
                                                          (mi % 2 * 2 - 1) * .07), card, radius=.11, gloss=.2))
    look = backdrop(bg, ambient=.68, vignette=.3, shadow_extent=12, fog=(34, 58))
    look.punch = .05 * hit
    look.aberration = .012 * hit
    cam = front(34)
    o = Overlay()
    o.brand(ink)
    o.text((540, 200), 'ON REPEAT IN', 36, ink, 'black', 'm')
    o.text((540, 265), full.upper(), 190, ink, 'display', 'm', scale=1 + .22 * hit, shadow=.3)
    o.rect((90, 1290, 990, 1440), INK, 75)
    o.text((540, 1340), song, 62, PAPER, 'black', 'm', max_width=800)
    for i in range(12):
        x = 138 + i * 73
        o.rect((x - 26, 1540, x + 26, 1554), ink[:3] + (255 if i <= mi else 70,), 7)
        o.text((x, 1575), C.MONTHS[i][0], 19, ink, 'black', 'm', 1 if i == mi else .5)
    return tiles, cam, look, o


def _floating_library(t, n, start, seed, dim=1.0):
    """Album cubes drifting around the edges, leaving the centre clear."""
    tiles = []
    p = ease_out(prog(t, start, 1.1))
    for i in range(n):
        side = -1 if i % 2 else 1
        z = span(i, seed, -16, 2)
        x = side * span(i, seed + 1, 4.3, 7.5) * (1 - z * .035)
        y = (span(i, seed + 2, -14, 14) + t * span(i, seed + 3, .3, 1.1) + 14) % 28 - 14
        x, y = x * (.15 + .85 * p), y * p
        s = span(i, seed + 4, .55, 1.25)
        tiles.append(Tile((x, y, z), (s, s, s * .24),
                          (t * span(i, seed + 5, -.7, .7), t * span(i, seed + 6, -.9, .9), span(i, seed + 7, -1, 1)),
                          i % 12, (dim,) * 3, radius=.08))
    return tiles


STATS = [(C.TOTAL_SONGS, 'DIFFERENT SONGS', '#ffd21f', 60.45), (C.TOTAL_ALBUMS, 'ALBUMS', '#19d3c5', 61.25),
         (C.TOTAL_ARTISTS, 'ARTISTS', '#ff5b7f', 62.05)]


def scene_totals(t):
    tiles = _floating_library(t, 96, 60.2, 80, .85)
    look = backdrop('#14102e', ambient=.66, vignette=.35, fog=(34, 54), shadow_extent=14, shadow_strength=.4)
    cam = front(32, yaw=math.sin((t - 60) * .5) * .08)
    o = Overlay()
    o.brand(PAPER)
    o.headline(['Your library got', 'seriously big.'], t, 60.35, PAPER, 112, 195, 540, 'm', out=63.75)
    for i, (value, label, colour, start) in enumerate(STATS):
        y = 590 + i * 350
        p = ease_back(prog(t, start - .15, .45))
        if p <= 0:
            continue
        half = 390 * p * (1 - ease_in(prog(t, 63.7, .25)))
        o.rect((540 - half, y - 45, 540 + half, y + 270), (10, 8, 28, 222), 52, rgba(colour), 4)
        if half > 385:
            o.odometer((540, y - 2), value, 170, t, start, .95, rgba(colour))
            o.text((540, y + 208), label, 34, PAPER, 'black', 'm')
    return tiles, cam, look, o


CARD = (80, 130, 1000, 1605)


def _summary_card(t):
    """Draw the full share card. ``t`` staggers the entrance of each block."""
    o = Overlay()
    red, grey = rgba('#e02d1e'), rgba('#6c675c')
    cream = rgba('#f7f3e8')
    o.rect((CARD[0] + 10, CARD[1] + 22, CARD[2] + 10, CARD[3] + 22), (0, 0, 0, 90), 56)
    o.rect(CARD, cream, 56)

    def row(n):
        return 64.55 + n * .14

    o.rise((140, 185), f'My {C.YEAR}', 150, t, row(0), INK, 'display')
    o.rise((143, 362), 'in sound', 66, t, row(1), red, 'black')
    top_key = C.ARTISTS[0][0]
    p = ease_back(prog(t, row(1), .5))
    if p > 0:
        s = 250 * p
        o.image(art_image(f'artist_{top_key}'), (815 - s / 2, 312 - s / 2, 815 + s / 2, 312 + s / 2), 36)
    o.rect((140, 468, 940, 472), INK)
    o.rise((143, 500), 'Minutes listened', 27, t, row(2), grey)
    o.odometer((140, 548), C.MINUTES, 140, t, row(2), 1.2, INK, 'l')
    o.pill((810, 612), f'{C.DAYS_NONSTOP:.1f} days', 27, t, row(4), INK, PAPER, 'black')
    o.rect((140, 725, 940, 729), INK)
    for col, (head, names, keys) in enumerate((
            ('Top artists', [a[1].replace('The ', '') for a in C.ARTISTS], [f'artist_{a[0]}' for a in C.ARTISTS]),
            ('Top songs', [s[0] for s in C.SONGS], [f'cover_{s[3]}' for s in C.SONGS]))):
        x = 143 + col * 420
        o.rise((x, 757), head, 27, t, row(3), grey)
        for i in range(5):
            y = 808 + i * 70
            a = prog(t, row(4 + i * .5), .35)
            if a <= 0:
                continue
            dx = (1 - ease_out(a)) * 60
            o.image(art_image(keys[i]), (x + dx, y, x + 54 + dx, y + 54), 12, ease_out(a))
            o.text((x + 70 + dx, y + 17), f'{i + 1}', 27, red, 'black', alpha=ease_out(a))
            o.text((x + 106 + dx, y + 17), names[i], 29, INK, 'bold', alpha=ease_out(a), max_width=270)
    o.rect((140, 1177, 940, 1181), INK)
    facts = [('Top genre', C.GENRES[0][0]), ('Biggest day', C.BIGGEST_DAY),
             ('Peak hour', f'{C.PEAK_HOUR % 12 or 12} {"AM" if C.PEAK_HOUR < 12 else "PM"}'),
             ('Top album', C.TOP_ALBUM)]
    for i, (head, value) in enumerate(facts):
        x, y = 143 + (i % 2) * 420, 1210 + (i // 2) * 105
        o.rise((x, y), head, 25, t, row(7 + i * .5), grey)
        o.rise((x, y + 38), value, 43, t, row(7 + i * .5) + .06, INK, 'black', max_width=380)
    rng = random.Random(365)
    for i in range(100):
        h = rng.randint(10, 58) + int(22 * math.sin(i * .31) ** 2)
        is_peak = i == 61
        h = 112 if is_peak else h
        h *= ease_out(prog(t, row(9) + i * .006, .4))
        x = 143 + i * 7.97
        o.rect((x, 1520 - h, x + 5, 1520), red if is_peak else grey, 2)
    o.rise((143, 1548), C.LISTENER_TYPE, 30, t, row(11), INK, 'black')
    o.rise((937, 1548), f'{C.BRAND} {C.TITLE}', 27, t, row(11), grey, anchor='r')
    return o


def scene_summary(t):
    tiles = _floating_library(t, 110, 64.0, 140, 1.0)
    tiles += confetti(t, 65.0, (0, 5.5, 1), ['#ffe14d', '#ff2e93', '#19c3ff', '#ffffff'], 160, 90, 1.1, 3.2)
    look = backdrop('#e8372a', ambient=.68, vignette=.3, fog=(36, 60), shadow_extent=14, shadow_strength=.4)
    cam = front(32, yaw=math.sin((t - 64) * .45) * .07)
    card = _summary_card(t)
    o = Overlay()
    p = ease_back(prog(t, 64.1, .75), 1.1)
    if p > 0:
        breathe = 1 + .006 * math.sin((t - 66) * 2.1) * smooth(prog(t, 67, 1))
        o.layer(card.im, scale=mix(.86, 1, p) * breathe, offset=(0, (1 - p) * 1500 - 35),
                pivot=(540, (CARD[1] + CARD[3]) / 2))
    pulse = 1 + .035 * math.sin(t * 6.2)
    if t > 68.0:
        a = ease_back(prog(t, 68.0, .5))
        o.rect((540 - 420 * a * pulse, 1645 - 55 * pulse, 540 + 420 * a * pulse, 1645 + 55 * pulse), INK, 60)
        o.text((540, 1631), C.CALL_TO_ACTION.upper(), 37, PAPER, 'black', 'm', clamp(a), max_width=770)
    return tiles, cam, look, o
