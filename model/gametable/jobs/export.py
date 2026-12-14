"""Export the six center/seat combinations for the web explorer.

    tools/blender run export:main --out web

writes models/<center>-<seat>.glb (the `table` collection plus `hidden` under its one parent empty,
stowed pose, Y-up, animations `center` and `seat`) and models/table.json, a copy of the spec.
"""
from __future__ import annotations

import json
import re
import shutil
import struct

import bpy

from gametable import geometry, mat, runtime


def _web_materials():
    """The web models carry placeholder colours and material names only; the explorer draws its own
    surfaces by name. Cover glass goes translucent so the screens under it can be seen."""
    glass = mat.get("glass_cover")
    p = glass.node_tree.nodes.get("Principled BSDF")
    if p is not None:
        p.inputs["Alpha"].default_value = 0.18
        p.inputs["Roughness"].default_value = 0.05
    if hasattr(glass, "surface_render_method"):
        glass.surface_render_method = "BLENDED"
    return "placeholder"


def _glb_summary(path):
    data = open(path, "rb").read()
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    names = {n.get("name") for n in doc.get("nodes", [])}
    anims = [a.get("name") for a in doc.get("animations", [])]
    return doc, names, anims


def main(combos: str = "all"):
    spec = runtime.spec()
    out = runtime.OUT / "models"
    out.mkdir(parents=True, exist_ok=True)
    wanted = None if combos == "all" else set(combos.split(","))
    report = {}
    for center in geometry.CENTERS:
        for seat in geometry.SEATS:
            key = f"{center}-{seat}"
            if wanted and key not in wanted:
                continue
            geometry.build(spec, center, seat)
            geometry.pose(0.0, 0.0)
            source = _web_materials()
            bpy.ops.object.select_all(action="DESELECT")
            tris = 0
            for name in ("table", "hidden"):
                coll = bpy.data.collections[name]
                coll.hide_render = False
                for ob in coll.objects:
                    ob.hide_set(False)
                    ob.select_set(True)
                    if ob.type == "MESH":
                        ob.data.calc_loop_triangles()
                        tris += len(ob.data.loop_triangles)
            path = out / f"{key}.glb"
            bpy.ops.export_scene.gltf(
                filepath=str(path), export_format="GLB", use_selection=True, export_yup=True,
                export_apply=True, export_animations=True, export_animation_mode="NLA_TRACKS",
                export_force_sampling=True, export_extras=True, export_cameras=False, export_lights=False,
                export_image_format="NONE",
                export_frame_range=False)
            doc, names, anims = _glb_summary(path)
            missing = [n for n in ("hidden", "screen_center") if n not in names]
            report[key] = {"triangles": tris, "bytes": path.stat().st_size, "nodes": len(names),
                           "animations": anims, "missing": missing, "materials": source}
            assert sorted(anims) == ["center", "seat"], f"{key}: animations {anims}"
            assert not missing, f"{key}: missing nodes {missing}"
            odd = sorted(n for n in names if not n or not re.fullmatch(r"[a-z0-9_]+", n))
            assert not odd, f"{key}: badly named nodes {odd[:5]}"
            assert not doc.get("images") and not doc.get("textures"), f"{key}: the web model must carry no images"
    shutil.copy(runtime.ROOT / "spec" / "table.json", out / "table.json")
    return report
