#!/usr/bin/env python3
"""Recover the small artwork textures from user-supplied Replay 26 footage.

This does not copy animation frames into the output. It only extracts square
album/portrait textures and the soundtrack used by the procedural renderer.
"""
from pathlib import Path
import subprocess
from PIL import Image

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source" / "source.mp4"
ASSETS = ROOT / "assets"


def frame_at(seconds: float, name: str) -> Image.Image:
    path = ASSETS / f"_{name}.png"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", str(seconds),
        "-i", str(SOURCE), "-frames:v", "1", "-y", str(path)
    ], check=True)
    # Crop boxes below are measured on a 1080 x 1920 frame.
    return Image.open(path).convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)


def extract_audio() -> None:
    """Copy the soundtrack, re-encoding only if it is not already AAC."""
    target = ASSETS / "soundtrack.aac"
    base = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(SOURCE), "-vn", "-y"]
    for codec in (["-c:a", "copy"], ["-c:a", "aac", "-b:a", "192k"]):
        if subprocess.run(base + codec + [str(target)]).returncode == 0:
            return
    target.unlink(missing_ok=True)
    print("No audio track found; render.py will use its generated beat instead.")


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit("Place the source video at source/source.mp4 first")
    ASSETS.mkdir(exist_ok=True)
    mosaic = frame_at(4.0, "mosaic")
    # Centers of settled tiles in the four digit mosaics (1080 x 1920).
    centers = [(180, 415), (680, 415), (180, 625), (680, 625),
               (180, 835), (680, 835), (180, 1045), (680, 1045),
               (180, 1255), (680, 1255), (180, 1465), (680, 1465)]
    for i, (x, y) in enumerate(centers):
        tile = mosaic.crop((x - 27, y - 27, x + 27, y + 27)).resize((128, 128), Image.Resampling.LANCZOS)
        tile.save(ASSETS / f"album_{i:02d}.png")

    # Clean, front-facing album covers from the shelf scene.
    shelf = frame_at(52.0, "shelf")
    for name, album, y in [("glass", 2, 408), ("wave", 0, 680),
                           ("monsoon", 6, 970), ("ember", 4, 1340), ("velvet", 5, 1620)]:
        shelf.crop((108, y - 82, 272, y + 82)).resize((256, 256), Image.Resampling.LANCZOS).save(
            ASSETS / f"cover_{name}.png")

    # Portrait texture bounds measured on settled, minimally tilted frames.
    portraits = [
        ("juno", 33.25, (94, 390, 974, 1278)),
        ("aya", 34.50, (92, 386, 978, 1280)),
        ("ferries", 35.75, (82, 375, 995, 1292)),
        ("kofi", 36.75, (78, 365, 1008, 1300)),
        ("mara", 40.0, (104, 370, 970, 1238)),
    ]
    for name, seconds, box in portraits:
        im = frame_at(seconds, f"portrait_{name}")
        im.crop(box).resize((512, 512), Image.Resampling.LANCZOS).save(ASSETS / f"artist_{name}.png")

    extract_audio()
    for p in ASSETS.glob("_*.png"):
        p.unlink()
    print(f"Recovered artwork and audio in {ASSETS}")


if __name__ == "__main__":
    main()
