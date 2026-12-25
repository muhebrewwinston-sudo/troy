"""Procedural scene choreography for the 72-second Replay 26 film.

Every visible 3D object is generated from time and a fixed random seed. No
source animation frames are played back by this module.
"""
from __future__ import annotations
import math
import random
import numpy as np
from PIL import Image, ImageDraw
from engine import Tile, clamp, smooth, ease_out, ease_back, mix, hex_color
from typography import Overlay, count, format_number

ALBUM = list(range(12))
ARTIST = {'juno': 12, 'aya': 13, 'ferries': 14, 'kofi': 15, 'mara': 16}
COVER = {'glass': 17, 'wave': 18, 'monsoon': 19, 'ember': 20, 'velvet': 21}
CREAM = hex_color('#f2eddf')
YELLOW = hex_color('#f5c400')
BLUE = hex_color('#2439ed')
PINK = hex_color('#efb5c8')
TEAL = hex_color('#08a69d')
RED = hex_color('#ed2c1b')
BLACK = (0.008, 0.008, 0.012)
WHITE = (1, 1, 1)
INK = (12, 12, 12, 255)
PAPER = (255, 255, 255, 255)


def lerp_color(a, b, p):
    return tuple(mix(a[i], b[i], clamp(p)) for i in range(3))


def flying_tiles(t, start, end, n=180, spread=12, seed=1, ybase=0):
    rng = random.Random(seed)
    tiles = []
    for i in range(n):
        x, y, z = rng.uniform(-spread, spread), rng.uniform(-spread*.7, spread*.7), rng.uniform(-7, 7)
        p = ease_out((t-start-rng.random()*.35)/(end-start))
        x *= 1+.25*(1-p)
        y = mix(y+8, y, p)
        tiles.append(Tile((x, y+ybase, z), (rng.uniform(.25, .8),)*2+(.10,),
                          (t*rng.uniform(-2, 2), t*rng.uniform(-2, 2), t*rng.uniform(-2, 2)),
                          rng.choice(ALBUM)))
    return tiles


def scene_day(t):
    tiles = []
    # Seven-row block digits, four quadrants. Each quadrant has three albums.
    glyphs = {
        '2': ['0111110','1111111','0000011','0000110','1111100','1111110','1111111','1111111','0111110'],
        '0': ['0111110','1111111','1100011','1100011','1100011','1100011','1100011','1111111','0111110'],
        '6': ['0111110','1111111','1100000','1100000','1111110','1111111','1100011','1111111','0111110'],
    }
    positions = [('2', -4.25, 3.5), ('0', 4.25, 3.5), ('2', -4.25, -4.6), ('6', 4.25, -4.6)]
    idx = 0
    rng = random.Random(26)
    for gi, (glyph, ox, oy) in enumerate(positions):
        rows = glyphs[glyph]
        for row, line in enumerate(rows):
            for col, bit in enumerate(line):
                if bit != '1':
                    continue
                x, y = ox+(col-3)*.91, oy+(4-row)*.91
                tex = gi*3 + (0 if row < 3 else 1 if row < 6 else 2)
                order = idx/365
                p = ease_back((t-.25-order*3.15)/.55)
                if t < .25+order*3.15:
                    continue
                # Tiles arrive on a sweeping diagonal ribbon, then settle.
                sx = 10*math.sin(order*11) + rng.uniform(-2, 2)
                sy = 10*math.cos(order*8) + rng.uniform(-2, 2)
                sz = rng.uniform(2, 9)
                xx, yy, zz = mix(sx, x, p), mix(sy, y, p), mix(sz, 0, p)
                rx, ry = (1-p)*rng.uniform(-3, 3), (1-p)*rng.uniform(-3, 3)
                if t > 5.45:
                    q = ease_out((t-5.45-order*.12)/.65)
                    xx += (x*.9+rng.uniform(-2, 2))*q
                    yy += (y*.5+rng.uniform(-1, 3))*q
                    zz += 10*q
                    rx += q*rng.uniform(-5, 5)
                tiles.append(Tile((xx, yy, zz), (.86*p, .86*p, .13), (rx, ry, 0), tex))
                idx += 1
    bg = lerp_color(CREAM, YELLOW, (t-5.75)/.35)
    eye = (0, 0, mix(34, 32, smooth(t/4)))
    target = (0, 0, 0)
    o = Overlay(1080, 1920)
    dark = t < 5.9
    o.brand(dark)
    o.reveal((64, 170), ['Every day', 'you pressed play.'], 76, INK, (t-.15)/.65, False, True)
    day = count(t, .05, 3.9, 365, 1)
    o.text((64, 1700), f'Day {day}', 80, INK, True)
    return tiles, bg, eye, target, 42, o


