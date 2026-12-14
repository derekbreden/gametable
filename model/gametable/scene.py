"""One call that builds the whole scene. See docs/build.md for what each argument means."""
from __future__ import annotations

import bpy

from gametable import runtime

COLLECTIONS = ("table", "stage", "rig", "hidden")


def collection(name: str) -> bpy.types.Collection:
    found = bpy.data.collections.get(name)
    if found is None:
        found = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(found)
    return found


def build(center: str = "leaf", seat: str = "fold", center_t: float = 1.0, seat_t: float = 1.0,
          game: str | None = "pitch", stage: str | None = "room", light: str = "evening",
          chairs: bool = True) -> dict:
    from gametable import geometry

    spec = runtime.spec()
    for name in COLLECTIONS:
        collection(name)
    geometry.build(spec, center=center, seat=seat)
    geometry.pose(center_t, seat_t)
    if stage is not None:
        from gametable import stage as stage_package

        stage_package.build(spec, stage, chairs=chairs, center=center, center_t=center_t)
    from gametable.look import lighting, materials

    materials.build(game=game)
    lighting.build(light, stage)
    return {"center": center, "seat": seat, "center_t": center_t, "seat_t": seat_t,
            "game": game, "stage": stage, "light": light, "chairs": chairs}
