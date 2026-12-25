#!/usr/bin/env python3
"""Render the Replay 26 film.

Examples:
  python3 render.py --stills                      # contact sheet of key moments
  python3 render.py --preview                     # fast 540x960 30 fps check
  python3 render.py                               # 1080x1920 60 fps master
  python3 render.py --motion-blur 4 --jobs 4      # smoother, slower
  python3 render.py --start 38 --end 42 --preview # one section only
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
KEY_MOMENTS = [2, 5, 9.5, 11.5, 14.5, 17.8, 22, 25, 30, 33, 40, 46.5, 52, 56.5, 63, 70]


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--stills', nargs='*', type=float, help='render single frames (seconds)')
    ap.add_argument('--preview', action='store_true', help='half size, 30 fps, faster encode')
    ap.add_argument('--fps', type=int, help='default 60 (30 with --preview)')
    ap.add_argument('--scale', type=float, help='default 1.0 (0.5 with --preview)')
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--end', type=float, help='default: end of the film')
    ap.add_argument('--motion-blur', type=int, default=1, metavar='N', help='sub-frames per frame')
    ap.add_argument('--jobs', type=int, default=1, help='parallel render processes')
    ap.add_argument('--audio', type=Path, help='soundtrack file (default: assets/soundtrack.aac)')
    ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--output', default='output/replay26.mp4')
    args = ap.parse_args()
    args.fps = args.fps or (30 if args.preview else 60)
    args.scale = args.scale or (.5 if args.preview else 1.0)
    if args.fps < 1 or args.jobs < 1 or args.motion_blur < 1 or not 0 < args.scale <= 2:
        ap.error('--fps, --jobs and --motion-blur must be >= 1 and 0 < --scale <= 2')
    return args


def even(v):
    return max(2, int(round(v / 2)) * 2)          # yuv420p needs even sizes


def make_renderer(args):
    from engine import TileRenderer
    return TileRenderer(even(1080 * args.scale), even(1920 * args.scale),
                        2048 if args.scale >= .75 else 1024)


def frame_bytes(renderer, t, args):
    from scenes import render_frame
    n = args.motion_blur
    if n == 1:
        return render_frame(renderer, t).tobytes()
    total = None
    for k in range(n):                            # 180 degree shutter
        im = np.asarray(render_frame(renderer, t + (k / n) * .5 / args.fps), dtype=np.uint16)
        total = im.copy() if total is None else total + im
    return (total // n).astype(np.uint8).tobytes()


def encode_range(args, first, last, path, audio=None, report=False):
    """Render frames [first, last) into ``path``."""
    renderer = make_renderer(args)
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{renderer.w}x{renderer.h}', '-r', str(args.fps), '-i', '-']
    if audio:
        cmd += ['-ss', str(args.start), '-i', str(audio), '-map', '0:v:0', '-map', '1:a:0',
                '-c:a', 'aac', '-b:a', '192k', '-t', str((last - first) / args.fps)]
    cmd += ['-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
            '-c:v', 'libx264', '-preset', 'veryfast' if args.preview else 'slow',
            '-crf', '23' if args.preview else '18', '-colorspace', 'bt709', '-color_primaries', 'bt709',
            '-color_trc', 'bt709', '-movflags', '+faststart', str(path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    started = time.time()
    try:
        for n, i in enumerate(range(first, last), 1):
            proc.stdin.write(frame_bytes(renderer, args.start + i / args.fps, args))
            if report and (n % (args.fps * 2) == 0 or n == last - first):
                rate = n / (time.time() - started)
                print(f'frame {n}/{last - first}  {rate:.1f} fps  ETA {(last - first - n) / rate / 60:.1f} min',
                      flush=True)
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code:
        raise SystemExit(f'ffmpeg failed with exit code {code}')


def _worker(job):
    encode_range(*job)


def stills(args, times):
    from scenes import render_frame
    renderer = make_renderer(args)
    out = ROOT / 'output'
    out.mkdir(exist_ok=True)
    cw, ch, cols = 360, 640, min(4, len(times))
    sheet = Image.new('RGB', (cw * cols, (ch + 34) * ((len(times) + cols - 1) // cols)), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        im = render_frame(renderer, t)
        im.save(out / f'frame_{t:06.2f}.png')
        x, y = (i % cols) * cw, (i // cols) * (ch + 34)
        sheet.paste(im.resize((cw, ch), Image.Resampling.LANCZOS), (x, y))
        d.text((x + 8, y + ch + 10), f'{t:.2f}s', fill='white')
    sheet.save(out / 'preview_contact.jpg', quality=92)
    print(out / 'preview_contact.jpg')


def soundtrack(args):
    if args.no_audio:
        return None
    if args.audio:
        if not args.audio.exists():
            raise SystemExit(f'Audio file not found: {args.audio}')
        return args.audio
    own = ROOT / 'assets' / 'soundtrack.aac'
    if own.exists():
        return own
    import audio
    print('No assets/soundtrack.aac - using the built-in generated beat.')
    return audio.write(ROOT / 'output' / 'soundtrack_generated.wav')


def main():
    args = parse_args()
    if args.stills is not None:
        stills(args, args.stills or KEY_MOMENTS)
        return
    if not shutil.which('ffmpeg'):
        raise SystemExit('ffmpeg is required and was not found on PATH')
    from scenes import DURATION
    end = min(args.end if args.end is not None else DURATION, DURATION)
    frames = round((end - args.start) * args.fps)
    if frames <= 0:
        raise SystemExit('Nothing to render: check --start and --end')
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    audio = soundtrack(args)
    started = time.time()

    if args.jobs == 1:
        encode_range(args, 0, frames, output, audio, report=True)
    else:
        os.environ.setdefault('LP_NUM_THREADS', '1')      # one thread per software-GL worker
        with tempfile.TemporaryDirectory() as tmp:
            step = max(1, -(-frames // (args.jobs * 6)))
            jobs = [(args, a, min(a + step, frames), Path(tmp) / f'part_{a:06d}.mp4')
                    for a in range(0, frames, step)]
            with mp.get_context('spawn').Pool(args.jobs) as pool:
                for done, _ in enumerate(pool.imap_unordered(_worker, jobs), 1):
                    print(f'segment {done}/{len(jobs)}  {(time.time() - started) / 60:.1f} min', flush=True)
            listing = Path(tmp) / 'parts.txt'
            listing.write_text(''.join(f"file '{j[3]}'\n" for j in jobs))
            cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0',
                   '-i', str(listing)]
            if audio:
                cmd += ['-ss', str(args.start), '-i', str(audio), '-map', '0:v:0', '-map', '1:a:0',
                        '-c:a', 'aac', '-b:a', '192k', '-t', str(frames / args.fps)]
            subprocess.run(cmd + ['-c:v', 'copy', '-movflags', '+faststart', str(output)], check=True)
    print(f'Finished in {(time.time() - started) / 60:.1f} min: {output}')


if __name__ == '__main__':
    main()