def scene_minutes(t):
    # 365 upright album dominoes around a slowly straightening spiral.
    tiles = []
    rng = random.Random(365)
    n = 365
    for i in range(n):
        u = i/(n-1)
        a = u*math.tau*1.12 + .5
        radius = mix(8.7, 7.4, u)
        x, z = radius*math.cos(a), radius*math.sin(a)
        arrive = ease_back((t-6.0-u*1.15)/.6)
        if arrive <= 0:
            continue
        fall = smooth((t-7.0-u*2.0)/.45)
        # At first the camera is inside the arc; later the full ring is visible.
        y = .25 + (1-arrive)*8
        lean = fall*1.42
        tiles.append(Tile((x*arrive, y, z*arrive), (.82, 1.5, .13),
                          (lean*math.sin(a), -a+math.pi/2, lean*math.cos(a)), i%12))
        if t > 11.85:
            q = ease_out((t-11.85-u*.25)/.65)
            tiles[-1].p = (x*(1+q), y+q*rng.uniform(-2, 5), z*(1+q))
            tiles[-1].r = (lean+q*4, -a+q*3, q*2)
    zoom = smooth((t-8.7)/1.5)
    eye = (mix(1, 0, zoom), mix(2.5, 21, zoom), mix(4, 24, zoom))
    target = (mix(4, 0, zoom), 0, mix(4, 0, zoom))
    bg = lerp_color(YELLOW, BLUE, (t-12.05)/.35)
    o = Overlay(1080, 1920)
    o.brand(t < 12.2)
    if t < 10.45:
        o.reveal((64, 170), ['One minute', 'led to another.'], 76, INK, (t-6.35)/.65, False, True)
    else:
        o.reveal((64, 170), ["That's 33½ days", 'without a pause.'], 72, INK, (t-10.45)/.55, False, True)
    if t > 9.1:
        minutes = count(t, 9.1, 11.45, 48213)
        o.text((540, 960), format_number(minutes), 116, INK, True, 'mm')
        o.text((540, 1040), 'minutes', 43, INK, False, 'mm')
    return tiles, bg, eye, target, 45, o


def scene_calendar(t):
    tiles = []
    rng = random.Random(1408)
    # 12 month strips, seven days across and five weeks deep.
    for month in range(12):
        for day in range(31):
            col, row = day % 7, day//7
            x = (month-5.5)*1.45 + (col-3)*.16
            z = (row-2)*1.05
            peak = 7.8 if month == 7 and day == 13 else rng.uniform(.25, 3.4)*(1+.25*math.sin(day))
            p = ease_back((t-12.25-(month*.025+day*.004))/.8)
            if p <= 0:
                continue
            h = peak*p
            if t > 18.35:
                q = ease_out((t-18.35-rng.random()*.25)/.65)
                h *= 1-q
                z += q*rng.uniform(-3, 5)
            tex = month%12 if not (month == 7 and day == 13) else 8
            tint = (1.35, 1.35, 1.25) if month == 7 and day == 13 else (1, 1, 1)
            tiles.append(Tile((x, h/2-1.7, z), (1.18, max(.08, h), .88), (0, 0, 0), tex, tint))
    zoom = smooth((t-15.4)/1.0)
    eye = (mix(11, 4, zoom), mix(12, 8, zoom), mix(25, 18, zoom))
    target = (mix(0, .6, zoom), mix(-.5, 1.5, zoom), 0)
    bg = lerp_color(BLUE, hex_color('#050526'), (t-18.45)/.4)
    o = Overlay(1080, 1920)
    o.brand(False)
    if t < 15.9:
        o.reveal((64, 170), ['And one day got', 'completely out of hand.'], 70, PAPER, (t-13.0)/.65, False, True)
        for i, m in enumerate(['JAN', 'FEB', 'MAR', 'APR']):
            o.text((90+i*250, 1550), m, 38, PAPER, True)
    else:
        o.reveal((64, 130), ['14 August'], 92, PAPER, (t-15.9)/.45, False, True)
        minutes = count(t, 16.0, 16.65, 612, 548)
        o.text((66, 260), f'{minutes} minutes. Your average is 132.', 31, PAPER)
    return tiles, bg, eye, target, 43, o


