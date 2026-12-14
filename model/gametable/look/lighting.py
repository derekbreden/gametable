"""The three lights: north daylight for dinner, game night, and a product studio.

`build(light, stage)` removes any light it made before, then sets the world, the lamps, the
exposure, and the brightness of every screen and bulb.
"""
from __future__ import annotations

import math
import os

import bpy
from mathutils import Vector

from gametable import runtime

MM = runtime.MM


def kelvin(k: float) -> tuple[float, float, float]:
    """Approximate linear RGB of a black body, normalised so the brightest channel is 1."""
    t = k / 100.0
    if t <= 66:
        r = 255.0
        g = 99.4708025861 * math.log(t) - 161.1195681661
        b = 0.0 if t <= 19 else 138.5177312231 * math.log(t - 10) - 305.0447927307
    else:
        r = 329.698727446 * (t - 60) ** -0.1332047592
        g = 288.1221695283 * (t - 60) ** -0.0755148492
        b = 255.0
    srgb = [min(max(c / 255.0, 0.0), 1.0) for c in (r, g, b)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    top = max(lin)
    return tuple(c / top for c in lin)


def _rig() -> bpy.types.Collection:
    from gametable import scene

    return scene.collection("rig")


def aim(ob: bpy.types.Object, target) -> None:
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def area(name, location, target, size, energy, k=5500.0, shape="RECTANGLE", size_y=None,
         spread=None, visible=False):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = shape
    data.size = size
    data.size_y = size_y if size_y is not None else size
    data.energy = energy
    data.color = kelvin(k)
    if spread is not None:
        data.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, data)
    ob["gt_look"] = True
    ob.location = location
    aim(ob, target)
    ob.visible_camera = visible
    _rig().objects.link(ob)
    return ob


def point(name, location, energy, k=2700.0, radius=0.02):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = energy
    data.color = kelvin(k)
    data.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, data)
    ob["gt_look"] = True
    ob.location = location
    ob.visible_camera = False
    _rig().objects.link(ob)
    return ob


def studio_exr(name: str) -> str:
    return os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", name)


def world(color=(0.0, 0.0, 0.0), strength=1.0, exr: str | None = None, exr_strength=0.0,
          exr_rotation=0.0, background_visible=None):
    w = bpy.data.worlds.get("gt_world") or bpy.data.worlds.new("gt_world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    shader = bg.outputs[0]
    if exr and os.path.exists(studio_exr(exr)):
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(studio_exr(exr), check_existing=True)
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Rotation"].default_value = (0, 0, exr_rotation)
        nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs[0], env.inputs["Vector"])
        bg2 = nt.nodes.new("ShaderNodeBackground")
        bg2.inputs["Strength"].default_value = exr_strength
        nt.links.new(env.outputs[0], bg2.inputs["Color"])
        add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(shader, add.inputs[0])
        nt.links.new(bg2.outputs[0], add.inputs[1])
        shader = add.outputs[0]
    if background_visible is not None:
        # what the camera sees of the world, separately from what it lights
        lp = nt.nodes.new("ShaderNodeLightPath")
        cam_bg = nt.nodes.new("ShaderNodeBackground")
        cam_bg.inputs["Color"].default_value = (*background_visible, 1.0)
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        nt.links.new(shader, mix.inputs[1])
        nt.links.new(cam_bg.outputs[0], mix.inputs[2])
        shader = mix.outputs[0]
    nt.links.new(shader, out.inputs["Surface"])
    return w


def set_gain(material_prefix: str, value: float) -> None:
    for m in bpy.data.materials:
        if m.name.startswith(material_prefix) and m.node_tree:
            n = m.node_tree.nodes.get("gt_gain")
            if n is not None:
                n.outputs[0].default_value = value


def objects_with(material_name: str):
    return [ob for ob in bpy.data.objects
            if ob.type == "MESH" and any(s.material and s.material.name == material_name for s in ob.material_slots)]


def clear() -> None:
    for ob in list(bpy.data.objects):
        if ob.get("gt_look"):
            data = ob.data
            bpy.data.objects.remove(ob)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Light):
                    bpy.data.lights.remove(data)
                elif isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)


def backdrop(radius=1.2, width=24.0, depth=12.0, height=4.0, y_back=2.2, color=(0.055, 0.053, 0.051)):
    """A seamless paper sweep: floor curving up into a wall behind the table (+Y)."""
    import bmesh

    from gametable.look import materials
    from gametable.look.nodes import fresh

    bm = bmesh.new()
    profile = []
    profile.append((-depth, 0.0))
    steps = 16
    y0 = y_back - radius
    profile.append((y0, 0.0))
    for i in range(1, steps + 1):
        a = (math.pi / 2) * i / steps
        profile.append((y0 + radius * math.sin(a), radius - radius * math.cos(a)))
    profile.append((y_back, height))
    for i, (y, z) in enumerate(profile):
        bm.verts.new((-width / 2, y, z))
        bm.verts.new((width / 2, y, z))
    bm.verts.ensure_lookup_table()
    for i in range(len(profile) - 1):
        a, b, c, d = bm.verts[2 * i], bm.verts[2 * i + 1], bm.verts[2 * i + 3], bm.verts[2 * i + 2]
        bm.faces.new((a, b, c, d))
    mesh = bpy.data.meshes.new("gt_backdrop")
    bm.to_mesh(mesh)
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("gt_backdrop", mesh)
    ob["gt_look"] = True
    m = bpy.data.materials.get("gt_backdrop") or bpy.data.materials.new("gt_backdrop")
    t = fresh(m)
    bsdf = t.principled(Base_Color=color, Roughness=0.85, Specular_IOR_Level=0.3)
    t.output(bsdf.outputs[0])
    mesh.materials.append(m)
    _rig().objects.link(ob)
    return ob


