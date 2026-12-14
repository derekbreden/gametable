"""The stage builder's checks: renders from the likely cameras, and clearance against the table.

    tools/blender run stage_check:main --out out/stage
    tools/blender run stage_check:main --arg views=sw,top --arg props=game --out out/stage
    tools/blender run stage_check:clearance --out out/stage
"""
from __future__ import annotations

import json
import math
import time

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from gametable import runtime, scene

VIEWS = {
    # name: (camera, target, lens mm)
    "sw": ((-3.35, -3.95, 1.62), (0.1, 0.25, 0.62), 24),
    "se": ((1.85, -3.95, 1.62), (-0.35, 0.2, 0.62), 24),
    "eye_s": ((-0.46, -0.886, 1.19), (0.05, 0.35, 0.70), 26),
    "eye_e": ((1.165, 0.0, 1.19), (-0.4, 0.05, 0.70), 26),
    "eye_n": ((0.46, 0.886, 1.19), (-0.05, -0.35, 0.70), 26),
    "eye_w": ((-1.165, 0.0, 1.19), (0.4, -0.05, 0.70), 26),
    "top": ((0.0, 0.0, 9.0), (0.0, 0.0, 0.0), 0),
    "south": ((1.4, 1.75, 1.55), (-1.2, -5.0, 1.0), 22),
    "door": ((0.3, -1.6, 1.45), (0.0, 6.0, 1.3), 24),
    "chair": ((0.35, -2.25, 0.95), (-0.46, -0.86, 0.55), 40),
    "table": ((-1.7, -2.1, 1.45), (0.0, 0.0, 0.76), 35),
    "island": ((1.2, -1.6, 1.5), (-2.6, 0.2, 0.9), 24),
    "living": ((-2.6, -2.6, 1.5), (1.6, -5.2, 1.3), 22),
    "stools": ((-0.2, -2.6, 1.35), (-2.1, -0.7, 0.6), 30),
    "bowl": ((1.02, 0.17, 0.98), (0.782, 0.43, 0.80), 50),
    "bowl_south": ((0.28, -0.98, 0.98), (0.0, -0.518, 0.80), 50),
    "place": ((-0.46, -0.886, 1.19), (-0.43, -0.33, 0.76), 32),
    "wide": ((-3.45, -4.7, 1.85), (0.25, 0.35, 0.55), 20),
    "outside": ((0.0, -0.6, 1.35), (0.0, 8.0, 1.1), 35),
    "outside_angle": ((-1.5, 0.2, 1.4), (1.2, 6.0, 1.0), 30),
    "lamp": ((1.2, -4.0, 1.5), (-0.3, -7.0, 1.2), 30),
}


def stand_in(spec):
    """A plain table of the spec's size, in `table`, until gametable.geometry exists."""
    t = spec["table"]
    col = scene.collection("table")
    mm = runtime.MM
    L, W, H, th = t["length"], t["width"], t["height"], t["top"]["thickness"]
    leg, inset = t["legs"]["section_top"], t["legs"]["inset_from_top_edge"]
    ap_h, ap_t = t["apron"]["height"], t["apron"]["thickness"]

    def box(name, cx, cy, cz, sx, sy, sz, material="walnut"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx * mm, cy * mm, cz * mm))
        ob = bpy.context.object
        ob.scale = (sx * mm, sy * mm, sz * mm)
        bpy.ops.object.transform_apply(scale=True)
        ob.name = name
        for c in ob.users_collection:
            c.objects.unlink(ob)
        col.objects.link(ob)
        from gametable import mat
        ob.data.materials.append(mat.get(material))
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = 0.003
        mod.segments = 2
        return ob

    box("top", 0, 0, H - th / 2, L, W, th)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"leg_{'n' if sy > 0 else 's'}{'e' if sx > 0 else 'w'}",
                sx * (L / 2 - inset - leg / 2), sy * (W / 2 - inset - leg / 2), (H - th) / 2, leg, leg, H - th)
    off = inset + 10 + ap_t / 2
    box("apron_south", 0, -(W / 2 - off), H - th - ap_h / 2, L - 2 * (inset + leg), ap_t, ap_h)
    box("apron_north", 0, W / 2 - off, H - th - ap_h / 2, L - 2 * (inset + leg), ap_t, ap_h)
    box("apron_east", L / 2 - off, 0, H - th - ap_h / 2, ap_t, W - 2 * (inset + leg), ap_h)
    box("apron_west", -(L / 2 - off), 0, H - th - ap_h / 2, ap_t, W - 2 * (inset + leg), ap_h)