def scene_clock(t):
    tiles = []
    rng = random.Random(24)
    hour_float = clamp((t-19.65)/4.0)*23
    hour = int(hour_float+.001)
    for i in range(24):
        a = i/24*math.tau-math.pi/2
        x, z = 6.8*math.sin(a), 6.8*math.cos(a)
        p = ease_back((t-18.65-i*.018)/.7)
        if p <= 0:
            continue
        active = 1 if i == hour else 0
        h = (.65 + .12*math.sin(i*2.1) + active*.65)*p
        if t > 25.35:
            q = ease_out((t-25.35-i*.008)/.65)
            h *= 1-q
            x *= 1+q*.5
            z *= 1+q*.5
        tiles.append(Tile((x, h/2, z), (1.05, h, .85), (0, -a, 0), i%12,
                          (1.3, 1.25, 1.05) if active else (1, 1, 1)))
    # Fine clock ticks are flat ivory tiles.
    for i in range(60):
        a = i/60*math.tau
        tiles.append(Tile((5.35*math.sin(a), .03, 5.35*math.cos(a)), (.035, .035, .16), (0, -a, 0), -1, (.8, .78, .65)))
    colors = [hex_color('#050526'), hex_color('#17143e'), hex_color('#e59b82'), hex_color('#f5edda'),
              hex_color('#f3bd72'), hex_color('#df7049'), hex_color('#8d174d'), hex_color('#070626')]
    phases = [18.5, 20.0, 20.9, 21.8, 22.5, 23.0, 23.35, 23.8]
    bg = colors[-1]
    for i in range(len(phases)-1):
        if phases[i] <= t <= phases[i+1]:
            bg = lerp_color(colors[i], colors[i+1], (t-phases[i])/(phases[i+1]-phases[i]))
            break
    if t < phases[0]: bg = colors[0]
    if t > 25.4: bg = lerp_color(colors[-1], PINK, (t-25.4)/.35)
    dark_text = 20.75 < t < 23.15 or t > 25.65
    eye = (0, mix(18, 16, smooth((t-19)/5)), mix(14, 16, smooth((t-19)/5)))
    o = Overlay(1080, 1920)
    o.brand(dark_text)
    ink = INK if dark_text else PAPER
    if t < 23.8:
        o.reveal((64, 170), ['Follow the sun', 'around your day.'], 74, ink, (t-19.25)/.55, False, True)
    else:
        yellow = (255, 238, 128, 255)
        o.reveal((64, 170), ['You are a', 'night owl.'], 78, yellow, (t-23.8)/.5, False, True)
    label = '12 AM' if hour == 0 else f'{hour} AM' if hour < 12 else '12 PM' if hour == 12 else f'{hour-12} PM'
    o.text((540, 990), label, 116, (255, 238, 128, 255) if t > 23.8 else ink, True, 'mm')
    o.text((540, 1370), 'Noon', 29, ink, False, 'mm')
    return tiles, bg, eye, (0, 0, 0), 43, o


