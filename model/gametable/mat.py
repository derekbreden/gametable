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
    "leather_tooling": (0.35, 0.25, 0.08),  # the gilded tooled line let into the Fold pads' leather
    "pcb_green": (0.03, 0.18, 0.08),        # circuit boards in the hidden view
    "cable_black": (0.02, 0.02, 0.022),
    "battery_case": (0.32, 0.33, 0.35),     # the battery pack's grey casing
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
    # the stage: room
    "chandelier_bronze": (0.045, 0.03, 0.018),
    "lamp_shade": (0.80, 0.74, 0.62),       # linen drum shades, lit from inside
    "candle_sleeve": (0.86, 0.82, 0.72),
    "cabinet_espresso": (0.03, 0.019, 0.013),
    "counter_stone": (0.78, 0.76, 0.72),    # light quartz
    "appliance_steel": (0.55, 0.55, 0.54),
    "sofa_fabric": (0.30, 0.31, 0.32),
    "rug_wool": (0.55, 0.51, 0.45),
    "art_paper": (0.86, 0.83, 0.76),
    "art_ochre": (0.62, 0.42, 0.18),
    "art_slate": (0.22, 0.27, 0.31),
    "art_sage": (0.45, 0.50, 0.40),
    "art_charcoal": (0.08, 0.08, 0.08),
    "exterior_concrete": (0.50, 0.49, 0.46),
    "exterior_grass": (0.16, 0.24, 0.08),
    "exterior_foliage": (0.08, 0.16, 0.05),
    "exterior_bark": (0.12, 0.09, 0.07),
    "exterior_fence": (0.40, 0.28, 0.18),
    "sky": (0.70, 0.80, 0.95),              # the far backdrop beyond the door; should emit
    "studio_backdrop": (0.55, 0.55, 0.55),
    "curtain_sheer": (0.88, 0.86, 0.80),    # a thin single surface: translucent, no thickness
    "blind_vane": (0.86, 0.85, 0.82),
    "exterior_foliage_light": (0.14, 0.24, 0.07),
    "exterior_foliage_dark": (0.04, 0.09, 0.03),
    "exterior_grass_dry": (0.26, 0.28, 0.12),
    # the stage: props
    "ceramic_white": (0.86, 0.85, 0.82),
    "ceramic_glaze": (0.55, 0.50, 0.43),    # stoneware bowls
    "napkin_linen": (0.70, 0.68, 0.62),
    "cutlery_steel": (0.65, 0.65, 0.64),
    "glass_clear": (0.95, 0.95, 0.95),      # glassware: real wall thickness, needs IOR 1.5
    "wine_red": (0.25, 0.02, 0.04),
    "water": (0.95, 0.97, 0.98),
    "drink_amber": (0.55, 0.28, 0.06),
    "coaster_cork": (0.55, 0.40, 0.25),
    "fruit_pear": (0.55, 0.55, 0.18),
    "fruit_stem": (0.15, 0.10, 0.06),
    "snack_nuts": (0.55, 0.38, 0.20),
    "snack_cashew": (0.78, 0.62, 0.40),     # snacks carry a per-piece face attribute `gt_tone` (0..1)
    "snack_almond": (0.45, 0.25, 0.12),
    "snack_pretzel": (0.50, 0.28, 0.10),
    "paper": (0.88, 0.87, 0.83),
    "cardboard": (0.45, 0.36, 0.26),
    "pencil_paint": (0.85, 0.62, 0.08),
    "pencil_wood": (0.75, 0.58, 0.40),
    "pencil_eraser": (0.75, 0.40, 0.38),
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
