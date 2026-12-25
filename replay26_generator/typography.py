"""Crisp, animated 2D typography and graphic overlays for Replay 26."""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import random

ROOT = Path(__file__).resolve().parent
FONT_REG = '/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf'
if not Path(FONT_REG).exists():
    FONT_REG = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
    FONT_BOLD = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'


@lru_cache(maxsize=128)
def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, max(1, int(size)))


def clamp(x, a=0., b=1.):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x*x*(3-2*x)


def ease_out(x):
    return 1-(1-clamp(x))**3


def count(t, start, end, target, initial=0):
    return int(initial + (target-initial)*ease_out((t-start)/(end-start)))


class Overlay:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.im = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, text, size, fill, bold=False, anchor=None, stroke=0):
        self.d.text(xy, str(text), font=font(size, bold), fill=fill, anchor=anchor,
                    stroke_width=stroke, stroke_fill=fill)

    def reveal(self, xy, lines, size, fill, progress, bold_first=False, bold_rest=True,
               line_gap=1.04, anchor='la'):
        """Clip-reveal lines upward, matching the source's sliding headlines."""
        x, y = xy
        for i, line in enumerate(lines):
            p = ease_out(progress*1.35-i*.15)
            if p <= 0:
                continue
            is_bold = bold_rest if i or not bold_first else bold_first
            f = font(size, is_bold)
            box = f.getbbox(line)
            h = int(size*1.15)
            layer = Image.new('RGBA', (self.w, h+30), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            yy = int((1-p)*size*.8)
            ld.text((x, yy-box[1]), line, font=f, fill=fill)
            if p < 1:
                mask = Image.new('L', layer.size, 0)
                md = ImageDraw.Draw(mask)
                md.rectangle((0, 0, self.w, int(h*p)), fill=255)
                layer.putalpha(Image.composite(layer.getchannel('A'), Image.new('L', layer.size, 0), mask))
            self.im.alpha_composite(layer, (0, int(y+i*size*line_gap)))

    def brand(self, dark=True):
        c = (12, 12, 12, 255) if dark else (255, 255, 255, 255)
        self.text((64, 92), 'Replay 26', 29, c, True)
        self.text((1016, 92), 'BitChord', 29, c, True, 'ra')

    def line(self, xy, fill, width=2):
        self.d.line(xy, fill=fill, width=width)

    def composite(self, background):
        background = background.convert('RGBA')
        background.alpha_composite(self.im)
        return background.convert('RGB')


def format_number(n):
    return f'{int(n):,}'
