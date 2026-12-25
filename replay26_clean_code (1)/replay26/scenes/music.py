"""0:32-0:54  Artist countdown, top song reveal and the top five chart."""
from __future__ import annotations

from functools import lru_cache
import math

import numpy as np

import content as C
from easing import (blend, ease_back, ease_in, ease_in_out, ease_out, mix, prog, rgb, rgba, shade, smooth, luminance)
from engine import Tile, TEX
from typography import INK, PAPER, Overlay
from .common import art_image, at, backdrop, confetti, front, motes, span

# countdown #5 -> #1
ARTIST_TIMES = [32.0, 33.9, 35.25, 36.6, 38.0]


def _split_flap(t, order, grid=8, size=8.6, centre=(540, 910)):
    """Portrait made of tiles that flip over to reveal the next artist."""
    tiles = []
    cell = size / grid
    cx, cy, _ = at(*centre)
    scatter = ease_in(prog(t, 41.3, .45))
    for row in range(grid):
        for col in range(grid):
            i = row * grid + col
            delay = (col + (grid - 1 - row)) / (2 * grid - 2) * .28
            index, angle, lift = 0, 0.0, 0.0
            for k in range(1, len(order)):
                p = ease_in_out(prog(t, ARTIST_TIMES[k] - .22 + delay, .36))
                if p > 0:
                    index, angle = (k, p * math.pi - math.pi) if p > .5 else (k - 1, p * math.pi)
                    lift = math.sin(p * math.pi) * 1.3
                    if p >= 1:
                        angle, lift = 0.0, 0.0
            intro = prog(t, ARTIST_TIMES[0] - .15 + delay, .6)
            if intro <= 0:
                continue
            k_in = ease_back(intro)
            x = cx + (col - (grid - 1) / 2) * cell
            y = cy + (row - (grid - 1) / 2) * cell
            z = lift + (1 - ease_out(intro)) * 9
            if scatter:
                x += (x - cx) * scatter * 1.6 + span(i, 41, -2, 2) * scatter
                y += (y - cy) * scatter * 1.6 + span(i, 42, -2, 2) * scatter
                z += scatter * span(i, 43, 3, 14)
                angle += scatter * span(i, 44, -5, 5)
            gap = .985 if angle == 0 else .93
            tiles.append(Tile((x, y, z), (cell * gap * k_in, cell * gap * k_in, .2),
                              (scatter * span(i, 45, -5, 5), angle, 0), TEX[f'artist_{order[index][0]}'],
                              uv_offset=(col / grid, row / grid), uv_scale=(1 / grid, 1 / grid),
                              radius=.025, gloss=.15))
    return tiles


def scene_artists(t):
    order = list(reversed(C.ARTISTS))                     # #5 first
    idx = max(i for i, s in enumerate(ARTIST_TIMES) if i == 0 or t >= s - .05)
    key, name, colour = order[idx]
    start = ARTIST_TIMES[idx]
    winner = idx == len(order) - 1

    previous = rgb(order[max(0, idx - 1)][2])
    bg = blend(previous, rgb(colour), prog(t, start - .15, .3))
    tiles = _split_flap(t, order)
    yaw = math.sin((t - 32) * 1.25) * .10
    cam = front(26, yaw=yaw, pitch=.02, zoom=1 + .035 * math.exp(-max(0, t - start) * 5))
    if winner:
        tiles += confetti(t, 38.15, (0, .8, .6), ['#ffe14d', '#ffffff', '#19c3ff', '#ff2e93'], 150, 5, 1.05, 3.0)
    tiles += motes(t, shade(bg, .45), 30, 33, 1, (.05, .2), (-9, -4))
    look = backdrop(bg, ambient=.7, vignette=.24, shadow_extent=10, shadow_strength=.6)

    ink = INK if luminance(rgb(colour)) > .42 else PAPER
    fade = 1 - smooth(prog(t, 41.3, .2))
    o = Overlay()
    o.brand(ink)
    if not winner:
        o.headline(['Who was in your', 'ears the most?'], t, 32.0, ink, 112, 195, out=37.8)
        rank = len(order) - idx
        o.pop((70, 1385), f'#{rank}', 250, t, start + .08, ink, anchor='l')
        o.rise((390, 1430), name.upper(), 84, t, start + .16, ink, 'display', max_width=620)
        o.rise((394, 1545), 'on repeat all year', 32, t, start + .24, ink, 'medium')
    else:
        o.headline(['Your number one'], t, 38.05, ink, 124, 230, 540, 'm', out=41.3)
        o.pill((540, 405), '#1 ARTIST', 34, t, 38.3, PAPER, INK, 'black')
        o.pop((540, 1365), name.upper(), 176, t, 38.2, ink, shadow=.35, out=41.3)
        value = int(C.TOP_ARTIST_MINUTES * ease_out(prog(t, 38.5, 1.3)))
        o.rise((540, 1545), f'{value:,} minutes together', 40, t, 38.5, ink, anchor='m', out=41.3)
        for j, (k2, n2, _) in enumerate(C.ARTISTS[1:]):
            p = ease_back(prog(t, 39.2 + j * .12, .45))
            if p <= 0 or fade <= 0:
                continue
            x, s = 180 + j * 240, 140 * p
            o.image(art_image(f'artist_{k2}'), (x - s / 2, 1710 - s / 2, x + s / 2, 1710 + s / 2), 28, fade)
            o.text((x, 1795), f'#{j + 2} {n2}', 23, ink, 'bold', 'm', smooth(prog(t, 39.35 + j * .12, .2)) * fade,
                   max_width=225)
    return tiles, cam, look, o