def white_balance(kelvin_: float | None, tint: float = 0.0) -> None:
    vs = bpy.context.scene.view_settings
    if not hasattr(vs, "use_white_balance"):
        return
    vs.use_white_balance = kelvin_ is not None
    if kelvin_ is not None:
        vs.white_balance_temperature = kelvin_
        vs.white_balance_tint = tint


def lamp_in(name: str):
    """The centre of an object's bounding box in world space, or None."""
    ob = bpy.data.objects.get(name)
    if ob is None:
        return None
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return sum(pts, Vector()) / 8


def build(light: str = "evening", stage: str | None = "room") -> dict:
    clear()
    scene = bpy.context.scene
    vs = scene.view_settings
    vs.view_transform = "AgX"
    vs.look = "AgX - Medium High Contrast"
    white_balance(None)
    table_top = 0.762
    target = (0.0, 0.0, table_top)

    if light == "studio":
        stage_col = bpy.data.collections.get("stage")
        has_stage = stage is not None and stage_col is not None and any(
            ob.type == "MESH" for ob in stage_col.all_objects)
        if not has_stage:
            backdrop()
        world(color=(0.004, 0.004, 0.004), strength=1.0, exr="studio.exr", exr_strength=0.05,
              background_visible=(0.02, 0.02, 0.02))
        # a large soft key raking low across the top from behind, a side light, a faint fill
        area("key", (2.3, 2.7, 1.45), (-0.2, -0.2, table_top), 2.6, 380.0, k=5600.0, size_y=1.0)
        area("side", (-3.0, -1.6, 1.7), target, 1.5, 110.0, k=5400.0, size_y=1.0)
        area("fill", (1.8, -3.6, 1.9), target, 2.5, 45.0, k=5800.0)
        area("top", (0.3, 0.2, 3.2), target, 2.0, 90.0, k=5600.0, size_y=1.2)
        vs.exposure = 0.0
        set_gain("screen_", 2.5)
        set_gain("bulb", 2.0)

    elif light == "day":
        # North light through the 1830 x 2032 sliding door: the door is the key, the outdoors far
        # brighter than the room, a little soft fill from the room behind the camera.
        world(color=(0.55, 0.62, 0.75), strength=2.5, exr="courtyard.exr", exr_strength=0.3,
              background_visible=(0.85, 0.88, 0.92))
        area("door_sky", (0.0, 1.95 + 0.25, 1.016), (0.0, -2.0, 0.6), 1.83, 2600.0, k=6800.0,
             size_y=2.03, spread=120.0)
        area("door_sky_soft", (0.0, 1.95 + 0.6, 1.4), (0.0, -2.0, 0.2), 3.0, 1000.0, k=7500.0,
             size_y=2.4, spread=160.0)
        area("living_room", (0.0, -6.0, 1.8), (0.0, 0.0, 0.9), 4.0, 110.0, k=5600.0, size_y=2.2)
        area("kitchen_bounce", (-3.5, -0.5, 2.0), target, 2.0, 60.0, k=5000.0)
        vs.exposure = -2.1
        white_balance(5400.0, tint=-12.0)
        set_gain("screen_", 2.2)
        set_gain("bulb", 0.0)
        set_gain("sky", 28.0)

    elif light == "evening":
        # Game night: a warm pool on the table from the chandelier, the room falling to soft shadow.
        world(color=(0.004, 0.006, 0.012), strength=1.0, background_visible=(0.004, 0.006, 0.012))
        has_floor_bulb = False
        for i, ob in enumerate(objects_with("bulb")):
            loc = ob.matrix_world @ Vector(ob.bound_box[0]).lerp(Vector(ob.bound_box[6]), 0.5)
            if ob.name.startswith("chandelier"):
                point(f"bulb_{i}", loc, 26.0, k=4000.0, radius=0.015)
            else:
                has_floor_bulb = True
                point(f"bulb_{i}", loc, 40.0, k=2700.0, radius=0.03)
        if not objects_with("bulb"):
            point("chandelier", (0.0, 0.0, 1.78), 120.0, k=2700.0, radius=0.12)
        floor_lamp = lamp_in("floor_lamp_shade")
        if floor_lamp is not None and not has_floor_bulb:
            point("floor_lamp", floor_lamp, 40.0, k=2700.0, radius=0.06)
        # what the open-bottomed shades throw down onto the table
        pool = area("chandelier_pool", (0.0, 0.0, 1.70), (0.0, 0.0, 0.0), 0.55, 25.0, k=4000.0,
                    shape="DISK", spread=130.0)
        pool.visible_glossy = False
        area("kitchen_glow", (-3.2, -1.0, 2.1), (-1.5, 0.0, 0.5), 1.2, 45.0, k=3000.0)
        area("room_bounce", (0.0, -1.0, 2.6), (0.0, 0.0, 0.0), 3.0, 45.0, k=3000.0)
        set_gain("bulb", 6.0)
        set_gain("sky", 0.004)
        white_balance(3200.0, tint=-30.0)
        vs.exposure = -0.75
        set_gain("screen_center", 4.0)
        set_gain("screen_seat", 3.8)

    else:
        raise ValueError(f"unknown light {light!r}")
    return {"light": light, "exposure": vs.exposure}
