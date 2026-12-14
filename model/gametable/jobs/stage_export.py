"""The chair for the web explorer, and where the six chairs stand.

    tools/blender run stage_export:main --out web

writes models/chair.glb (one chair at the origin, front toward +Y, exported Y-up: the render
chair at about 9k triangles, or `--arg light=true` for a 2.6k copy) and models/stage.json (each
seat's chair position and turn, tucked and seated, in metres and radians in the table's frame).
"""
from __future__ import annotations

import json
import math

import bpy
from mathutils import Matrix

from gametable import mat, runtime, scene


def _web_materials():
    """The look package's web materials if it has them (as the table's export uses); placeholders otherwise."""
    try:
        from gametable.look import web
    except ImportError:
        return "placeholder"
    if hasattr(web, "build"):
        try:
            web.build(center="leaf", seat="fold")
            return "look.web"
        except Exception as exc:  # noqa: BLE001 - another helper's package may be mid-edit
            print("look.web.build failed, keeping placeholders:", repr(exc))
    return "placeholder"


def placements_json(spec):
    from gametable.stage import chairs

    out = {
        "frame": "table frame: origin on the floor under the table's center, +X along the length, +Y across, "
                 "+Z up; metres. `turn` is radians about +Z (counter-clockwise from above); at 0 the chair "
                 "faces +Y. In the Y-up glTF scene a point (x, y, z) here is (x, z, -y) and the turn is "
                 "the same angle about +Y.",
        "chair_model": "models/chair.glb: origin on the floor under the seat's center, front toward +Y "
                       "(toward the table), seat height 0.457, back height 1.016",
        "seats": [],
    }
    exact = {pose: chairs.placements(spec, pose, jitter=0.0) for pose in ("tucked", "seated")}
    rendered = {pose: chairs.placements(spec, pose, jitter=1.0) for pose in ("tucked", "seated")}
    names = {p["id"]: p["name"] for p in spec["seats"]["positions"]}
    for sid in sorted(exact["tucked"]):
        entry = {"id": sid, "name": names[sid]}
        for pose in ("tucked", "seated"):
            for key, src in ((pose, exact), (f"{pose}_as_rendered", rendered)):
                x, y, rz = src[pose][sid]
                entry[key] = {"position": [round(x * runtime.MM, 4), round(y * runtime.MM, 4), 0.0],
                              "turn": round(math.radians(rz), 5)}
        out["seats"].append(entry)
    return out


def main(light: bool = False):
    spec = runtime.spec()
    from gametable.stage import chairs

    scene.collection("stage")
    root = chairs.build_chair(None, Matrix.Identity(4), chairs.CHAIR, chairs.LIGHT if light else chairs.FULL)
    for name in sorted({s.material.name for ob in root.children for s in ob.material_slots if s.material}):
        mat.get(name)
    source = _web_materials()

    deps = bpy.context.evaluated_depsgraph_get()
    tris = 0
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for ob in root.children:
        ob.select_set(True)
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        ev.to_mesh_clear()
    out = runtime.OUT / "models"
    out.mkdir(parents=True, exist_ok=True)
    path = out / "chair.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True,
                              export_apply=True, export_animations=False, export_extras=True,
                              export_cameras=False, export_lights=False)
    data = placements_json(spec)
    data["chair_triangles"] = tris
    (out / "stage.json").write_text(json.dumps(data, indent=1) + "\n")
    return {"triangles": tris, "bytes": path.stat().st_size, "materials": source,
            "parts": len(root.children), "light": light}