def scene_genres(t):
    tiles = []
    rng = random.Random(5)
    # Five spherical mosaics suspended by thin cords.
    specs = [
        ('Indie Pop', 34, 0, 5.0, 2.0, (1.25, .12, .10)),
        ('Electronic', 18, -3.8, .7, 1.25, (1.25, 1.1, .08)),
        ('Afrobeats', 24, 3.8, .7, 1.45, (.12, .12, 1.35)),
        ('R&B', 14, -3.0, -3.1, 1.0, (.08, 1.15, .45)),
        ('Amapiano', 10, 3.0, -3.1, .85, (.15, .15, .18)),
    ]
    starts = [28.0, 26.8, 27.25, 26.0, 26.1]
    for si, (name, pct, cx, cy, radius, tint) in enumerate(specs):
        p = ease_back((t-starts[si])/.85)
        if p <= 0:
            continue
        rr = radius*p
        for j in range(190):
            # Fibonacci sphere gives an even, non-overlapping tile distribution.
            yy = 1-2*(j+.5)/190
            a = j*math.pi*(3-math.sqrt(5)) + t*.12*(1 if si%2 else -1)
            r = math.sqrt(1-yy*yy)
            v = np.array([r*math.cos(a), yy, r*math.sin(a)])
            pos = v*rr + np.array([cx, cy, 0])
            size = .20*radius*p
            tiles.append(Tile(tuple(pos), (size, size, .10), (v[1]*.4, a, v[0]*.3), (j+si*2)%12, tint))
        if t > 31.35:
            q = ease_out((t-31.35)/.65)
            for tile in tiles[-190:]:
                x, y, z = tile.p
                tile.p = (x+(x-cx)*q*1.5, y+(y-cy)*q*1.5-3*q*q, z+q*rng.uniform(-2, 4))
                tile.r = tuple(v+q*4 for v in tile.r)
    bg = lerp_color(PINK, hex_color('#09b85b'), (t-31.75)/.3)
    eye = (0, 0, 25)
    o = Overlay(1080, 1920)
    o.brand(t < 31.9)
    o.reveal((64, 170), ['Turns out you', 'have a type.'], 76, INK if t < 31.9 else PAPER, (t-26.25)/.55, False, True)
    # Positions projected to screen using the fixed front camera.
    positions = [(540, 530), (250, 900), (830, 900), (290, 1270), (790, 1270)]
    for si, (name, pct, cx, cy, radius, tint) in enumerate(specs):
        if t < starts[si]+.35:
            continue
        value = count(t, starts[si]+.25, starts[si]+1.25, pct)
        x, y = positions[si]
        fs = 39 if si == 0 else 28 if si < 3 else 23
        o.text((x, y), name, fs, PAPER if si != 1 else INK, True, 'mm')
        o.text((x, y+fs*.9), f'{value}%', fs, PAPER if si != 1 else INK, True, 'mm')
    return tiles, bg, eye, (0, 0, 0), 42, o


def portrait_tiles(name, t, start, flip=0, scatter=0, small=False):
    tiles = []
    rng = random.Random(name)
    n = 22 if not small else 10
    span = 9.0 if not small else 2.0
    cell = span/n
    for row in range(n):
        for col in range(n):
            x, y = (col-(n-1)/2)*cell, (row-(n-1)/2)*cell
            delay = (row+col)/(2*n)*.35
            p = ease_back((t-start-delay)/.55)
            if p <= 0:
                continue
            z = (1-p)*rng.uniform(-4, 5)
            angle = flip
            # Vertical louvers settle completely before the next transition.
            angle += (1-p)*math.pi*.5
            if p > .995:
                angle = flip
            tiles.append(Tile((x, y, z), (cell*.96*p, cell*.96*p, .10), (0, angle, 0), ARTIST[name],
                              (1, 1, 1), 1, (col/n, row/n), (1/n, 1/n)))
            if scatter:
                q = scatter
                tiles[-1].p = (x*(1+q)+rng.uniform(-2, 2)*q, y*(1+q)+rng.uniform(-2, 2)*q, z+q*8)
                tiles[-1].r = (q*rng.uniform(-4, 4), angle+q*4, q*rng.uniform(-4, 4))
    return tiles


