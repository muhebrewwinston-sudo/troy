# Replay 26 — Procedural Video Recreation

A Python/ModernGL reconstruction of the supplied 72-second portrait video.
It generates geometry, cameras, lighting, shadows, tile animation, counters,
typography, and summary graphics from code. It does not replay source frames.

## Included

- `engine.py`: headless EGL 3D cube renderer, texture atlas, lighting/shadows
- `scenes.py`: all 11 scene systems and their timeline
- `typography.py`: fonts, headline reveals, counters, labels
- `render.py`: still preview and MP4 rendering CLI
- `extract_assets.py`: recovers album/portrait textures and audio from source
- `assets/`: recovered textures and soundtrack
- `replay26_preview.mp4`: complete 540x960, 30 fps preview with audio
- `output/preview_contact.jpg`: representative rendered frames

## Run

Requires Python 3, FFmpeg, Pillow, NumPy, ModernGL, and EGL/Mesa.
On Debian/Ubuntu, the system packages are `libegl1`, `libgl1`, and Mesa drivers.

```bash
python3 -m pip install numpy pillow moderngl==5.12.0

# Render selected full-resolution frames
python3 render.py --stills 4 10.5 17 22.5 30 34.5 40 47 52 56 62.5 68

# Fast complete preview
python3 render.py --preview --fps 30 --scale 0.5 --output replay26_preview.mp4

# Full-resolution render (4,320 frames)
python3 render.py --fps 60 --scale 1.0 --output replay26_recreated.mp4
```

To rebuild the artwork from the user's source video, place it at
`source/source.mp4`, then run `python3 extract_assets.py`.

## Editing

Scene boundaries and choreography are in `scenes.py:get_scene`. Each scene
returns tiles, background, camera, field of view, and a 2D overlay. `Tile`
contains position, scale, Euler rotation, texture, tint, and UV mapping.
All procedural randomness uses fixed seeds.

## Fidelity notes

This is a procedural approximation, not a pixel-perfect reconstruction.
The 11-scene structure, 72-second duration, album-tile visual language,
principal text/statistics, and soundtrack are present. Camera paths, physics,
portrait louver transitions, sphere/shelf geometry, lighting, and exact frame
timing need additional manual matching for production-level fidelity.
The delivered preview is 540x960/30 fps; full 1080x1920/60 fps is supported
by the renderer but is not the included rendered file.
