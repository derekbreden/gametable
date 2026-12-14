"""Publish finished renders to web/renders/: progressive JPEG, quality 88, and index.json.

Runs on this Mac with Pillow, not in Blender:

    video-python model/gametable/look/publish.py out/look/final/renders

A single picture becomes 2560 px wide; a strip is scaled so each of its frames is 1600 px wide.
Masters (4K PNG) stay under out/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "model"))

from gametable.look.shots import SHOTS  # noqa: E402  (shots.py does not import bpy)

WIDTH = 2560
FRAME_WIDTH = 1600
TOE = 0.38      # the shadow lift fades out by this luminance, so the wood's mid-tones and the screens keep their values


def lift(rgb, strength):
    """Raise the shadows along luminance only (hue kept), leaving everything above TOE untouched."""
    import numpy as np

    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    w = np.clip(1.0 - lum / TOE, 0.0, 1.0) ** 2
    gain = 1.0 + strength * w
    return np.clip(rgb * gain[..., None], 0.0, 1.0)


def lift_to_mean(rgb, target):
    """The smallest shadow lift that brings the picture's mean (0-255) up to `target`."""
    lo, hi = 0.0, 6.0
    if rgb.mean() * 255 >= target:
        return rgb, 0.0
    for _ in range(18):
        mid = (lo + hi) / 2
        if lift(rgb, mid).mean() * 255 < target:
            lo = mid
        else:
            hi = mid
    return lift(rgb, hi), hi


def main(masters: str) -> None:
    from PIL import Image

    src = Path(masters)
    dest = ROOT / "web" / "renders"
    dest.mkdir(parents=True, exist_ok=True)
    index = []
    for shot in SHOTS.values():
        if not shot.publish:
            continue
        png = src / f"{shot.file}.png"
        if not png.exists():
            print(f"missing {png}", file=sys.stderr)
            continue
        im = Image.open(png).convert("RGB")
        if shot.crop:
            t, b = shot.crop
            im = im.crop((0, round(im.height * t), im.width, round(im.height * b)))
        n = len(shot.frames)
        if n == 1:
            width = WIDTH
        else:
            frame = (im.width - shot.gap * (n - 1)) / n
            width = round(im.width * FRAME_WIDTH / frame)
        height = round(im.height * width / im.width)
        im = im.resize((width, height), Image.LANCZOS)
        strength = 0.0
        if shot.lift_to:
            import numpy as np

            rgb = np.asarray(im, np.float32) / 255.0
            rgb, strength = lift_to_mean(rgb, shot.lift_to)
            noise = np.random.default_rng(0).uniform(-0.5, 0.5, rgb.shape)   # dither the stretched darks
            im = Image.fromarray(np.clip(rgb * 255 + noise, 0, 255).astype(np.uint8))
        out = dest / f"{shot.file}.jpg"
        im.save(out, "JPEG", quality=88, progressive=True, optimize=True)
        index.append({"file": out.name, "title": shot.title})
        print(out, im.size, f"lift {strength:.2f}" if strength else "")
    (dest / "index.json").write_text(json.dumps(index, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