REVEAL = 44.0


def scene_top_song(t):
    title, artist, plays, cover = C.SONGS[0]
    tiles = []
    tex = TEX[f'cover_{cover}']
    lift = ease_back(prog(t, 41.75, .8))
    exit_ = ease_in(prog(t, 48.2, .45))
    cy = at(540, 790)[1]
    # Mystery sleeve: one continuous spin that accelerates, then eases onto the cover.
    spin = math.pi + math.pi * 7 * ease_in_out(prog(t, 42.0, REVEAL + .25 - 42.0))
    sway = math.sin((t - REVEAL - .25) * 1.4) * .22 * smooth(prog(t, REVEAL + .25, .5))
    angle = spin + sway
    facing = math.cos(angle) > 0
    slide = ease_back(prog(t, REVEAL + .35, .9), 1.1)
    size = 5.6 * lift * (1 + .12 * math.exp(-max(0, t - REVEAL - .2) * 6) * (t > REVEAL + .2))
    x = -1.15 * slide
    y = cy + math.sin(t * 1.7) * .12 + exit_ * 16
    tiles.append(Tile((x, y, 0), (size, size, .34), (0, angle if facing else angle - math.pi, 0),
                      tex if facing else -1, (1, 1, 1) if facing else rgb('#3d3a86'), radius=.1, gloss=.2))
    if slide > 0:
        tiles.append(Tile((x + 3.05 * slide, y, -.35), (5.15, 5.15, .12), (0, .0, -(t - REVEAL) * 3.1), tex,
                          (.05, .05, .065), mesh='vinyl', gloss=.6))
    orbit_p = ease_out(prog(t, REVEAL + .2, 1.2))
    if orbit_p > 0:
        for ring in range(2):
            for i in range(26):
                a = i / 26 * math.tau + t * (.55 if ring == 0 else -.38)
                r = (4.7 + ring * 1.25) * orbit_p * (1 + exit_)
                s = (.42 if ring == 0 else .28) * orbit_p
                tiles.append(Tile((math.cos(a) * r, cy + math.sin(a) * r * .34 + math.cos(a) * r * .1,
                                   math.sin(a) * r * .85), (s, s, .1), (a * .5, -a, a),
                                  TEX[f'cover_{C.SONGS[(i + ring) % 5][3]}'], radius=.04))
    tiles += confetti(t, REVEAL + .22, (0, cy, .5), ['#ffe14d', '#ff2e93', '#ffffff', '#19c3ff'], 140, 61, 1.0)
    for i in range(90):                                  # steady confetti fall
        fall = (span(i, 70, -11, 11) - max(0, t - 42) * span(i, 71, .8, 2.4) + 11) % 22 - 11
        s = span(i, 72, .1, .2) * smooth(prog(t, REVEAL, .6))
        tiles.append(Tile((span(i, 73, -7, 7), fall, span(i, 74, -7, -2)), (s, s * 1.8, .04),
                          (t * span(i, 75, -4, 4), t * span(i, 76, -4, 4), 0),
                          tint=rgb(['#ffe14d', '#ff2e93', '#f2eddf', '#0b4f6c'][i % 4]), radius=.02))

    reveal = smooth(prog(t, REVEAL - .05, .35))
    look = backdrop(blend(rgb('#0d0b2b'), rgb('#08a69d'), reveal), ambient=.68, vignette=.3,
                    shadow_extent=10, shadow_strength=.55)
    cam = front(30, yaw=math.sin(t * .7) * .12, zoom=mix(1, 1.04, prog(t, 44, 4)))
    o = Overlay()
    ink = INK if t > REVEAL + .1 else PAPER
    o.brand(ink)
    if t < REVEAL:
        o.headline(['And the song', 'you wore out?'], t, 41.9, PAPER, 124, 195, out=43.75)
        pulse = 1 + .08 * math.sin(t * 11)
        o.text((540, 1340), '?', 300, rgba('#ffe14d'), 'display', 'm', smooth(prog(t, 42.3, .3)), pulse)
    else:
        o.headline(['You wore out', 'this one.'], t, 44.05, INK, 124, 195, out=48.25)
        o.pop((540, 1270), title.upper(), 196, t, 44.3, PAPER, shadow=.5, out=48.2)
        o.rise((540, 1500), artist, 50, t, 44.55, INK, anchor='m', out=48.2)
        n = int(plays * ease_out(prog(t, 44.8, 1.4)))
        if t < 48.25:
            o.pill((540, 1630), f'{n} PLAYS', 40, t, 44.8, INK, PAPER, 'black')
    return tiles, cam, look, o


