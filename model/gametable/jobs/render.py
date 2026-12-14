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
    """`scene.build`, plus what it does not pass on: stage options (chair pose, door cover, ...),
    the polarizer, and props taken off the table for a cleaner picture.

    Extra keys: stage_options (dict), polarizer (0..1), props_off_seats (list of seat ids),
    props_off_center (bool: nothing standing on the center), props_keep (list of name fragments:
    remove every other prop).
    """
    import inspect

    from gametable import geometry, scene
    from gametable import stage as stage_package
    from gametable.look import lighting, materials

    args = dict(args)
    options = args.pop("stage_options", None) or {}
    materials.POLARIZER = args.pop("polarizer", 0.5 if args.get("stage") == "room" else 0.0)
    lights_off = args.pop("lights_off", None)
    extra_lights = args.pop("extra_lights", None)
    off_seats = args.pop("props_off_seats", None)
    off_center = args.pop("props_off_center", False)
    keep = args.pop("props_keep", None)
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
    _clear_props(off_seats, off_center, keep)
    materials.build(game=args.get("game"))
    lighting.build(args.get("light", "evening"), args.get("stage"))
    for name in lights_off or []:
        ob = bpy.data.objects.get(name)
        if ob is not None:
            bpy.data.objects.remove(ob)
    for spec_ in extra_lights or []:
        lighting.area(**spec_)
    _matte_slates()
    _hide_inner_parts()


def _hide_inner_parts() -> None:
    """The steel frame, panel trays and electronics: unseen, but they still block light, as in
    the real table (no light leaks through the gaps round the glass onto the floor)."""
    hidden = bpy.data.collections.get("hidden")
    if hidden is None:
        return
    for layer_col in bpy.context.view_layer.layer_collection.children:
        if layer_col.collection == hidden:
            layer_col.exclude = False
    hidden.hide_render = False
    for ob in hidden.all_objects:
        ob.hide_render = False
        ob.visible_camera = False
        ob.visible_glossy = False


def _matte_slates() -> None:
    """A Slide slate lies face up under the lamp; a photographer flags the lamp off its glass."""
    from gametable.look import materials

    slates = [ob for ob in bpy.data.objects if ob.name.startswith("slide_glass")]
    if not slates:
        return
    m = bpy.data.materials.get("glass_cover_flagged") or bpy.data.materials.new("glass_cover_flagged")
    materials.build_glass(m, roughness=0.07, reflect=0.0)
    for ob in slates:
        for slot in ob.material_slots:
            slot.material = m


def _clear_props(off_seats, off_center, keep) -> None:
    from mathutils import Vector

    if not (off_seats or off_center or keep is not None):
        return
    roots = [ob for ob in bpy.data.objects if ob.name.startswith("props_")]
    doomed = []
    for root in roots:
        for ob in root.children_recursive:
            if ob.type != "MESH":
                continue
            seat = ob.get("gt_seat")
            if seat is None:
                tail = ob.name.rsplit("_", 1)[-1]
                seat = int(tail) if tail.isdigit() and not ob.name.startswith(("snack", "snacks")) else None
            pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            c = sum(pts, Vector()) / 8
            if keep is not None and not any(k in ob.name for k in keep):
                doomed.append(ob)
            elif off_seats and seat is not None and int(seat) in off_seats:
                doomed.append(ob)
            elif off_center and abs(c.x) < 0.66 and abs(c.y) < 0.39:
                doomed.append(ob)
            elif off_seats and set(off_seats) <= {0, 1} and c.y < -0.39 and abs(c.x) < 0.95:
                doomed.append(ob)     # the near long side kept bare
    for ob in doomed:
        bpy.data.objects.remove(ob)


def _frame_png(frame, width, height, samples, path):
    from gametable.look import camera

    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene(frame.scene)
    cam = camera.place(frame.location, frame.target, lens=frame.lens, fstop=frame.fstop, focus=frame.focus)
    if frame.ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = frame.ortho * 2
    camera.settings(width=width, height=height, samples=samples)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main(shot: str = "hero-evening", width: int | None = None, samples: int | None = None,
         name: str | None = None, frame_width: int = 2400):
    import numpy as np

    from gametable.look import camera
    from gametable.look.shots import SHOTS

    started = time.monotonic()
    s = SHOTS[shot]
    n = len(s.frames)
    gap = s.gap if n > 1 else 0
    if width is None:
        width = 3840 if n == 1 else n * frame_width + gap * (n - 1)
    else:
        gap = round(gap * width / max(3840, n * frame_width))
    fw = (width - gap * (n - 1)) // n
    height = round(fw * n / s.aspect)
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
