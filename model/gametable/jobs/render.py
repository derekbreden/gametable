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
    flag_glass = args.pop("flag_glass", ())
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
    _matte_slates(("slide_glass",) + tuple(flag_glass))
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


def _matte_slates(prefixes=("slide_glass",)) -> None:
    """A screen lying back under the lamp mirrors it; a photographer flags the lamp off its glass."""
    from gametable.look import materials

    slates = [ob for ob in bpy.data.objects if ob.name.startswith(tuple(prefixes))]
    if not slates:
        return
    m = bpy.data.materials.get("glass_cover_flagged") or bpy.data.materials.new("glass_cover_flagged")
    materials.build_glass(m, roughness=0.15, reflect=0.15)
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


def _quick(scene_args: dict) -> dict:
    """For test renders: the same scene with a lighter garden beyond the door."""
    args = dict(scene_args)
    if args.get("stage") == "room":
        args["stage_options"] = {**(args.get("stage_options") or {}), "exterior_detail": 0.15}
    return args


def main(shot: str = "hero-evening", width: int | None = None, samples: int | None = None,
         name: str | None = None, frame_width: int = 2400, quick: bool = False):
    import dataclasses

    import numpy as np

    from gametable.look import camera
    from gametable.look.shots import SHOTS

    started = time.monotonic()
    s = SHOTS[shot]
    n = len(s.frames)
    column = s.stack == "column"
    gap = s.gap if n > 1 else 0
    if column:
        width = width or 3840
        gap = round(gap * width / 3840)
        fw, fh = width, round(width / s.aspect)
        height = fh * n + gap * (n - 1)
    else:
        if width is None:
            width = 3840 if n == 1 else n * frame_width + gap * (n - 1)
        else:
            gap = round(gap * width / max(3840, n * frame_width))
        fw = (width - gap * (n - 1)) // n
        height = fh = round(fw * n / s.aspect)
    samples = samples or s.samples
    stem = name or s.file
    paths = []
    for i, frame in enumerate(s.frames):
        if quick:
            frame = dataclasses.replace(frame, scene=_quick(frame.scene))
        p = runtime.out(f"renders/frames/{stem}-{i}.png") if n > 1 else runtime.out(f"renders/{stem}.png")
        _frame_png(frame, fw, fh, samples, p)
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
        if column:
            sep = np.ones((gap, fw, 4), np.float32)
            sep[..., :3] = 0.93
            parts = []
            for i, tile in enumerate(reversed(tiles)):     # Blender's rows run bottom-up
                if i:
                    parts.append(sep)
                parts.append(tile)
            strip = np.concatenate(parts, 0)
        else:
            sep = np.ones((fh, gap, 4), np.float32)
            sep[..., :3] = 0.93
            parts = []
            for i, tile in enumerate(tiles):
                if i:
                    parts.append(sep)
                parts.append(tile)
            strip = np.concatenate(parts, 1)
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


def loop(shot: str, frames: int = 36, hold: int = 6, width: int = 960, samples: int = 160,
         name: str | None = None):
    """A short there-and-back loop of a variation's motion, from its still's camera.

    Writes out/loops/<name>/0000.png ... (or, for a shot with `motion_states`, one picture per
    held state, state_0.png ..., which publish.py dissolves between). Encode on the Mac with
    look/publish.py. Sampling is fixed (no adaptive stopping) so frames do not flicker.
    """
    import math

    from gametable import geometry
    from gametable.look import camera
    from gametable.look.shots import SHOTS

    started = time.monotonic()
    s = SHOTS[shot]
    frame = s.frames[0]
    args = dict(frame.scene)
    key = "center_t" if s.motion == "center" else "seat_t"
    args[key] = 0.0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene(args)
    camera.place(frame.location, frame.target, lens=frame.lens, fstop=frame.fstop, focus=frame.focus)
    camera.settings(width=width, height=round(width * 9 / 16), samples=samples)
    c = bpy.context.scene.cycles
    c.use_adaptive_sampling = False
    c.seed = 7
    c.use_animated_seed = False
    stem = name or s.motion_name or shot

    def pose(t):
        ct = t if key == "center_t" else args["center_t"]
        st = t if key == "seat_t" else args["seat_t"]
        geometry.pose(ct, st)

    if s.motion_states:
        for i, t in enumerate(s.motion_states):
            pose(t)
            bpy.context.scene.render.filepath = runtime.out(f"loops/{stem}/state_{i}.png")
            bpy.ops.render.render(write_still=True)
        n = len(s.motion_states)
    else:
        move = (frames - 2 * hold) // 2
        ts = [0.0] * hold
        ts += [0.5 - 0.5 * math.cos(math.pi * (i + 1) / move) for i in range(move)]
        ts += [1.0] * hold
        ts += [0.5 + 0.5 * math.cos(math.pi * (i + 1) / move) for i in range(move)]
        for i, t in enumerate(ts):
            pose(t)
            bpy.context.scene.render.filepath = runtime.out(f"loops/{stem}/{i:04d}.png")
            bpy.ops.render.render(write_still=True)
        n = len(ts)
    return {"shot": shot, "frames": n, "seconds": round(time.monotonic() - started, 1)}
