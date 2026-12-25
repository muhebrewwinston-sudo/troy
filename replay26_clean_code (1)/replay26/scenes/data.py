"""0:12-0:32  The year as a city, the 24 h clock and the genre bubbles."""
from __future__ import annotations

import calendar
import math

import content as C
from easing import (blend, clamp, ease_back, ease_in, ease_in_out, ease_out, mix, prog, rgb, rgba,
                    smooth, spring, luminance)
from engine import Tile
from typography import INK, PAPER, Overlay
from .common import at, backdrop, front, motes, orbit, rnd

HEAT = [rgb(c) for c in ('#2b4cff', '#19c3ff', '#2ee6a6', '#ffd23f', '#ff6b4a', '#ff2e93')]
GOLD = rgb('#ffe14d')


def _heat(v):
    v = clamp(v) * (len(HEAT) - 1)
    i = min(int(v), len(HEAT) - 2)
    return blend(HEAT[i], HEAT[i + 1], v - i)


def _day_height(month, day):
    n = month * 31 + day
    season = .5 + .5 * math.sin(n / 365 * math.tau * 2.2 + .8)
    weekend = .55 if n % 7 in (5, 6) else 0
    return .2 + 2.3 * (.45 * rnd(n, 4) ** 1.5 + .35 * season) + weekend * rnd(n, 5)


def scene_calendar(t):
    tiles = []
    peak = (C.BIGGEST_DAY_MONTH - 1, C.BIGGEST_DAY_NUMBER - 1)
    exit_ = ease_in(prog(t, 18.35, .45))
    focus = ease_in_out(prog(t, 15.3, 1.3))
    px, pz = peak[0] - 5.5, (peak[1] - 15) * .66
    for month in range(12):
        for day in range(calendar.monthrange(int(C.YEAR), month + 1)[1]):
            x, z = month - 5.5, (day - 15) * .66
            p = prog(t, 12.3 + month * .07 + day * .022, .7)
            if p <= 0:
                continue
            is_peak = (month, day) == peak
            h = _day_height(month, day)
            colour = _heat((h - .2) / 2.6)
            glow, width = 0.0, .76
            if is_peak:
                h = 7.4 * spring(prog(t, 14.3, 1.1)) + h
                colour = blend(colour, GOLD, smooth(prog(t, 14.3, .4)))
                glow, width = .45 * smooth(prog(t, 14.3, .5)), .86
            else:
                colour = blend(colour, rgb('#17206b'), focus * .55)
            h = max(.06, h * ease_back(p) * (1 - exit_))
            tiles.append(Tile((x, h / 2, z), (width, h, .54 if not is_peak else .7), tint=colour,
                              radius=.09, glow=glow, gloss=.4))
    tiles.append(Tile((0, -.02, 0), (80, 1, 80), mesh='floor'))

    look = backdrop('#111a70', ambient=.55, vignette=.3, shadow_extent=14, shadow_strength=.8)
    yaw = mix(-.62, -.30, ease_out(prog(t, 12.3, 3.2))) + focus * .62
    cam = orbit(blend((0, .5, 0), (px, 4.2, pz), focus), mix(mix(84, 72, prog(t, 12.3, 3)), 44, focus),
                yaw, mix(.82, .36, focus), 28, shift=(0, mix(-.08, -.12, focus)))
    o = Overlay()
    o.brand(PAPER)
    if t < 15.55:
        o.headline(['And one day got', 'completely out of hand.'], t, 12.75, PAPER, 100, 195,
                   shadow=.7, out=15.4)
        fade = smooth(prog(t, 13.2, .4)) * (1 - focus)
        for month in range(12):
            x, y = cam.project((month - 5.5, 0, 16 * .66 + .3))
            o.text((x, y + 8), calendar.month_abbr[month + 1][0], 30, PAPER, 'black', 'm', fade)
    else:
        o.headline([C.BIGGEST_DAY], t, 15.6, PAPER, 210, 205, shadow=.7, out=18.45)
        top = cam.project((px, (7.4 + _day_height(*peak)) * (1 - exit_), pz))
        o.glow(top, 110, rgba('#ffe14d'), .45 * smooth(prog(t, 16.0, .5)) * (1 - exit_))
        out = 1 - smooth(prog(t, 18.35, .25))
        if t > 16.1 and out > 0:
            y = 1430
            o.rect((110, y - 40, 970, y + 230), (8, 10, 44, int(225 * out * smooth(prog(t, 16.1, .3)))), 48)
            if out > .9:
                o.odometer((540, y), C.BIGGEST_DAY_MINUTES, 130, t, 16.2, 1.0, rgba('#ffe14d'))
                times = C.BIGGEST_DAY_MINUTES / C.DAILY_AVERAGE
                o.rise((540, y + 160), f'minutes  •  {times:.1f}× your daily average', 33, t, 16.7,
                       PAPER, anchor='m', max_width=780)
    return tiles, cam, look, o


