"""Everything in the picture that is not the table: the room, the chairs, the props.

`build(spec, stage, chairs, center, center_t)` is what `scene.build` calls; the keyword options
after those have defaults. `LAYOUT` (or `layout(spec)`) gives the room in metres for lights and
cameras.
"""
from __future__ import annotations

import json
from pathlib import Path

from gametable.stage.layout import layout

try:
    LAYOUT = layout(json.loads((Path(__file__).resolve().parents[3] / "spec" / "table.json").read_text()))
except (OSError, ValueError, KeyError):
    LAYOUT = None

SEAT_PARTS = {"fold": "fold_lid_", "rise": "rise_cap_", "slide": "slide_front_"}


def seat_variant() -> str | None:
    """Which seat screens the table in the scene has, from its parts' names (None if unknown)."""
    import bpy

    for variant, prefix in SEAT_PARTS.items():
        if any(ob.name.startswith(prefix) for ob in bpy.data.objects):
            return variant
    return None


def build(spec: dict, stage: str | None, chairs=True, center: str = "leaf", center_t: float = 1.0, *,
          seat: str | None = None, chair_pose="tucked", chair_jitter: float = 1.0, props: str | None = "auto",
          ceiling: bool = True, exterior_detail: float = 1.0, stools: int = 3, prop_jitter: float = 1.0,
          door_cover: str | None = None, door_cover_open: float = 0.0) -> dict:
    """Build the stage into the `stage` collection.

    stage: "room" or "studio" (None builds nothing).
    chairs: True for all six, False for none, or a list of seat ids. In the studio, chairs come
        only when given as a list.
    center, center_t: the table's center and how far it is uncovered (dinner props need < 0.5).
    seat: "fold", "rise" or "slide"; found from the table's parts when not given. Props keep
        clear of that variant's lids, slots and swing (of all three when unknown).
    chair_pose: "tucked", "seated", or a per-seat list/dict of those.
    chair_jitter: scale of the small fixed offsets and turns that keep the chairs from looking cloned.
    props: "dinner", "game", None, or "auto" (in the room: dinner when the center is covered,
        game night when it is not; none in the studio).
    ceiling: False leaves the ceiling out (for a plan view from above).
    exterior_detail: 0..1, how much planting beyond the door (1 for pictures, lower for quick checks).
    stools: how many counter stools at the island (0 to 3).
    prop_jitter: scale of the small fixed offsets and turns that keep the props from looking set by
        machine (0 for a perfectly square table); a nudge is kept only if the prop stays clear.
    door_cover: None, "sheer" (a gathered sheer on a rod) or "blinds" (vertical vanes) over the door.
    door_cover_open: 0..1; the sheer drawn aside, or the vanes turned edge-on.
    """
    if stage is None:
        return {}
    from gametable.stage import chairs as chair_mod
    from gametable.stage import props as props_mod
    from gametable.stage import room, studio

    out: dict = {"stage": stage}
    if stage == "room":
        made = room.build(spec, ceiling=ceiling, exterior_detail=exterior_detail, stool_count=stools,
                          door_cover=door_cover, door_cover_open=door_cover_open)
        out["lamps_m"] = [tuple(round(c * 0.001, 4) for c in p) for p in made["bulbs"]]
    elif stage == "studio":
        out.update(studio.build(spec))
    else:
        raise ValueError(f"unknown stage {stage!r}")

    which = None
    if isinstance(chairs, (list, tuple, set)):
        which = list(chairs)
    elif chairs and stage == "room":
        which = None
    else:
        which = []
    if which is None or which:
        chair_mod.build(spec, pose=chair_pose, jitter=chair_jitter, seats=which)
    out["chairs"] = "all" if which is None else which

    if props == "auto":
        props = ("dinner" if center_t < 0.5 else "game") if stage == "room" else None
    if props:
        variant = seat or seat_variant()
        res = props_mod.build(spec, props, variant, center_covered=center_t < 0.5,
                              surface_z=float(spec["table"]["height"]), center=center,
                              life=prop_jitter)
        out["props"] = res
        out["seat_variant"] = variant
    return out
