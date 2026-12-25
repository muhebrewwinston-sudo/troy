#!/usr/bin/env python3
"""Render the procedural Replay 26 recreation.

Examples:
  python3 render.py --stills 4 10.5 17 30 40 47 52 56 62.5 68
  python3 render.py --preview --fps 30 --scale 0.5
  python3 render.py --fps 60 --output replay26_recreated.mp4
"""
from __future__ import annotations
import argparse
from pathlib import Path
import subprocess
import sys
import time
from PIL import Image, ImageDraw
from engine import TileRenderer
from scenes import render_frame

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', nargs='*', type=float)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--fps', type=int, default=60)
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--duration', type=float, default=72.0)
    ap.add_argument('--start', type=float, default=0.0)
    ap.add_argument('--output', default='replay26_recreated.mp4')
    ap.add_argument('--no-audio', action='store_true')
    args = ap.parse_args()
    w, h = round(1080*args.scale), round(1920*args.scale)
    renderer = TileRenderer(w, h, 1024 if args.scale >= .75 else 512)
    out = ROOT / 'output'
    out.mkdir(exist_ok=True)
    if args.stills is not None:
        times = args.stills or [4, 10.5, 17, 22.5, 30, 34.5, 40, 47, 52, 56, 62.5, 68]
        thumbs = []
        for t in times:
            print(f'Rendering t={t:.3f}s', flush=True)
            im = render_frame(renderer, t, w, h)
            path = out / f'frame_{t:06.2f}.png'
            im.save(path)
            thumbs.append((t, im))
        sheet = Image.new('RGB', (w//3*4, (h//3+30)*((len(thumbs)+3)//4)), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for i, (t, im) in enumerate(thumbs):
            thumb = im.resize((w//3, h//3), Image.Resampling.LANCZOS)
            x, y = (i%4)*w//3, (i//4)*(h//3+30)
            sheet.paste(thumb, (x, y))
            d.text((x+8, y+h//3+6), f'{t:.2f}s', fill='white')
        sheet.save(out / 'preview_contact.jpg', quality=92)
        print(out / 'preview_contact.jpg')
        return

    fps = args.fps
    frames = round((args.duration-args.start)*fps)
    output = ROOT / args.output
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-']
    audio = ROOT / 'assets' / 'soundtrack.aac'
    if not args.no_audio and audio.exists():
        cmd += ['-ss', str(args.start), '-i', str(audio)]
    cmd += ['-map', '0:v:0']
    if not args.no_audio and audio.exists():
        cmd += ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '192k']
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast' if args.preview else 'medium',
            '-crf', '22' if args.preview else '18', '-pix_fmt', 'yuv420p',
            '-movflags', '+faststart', '-t', str(frames/fps), str(output)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    started = time.time()
    try:
        for i in range(frames):
            t = args.start+i/fps
            im = render_frame(renderer, t, w, h)
            proc.stdin.write(im.tobytes())
            if i % max(1, fps) == 0:
                elapsed = time.time()-started
                rate = (i+1)/max(.01, elapsed)
                eta = (frames-i-1)/max(.01, rate)
                print(f'frame {i+1}/{frames}  t={t:6.2f}s  {rate:.2f} fps  ETA {eta/60:.1f} min', flush=True)
    finally:
        if proc.stdin:
            proc.stdin.close()
    code = proc.wait()
    if code:
        raise SystemExit(code)
    print(f'Finished: {output}')


if __name__ == '__main__':
    main()