def scene_artists(t):
    # #5 -> #1, each portrait built from a 22 x 22 grid of textured tiles.
    schedule = [(31.85, 'juno', '#5', 'Juno Park', '#09b85b'),
                (34.0, 'aya', '#4', 'Aya Sol', '#f5c400'),
                (35.15, 'ferries', '#3', 'The Night Ferries', '#2852df'),
                (36.3, 'kofi', '#2', 'Kofi Lumen', '#08a69d'),
                (37.45, 'mara', '', 'Mara Vale', '#ed2c1b')]
    current = schedule[0]
    for item in schedule:
        if t >= item[0]: current = item
    start, name, rank, display, color = current
    idx = schedule.index(current)
    next_start = schedule[idx+1][0] if idx+1 < len(schedule) else 41.5
    flip = smooth((t-(next_start-.35))/.35)*math.pi*.52 if idx < 4 else 0
    scatter = ease_out((t-41.25)/.6) if name == 'mara' else 0
    tiles = portrait_tiles(name, t, start, flip, scatter)
    # Additional thumbnails under the winner.
    if name == 'mara' and t > 39.0:
        for j, nm in enumerate(['kofi', 'ferries', 'aya', 'juno']):
            p = ease_back((t-39-j*.16)/.5)
            if p > 0:
                tiles.append(Tile(((j-1.5)*2.25, -7.2, .2), (1.85*p, 1.85*p, .12), (0, 0, 0), ARTIST[nm]))
    bg = lerp_color(hex_color(color), hex_color('#07534c'), (t-41.4)/.4) if name == 'mara' else hex_color(color)
    eye = (0, 0, 25)
    o = Overlay(1080, 1920)
    dark_text = name in ('juno', 'aya')
    o.brand(dark_text)
    ink = INK if dark_text else PAPER
    if name != 'mara':
        o.reveal((64, 150), ['Who was in', 'your ears the most?'], 72, ink, (t-start)/.45, False, True)
        o.text((64, 1380), rank, 142, ink, True)
        o.text((68, 1560), display, 62, ink)
    else:
        o.reveal((64, 170), ['Your number one'], 72, PAPER, (t-start)/.5, False, True)
        o.text((540, 1300), 'Mara Vale', 138, PAPER, True, 'mm')
        o.text((540, 1430), '6,904 minutes together', 39, PAPER, False, 'mm')
        if t > 39.0:
            for j, label in enumerate(['2 Kofi Lumen', '3 Night Ferries', '4 Aya Sol', '5 Juno Park']):
                o.text((190+j*235, 1740), label, 23, PAPER, True, 'mm')
    return tiles, bg, eye, (0, 0, 0), 42, o


def scene_top_song(t):
    tiles = []
    rng = random.Random(212)
    # Confetti carpet left by the exploding portraits.
    for i in range(180):
        x, z = rng.uniform(-13, 13), rng.uniform(-6, 5)
        y = -6.7+rng.uniform(-.12, .12)
        tiles.append(Tile((x, y, z), (.45, .07, .45), (0, rng.random()*6, 0), i%12))
    reveal = smooth((t-43.75)/.65)
    spin = (1-reveal)*math.pi*2 + math.sin(t*.8)*.08
    # Vinyl disc, approximated by concentric dark tile rings behind the sleeve.
    if reveal > .05:
        for i in range(90):
            a = i/90*math.tau
            r = 2.35
            tiles.append(Tile((1.1+math.cos(a)*r, .2+math.sin(a)*r, -.35), (.22, .22, .12), (0, 0, a), -1, (.035, .035, .045)))
    tiles.append(Tile((-.65, .2, 0), (5.1, 5.1, .22), (0, spin, 0), COVER['glass'] if reveal > .45 else 11))
    # Two orbiting rings of tiny sleeves.
    orbit_p = ease_out((t-44.1)/1.0)
    for ring in range(2):
        for i in range(72):
            a = i/72*math.tau + t*(.65 if ring == 0 else -.45)
            r = (5.0+ring*1.15)*orbit_p
            x, y = math.cos(a)*r, math.sin(a)*r*.48+.2
            z = math.sin(a)*2.0
            tiles.append(Tile((x-.4, y, z), (.28, .28, .07), (a*.2, -a, a), COVER['glass']))
    if t > 48.1:
        q = ease_out((t-48.1)/.55)
        for tile in tiles:
            x, y, z = tile.p
            tile.p = (x*(1+q*.5), y+q*rng.uniform(-3, 5), z+q*5)
            tile.r = tuple(v+q*3 for v in tile.r)
    bg = lerp_color(hex_color('#07534c'), TEAL, smooth((t-43.5)/.8))
    bg = lerp_color(bg, CREAM, (t-48.35)/.35)
    eye = (0, 0, 23)
    o = Overlay(1080, 1920)
    o.brand(t > 48.5)
    ink = INK if t > 43.65 else PAPER
    if t < 43.85:
        o.reveal((64, 170), ['And the song you', 'wore out?'], 76, PAPER, (t-41.75)/.55, False, True)
        o.text((540, 800), '?', 180, PAPER, True, 'mm')
    else:
        o.reveal((64, 170), ['You wore out', 'this one.'], 76, INK, (t-43.85)/.5, False, True)
        o.text((540, 1240), 'Glass Hours', 126, INK, True, 'mm')
        o.text((540, 1370), 'Kofi Lumen', 43, INK, False, 'mm')
        plays = count(t, 44.1, 45.6, 212)
        o.text((540, 1440), f'{plays} plays, all in orbit', 34, INK, False, 'mm')
    return tiles, bg, eye, (0, 0, 0), 42, o


