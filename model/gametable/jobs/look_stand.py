"""Material and light studies on a stand-in table, until the real geometry exists.

    tools/blender run look_stand:main --arg shot=macro --arg width=960 --arg samples=128 --out out/look/stand
"""
from __future__ import annotations

import time

import bmesh
import bpy

from gametable import mat, runtime
from gametable import scene as scene_module

MM = runtime.MM


def box(name, size, location, material, rot_z=0.0, rot_y=0.0, bevel=0.0018, segments=3, seed=True,
        collection="table", uv=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if uv:
        layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for loop in f.loops:
                loop[layer].uv = (loop.vert.co.x / size[0] + 0.5, loop.vert.co.y / size[1] + 0.5)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    ob.location = location
    ob.rotation_euler = (0.0, rot_y, rot_z)
    mesh.materials.append(mat.get(material))
    if seed:
        ob["gt_seed"] = mat.seed(name)
    if bevel > 0:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.harden_normals = True
    scene_module.collection(collection).objects.link(ob)
    return ob


def plane(name, size, location, material):
    mesh = bpy.data.meshes.new(name)
    w, h = size
    mesh.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)],
                     [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, co in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = co
    ob = bpy.data.objects.new(name, mesh)
    ob.location = location
    mesh.materials.append(mat.get(material))
    scene_module.collection("table").objects.link(ob)
    return ob


def stand_in_table():
    """A simplified table to the spec's main dimensions: top frame, opening, legs, tenons, sabots."""
    for c in scene_module.COLLECTIONS:
        scene_module.collection(c)
    top_z, t = 0.762, 0.057
    zc = top_z - t / 2
    L, W = 1.930, 1.372
    stile_in = 0.686 - 0.330
    for side, sy in (("south", -1), ("north", 1)):
        for i, letter in enumerate("ab"):
            y0 = sy * (stile_in + 0.165 * (i + 0.5))
            box(f"stile_{side}_{letter}", (L, 0.165, t), (0, y0, zc), "walnut", bevel=0.003)
    for end, sx in (("west", -1), ("east", 1)):
        for i, letter in enumerate("ab"):
            x0 = sx * (0.621 + 0.172 * (i + 0.5))
            box(f"end_rail_{end}_{letter}", (2 * stile_in, 0.172, t), (x0, 0, zc), "walnut",
                rot_z=1.5708, bevel=0.003)
    # bronze line round the opening
    ox, oy = 0.621, 0.356
    tr = 0.005
    box("trim_s", (2 * ox, tr, 0.03), (0, -oy + tr / 2, top_z - 0.015 + 0.0002), "bronze", bevel=0.0008, seed=False)
    box("trim_n", (2 * ox, tr, 0.03), (0, oy - tr / 2, top_z - 0.015 + 0.0002), "bronze", bevel=0.0008, seed=False)
    box("trim_w", (tr, 2 * oy - 2 * tr, 0.03), (-ox + tr / 2, 0, top_z - 0.015 + 0.0002), "bronze", bevel=0.0008, seed=False)
    box("trim_e", (tr, 2 * oy - 2 * tr, 0.03), (ox - tr / 2, 0, top_z - 0.015 + 0.0002), "bronze", bevel=0.0008, seed=False)
    # well: glass, screen, frit, housing
    gz = top_z - 0.025
    box("glass_center", (2 * ox - 2 * tr, 2 * oy - 2 * tr, 0.006), (0, 0, gz - 0.003), "glass_cover",
        bevel=0.0008, seed=False)
    plane("screen_center", (1.2096, 0.6804), (0, 0, gz - 0.0062), "screen_center")
    box("frit", (2 * ox - 2 * tr, 2 * oy - 2 * tr, 0.001), (0, 0, gz - 0.0068), "frit_black", bevel=0, seed=False)
    box("well_floor", (2 * ox, 2 * oy, 0.01), (0, 0, gz - 0.015), "housing_black", bevel=0, seed=False)
    # legs, tenons, wedges, sabots, aprons
    lx, ly = 0.965 - 0.014 - 0.065, 0.686 - 0.014 - 0.065
    leg_bottom = 0.062 + 0.006
    leg_top = top_z - t
    for name, sx, sy in (("ne", 1, 1), ("nw", -1, 1), ("se", 1, -1), ("sw", -1, -1)):
        h = leg_top - leg_bottom
        leg = box(f"leg_{name}", (h, 0.13, 0.13), (sx * lx, sy * ly, leg_bottom + h / 2), "walnut",
                  rot_y=-1.5708, bevel=0.005, segments=4)
        ten = box(f"tenon_{name}", (t + 0.0008, 0.06, 0.06), (sx * lx, sy * ly, top_z - t / 2 + 0.0004),
                  "walnut", rot_y=-1.5708, bevel=0.0012, segments=3, seed=False)
        ten["gt_seed"] = leg["gt_seed"]
        for k, off in enumerate((-0.015, 0.015)):
            box(f"wedge_{name}_{k}", (0.05, 0.005, 0.01), (sx * lx + off, sy * ly, top_z + 0.0008 - 0.005 + 0.0001),
                "ebony", rot_z=1.5708, bevel=0.0006, segments=2)
        box(f"sabot_{name}", (0.104, 0.104, 0.062), (sx * lx, sy * ly, 0.006 + 0.031), "bronze",
            bevel=0.0025, segments=3, seed=False)
    ap_h, ap_t = 0.076, 0.032
    for side, sy in (("south", -1), ("north", 1)):
        y = sy * (0.686 - 0.014 - 0.010 - ap_t / 2)
        box(f"apron_{side}", (2 * lx - 0.13, ap_t, ap_h), (0, y, leg_top - ap_h / 2), "walnut", bevel=0.002)
    for end, sx in (("west", -1), ("east", 1)):
        x = sx * (0.965 - 0.014 - 0.010 - ap_t / 2)
        box(f"apron_{end}", (2 * ly - 0.13, ap_t, ap_h), (x, 0, leg_top - ap_h / 2), "walnut",
            rot_z=1.5708, bevel=0.002)


SHOTS = {
    "macro": dict(location=(0.64, 0.36, 0.90), target=(0.886, 0.607, 0.762), lens=85, fstop=4.0),
    "macro_trim": dict(location=(0.80, -0.12, 0.90), target=(0.60, -0.33, 0.755), lens=85, fstop=4.0),
    "mid": dict(location=(1.75, -1.25, 1.30), target=(0.50, -0.20, 0.70), lens=50, fstop=5.6),
    "wide": dict(location=(3.1, -2.9, 1.75), target=(0.0, 0.0, 0.48), lens=40, fstop=8.0),
    "plan": dict(location=(0.0, -0.01, 3.2), target=(0.0, 0.0, 0.7), lens=35),
    "swatch": dict(location=(0.62, -0.62, 1.25), target=(0.62, -0.50, 0.762), lens=50),
    "sabot": dict(location=(1.45, -1.25, 0.22), target=(0.886, -0.607, 0.07), lens=85, fstop=4.0),
}


def albedo_view(name="walnut"):
    """Show a material's base colour as flat emission, to judge the texture without the light."""
    m = bpy.data.materials[name]
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    src = bsdf.inputs["Base Color"].links[0].from_socket
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(src, em.inputs["Color"])
    em.inputs["Strength"].default_value = 3.0
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(em.outputs[0], out.inputs["Surface"])


def main(shot="mid", width=960, samples=128, light="studio", game="pitch", name=None, albedo=False):
    from gametable.look import camera, lighting, materials

    started = time.monotonic()
    stand_in_table()
    materials.build(game=game)
    lighting.build(light, None)
    if albedo:
        albedo_view("walnut")
    s = SHOTS[shot]
    camera.place(s["location"], s["target"], lens=s["lens"], fstop=s.get("fstop"))
    backend = camera.settings(width=width, height=round(width * 9 / 16), samples=samples)
    scene = bpy.context.scene
    path = runtime.out(f"{name or shot}.png")
    scene.render.filepath = path
    built = time.monotonic()
    bpy.ops.render.render(write_still=True)
    rendered = time.monotonic()
    import shutil
    shutil.copy(path, path[:-4] + "-raw.png")
    camera.finish(path, None)
    return {"backend": backend, "build": round(built - started, 1), "render": round(rendered - built, 1),
            "post": round(time.monotonic() - rendered, 1)}
