"""Animated 2D typography and graphic overlays on a 1080 x 1920 canvas.

Text is positioned by its cap height, so ``y`` is where the letters visibly
start whatever the font. Rendered strings are cached for speed.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import content
from easing import clamp, ease_back, ease_out, prog, spring

FONTS = Path(__file__).resolve().parent / 'fonts'
WIDTH, HEIGHT = 1080, 1920
INK = (14, 13, 20, 255)
PAPER = (255, 253, 247, 255)


@lru_cache(maxsize=256)
def font(size, face='bold'):
    """face: 'display' (Anton) or a Montserrat weight: medium | bold | black."""
    size = max(4, int(size))
    if face == 'display':
        return ImageFont.truetype(str(FONTS / 'Anton-Regular.ttf'), size)
    f = ImageFont.truetype(str(FONTS / 'Montserrat.ttf'), size)
    f.set_variation_by_name({'medium': 'Medium', 'bold': 'Bold', 'black': 'ExtraBold'}[face])
    return f


def width_of(text, size, face='bold'):
    return font(size, face).getlength(str(text))


def fit(text, size, face, max_width):
    w = width_of(text, size, face)
    return size if not max_width or w <= max_width else int(size * max_width / w)


@lru_cache(maxsize=1024)
def _sprite(text, size, face, fill, shadow):
    f = font(size, face)
    cap_top = f.getbbox('H')[1]
    ascent, descent = f.getmetrics()
    pad = int(size * .3) + 8
    w = int(f.getlength(text)) + pad * 2
    h = ascent + descent - cap_top + pad * 2
    im = Image.new('RGBA', (w, h), fill[:3] + (0,))
    ImageDraw.Draw(im).text((pad, pad - cap_top), text, font=f, fill=fill)
    if shadow:
        alpha = im.getchannel('A').filter(ImageFilter.GaussianBlur(max(2, size * .09)))
        base = Image.new('RGBA', im.size, (8, 6, 16, 0))
        base.putalpha(alpha.point(lambda a: min(255, int(a * shadow))))
        drop = Image.new('RGBA', im.size, (8, 6, 16, 0))
        drop.paste(base, (0, max(2, size // 22)))
        drop.alpha_composite(im)
        im = drop
    cap_height = f.getbbox('H')[3] - cap_top
    return im, pad, int(f.getlength(text)), cap_height


class Overlay:
    def __init__(self):
        self.im = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def _put(self, layer, x, y, alpha=1.0):
        if alpha <= .004:
            return
        if alpha < .999:
            layer = layer.copy()
            layer.putalpha(layer.getchannel('A').point(lambda a: int(a * alpha)))
        x, y = int(round(x)), int(round(y))
        sx, sy = max(0, -x), max(0, -y)
        if sx >= layer.width or sy >= layer.height or x >= WIDTH or y >= HEIGHT:
            return
        self.im.alpha_composite(layer, (max(0, x), max(0, y)), (sx, sy))

    def text(self, xy, text, size, fill=PAPER, face='bold', anchor='l', alpha=1.0,
             scale=1.0, max_width=None, shadow=0.0, angle=0.0):
        """anchor: l | m | r horizontally; ``y`` is the top of the capitals."""
        text = str(text)
        size = fit(text, int(size), face, max_width)
        if alpha <= .004 or scale <= .02 or not text:
            return
        im, pad, w, cap = _sprite(text, size, face, tuple(fill), shadow)
        x = xy[0] - {'l': 0, 'm': w / 2, 'r': w}[anchor]
        y = xy[1]
        cx, cy = x + w / 2, y + cap / 2
        dx, dy = x - pad - cx, y - pad - cy
        if scale != 1.0 or angle:
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))),
                           Image.Resampling.BILINEAR)
            dx, dy = dx * scale, dy * scale
            if angle:
                before = im.size
                im = im.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
                dx -= (im.width - before[0]) / 2
                dy -= (im.height - before[1]) / 2
        self._put(im, cx + dx, cy + dy, alpha)

    def headline(self, lines, t, start, fill=PAPER, size=108, y=200, x=64, anchor='l',
                 accent=None, shadow=0.0, max_width=920, out=None):
        """Word-by-word pop-in. Words listed in ``accent`` get a marker block."""
        size = min(fit(line.upper(), size, 'display', max_width) for line in lines)
        space = width_of(' ', size, 'display') * 1.1
        index = 0
        leave = 1 - ease_out(prog(t, out, .18)) if out else 1.0
        for row, line in enumerate(lines):
            words = line.upper().split()
            widths = [width_of(w, size, 'display') for w in words]
            total = sum(widths) + space * (len(words) - 1)
            wx = x - {'l': 0, 'm': total / 2, 'r': total}[anchor]
            wy = y + row * size * 1.17
            for word, w in zip(words, widths):
                p = prog(t, start + index * .065, .34)
                index += 1
                if p > 0:
                    lift = (1 - ease_back(p)) * size * .6
                    colour = fill
                    if accent and word.strip('.,?!') in accent[0].upper().split():
                        grow = ease_out(prog(t, start + index * .065 + .1, .3))
                        if grow > 0:
                            self.rect((wx - 10, wy + lift - size * .14,
                                       wx - 10 + (w + 20) * grow, wy + lift + size * 1.02),
                                      accent[1][:3] + (int(accent[1][3] * leave),), 10)
                            colour = accent[2]
                    self.text((wx + w / 2, wy + lift), word, size, colour, 'display', 'm',
                              alpha=min(1, p * 2.5) * leave, shadow=shadow)
                wx += w + space

    def pop(self, xy, text, size, t, start, fill=PAPER, face='display', anchor='m',
            max_width=940, shadow=0.0, out=None):
        p = prog(t, start, .55)
        if p <= 0:
            return
        leave = 1 - ease_out(prog(t, out, .18)) if out else 1.0
        self.text(xy, text, size, fill, face, anchor, min(1, p * 5) * leave,
                  .55 + .45 * spring(p), max_width, shadow)

    def rise(self, xy, text, size, t, start, fill=PAPER, face='bold', anchor='l',
             max_width=940, shadow=0.0, out=None):
        p = prog(t, start, .4)
        if p <= 0:
            return
        leave = 1 - ease_out(prog(t, out, .18)) if out else 1.0
        self.text((xy[0], xy[1] + (1 - ease_out(p)) * size * .7), text, size, fill, face, anchor,
                  ease_out(p) * leave, max_width=max_width, shadow=shadow)

    def odometer(self, xy, value, size, t, start, duration, fill=PAPER, anchor='m', shadow=0.0):
        """Slot-machine digits that lock in from left to right."""
        final = f'{int(value):,}'
        if t < start:
            return
        digit_w = max(width_of(str(d), size, 'display') for d in range(10))
        widths = [digit_w if c.isdigit() else width_of(c, size, 'display') for c in final]
        x = xy[0] - {'l': 0, 'm': sum(widths) / 2, 'r': sum(widths)}[anchor]
        cap = font(size, 'display').getbbox('H')
        window = int((cap[3] - cap[1]) * 1.22)
        top = int(xy[1] - (window - (cap[3] - cap[1])) / 2)
        layer = Image.new('RGBA', (WIDTH, window + 20), (0, 0, 0, 0))
        inner = Overlay.__new__(Overlay)
        inner.im, inner.d = layer, ImageDraw.Draw(layer)
        for i, (char, w) in enumerate(zip(final, widths)):
            settle = prog(t, start, duration * (.55 + .45 * (i + 1) / len(final)))
            y = xy[1] - top + 10
            if char.isdigit() and settle < 1:
                roll = (1 - ease_out(settle)) * (7 + i * 2) + int(char)
                whole, frac = int(roll), roll - int(roll)
                for k in (0, 1):
                    inner.text((x + w / 2, y + (k - frac) * window * 1.15), str((whole + k) % 10), size, fill, 'display', 'm')
            else:
                inner.text((x + w / 2, y), char, size, fill, 'display', 'm', shadow=shadow)
            x += w
        strip = layer.crop((0, 10, WIDTH, window + 10))
        if prog(t, start, duration) < 1:            # soft edges while the digits roll
            edge = max(1, int(window * .16))
            ramp = [min(1.0, (min(y, window - 1 - y) + 1) / edge) for y in range(window)]
            mask = Image.new('L', (1, window))
            mask.putdata([int(255 * v) for v in ramp])
            strip.putalpha(ImageChops.multiply(strip.getchannel('A'), mask.resize(strip.size)))
        self._put(strip, 0, top)

    def rect(self, box, fill, radius=0, outline=None, width=0):
        x0, y0, x1, y1 = box
        if x1 - x0 < 1 or y1 - y0 < 1 or fill[3] == 0:
            return
        layer = Image.new('RGBA', (int(x1 - x0) + 1, int(y1 - y0) + 1), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle((0, 0, x1 - x0, y1 - y0),
                                                min(radius, (x1 - x0) / 2, (y1 - y0) / 2),
                                                fill=fill, outline=outline, width=width)
        self._put(layer, x0, y0)

    def pill(self, centre, text, size, t, start, fill=PAPER, ink=INK, face='bold'):
        p = prog(t, start, .45)
        if p <= 0:
            return
        k = ease_back(p)
        w = (width_of(text, size, face) + size * 1.5) * k
        h = size * 1.85 * k
        x, y = centre
        self.rect((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill, h / 2)
        self.text((x, y - size * .36 * k), text, size, ink, face, 'm', min(1, p * 3), k)

    def brand(self, ink=PAPER):
        self.dot((76, 102), 11, ink)
        self.text((100, 90), content.TITLE.upper(), 27, ink, 'black')
        self.text((1016, 90), content.BRAND.upper(), 27, ink, 'black', 'r')

    def image(self, art, box, radius=0, alpha=1.0):
        """Draw an RGBA picture into ``box`` with rounded corners."""
        x0, y0, x1, y1 = box
        w, h = int(x1 - x0), int(y1 - y0)
        if w < 2 or h < 2 or alpha <= .004:
            return
        layer = art.resize((w, h), Image.Resampling.LANCZOS)
        mask = Image.new('L', (w * 2, h * 2), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), radius * 2, fill=255)
        layer.putalpha(mask.resize((w, h), Image.Resampling.LANCZOS))
        self._put(layer, x0, y0, alpha)

    def layer(self, im, scale=1.0, offset=(0, 0), pivot=(540, 960)):
        """Composite another full-frame overlay, scaled about ``pivot``."""
        if abs(scale - 1) > 1e-4:
            im = im.resize((int(WIDTH * scale), int(HEIGHT * scale)), Image.Resampling.BICUBIC)
        self._put(im, pivot[0] * (1 - scale) + offset[0], pivot[1] * (1 - scale) + offset[1])

    def glow(self, xy, radius, colour, strength=1.0):
        size = int(radius * 4)
        if size < 4 or strength <= 0:
            return
        layer = _halo(size, tuple(colour))
        self._put(layer, xy[0] - size / 2, xy[1] - size / 2, clamp(strength))

    def dot(self, xy, radius, fill):
        r = int(radius * 3) + 3
        big = Image.new('RGBA', (r * 2, r * 2), (0, 0, 0, 0))
        ImageDraw.Draw(big).ellipse((r - radius * 2, r - radius * 2, r + radius * 2, r + radius * 2), fill=fill)
        self._put(big.resize((r, r), Image.Resampling.LANCZOS), xy[0] - r / 2, xy[1] - r / 2)

    def composite(self, background):
        if background.size != (WIDTH, HEIGHT):
            layer = self.im.convert('RGBa').resize(background.size, Image.Resampling.LANCZOS).convert('RGBA')
        else:
            layer = self.im
        out = background.copy()
        out.paste(layer, (0, 0), layer)
        return out


@lru_cache(maxsize=32)
def _halo(size, colour):
    mask = Image.new('L', (64, 64), 0)
    ImageDraw.Draw(mask).ellipse((18, 18, 46, 46), fill=200)
    mask = mask.filter(ImageFilter.GaussianBlur(8)).resize((size, size), Image.Resampling.BILINEAR)
    layer = Image.new('RGBA', (size, size), colour[:3] + (0,))
    layer.putalpha(mask)
    return layer
