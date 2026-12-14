"""Print what this Blender offers the look: color management and denoisers."""
import os

import bpy


def main():
    info = {}
    root = bpy.utils.system_resource("DATAFILES")
    cm = os.path.join(root, "colormanagement")
    info["cm_dir"] = os.listdir(cm) if os.path.isdir(cm) else f"missing {cm}"
    info["OCIO"] = os.environ.get("OCIO")
    scene = bpy.context.scene
    vs = scene.view_settings
    for vt in ("AgX", "Filmic", "Standard", "Khronos PBR Neutral"):
        try:
            vs.view_transform = vt
            info[vt] = "ok"
        except Exception as e:  # noqa: BLE001
            info[vt] = repr(e)
    try:
        vs.view_transform = "AgX"
        info["looks"] = [e.identifier for e in vs.bl_rna.properties["look"].enum_items_static] if False else None
        for lk in ("AgX - Medium High Contrast", "Medium High Contrast", "AgX - Base Contrast"):
            try:
                vs.look = lk
                info["look " + lk] = "ok"
            except Exception as e:  # noqa: BLE001
                info["look " + lk] = repr(e)[:120]
    except Exception:
        pass
    scene.render.engine = "CYCLES"
    for d in ("OPTIX", "OPENIMAGEDENOISE"):
        try:
            scene.cycles.denoiser = d
            info["den " + d] = "ok"
        except Exception as e:  # noqa: BLE001
            info["den " + d] = repr(e)[:120]
    info["devices"] = scene.display_settings.display_device
    return info