def scene_shelves(t):
    tiles = []
    rng = random.Random(5)
    songs = [('Glass Hours', 'Kofi Lumen', 212, 'glass'), ('Neon Tide', 'Mara Vale', 188, 'wave'),
             ('Monsoon', 'Aya Sol', 171, 'monsoon'), ('Ember', 'The Night Ferries', 154, 'ember'),
             ('Velvet', 'Juno Park', 139, 'velvet')]
    for row, (title, artist, plays, cover) in enumerate(songs):
        start = 48.75+row*.32
        p = ease_out((t-start)/1.25)
        visible = max(1, int(plays/8*p))
        y = 5.6-row*2.75
        # White shelf slab.
        tiles.append(Tile((0, y-.85, -.3), (13.7, .16, 1.25), (0, 0, 0), -1, (1.05, 1.03, .96)))
        for j in range(visible):
            x = -5.6+j*.064
            tiles.append(Tile((x, y, 0), (.052, 1.5, .78), (0, 0, 0), COVER[cover]))
        tiles.append(Tile((-6.25, y, .1), (1.5, 1.5, .13), (0, 0, 0), COVER[cover]))
    if t > 53.25:
        q = ease_out((t-53.25)/.55)
        for tile in tiles:
            x, y, z = tile.p
            tile.p = (x*(1-q*.8), y*(1-q*.2), z+q*8)
            tile.r = (q*2, q*3, q)
    bg = lerp_color(CREAM, hex_color('#b00038'), (t-53.45)/.3)
    eye = (1.2, 1.0, 29)
    o = Overlay(1080, 1920)
    o.brand(t < 53.6)
    o.reveal((64, 150), ['The songs you', 'kept closest.'], 74, INK if t < 53.6 else PAPER, (t-48.8)/.55, False, True)
    for row, (title, artist, plays, cover) in enumerate(songs):
        start = 48.75+row*.32
        if t < start+.35:
            continue
        value = count(t, start+.25, start+1.4, plays)
        y = 500+row*290
        o.text((96, y), title, 43, INK, True)
        title_w = o.d.textlength(title, font=__import__('typography').font(43, True))
        o.text((110+title_w, y+10), artist, 28, (70, 65, 58, 255))
        o.text((980, y), str(value), 43, INK, True, 'ra')
    return tiles, bg, eye, (0, 0, 0), 42, o


MONTHS = [
    ('JAN', 'January', 'Neon Tide', '#ae0036'), ('FEB', 'February', 'Glass Hours', '#08a69d'),
    ('MAR', 'March', 'Ember', '#ed6508'), ('APR', 'April', 'Low Orbit', '#21134f'),
    ('MAY', 'May', 'Salt & Sun', '#f5c400'), ('JUN', 'June', 'Velvet', '#710044'),
    ('JUL', 'July', 'Monsoon', '#329bd4'), ('AUG', 'August', 'Paper Moon', '#eee9dc'),
    ('SEP', 'September', 'Wildfire', '#e82916'), ('OCT', 'October', 'Jade', '#54b900'),
    ('NOV', 'November', 'Afterglow', '#df5e91'), ('DEC', 'December', 'Static', '#08090d'),
]


