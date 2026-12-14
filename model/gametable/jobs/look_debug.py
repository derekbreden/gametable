"""Print the walnut shader's reflection settings after a shot's scene is built."""
import bpy


def main(shot="dinner-day"):
    from gametable.jobs import render
    from gametable.look.shots import SHOTS

    args = render._quick(SHOTS[shot].frames[0].scene)
    render.build_scene(args)
    out = {}
    m = bpy.data.materials["walnut"]
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            for k in ("Specular IOR Level", "Coat Weight", "Roughness", "Anisotropic", "Sheen Weight", "IOR"):
                s = n.inputs[k]
                out[k] = ("linked " + s.links[0].from_node.bl_idname) if s.links else s.default_value
    ob = bpy.data.objects.get("stile_south_a")
    out["stile_material"] = [sl.material.name for sl in ob.material_slots] if ob else None
    out["view"] = (bpy.context.scene.view_settings.view_transform, bpy.context.scene.view_settings.look)
    from gametable.look import materials
    out["polarizer"] = materials.POLARIZER
    return out
