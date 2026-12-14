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
        n = len(shot.frames)
        if n == 1:
            width = WIDTH
        else:
            frame = (im.width - shot.gap * (n - 1)) / n
            width = round(im.width * FRAME_WIDTH / frame)
        height = round(im.height * width / im.width)
        im = im.resize((width, height), Image.LANCZOS)
        out = dest / f"{shot.file}.jpg"
        im.save(out, "JPEG", quality=88, progressive=True, optimize=True)
        index.append({"file": out.name, "title": shot.title})
        print(out, im.size)
    (dest / "index.json").write_text(json.dumps(index, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