def table(spec, center, seat, center_t, seat_t):
    try:
        from gametable import geometry

        geometry.build(spec, center=center, seat=seat)
        geometry.pose(center_t, seat_t)
        return "geometry"
    except Exception as exc:  # noqa: BLE001 - the table is another helper's work in progress
        print("geometry not usable yet, using the stand-in:", repr(exc))
        for ob in list(scene.collection("table").all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        stand_in(spec)
        return "stand-in"


def quick_look(game=None):
    """The look helper's materials if they build; otherwise plain placeholders made legible."""
    try:
        from gametable.look import materials

        materials.build(game=game)
        used = "look"
    except Exception as exc:  # noqa: BLE001 - another helper's package may be mid-edit
        print("look.materials failed, using placeholders:", repr(exc))
        used = "placeholder"
    for m in bpy.data.materials:
        if used == "look" and m.name not in ("sky", "glass_clear", "water", "wine_red", "drink_amber",
                                             "lamp_shade", "candle_sleeve"):
            continue
        nodes = m.node_tree.nodes if m.use_nodes else None
        bsdf = nodes.get("Principled BSDF") if nodes else None
        if m.name == "sky" and nodes:
            nodes.clear()
            em = nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1)
            em.inputs["Strength"].default_value = 3.0
            out = nodes.new("ShaderNodeOutputMaterial")
            m.node_tree.links.new(em.outputs[0], out.inputs[0])
        elif m.name == "bulb" and nodes and used != "look":
            nodes.clear()
            em = nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (1.0, 0.6, 0.3, 1)
            em.inputs["Strength"].default_value = 30.0
            out = nodes.new("ShaderNodeOutputMaterial")
            m.node_tree.links.new(em.outputs[0], out.inputs[0])
        elif bsdf is not None and m.name in ("window_glass", "glass_clear", "water", "wine_red", "drink_amber"):
            bsdf.inputs["Transmission Weight"].default_value = 1.0
            bsdf.inputs["Roughness"].default_value = 0.0
            bsdf.inputs["IOR"].default_value = 1.33 if m.name in ("water", "wine_red", "drink_amber") else 1.5
            if m.name in ("window_glass", "glass_clear", "water"):
                bsdf.inputs["Base Color"].default_value = (0.98, 0.99, 0.99, 1)
        elif bsdf is not None and m.name in ("lamp_shade", "candle_sleeve"):
            bsdf.inputs["Subsurface Weight"].default_value = 0.0
            bsdf.inputs["Transmission Weight"].default_value = 0.35 if m.name == "lamp_shade" else 0.0
            bsdf.inputs["Roughness"].default_value = 0.9
        elif bsdf is not None and used != "look":
            bsdf.inputs["Roughness"].default_value = 0.5
    return used


def simple_light(lamps):
    sc = bpy.context.scene
    world = bpy.data.worlds.new("check") if sc.world is None else sc.world
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
    bg.inputs["Strength"].default_value = 1.0
    rig = scene.collection("rig")

    def add(name, kind, loc, energy, size=None, rot=None, color=(1, 1, 1)):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        data.color = color
        if size is not None:
            data.size = size
        ob = bpy.data.objects.new(name, data)
        ob.location = loc
        if rot is not None:
            ob.rotation_euler = rot
        rig.objects.link(ob)
        return ob

    add("check_door", "AREA", (0, 2.3, 1.1), 1500, size=2.0, rot=(math.radians(-90), 0, 0), color=(0.9, 0.95, 1.0))
    add("check_fill", "AREA", (0, -1.5, 2.9), 500, size=3.0, color=(1.0, 0.95, 0.88))
    add("check_living", "AREA", (-1.0, -5.0, 3.5), 500, size=4.0, color=(1.0, 0.95, 0.9))
    add("check_kitchen", "AREA", (-3.6, 0.0, 2.3), 200, size=2.0, color=(1.0, 0.95, 0.9))
    for i, p in enumerate(lamps):
        add(f"check_bulb_{i}", "POINT", p, 12, color=(1.0, 0.7, 0.45)).data.shadow_soft_size = 0.012


def camera(name, loc, target, lens):
    data = bpy.data.cameras.new(name)
    ob = bpy.data.objects.new(name, data)
    scene.collection("rig").objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if lens:
        data.lens = lens
    else:
        data.type = "ORTHO"
        data.ortho_scale = 8.0
    data.clip_start = 0.02
    data.clip_end = 600
    return ob