SKY = [(18.8, '#0b0b30'), (20.0, '#2b1c55'), (20.8, '#f29a7a'), (21.6, '#ffe9bd'), (22.3, '#ffc56b'),
       (22.9, '#e8653f'), (23.35, '#7d1650'), (23.85, '#0a0826'), (99, '#0a0826')]


def _sky(t):
    for (a, ca), (b, cb) in zip(SKY, SKY[1:]):
        if t <= b:
            return blend(rgb(ca), rgb(cb), (t - a) / (b - a))
    return rgb(SKY[-1][1])


def _hour_label(h):
    return f'{h % 12 or 12} {"AM" if h < 12 else "PM"}'


def scene_clock(t):
    tiles = []
    sweep = clamp((t - 19.55) / 3.9)
    hour_f = sweep * 24
    settled = ease_in_out(prog(t, 23.45, .4))
    hour = C.PEAK_HOUR if t >= 23.55 else min(23, int(hour_f))
    radius = 4.25
    exit_ = ease_in(prog(t, 25.3, .45))
    busiest = max(C.HOURS)
    for i in range(24):
        a = i / 24 * math.tau
        p = ease_back(prog(t, 18.8 + i * .028, .6))
        if p <= 0:
            continue
        active = i == hour
        level = C.HOURS[i] / busiest
        seen = clamp(hour_f - i + 1)
        h = (.3 + 2.7 * level ** 1.6 * seen) * p * (1 - exit_)
        colour = blend(rgb('#7a78b8'), _heat(level), seen)
        if active:
            h += .7 * (1 - exit_)
            colour = GOLD
        r = radius * (1 + exit_ * .9)
        tiles.append(Tile((math.sin(a) * r, h / 2, -math.cos(a) * r), (.82, max(.05, h), .82),
                          (0, -a, 0), tint=colour, radius=.2, glow=.5 if active else 0, gloss=.5))
    # Hand pointing at the current hour, plus a sun or moon riding the rim.
    a = mix(hour_f, C.PEAK_HOUR, settled) / 24 * math.tau
    tiles.append(Tile((math.sin(a) * 2.85, .12, -math.cos(a) * 2.85), (.13, .16, 1.5), (0, -a, 0),
                      tint=GOLD, radius=.06, glow=.6))
    day_time = 6 <= (a / math.tau * 24) % 24 < 19
    orb = (math.sin(a) * 5.55, .65 + .25 * math.sin(t * 3), -math.cos(a) * 5.55)
    tiles.append(Tile(orb, (.85,) * 3, tint=rgb('#ffcf33') if day_time else rgb('#dfe6ff'),
                      mesh='sphere', glow=.75, gloss=.8))
    tiles.append(Tile((0, -.02, 0), (60, 1, 60), mesh='floor'))

    sky = _sky(t)
    dark_bg = luminance(sky) < .5
    if dark_bg:
        tiles += motes(t, (1, .95, .8), 60, 12, 1, (.02, .08), (-9, -6), (9, 15))
    look = backdrop(sky, ambient=.6 if dark_bg else .66, vignette=.22, shadow_extent=10)
    cam = orbit((0, 0, 0), mix(46, 43, smooth(prog(t, 18.8, 6))), mix(-.35, .2, smooth(prog(t, 18.8, 6.8))),
                mix(1.15, .92, ease_in_out(prog(t, 18.8, 2.0))), 29, shift=(0, -.14))

    ink = PAPER if dark_bg else INK
    o = Overlay()
    o.brand(ink)
    if t < 23.75:
        o.headline(['Follow the sun', 'around your day.'], t, 19.0, ink, 112, 195, out=23.6)
    else:
        owl = C.LISTENER_TYPE
        o.headline(['You are a', f'{owl}.'], t, 23.8, PAPER, 138, 195,
                   accent=(owl, rgba('#ffe14d'), INK), out=25.45)
    cx, cy = cam.project((0, .4, 0))
    shown = 1 - smooth(prog(t, 25.3, .25))
    scale = 1 + .18 * math.exp(-max(0, t - 23.55) * 7) * (t >= 23.55)
    o.text((cx, cy - 75), _hour_label(hour), 140, ink if t < 23.55 else rgba('#ffe14d'), 'display', 'm',
           smooth(prog(t, 19.3, .3)) * shown, scale)
    o.text((cx, cy + 75), 'PEAK HOUR' if t >= 23.55 else 'NOW PLAYING', 26, ink, 'black', 'm',
           smooth(prog(t, 19.5, .3)) * shown)
    for label, h in (('MIDNIGHT', 0), ('6 AM', 6), ('NOON', 12), ('6 PM', 18)):
        a = h / 24 * math.tau
        x, y = cam.project((math.sin(a) * 2.45, 0, -math.cos(a) * 2.45))
        o.text((x, y - 10), label, 21, ink, 'bold', 'm', .75 * smooth(prog(t, 19.4, .4)) * shown)
    return tiles, cam, look, o