def scene_months(t):
    month_duration = .535
    mi = min(11, max(0, int((t-53.65)/month_duration)))
    local = (t-53.65)-mi*month_duration
    abbr, full, song, color = MONTHS[mi]
    tiles = []
    rng = random.Random(mi+100)
    # Nested square-tile rings create a tunnel rushing toward the camera.
    for ring in range(8):
        radius = 1.25+ring*.78
        n = 16+ring*8
        z = -ring*.65 + (local/month_duration)*3.2
        for j in range(n):
            a = j/n*math.tau + ring*.12
            x, y = math.cos(a)*radius, math.sin(a)*radius*1.25
            tiles.append(Tile((x, y, z), (.43+ring*.035, .43+ring*.035, .12),
                              (0, 0, a+math.pi/2), (j+ring+mi)%12))
    bg = hex_color(color)
    if mi == 11 and local > month_duration*.7:
        bg = lerp_color(bg, BLACK, (local/month_duration-.7)/.3)
    eye = (0, 0, 21)
    o = Overlay(1080, 1920)
    dark_text = mi in (2, 4, 6, 7, 8, 9)
    o.brand(dark_text)
    ink = INK if dark_text else PAPER
    o.text((64, 160), f'On repeat in {full}', 34, ink)
    o.text((64, 202), song, 56, ink, True)
    o.text((540, 970), abbr, 116, ink, True, 'mm')
    return tiles, bg, eye, (0, 0, 0), 45, o


def scene_totals(t):
    tiles = flying_tiles(t, 60.0, 60.8, 260, 11, 1284)
    # Calm, slow drift after the initial explosion.
    for i, tile in enumerate(tiles):
        x, y, z = tile.p
        tile.p = (x+math.sin(t*.3+i)*.3, y+math.cos(t*.25+i)*.25, z)
    bg = BLACK
    eye = (0, 0, 25)
    o = Overlay(1080, 1920)
    o.brand(False)
    yellow = (255, 211, 20, 255)
    coral = (255, 91, 63, 255)
    songs = count(t, 60.45, 61.55, 1284)
    albums = count(t, 61.15, 62.25, 476)
    artists = count(t, 61.85, 63.05, 312)
    if t > 60.4:
        o.text((64, 220), format_number(songs), 142, yellow, True)
        o.text((70, 375), 'different songs', 31, PAPER, True)
    if t > 61.1:
        o.text((64, 520), format_number(albums), 142, PAPER, True)
        o.text((70, 675), 'albums', 31, PAPER, True)
    if t > 61.8:
        o.text((64, 820), format_number(artists), 142, coral, True)
        o.text((70, 975), 'artists', 31, PAPER, True)
    return tiles, bg, eye, (0, 0, 0), 45, o


def summary_border(t):
    tiles = []
    rng = random.Random(2026)
    p = ease_out((t-63.75)/1.65)
    # A dense, colorful square-tile frame around the cream report card.
    for side in range(4):
        n = 28 if side < 2 else 46
        for j in range(n):
            q = j/(n-1)
            if side == 0: x, y = -7.1+q*14.2, 11.4
            elif side == 1: x, y = -7.1+q*14.2, -11.4
            elif side == 2: x, y = -7.1, -11.4+q*22.8
            else: x, y = 7.1, -11.4+q*22.8
            for row in range(3):
                xx, yy = x, y
                if side < 2: yy += (row-1)*.48*(1 if side == 0 else -1)
                else: xx += (row-1)*.48*(1 if side == 3 else -1)
                delay = (j/n)*.7
                pp = ease_back((t-63.8-delay)/.6)
                if pp <= 0: continue
                tiles.append(Tile((xx, yy, (1-pp)*rng.uniform(-3, 5)), (.45*pp, .45*pp, .13),
                                  ((1-pp)*3, (1-pp)*2, 0), (j+row+side*3)%12))
    # The card itself is a thin, untextured cube.
    tiles.append(Tile((0, 0, -.3), (12.25*p, 20.7*p, .15), (0, 0, 0), -1, (.95, .93, .86)))
    return tiles


