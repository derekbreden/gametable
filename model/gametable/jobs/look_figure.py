"""The walnut's figure seen flat: the real table's top from above, base colour only, no light.

    tools/blender run look_figure:main --out out/look/figure
"""
from __future__ import annotations

import bpy

from gametable import runtime, scene


def main(width=1920, center="turn", center_t=0.0, x0=-0.97, x1=0.97, y0=-0.69, y1=0.69, name="figure"):
    from gametable.look import camera

    scene.build(center=center, seat="fold", center_t=center_t, seat_t=0.0, game=None, stage=None,
                light="studio", chairs=False)
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if bsdf is None or out is None:
            continue
        em = nt.nodes.new("ShaderNodeEmission")
        src = bsdf.inputs["Base Color"]
        if src.links:
            nt.links.new(src.links[0].from_socket, em.inputs["Color"])
        else:
            em.inputs["Color"].default_value = src.default_value
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    w = bpy.context.scene.world
    if w:
        w.node_tree.nodes.clear()
    for ob in list(bpy.data.objects):
        if ob.type == "LIGHT":
            bpy.data.objects.remove(ob)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cam = camera.place((cx, cy, 3.0), (cx, cy, 0.0), lens=50)
    cam.rotation_euler = (0.0, 0.0, 0.0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = x1 - x0
    height = round(width * (y1 - y0) / (x1 - x0))
    camera.settings(width=width, height=height, samples=16)
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.cycles.use_denoising = False
    sc.render.filepath = runtime.out(f"{name}.png")
    bpy.ops.render.render(write_still=True)
    return {"size": [width, height]}
