"""The room seen from the table's center in every direction, without the table: the explorer's light.

    tools/blender run pano:main --arg light=evening --out out/pano

Writes `out/pano/<light>.hdr` (scene-linear, for image-based lighting) and `out/pano/<light>.jpg`
(as the eye would see it, to check it).
"""
from __future__ import annotations

import bpy

from gametable import runtime
from gametable.jobs import render


def main(light: str = "evening", width: int = 2048, samples: int = 256, z: float = 0.95):
    from gametable.look import camera

    render.build_scene({
        "center": "leaf", "seat": "fold", "center_t": 0.0, "seat_t": 0.0, "game": None,
        "stage": "room", "light": light, "chairs": False, "stage_options": {"props": None},
    })
    # The table itself is drawn live in the explorer; here it would only be in its own reflection.
    for name in ("table", "hidden"):
        for layer in bpy.context.view_layer.layer_collection.children:
            if layer.collection.name == name:
                layer.exclude = True

    cam = camera.place((0.0, 0.0, z), (0.0, 1.0, z), lens=18.0)
    cam.data.type = "PANO"
    for holder in (cam.data, getattr(cam.data, "cycles", None)):
        if holder is not None and hasattr(holder, "panorama_type"):
            holder.panorama_type = "EQUIRECTANGULAR"
    cam.data.dof.use_dof = False

    backend = camera.settings(width=width, height=width // 2, samples=samples)
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "HDR"
    try:
        scene.render.image_settings.color_depth = "32"
    except TypeError:
        pass
    scene.render.filepath = runtime.out(f"pano/{light}.hdr")
    bpy.ops.render.render(write_still=True)

    image = bpy.data.images["Render Result"]
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    image.save_render(runtime.out(f"pano/{light}.jpg"), scene=scene)
    return {"backend": backend, "light": light, "size": [width, width // 2]}