def scene_summary(t):
    tiles = summary_border(t)
    bg = BLACK
    eye = (0, 0, 31)
    o = Overlay(1080, 1920)
    # No corner brand on the final report card.
    reveal = smooth((t-65.55)/.55)
    if reveal <= 0:
        return tiles, bg, eye, (0, 0, 0), 43, o
    # Card coordinates are matched to the source's 1080 x 1920 layout.
    o.text((194, 220), 'My 2026', 132, INK, True)
    o.text((198, 365), 'in sound', 70, (224, 45, 30, 255), True)
    o.line(((198, 495), (882, 495)), INK, 3)
    o.text((198, 530), 'Minutes', 28, (90, 85, 75, 255))
    o.text((880, 530), '33½ days straight', 25, (90, 85, 75, 255), False, 'ra')
    minutes = count(t, 65.65, 67.0, 48213)
    o.text((190, 565), format_number(minutes), 122, INK, True)
    o.line(((198, 735), (882, 735)), INK, 3)
    o.text((198, 765), 'Top artists', 27, (90, 85, 75, 255))
    o.text((555, 765), 'Top songs', 27, (90, 85, 75, 255))
    artists = ['Mara Vale', 'Kofi Lumen', 'Night Ferries', 'Aya Sol', 'Juno Park']
    songs = ['Glass Hours', 'Neon Tide', 'Monsoon', 'Ember', 'Velvet']
    for i in range(5):
        y = 815+i*54
        o.text((198, y), str(i+1), 35, (224, 45, 30, 255), True)
        o.text((235, y), artists[i], 34, INK, True)
        o.text((555, y), str(i+1), 35, (224, 45, 30, 255), True)
        o.text((592, y), songs[i], 34, INK, True)
    o.line(((198, 1120), (882, 1120)), INK, 3)
    o.text((198, 1150), 'Top genre', 26, (90, 85, 75, 255))
    o.text((555, 1150), 'Biggest day', 26, (90, 85, 75, 255))
    o.text((198, 1185), 'Indie Pop', 48, INK, True)
    o.text((555, 1185), '14 August', 48, INK, True)
    o.text((198, 1270), 'Peak hour', 26, (90, 85, 75, 255))
    o.text((555, 1270), 'Top album', 26, (90, 85, 75, 255))
    o.text((198, 1305), '11 PM', 48, INK, True)
    o.text((555, 1305), 'Low Orbit', 48, INK, True)
    # Listening histogram with the August peak highlighted.
    rng = random.Random(365)
    base = 1630
    for i in range(180):
        h = rng.randint(12, 100) + int(35*math.sin(i*.17)**2)
        if i == 112: h = 245
        c = (224, 45, 30, 255) if i == 112 else (100, 96, 82, 255)
        o.line(((200+i*3.75, base), (200+i*3.75, base-h)), c, 2)
    o.text((198, 1680), 'Night owl', 31, INK, True)
    o.text((880, 1680), 'BitChord Replay 26', 31, INK, False, 'ra')
    return tiles, bg, eye, (0, 0, 0), 43, o


def get_scene(t):
    if t < 6.0: return scene_day(t)
    if t < 12.35: return scene_minutes(t)
    if t < 18.8: return scene_calendar(t)
    if t < 25.75: return scene_clock(t)
    if t < 32.0: return scene_genres(t)
    if t < 41.75: return scene_artists(t)
    if t < 48.65: return scene_top_song(t)
    if t < 53.75: return scene_shelves(t)
    if t < 60.25: return scene_months(t)
    if t < 64.0: return scene_totals(t)
    return scene_summary(t)


def render_frame(renderer, t, width=1080, height=1920):
    tiles, bg, eye, target, fov, overlay = get_scene(t)
    im = renderer.render(tiles, bg, eye, target, fov)
    if (width, height) != (1080, 1920):
        overlay.im = overlay.im.resize((width, height), Image.Resampling.LANCZOS)
    return overlay.composite(im)
