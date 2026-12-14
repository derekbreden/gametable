"""Geometry checks: views of one center/seat combination in several poses under a plain neutral light,
the overall bounding box against the spec, and a sweep for moving parts that touch anything.

    tools/blender run geo_check:main --arg center=leaf --arg seat=fold --include 'out/geo_assets/*.png' --out out
    tools/blender run geo_check:collide --arg center=turn --arg seat=slide --out out
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from gametable import geometry, mat, runtime

MM = 0.001


def _look(cam, loc, target, lens=40.0):
    cam.location = Vector(loc) * MM
    direction = Vector(target) * MM - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens


def _stage(samples, res):
    scene = bpy.context.scene
    runtime.use_gpu(scene)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("geo_world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.42, 0.42, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("geo_sun", bpy.data.lights.new("geo_sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    scene.collection.objects.link(sun)
    key = bpy.data.objects.new("geo_key", bpy.data.lights.new("geo_key", "AREA"))
    key.data.energy = 900
    key.data.size = 2.5
    key.location = (-1.5, -2.0, 3.0)
    key.rotation_euler = (math.radians(35), 0, math.radians(-35))
    scene.collection.objects.link(key)
    floor_me = bpy.data.meshes.new("geo_floor")
    floor_me.from_pydata([(-6, -6, 0), (6, -6, 0), (6, 6, 0), (-6, 6, 0)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new("geo_floor", floor_me)
    fm = bpy.data.materials.new("geo_floor")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.5, 0.48, 0.45, 1)
    floor_me.materials.append(fm)
    scene.collection.objects.link(floor)
    cam = bpy.data.objects.new("geo_cam", bpy.data.cameras.new("geo_cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    hidden = bpy.data.collections.get("hidden")
    if hidden:
        hidden.hide_render = True
    return cam


def _materials():
    """Check-only looks: clear cover glass, test images on the screens, a little sheen on bronze."""
    glass = mat.get("glass_cover")
    p = glass.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (1, 1, 1, 1)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.03
    bronze = mat.get("bronze").node_tree.nodes["Principled BSDF"]
    bronze.inputs["Metallic"].default_value = 1.0
    bronze.inputs["Base Color"].default_value = (0.35, 0.22, 0.12, 1)
    bronze.inputs["Roughness"].default_value = 0.3
    assets = runtime.ROOT / "out" / "geo_assets"
    for name in ["screen_center"] + [f"screen_seat_{i}" for i in range(6)]:
        m = mat.get(name)
        path = assets / ("center.png" if name == "screen_center" else f"seat_{name[-1]}.png")
        if not path.exists():
            continue
        nt = m.node_tree
        nt.nodes.clear()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path))
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Strength"].default_value = 1.2
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])


VIEWS = {
    "hero": ((2900, -3100, 2100), (0, 0, 550), 40),
    "top": None,
    "seat": ((460, -900, 1190), (460, -560, 770), 35),
    "end": ((2600, -900, 1500), (900, 0, 600), 38),
    "leg": ((1600, -1350, 480), (900, -620, 420), 45),
    "tenon": ((1300, 950, 720), (951, 640, 665), 50),
    "under": ((1300, -1500, 200), (300, -250, 640), 30),
    "well": ((0, 0, 0), (0, 0, 0), 45),
    "back": ((0, 0, 0), (0, 0, 0), 45),
    "pull": ((0, 0, 0), (0, 0, 0), 45),
    "case": ((0, 0, 0), (0, 0, 0), 45),
    "edge": ((0, 0, 0), (0, 0, 0), 45),
    "case_low": ((0, 0, 0), (0, 0, 0), 45),
    "hinge": ((0, 0, 0), (0, 0, 0), 45),
}


def _view(cam, name, center, seat):
    if name == "top":
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 4.6 if center == "leaf" else 2.3
        cam.location = (0.5 if center == "leaf" else 0.0, 0.35 if center == "leaf" else 0.0, 4.0)
        cam.rotation_euler = (0, 0, 0)
        return
    cam.data.type = "PERSP"
    loc, target, lens = VIEWS[name]
    if name == "back":
        loc, target, lens = (520, 350, 1030), (460, -540, 800), 55
    if name == "pull":
        loc, target, lens = (540, -430, 900), (425, -290, 762), 60
    if name == "case":
        loc, target, lens = (900, 200, 1050), (1900, 1150, 280), 38
    if name == "case_low":
        loc, target, lens = (700, 250, 480), (1900, 1150, 220), 40
    if name == "edge":
        loc, target, lens = (1500, -1600, 430), (0, 0, 640), 32
    if name == "well":
        loc, target, lens = (760, -470, 860), (590, -330, 745), 45
    if name == "hinge":
        loc, target, lens = {"fold": ((600, -720, 850), (460, -535, 760), 55),
                             "rise": ((600, -760, 860), (460, -540, 790), 50),
                             "slide": ((620, -1000, 560), (460, -650, 640), 45)}[seat]
    if name == "seat" and seat == "slide":
        loc, target = (460, -1300, 980), (460, -720, 680)
    if name == "end" and center == "turn":
        loc, target, lens = (1200, -380, 1050), (650, 0, 750), 45
    if name == "end" and center == "leaf":
        loc, target, lens = (600, -2300, 1500), (1300, 250, 500), 32
    _look(cam, loc, target, lens)


def bbox(include_caddy=False):
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    for ob in bpy.data.collections["table"].objects:
        if ob.type != "MESH" or (ob.get("gt_caddy") and not include_caddy):
            continue
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return [round(x / MM, 2) for x in lo], [round(x / MM, 2) for x in hi]


def check_bbox(spec):
    lo, hi = bbox()
    t = spec["table"]
    want_lo = [-t["length"] / 2, -t["width"] / 2, 0]
    want_hi = [t["length"] / 2, t["width"] / 2, t["height"]]
    errs = [abs(a - b) for a, b in zip(lo + hi, want_lo + want_hi)]
    assert max(errs) < 0.6, f"bounding box {lo} {hi} is not the spec's {want_lo} {want_hi}"
    return {"lo": lo, "hi": hi}


def screen_rays():
    """From in front of the middle of every screen, a ray back toward it must meet the cover glass first
    and the lit area next, with nothing else in the way."""
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    bad = {}
    names = ["screen_center"] + [f"screen_seat_{i}" for i in range(6)]
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob is None:
            bad[name] = "missing"
            continue
        me = ob.data
        centre = ob.matrix_world @ (sum((v.co for v in me.vertices), Vector()) / len(me.vertices))
        normal = (ob.matrix_world.to_3x3() @ me.polygons[0].normal).normalized()
        origin = centre + normal * 0.3
        hits = []
        for _ in range(5):
            ok, loc, _, _, hit, _ = scene.ray_cast(dg, origin, -normal)
            if not ok:
                break
            hits.append(hit.name)
            if hit.name == name:
                break
            origin = loc - normal * 1e-5
        want = ("glass_center", "turn_glass") if name == "screen_center" else \
            tuple(f"{kind}_glass_{name[-1]}" for kind in ("fold", "rise", "slide"))
        seen = [h for i, h in enumerate(hits) if i == 0 or h != hits[i - 1]]   # the glass's two faces count once
        if not (len(seen) >= 2 and seen[0] in want and seen[1] == name):
            bad[name] = hits
    return bad


def main(center="leaf", seat="fold", views="hero,top,seat,end,leg,tenon,under", poses="0,0.5,1",
         samples=48, width=1280, height=720):
    spec = runtime.spec()
    geometry.build(spec, center, seat)
    box = check_bbox(spec)
    geometry.pose(1.0, 1.0)
    rays = screen_rays()
    assert not rays, f"screens hidden at pose 1: {rays}"
    geometry.pose(0.0, 0.0)
    cam = _stage(samples, (width, height))
    _materials()
    out = runtime.OUT / "geo" / f"{center}-{seat}"
    out.mkdir(parents=True, exist_ok=True)
    tris = sum(len(ob.data.loop_triangles) if ob.data.calc_loop_triangles() is None else 0
               for ob in bpy.data.collections["table"].objects if ob.type == "MESH")
    for t in [float(x) for x in str(poses).split(",")]:
        geometry.pose(t, t)
        for name in str(views).split(","):
            _view(cam, name, center, seat)
            bpy.context.scene.render.filepath = str(out / f"{name}_t{t:.2f}.png")
            bpy.ops.render.render(write_still=True)
    return {"bbox": box, "triangles_table": tris, "screens_seen": "all seven"}


# ---------------------------------------------------------------- collisions

def _mover(ob):
    cur, found = ob, None
    while cur is not None:
        ad = cur.animation_data
        if ad is not None and len(ad.nla_tracks):
            found = cur
        cur = cur.parent
    return found


def _bvh(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    m = ob.matrix_world
    verts = [m @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    _POLYS[ob.name] = (verts, polys)
    lo = Vector(map(min, *verts)) if verts else Vector()
    hi = Vector(map(max, *verts)) if verts else Vector()
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0), lo, hi


_POLYS = {}


def collide(center="leaf", seat="fold", steps=20):
    spec = runtime.spec()
    geometry.build(spec, center, seat)
    obs = [ob for ob in bpy.data.collections["table"].objects if ob.type == "MESH"]
    movers = {ob.name: _mover(ob) for ob in obs}
    moving = [ob for ob in obs if movers[ob.name] is not None]
    static = [ob for ob in obs if movers[ob.name] is None]
    hits, where = {}, {}
    for i in range(steps + 1):
        t = i / steps
        geometry.pose(t, t)
        dg = bpy.context.evaluated_depsgraph_get()
        trees = {ob.name: _bvh(ob, dg) for ob in obs}
        for a in moving:
            ta, alo, ahi = trees[a.name]
            for b in obs:
                if b is a or movers[b.name] is movers[a.name]:
                    continue
                if b in moving and b.name < a.name:
                    continue
                tb, blo, bhi = trees[b.name]
                if any(alo[k] > bhi[k] or blo[k] > ahi[k] for k in range(3)):
                    continue
                pairs = ta.overlap(tb)
                if pairs:
                    key = f"{a.name} x {b.name}"
                    hits.setdefault(key, []).append(round(t, 2))
                    verts, polys = _POLYS[a.name]
                    c = sum((verts[i] for i in polys[pairs[0][0]]), Vector()) / len(polys[pairs[0][0]])
                    vb, pb = _POLYS[b.name]
                    cb = sum((vb[i] for i in pb[pairs[0][1]]), Vector()) / len(pb[pairs[0][1]])
                    where.setdefault(key, [round(t, 3), [round(x / MM, 1) for x in c], [round(x / MM, 1) for x in cb],
                                           len(pairs)])
    # the test must see a known contact: the leg runs down inside its bronze sabot
    probe = len(trees["leg_ne"][0].overlap(trees["sabot_ne"][0]))
    print("collisions:", hits)
    return {"moving": len(moving), "static": len(static), "hits": hits, "where": where, "probe_leg_in_sabot": probe}


# ---------------------------------------------------------------- x-ray

GHOST = ("walnut", "walnut_figured", "ebony", "leather", "felt")
XRAY = {
    "xray_hero": ((2300, -2500, 2000), (0, 0, 600), 35),
    "xray_under": ((1500, -1700, 250), (200, -150, 660), 28),
    "xray_corner": ((1350, 1100, 950), (760, 470, 670), 40),
    "xray_end": ((-1500, -700, 1100), (-700, 0, 690), 40),
}


def xray(center="leaf", seat="rise", poses="0", samples=64, width=1600, height=900):
    """The hidden parts with the wood ghosted, as the explorer's x-ray view shows them."""
    spec = runtime.spec()
    geometry.build(spec, center, seat)
    cam = _stage(samples, (width, height))
    _materials()
    bpy.data.collections["hidden"].hide_render = False
    for name in GHOST:
        p = mat.get(name).node_tree.nodes["Principled BSDF"]
        p.inputs["Alpha"].default_value = 0.1
    out = runtime.OUT / "geo" / "xray"
    out.mkdir(parents=True, exist_ok=True)
    labels = sorted({ob.get("gt_label", "") for ob in bpy.data.collections["hidden"].objects})
    unlabelled = [ob.name for ob in bpy.data.collections["hidden"].objects if not ob.get("gt_label")]
    for t in [float(x) for x in str(poses).split(",")]:
        geometry.pose(t, t)
        for name, (loc, target, lens) in XRAY.items():
            cam.data.type = "PERSP"
            _look(cam, loc, target, lens)
            bpy.context.scene.render.filepath = str(out / f"{center}-{seat}_{name}_t{t:.2f}.png")
            bpy.ops.render.render(write_still=True)
    return {"hidden_objects": len(bpy.data.collections["hidden"].objects), "unlabelled": unlabelled,
            "labels": labels}
