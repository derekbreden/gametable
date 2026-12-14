"""Publish finished renders to web/renders/: progressive JPEG, quality 88, and index.json.

Runs on this Mac with Pillow, not in Blender:

    video-python model/gametable/look/publish.py out/look/final/renders [out/look/final/loops]

A single picture becomes 2560 px wide; a strip is scaled so each of its frames is 1600 px wide.
Masters (4K PNG) stay under out/. Given a loops folder (frames from `render:loop`), each variation's
loop is encoded with ffmpeg as web/renders/<name>.gif. Files in web/renders/ that the shot list no
longer names are removed.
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
        if n == 1 or shot.stack == "column":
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
    keep = {e["file"] for e in index} | {"index.json"}
    keep |= {f"{s.motion_name}.gif" for s in SHOTS.values() if s.motion_name}
    for f in dest.iterdir():
        if f.name not in keep:
            f.unlink()
            print("removed", f.name)


def _dissolves(d: Path, hold: int = 7, fade: int = 5) -> None:
    """Held states with soft dissolves between, there and back: 0, 1, ... n-1, ... 1, 0."""
    import numpy as np
    from PIL import Image

    for f in d.glob("[0-9]*.png"):
        f.unlink()
    states = [np.asarray(Image.open(p).convert("RGB"), np.float32)
              for p in sorted(d.glob("state_*.png"), key=lambda p: int(p.stem.split("_")[1]))]
    order = list(range(len(states))) + list(range(len(states) - 2, 0, -1))
    frames = []
    for k, i in enumerate(order):
        j = order[(k + 1) % len(order)]
        frames += [states[i]] * hold
        for f in range(1, fade + 1):
            a = f / (fade + 1)
            a = a * a * (3 - 2 * a)
            frames.append(states[i] * (1 - a) + states[j] * a)
    for n, fr in enumerate(frames):
        Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)).save(d / f"{n:04d}.png")


def encode_loops(loops: str, width: int = 800, fps: int = 16, limit_mb: float = 4.0) -> None:
    """Each loop folder of numbered PNGs becomes a looping GIF with its own palette."""
    import subprocess

    dest = ROOT / "web" / "renders"
    for d in sorted(Path(loops).iterdir()):
        if not d.is_dir():
            continue
        if (d / "state_0.png").exists():
            _dissolves(d)
        out = dest / f"{d.name}.gif"
        w = width
        while True:
            palette = d / "palette.png"
            scale = f"fps={fps},scale={w}:-1:flags=lanczos"
            subprocess.run(["/opt/homebrew/bin/ffmpeg", "-v", "error", "-y", "-framerate", str(fps),
                            "-i", str(d / "%04d.png"), "-vf", f"{scale},palettegen=stats_mode=diff",
                            str(palette)], check=True)
            subprocess.run(["/opt/homebrew/bin/ffmpeg", "-v", "error", "-y", "-framerate", str(fps),
                            "-i", str(d / "%04d.png"), "-i", str(palette), "-lavfi",
                            f"{scale}[x];[x][1:v]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
                            "-loop", "0", str(out)], check=True)
            palette.unlink()
            size = out.stat().st_size / 1e6
            if size <= limit_mb or w <= 480:
                break
            w -= 80
        print(out, f"{w} px, {size:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
    if len(sys.argv) > 2:
        encode_loops(sys.argv[2])
