"""Texture loading, with generated stand-in art for anything that is missing.

Real artwork in ``assets/`` (for example from ``extract_assets.py``) always
wins. Only files that do not exist are generated, in memory, so the film can be
rendered on a fresh checkout without ever overwriting your own images.

Run ``python3 artwork.py`` to preview the full texture set.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
SIZE = 512
_S = SIZE * 2  # drawing resolution, downsampled for clean edges

ARTIST_KEYS = ('juno', 'aya', 'ferries', 'kofi', 'mara')
COVER_KEYS = ('glass', 'wave', 'monsoon', 'ember', 'velvet')
NAMES = ([f'album_{i:02d}' for i in range(12)]
         + [f'artist_{n}' for n in ARTIST_KEYS]
         + [f'cover_{n}' for n in COVER_KEYS])

PALETTES = [
    ('#1b1464', '#ff5a5f', '#ffd166', '#fff4e0'),
    ('#06373a', '#08a69d', '#f5c400', '#f2eddf'),
    ('#2a0a3d', '#d6336c', '#ff922b', '#ffe8cc'),
    ('#0b132b', '#2439ed', '#5bc0be', '#efb5c8'),
    ('#3d0c02', '#ed2c1b', '#ff9f1c', '#fff1d0'),
    ('#10240f', '#54b900', '#d9ed92', '#f8fbe9'),
    ('#1d1d2c', '#7b2cbf', '#e0aaff', '#f5f0ff'),
    ('#002147', '#329bd4', '#f5edda', '#ff6b35'),
    ('#3b0a2a', '#df5e91', '#f9c5d1', '#2439ed'),
    ('#111111', '#e8e2d0', '#f5c400', '#ed2c1b'),
    ('#052f5f', '#06a77d', '#f1a208', '#d5c67a'),
    ('#360568', '#00f5d4', '#f15bb5', '#fee440'),
]


def _rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _gradient(top, bottom, angle=0.0, size=_S):
    yy, xx = np.mgrid[0:size, 0:size].astype('f4') / size
    k = np.clip((xx - .5) * math.sin(angle) + (yy - .5) * math.cos(angle) + .5, 0, 1)[..., None]
    a, b = np.array(_rgb(top), 'f4'), np.array(_rgb(bottom), 'f4')
    return Image.fromarray((a + (b - a) * k).astype('uint8'), 'RGB')


def _glow(im, centre, radius, colour, strength=1.0):
    mask = Image.new('L', im.size, 0)
    x, y = centre
    ImageDraw.Draw(mask).ellipse((x - radius, y - radius, x + radius, y + radius),
                                 fill=int(255 * strength))
    mask = mask.filter(ImageFilter.GaussianBlur(radius * .55))
    im.paste(Image.new('RGB', im.size, _rgb(colour)), (0, 0), mask)


def _album(index):
    """Twelve distinct poster-style motifs."""
    dark, a, b, light = PALETTES[index % len(PALETTES)]
    rng = random.Random(900 + index)
    im = _gradient(dark, a, rng.uniform(-.8, .8))
    d = ImageDraw.Draw(im)
    s, c = _S, _S / 2
    kind = index % 6
    if kind == 0:  # setting sun
        d.ellipse((s * .2, s * .14, s * .8, s * .74), fill=_rgb(b))
        for k in range(6):
            y = s * (.46 + k * .055)
            d.rectangle((0, y, s, y + s * (.008 + k * .004)), fill=_rgb(dark))
        d.rectangle((0, s * .76, s, s), fill=_rgb(dark))
        for k in range(5):
            y = s * (.8 + k * .042)
            d.line((s * (.2 + k * .04), y, s * (.8 - k * .04), y), fill=_rgb(light), width=8)
    elif kind == 1:  # concentric rings
        for k in range(9, 0, -1):
            r = s * .058 * k
            d.ellipse((c - r, c - r, c + r, c + r), fill=_rgb((b, dark, light, a)[k % 4]))
    elif kind == 2:  # layered waves
        for k in range(8):
            colour = (b, light, a, dark)[k % 4]
            base = s * (.2 + k * .11)
            pts = [(x, base + math.sin(x / s * math.tau * 1.4 + k * .8) * s * .06)
                   for x in range(0, s + 16, 16)]
            d.polygon(pts + [(s, s), (0, s)], fill=_rgb(colour))
    elif kind == 3:  # quarter-circle tiles
        n = 4
        q = s / n
        for row in range(n):
            for col in range(n):
                x0, y0 = col * q, row * q
                d.rectangle((x0, y0, x0 + q, y0 + q), fill=_rgb(rng.choice((dark, a, b))))
                corner = rng.randrange(4)
                cx = x0 + (q if corner in (1, 2) else 0)
                cy = y0 + (q if corner in (2, 3) else 0)
                start = (0, 90, 180, 270)[corner]
                d.pieslice((cx - q, cy - q, cx + q, cy + q), start, start + 90,
                           fill=_rgb(rng.choice((b, light, a))))
    elif kind == 4:  # orbiting planets
        for k in range(3):
            r = s * (.18 + k * .12)
            d.ellipse((c - r, c - r, c + r, c + r), outline=_rgb(light), width=7)
            ang = rng.uniform(0, math.tau)
            px, py, pr = c + r * math.cos(ang), c + r * math.sin(ang), s * (.035 + k * .012)
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=_rgb(b))
        d.ellipse((c - s * .11, c - s * .11, c + s * .11, c + s * .11), fill=_rgb(b))
    else:  # bold diagonal beams
        for k in range(-6, 8):
            x = k * s * .16
            d.polygon([(x, 0), (x + s * .075, 0), (x + s * .575, s), (x + s * .5, s)],
                      fill=_rgb((b, light, dark)[k % 3]))
        d.ellipse((s * .27, s * .27, s * .73, s * .73), fill=_rgb(dark))
        d.ellipse((s * .36, s * .36, s * .64, s * .64), fill=_rgb(b))
    return im


def _portrait(key):
    """Flat, rim-lit illustrated bust. Deliberately graphic, not photographic."""
    style = {
        'juno': ('#0a7d46', '#b8f2c9', '#f1c9a5', '#20140f', '#111111', 'bob'),
        'aya': ('#e0a100', '#ffe98a', '#a9714b', '#1a0f0a', '#7a1f5c', 'bun'),
        'ferries': ('#1c3fb5', '#8fb2ff', '#e8b48f', '#2b1d14', '#0b132b', 'band'),
        'kofi': ('#066f69', '#7fe5d8', '#7a4a32', '#0e0806', '#f2eddf', 'afro'),
        'mara': ('#b8170a', '#ff9d7a', '#d99a72', '#3a0a12', '#120608', 'long'),
    }[key]
    bg, rim, skin, hair, coat, cut = style
    s = _S
    im = _gradient(bg, '#0c0b14', .25)
    _glow(im, (s * .7, s * .26), s * .3, rim, .8)
    d = ImageDraw.Draw(im)
    for k in range(5):
        r = s * (.3 + k * .085)
        d.ellipse((s * .5 - r, s * .42 - r, s * .5 + r, s * .42 + r), outline=_rgb(rim), width=3)

    def bust(cx, scale, tone_skin, tone_hair, tone_coat, offset=0):
        x = lambda v: cx + (v * scale) * s + offset
        y = lambda v: s - (1 - v) * scale * s
        box = lambda a, b, c_, e: (x(a), y(b), x(c_), y(e))
        if cut == 'long':
            d.rounded_rectangle(box(-.25, .17, .25, .86), radius=int(s * .22 * scale), fill=tone_hair)
        if cut == 'afro':
            d.ellipse(box(-.29, .09, .29, .62), fill=tone_hair)
        if cut == 'bun':
            d.ellipse(box(-.1, .07, .1, .26), fill=tone_hair)
        d.ellipse(box(-.37, .74, .37, 1.35), fill=tone_coat)
        d.rounded_rectangle(box(-.075, .56, .075, .82), radius=int(s * .06 * scale), fill=tone_skin)
        d.ellipse(box(-.175, .22, .175, .67), fill=tone_skin)
        if cut in ('bob', 'long'):
            d.chord(box(-.2, .19, .2, .56), 165, 15, fill=tone_hair)
            d.polygon([(x(-.2), y(.36)), (x(-.14), y(.33)), (x(-.15), y(.6)), (x(-.22), y(.62))], fill=tone_hair)
            d.polygon([(x(.2), y(.36)), (x(.14), y(.33)), (x(.15), y(.6)), (x(.22), y(.62))], fill=tone_hair)
        elif cut == 'bun':
            d.chord(box(-.185, .2, .185, .52), 170, 10, fill=tone_hair)
        elif cut == 'afro':
            d.chord(box(-.19, .2, .19, .46), 180, 0, fill=tone_hair)
        else:
            d.chord(box(-.19, .19, .19, .5), 160, 20, fill=tone_hair)
        # Shades give each bust a focal point that survives tile slicing.
        lens = _rgb('#0c0b14')
        d.rounded_rectangle(box(-.145, .405, -.018, .48), radius=int(s * .028 * scale), fill=lens)
        d.rounded_rectangle(box(.018, .405, .145, .48), radius=int(s * .028 * scale), fill=lens)
        d.line((x(-.02), y(.425), x(.02), y(.425)), fill=lens, width=max(2, int(s * .01 * scale)))
        d.line((x(-.12), y(.425), x(-.07), y(.418)), fill=_rgb(rim), width=max(2, int(s * .008 * scale)))
        d.line((x(.042), y(.425), x(.092), y(.418)), fill=_rgb(rim), width=max(2, int(s * .008 * scale)))
        d.arc(box(-.06, .5, .06, .58), 30, 150, fill=_rgb('#5a1f1a'), width=max(2, int(s * .009 * scale)))

    if key == 'ferries':  # a band: three busts
        for cx, scale in ((s * .24, .68), (s * .76, .68), (s * .5, .86)):
            bust(cx, scale, _rgb(rim), _rgb(rim), _rgb(rim), offset=14)
            bust(cx, scale, _rgb(skin), _rgb(hair), _rgb(coat))
    else:
        bust(s * .5, 1.0, _rgb(rim), _rgb(rim), _rgb(rim), offset=22)
        bust(s * .5, 1.0, _rgb(skin), _rgb(hair), _rgb(coat))
    return im


def _cover(key):
    s = _S
    if key == 'glass':
        im = _gradient('#0b4f6c', '#f2eddf', .2)
        _glow(im, (s * .5, s * .42), s * .24, '#ffd166', .95)
        layer = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        # Hourglass made of two translucent panes.
        d.polygon([(s * .24, s * .12), (s * .76, s * .12), (s * .5, s * .5)], fill=(255, 255, 255, 105))
        d.polygon([(s * .5, s * .5), (s * .76, s * .88), (s * .24, s * .88)], fill=(8, 166, 157, 190))
        for y in (.11, .89):
            d.rounded_rectangle((s * .2, s * (y - .025), s * .8, s * (y + .025)), 24, fill=(12, 20, 40, 255))
        d.line((s * .5, s * .5, s * .5, s * .84), fill=(255, 209, 102, 255), width=12)
        d.polygon([(s * .5, s * .75), (s * .62, s * .87), (s * .38, s * .87)], fill=(255, 209, 102, 255))
        im = Image.alpha_composite(im.convert('RGBA'), layer).convert('RGB')
    elif key == 'wave':
        im = _gradient('#150050', '#ff2e93', .1)
        _glow(im, (s * .5, s * .3), s * .2, '#ffd6f0', .9)
        d = ImageDraw.Draw(im)
        for k in range(14):
            base = s * (.44 + k * .042)
            pts = [(x, base + math.sin(x / s * math.tau * 2 + k * .5) * s * (.012 + k * .0028))
                   for x in range(0, s + 12, 12)]
            d.line(pts, fill=_rgb('#00f5d4' if k % 2 else '#f2eddf'), width=8 + k)
    elif key == 'monsoon':
        im = _gradient('#021b2b', '#329bd4', 0)
        d = ImageDraw.Draw(im)
        rng = random.Random(77)
        for _ in range(260):
            x, y, ln = rng.uniform(-80, s), rng.uniform(-80, s), rng.uniform(40, 130)
            d.line((x, y, x + ln * .35, y + ln), fill=_rgb(rng.choice(('#9bdcff', '#ffffff', '#5bc0be'))), width=5)
        d.pieslice((s * .2, s * .3, s * .8, s * .9), 180, 360, fill=_rgb('#f5c400'))
        d.line((s * .5, s * .6, s * .5, s * .84), fill=_rgb('#f2eddf'), width=18)
    elif key == 'ember':
        im = _gradient('#1a0501', '#7a1402', 0)
        _glow(im, (s * .5, s * .7), s * .32, '#ff7a00', .95)
        d = ImageDraw.Draw(im)
        for scale, colour in ((1.0, '#ed2c1b'), (.72, '#ff9f1c'), (.44, '#ffe66d')):
            w, h, base = s * .27 * scale, s * .62 * scale, s * .84
            pts = []
            for i in range(121):
                a = i / 120 * math.tau
                px = math.sin(a) * w * (1 - math.cos(a)) * .65
                py = base - h * (1 - math.cos(a)) / 2
                pts.append((s / 2 + px, py))
            d.polygon(pts, fill=_rgb(colour))
    else:  # velvet
        im = _gradient('#2b0019', '#710044', .5)
        d = ImageDraw.Draw(im)
        for k in range(22):
            x = k * s / 20
            pts = [(x + math.sin(y / s * 5 + k * .7) * s * .035, y) for y in range(-20, s + 40, 20)]
            d.line(pts, fill=_rgb('#b0175f' if k % 2 else '#4a0030'), width=34)
        d.ellipse((s * .3, s * .3, s * .7, s * .7), fill=_rgb('#f9c5d1'))
        d.ellipse((s * .38, s * .25, s * .76, s * .63), fill=_rgb('#3b0a2a'))
    return im


def _generate(name):
    kind, _, key = name.partition('_')
    if kind == 'album':
        im = _album(int(key))
    elif kind == 'artist':
        im = _portrait(key)
    else:
        im = _cover(key)
    return im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def load_textures(verbose=True):
    """Return ``SIZE`` x ``SIZE`` RGB images in the order of ``NAMES``."""
    images, generated = [], []
    for name in NAMES:
        path = ASSETS / f'{name}.png'
        if path.exists():
            im = Image.open(path).convert('RGB')
            if im.size != (SIZE, SIZE):
                im = im.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        else:
            im = _generate(name)
            generated.append(name)
        images.append(im)
    if generated and verbose:
        print(f'artwork: using generated stand-ins for {len(generated)}/{len(NAMES)} textures '
              f'(add PNGs to {ASSETS} to replace them)', flush=True)
    return images


if __name__ == '__main__':
    sheet = Image.new('RGB', (256 * 6, 256 * 4), (20, 20, 20))
    for i, im in enumerate(load_textures()):
        sheet.paste(im.resize((256, 256), Image.Resampling.LANCZOS), ((i % 6) * 256, (i // 6) * 256))
    (ROOT / 'output').mkdir(exist_ok=True)
    sheet.save(ROOT / 'output' / 'artwork_sheet.jpg', quality=92)
    print(ROOT / 'output' / 'artwork_sheet.jpg')