@lru_cache(maxsize=None)
def _accent(cover):
    """A saturated, dark-enough bar colour sampled from the cover art."""
    im = art_image(f'cover_{cover}').convert('RGB').resize((24, 24))
    pixels = [tuple(int(v) for v in p) for p in np.asarray(im).reshape(-1, 3)]
    best = max(pixels, key=lambda c: (max(c) - min(c)) * (1 - abs(sum(c) / 765 - .45)))
    colour = tuple(v / 255 for v in best)
    while luminance(colour) > .33:
        colour = shade(colour, -.12)
    return colour


def scene_chart(t):
    tiles = []
    o = Overlay()
    top = max(s[2] for s in C.SONGS)
    exit_ = ease_in(prog(t, 53.3, .45))
    cam = front(24, yaw=mix(.07, -.02, smooth(prog(t, 48.65, 4))), pitch=.03)
    rows = []
    for i, (title, artist, plays, cover) in enumerate(C.SONGS):
        start = 48.85 + i * .34
        py = 560 + i * 238
        p = prog(t, start, .7)
        if p <= 0:
            continue
        push = exit_ * (14 + i * 2) * (1 if i % 2 else -1)
        grow = ease_out(prog(t, start + .15, 1.1))
        width = (290 + 310 * plays / top) * grow
        x0 = 292
        if width > 20:
            bx, by, _ = at(x0 + width / 2, py)
            tiles.append(Tile((bx + push, by, -.35), (width / 100, 1.86, .7), tint=_accent(cover),
                              radius=.3, gloss=.45))
        cx, cy, _ = at(160, py)
        k = ease_back(p)
        tiles.append(Tile((cx + push, cy, .1), (2.0 * k, 2.0 * k, .45),
                          (0, (1 - ease_out(p)) * math.tau + math.sin(t * 2 + i) * .13, 0),
                          TEX[f'cover_{cover}'], radius=.09))
        rows.append((i, title, artist, plays, py, grow, width, start, push * 100))
    tiles += motes(t, rgb('#ff5d8f'), 26, 51, .6, (.06, .2), (-9, -5))
    look = backdrop('#f4efe1', ambient=.74, vignette=.12, shadow_extent=12, shadow_strength=.5)
    o.brand(INK)
    o.headline(['The songs you', 'kept closest.'], t, 48.75, INK, 116, 195,
               accent=('closest', rgba('#b00038'), PAPER), out=53.35)
    for i, title, artist, plays, py, grow, width, start, push in rows:
        a = smooth(prog(t, start + .3, .25))
        o.text((322 + push, py - 46), title, 46, PAPER, 'black', alpha=a, max_width=max(120, width - 50), shadow=.6)
        o.text((322 + push, py + 20), artist, 29, PAPER, 'medium', alpha=a, max_width=max(120, width - 50), shadow=.6)
        o.text((292 + width + 20 + push, py - 27), str(int(plays * grow)), 72, INK, 'display', alpha=a)
        if a > .5:
            o.dot((66 + push, py - 92), 30, INK)
            o.text((66 + push, py - 107), str(i + 1), 34, PAPER, 'black', 'm')
    return tiles, cam, look, o
