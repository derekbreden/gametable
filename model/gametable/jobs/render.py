"""Render a finished picture by name (see `gametable.look.shots`).

    tools/blender run render:main --arg shot=hero-evening --include 'screens/png/**/*.png' --out out/look
    tools/blender run render:main --arg shot=leaf-center --arg width=960 --arg samples=96   # a quick look

Writes `out/renders/<NN-name>.png` and `.jpg` (quality 92).
"""
from __future__ import annotations

import time

import bpy

from gametable import runtime


def build_scene(args: dict) -> None:
    """`scene.build`, plus stage options it does not pass on (chair pose, curtain, ...)."""
    import inspect

    from gametable import geometry, scene
    from gametable import stage as stage_package
    from gametable.look import lighting, materials

    args = dict(args)
    options = args.pop("stage_options", None)
    if not options:
        scene.build(**args)
        return
    accepted = inspect.signature(stage_package.build).parameters
    options = {k: v for k, v in options.items() if k in accepted}
    spec = runtime.spec()
    for name in scene.COLLECTIONS:
        scene.collection(name)
    geometry.build(spec, center=args["center"], seat=args["seat"])
    geometry.pose(args["center_t"], args["seat_t"])
    if args.get("stage") is not None:
        stage_package.build(spec, args["stage"], chairs=args.get("chairs", True), center=args["center"],
                            center_t=args["center_t"], **options)
    materials.build(game=args.get("game"))
    lighting.build(args.get("light", "evening"), args.get("stage"))


def _frame_png(frame, width, height, samples, path):
    from gametable.look import camera

    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene(frame.scene)
    hidden = bpy.data.collections.get("hidden")
    if hidden is not None:
        for layer_col in bpy.context.view_layer.layer_collection.children:
            if layer_col.collection == hidden:
                layer_col.exclude = True
    cam = camera.place(frame.location, frame.target, lens=frame.lens, fstop=frame.fstop, focus=frame.focus)
    if frame.ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = frame.ortho * 2
    camera.settings(width=width, height=height, samples=samples)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main(shot: str = "hero-evening", width: int = 3840, samples: int | None = None, name: str | None = None):
    import numpy as np

    from gametable.look import camera
    from gametable.look.shots import SHOTS

    started = time.monotonic()
    s = SHOTS[shot]
    n = len(s.frames)
    gap = s.gap if n > 1 else 0
    gap = round(gap * width / 3840)
    fw = (width - gap * (n - 1)) // n
    height = round(width / s.aspect)
    samples = samples or s.samples
    stem = name or s.file
    paths = []
    for i, frame in enumerate(s.frames):
        p = runtime.out(f"renders/frames/{stem}-{i}.png") if n > 1 else runtime.out(f"renders/{stem}.png")
        _frame_png(frame, fw, height, samples, p)
        paths.append(p)
    if n > 1:
        tiles = []
        for p in paths:
            img = bpy.data.images.load(p)
            img.colorspace_settings.name = "Non-Color"
            a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
            img.pixels.foreach_get(a)
            tiles.append(a.reshape(img.size[1], img.size[0], 4))
            bpy.data.images.remove(img)
        sep = np.ones((height, gap, 4), np.float32)
        sep[..., :3] = 0.93
        row = []
        for i, tile in enumerate(tiles):
            if i:
                row.append(sep)
            row.append(tile)
        strip = np.concatenate(row, 1)
        if strip.shape[1] < width:
            strip = np.concatenate([strip, np.repeat(strip[:, -1:], width - strip.shape[1], 1)], 1)
        out = bpy.data.images.new(stem, strip.shape[1], strip.shape[0], float_buffer=True)
        out.colorspace_settings.name = "Non-Color"
        out.pixels.foreach_set(strip.ravel())
        path = runtime.out(f"renders/{stem}.png")
        out.filepath_raw = path
        out.file_format = "PNG"
        out.save()
        bpy.data.images.remove(out)
    path = runtime.out(f"renders/{stem}.png")
    camera.finish(path, path[:-4] + ".jpg", vignette=s.vignette, bloom=s.bloom)
    return {"shot": shot, "file": stem, "frames": n, "size": [width, height], "samples": samples,
            "seconds": round(time.monotonic() - started, 1)}