def main(views="sw,se,eye_s,eye_e,eye_n,eye_w,top", stage="room", props="auto", center="leaf",
         seat="fold", center_t=0.0, seat_t=0.0, chair_pose="tucked", samples=64, width=1280, height=720,
         tag="", door_cover=None, door_cover_open=0.0, exterior_detail=1.0, views_extra=None):
    started = time.time()
    sc = bpy.context.scene
    backend = runtime.use_gpu(sc)
    spec = runtime.spec()
    for name in scene.COLLECTIONS:
        scene.collection(name)
    table_kind = table(spec, center, seat, center_t, seat_t)
    from gametable import stage as stage_pkg

    result = stage_pkg.build(spec, stage, chairs=True, center=center, center_t=center_t, seat=seat,
                             props=props, chair_pose=chair_pose, door_cover=door_cover,
                             door_cover_open=door_cover_open, exterior_detail=exterior_detail)
    used = quick_look()
    lamps = stage_pkg.LAYOUT["chandelier"]["lamps"]
    simple_light(lamps)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 0.0
    hide_for_top = [ob for ob in bpy.data.objects if ob.name == "ceiling" or ob.name.startswith("chandelier")]
    written = []
    for v in [v for v in views.split(",") if v]:
        loc, target, lens = VIEWS[v]
        if v == "top":
            loc = (0.0, 0.0, 9.0)
        cam = camera(f"cam_{v}", loc, target, lens)
        if v == "top":
            cam.rotation_euler = (0, 0, 0)
        sc.camera = cam
        for ob in hide_for_top:
            ob.visible_camera = v != "top"
        path = runtime.out(f"stage/{v}{tag}.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        written.append(path)
    bulbs = result.get("lamps_m")
    return {"backend": backend, "table": table_kind, "look": used, "stage": {k: v for k, v in result.items()
            if k != "lamps_m"}, "bulbs_built": bulbs, "bulbs_layout": lamps, "written": written,
            "objects": len(bpy.data.objects), "seconds": round(time.time() - started, 1)}


def _tree(ob, deps):
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    mw = ob.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    if not polys:
        return None
    return BVHTree.FromPolygons(verts, polys)


def _clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


CASES = (
    # (center_t, seat_t, props): dinner wants the center covered and the seat screens stowed
    (0.0, 0.0, "dinner"),
    (0.0, 0.0, "game"),
    (1.0, 1.0, "game"),
)


def clearance(centers="leaf,turn", seats="fold,rise,slide", poses="tucked,seated"):
    """Every table combination x stowed/deployed x tucked/seated x dinner/game: does anything touch?"""
    spec = runtime.spec()
    from gametable import stage as stage_pkg

    report = []
    for center in centers.split(","):
        for seat in seats.split(","):
            for ct, st, props in CASES:
                for pose in poses.split(","):
                    _clear()
                    for name in scene.COLLECTIONS:
                        scene.collection(name)
                    kind = table(spec, center, seat, ct, st)
                    res = stage_pkg.build(spec, "room", chairs=True, center=center, center_t=ct, seat=seat,
                                          chair_pose=pose, props=props)
                    deps = bpy.context.evaluated_depsgraph_get()
                    table_obs = [o for o in bpy.data.collections["table"].all_objects if o.type == "MESH"]
                    stage_obs = [o for o in bpy.data.collections["stage"].all_objects if o.type == "MESH" and (
                        o.name.startswith("chair_") or (o.parent and o.parent.name.startswith("props_")))]
                    ttrees = [(o, _tree(o, deps)) for o in table_obs]
                    hits = []
                    for so in stage_obs:
                        tr = _tree(so, deps)
                        if tr is None:
                            continue
                        for to, tt in ttrees:
                            if tt is not None and tr.overlap(tt):
                                hits.append(f"{so.name} x {to.name}")
                    report.append({"center": center, "seat": seat, "center_t": ct, "seat_t": st, "props": props,
                                   "pose": pose, "table": kind, "hits": hits,
                                   "prop_problems": res.get("props", {}).get("problems")})
    path = runtime.out("stage/clearance.json")
    with open(path, "w") as f:
        json.dump(report, f, indent=1)
    return {"cases": len(report), "tables": sorted({r["table"] for r in report}),
            "with_problems": [r for r in report if r["hits"] or r["prop_problems"]]}


def profile(step=4.0):
    """Table-top heights (mm) along lines from the south edge to the center, for each center, stowed."""
    from gametable.stage.props import Surface

    spec = runtime.spec()
    out = {}
    for center in ("leaf", "turn"):
        _clear()
        for name in scene.COLLECTIONS:
            scene.collection(name)
        table(spec, center, "slide", 0.0, 0.0)
        s = Surface(762.0)
        for x in (0.0, -460.0):
            row = []
            y = -686.0 + 2
            while y < 10:
                hs = s.heights(x, y, 0.0)
                row.append((round(y), None if hs[0] is None else round(hs[0], 2)))
                y += step
            # keep only the places where the height changes
            changes = [row[0]] + [b for a, b in zip(row, row[1:]) if a[1] != b[1]]
            out[f"{center} x={x:.0f}"] = changes
    return out