# layout centre (px), radius (px) and arrival time, largest genre first
BUBBLES = [((540, 735), 275, 28.7), ((300, 1180), 222, 28.0), ((795, 1155), 196, 27.3),
           ((370, 1550), 160, 26.65), ((735, 1500), 140, 26.15)]


def scene_genres(t):
    tiles = []
    o = Overlay()
    burst = ease_in(prog(t, 31.45, .55))
    cam = front(24)
    labels = []
    for i, ((name, pct, colour), (centre, radius, start)) in enumerate(zip(C.GENRES, BUBBLES)):
        p = prog(t, start, .9)
        if p <= 0:
            continue
        k = spring(p)
        bob = (math.sin(t * 1.9 + i * 2.1) * 12, math.cos(t * 1.6 + i * 1.3) * 15)
        px = centre[0] + bob[0] + (centre[0] - 540) * burst * 2.4
        py = centre[1] + bob[1] + (centre[1] - 1100) * burst * 2.0 - (1 - ease_out(p)) * 260
        d = radius * 2 / 100 * k
        pos = at(px, py)
        tiles.append(Tile(pos, (d, d, d), tint=rgb(colour), mesh='sphere', gloss=.75))
        for j in range(7):                               # little satellites
            a = t * (.9 + .15 * i) * (-1) ** i + j / 7 * math.tau
            r = d / 2 * 1.16
            s = .17 * k * (1 - burst)
            tiles.append(Tile((pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r * .32,
                               math.sin(a) * r), (s, s, s), (a, a * 1.3, 0), (i * 2 + j) % 12, radius=.03))
        labels.append((i, name, pct, colour, px, py, radius * k, p, start))
    tiles += motes(t, (1, 1, 1), 34, 21, 1, (.04, .14), (-9, -5))
    look = backdrop('#f4b8cf', ambient=.56, vignette=.16, shadow_extent=12, shadow_strength=.5,
                    light=(-.5, -.75, -.65))
    o.brand(INK)
    o.headline(['Turns out you', 'have a type.'], t, 25.95, INK, 122, 195,
               accent=('type', INK, PAPER), out=31.45)
    for i, name, pct, colour, px, py, radius, p, start in labels:
        alpha = smooth(prog(t, start + .22, .25)) * (1 - smooth(prog(t, 31.4, .15)))
        ink = INK if luminance(rgb(colour)) > .55 else PAPER
        value = int(round(pct * ease_out(prog(t, start + .2, .9))))
        o.text((px, py - radius * .34), f'{value}%', radius * .55, ink, 'display', 'm', alpha, shadow=.3)
        o.text((px, py + radius * .24), name.upper(), radius * .15, ink, 'black', 'm', alpha,
               max_width=radius * 1.65, shadow=.3)
    return tiles, cam, look, o
