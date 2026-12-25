"""Timeline, transitions and frame rendering for the 72 second film."""
from __future__ import annotations

import math

from easing import ease_in_out, prog, rgba
from typography import HEIGHT, WIDTH
from . import data, finale, music, opening

DURATION = 72.0

# (start time, scene function)
TIMELINE = [
    (0.0, opening.scene_day),
    (6.0, opening.scene_minutes),
    (12.35, data.scene_calendar),
    (18.8, data.scene_clock),
    (25.75, data.scene_genres),
    (31.95, music.scene_artists),
    (41.75, music.scene_top_song),
    (48.65, music.scene_chart),
    (finale.MONTHS_START, finale.scene_months),
    (finale.MONTHS_END, finale.scene_totals),
    (64.0, finale.scene_summary),
]

# cut time -> (main colour, accent colour, style). Cuts not listed use a flash-free punch.
WIPES = {
    12.35: ('#111a70', '#ff2e93', 'bars'),
    18.8: ('#0b0b30', '#ffe14d', 'slats'),
    25.75: ('#f4b8cf', '#2f5bff', 'bars'),
    31.95: ('#09a85b', '#ffe14d', 'slats'),
    41.75: ('#0d0b2b', '#08a69d', 'bars'),
    48.65: ('#f4efe1', '#b00038', 'slats'),
    53.75: ('#ae0036', '#ffe14d', 'bars'),
    64.0: ('#e8372a', '#fffdf7', 'slats'),
}


def scene_at(t):
    fn = TIMELINE[0][1]
    for start, candidate in TIMELINE:
        if t >= start:
            fn = candidate
    return fn(t)


def _wipe(o, t):
    for cut, (main, accent, style) in WIPES.items():
        if not cut - .24 < t < cut + .28:
            continue
        for i in range(6):
            enter = ease_in_out(prog(t, cut - .24 + i * .016, .16))
            leave = ease_in_out(prog(t, cut + i * .016, .19))
            a, b = (leave, enter)                       # covered fraction is [a, b]
            if b - a <= .001:
                continue
            if style == 'bars':                         # rise from the bottom
                x0, y0, x1, y1 = i * 180, HEIGHT * (1 - b), (i + 1) * 180, HEIGHT * (1 - a)
                edge = (x0, y0 - 26, x1, y0)
            else:                                       # sweep left to right
                x0, y0, x1, y1 = WIDTH * a, i * 320, WIDTH * b, (i + 1) * 320
                edge = (x1, y0, x1 + 26, y1)
            o.rect((x0, y0, x1, y1), rgba(main))
            if enter < 1:
                o.rect(edge, rgba(accent))


def build_frame(t):
    """Everything needed to draw time ``t``: tiles, camera, look and overlay."""
    tiles, camera, look, overlay = scene_at(t)
    for start, _ in TIMELINE[1:]:
        age = t - start
        if 0 <= age < .5:
            look.punch += .045 * math.exp(-age * 10)
            look.aberration += .010 * math.exp(-age * 12)
    _wipe(overlay, t)
    return tiles, camera, look, overlay


def render_frame(renderer, t):
    tiles, camera, look, overlay = build_frame(t)
    return overlay.composite(renderer.render(tiles, camera, look))
