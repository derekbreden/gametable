"""Material names. Geometry assigns them; `look.materials.build()` fills in their shaders."""
from __future__ import annotations

import bpy

# name: the flat color shown until the real shader is built
NAMES: dict[str, tuple[float, float, float]] = {
    # the table
    "walnut": (0.16, 0.085, 0.045),
    "walnut_figured": (0.19, 0.10, 0.05),  # the Turn slab's dining face
    "ebony": (0.012, 0.010, 0.009),
    "bronze": (0.11, 0.075, 0.045),
    "steel": (0.25, 0.26, 0.27),
    "leather": (0.20, 0.10, 0.05),
    "felt": (0.07, 0.085, 0.07),
    "glass_cover": (0.02, 0.02, 0.02),
    "frit_black": (0.004, 0.004, 0.004),
    "housing_black": (0.015, 0.015, 0.016),
    "screen_center": (0.05, 0.12, 0.10),
    "screen_seat_0": (0.05, 0.10, 0.14),
    "screen_seat_1": (0.05, 0.10, 0.14),
    "screen_seat_2": (0.05, 0.10, 0.14),
    "screen_seat_3": (0.05, 0.10, 0.14),
    "screen_seat_4": (0.05, 0.10, 0.14),
    "screen_seat_5": (0.05, 0.10, 0.14),
    # the stage
    "chair_wood": (0.035, 0.022, 0.016),
    "chair_fabric": (0.62, 0.56, 0.47),
    "floor_plank": (0.52, 0.49, 0.45),
    "wall_paint": (0.60, 0.58, 0.55),
    "trim_paint": (0.85, 0.85, 0.84),
    "ceiling_paint": (0.86, 0.86, 0.85),
    "window_glass": (0.6, 0.7, 0.75),
    "metal_dark": (0.03, 0.025, 0.02),
    "bulb": (1.0, 0.75, 0.45),
}


def get(name: str) -> bpy.types.Material:
    """The material of this name, made as a flat placeholder if nobody has built it yet."""
    material = bpy.data.materials.get(name)
    if material is None:
        if name not in NAMES:
            raise KeyError(f"unknown material {name!r}: add it to gametable.mat.NAMES")
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*NAMES[name], 1.0)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        if shader is not None:
            shader.inputs["Base Color"].default_value = (*NAMES[name], 1.0)
    return material


def seed(name: str) -> float:
    """A fixed pseudo-random number in 0…1 for an object's name: its board's place in the log."""
    value = 2166136261
    for byte in name.encode():
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value / 0xFFFFFFFF
