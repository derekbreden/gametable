"""The table as Blender geometry: `build(spec, center, seat)` makes it, `pose(center_t, seat_t)` poses it.

Collections: `table` (everything that shows) and `hidden` (steel, electronics, cables), the latter all
parented to one empty named `hidden`. Motion lives on NLA tracks `center` and `seat`, frames 0-100.
"""
from __future__ import annotations

import bpy

from gametable.geometry import center as center_mod
from gametable.geometry import kit, motion, seats, structure
from gametable.geometry.frames import Ctx, Dims, boards

CENTERS = ("leaf", "turn")
SEATS = ("fold", "rise", "slide")


def _collection(name):
    found = bpy.data.collections.get(name)
    if found is None:
        found = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(found)
    return found


def clear():
    """Remove a previous build: every object in `table` and `hidden`, and the data only they used."""
    for name in ("table", "hidden"):
        coll = bpy.data.collections.get(name)
        if coll is None:
            continue
        for ob in list(coll.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.actions, bpy.data.curves):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def build(spec: dict, center: str = "leaf", seat: str = "fold") -> Ctx:
    if center not in CENTERS or seat not in SEATS:
        raise ValueError(f"unknown variant {center!r} / {seat!r}")
    clear()
    d = Dims(spec)
    ctx = Ctx(spec=spec, center=center, seat=seat, d=d, table=_collection("table"), hidden=_collection("hidden"),
              boards=boards(d))
    ctx.cable_ends = []
    bpy.context.scene.frame_set(0)
    for s in ctx.seats():
        seats.BUILDERS[seat](ctx, s)
    if center == "leaf":
        center_mod.build_leaf(ctx)
    else:
        center_mod.build_turn(ctx)
    structure.build_top(ctx)
    structure.build_legs(ctx)
    structure.build_aprons(ctx)
    structure.build_hidden(ctx)
    ctx.cable_ends.append(("display", (0, 0, d.z_under - 40)))
    structure.build_cables(ctx, ctx.cable_ends)
    root = kit.empty("hidden", ctx.hidden)
    for ob in list(ctx.hidden.objects):
        if ob is not root and ob.parent is None:
            kit.parent(ob, root)
    leftovers = [ob.name for ob in ctx.table.objects if ob.name.startswith("_")]
    if leftovers:
        raise RuntimeError(f"unused cutters left in the scene: {leftovers}")
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, motion.FRAMES
    scene["gt_center"], scene["gt_seat"] = center, seat
    motion.pose(0.0, 0.0)
    return ctx


def pose(center_t: float, seat_t: float) -> None:
    motion.pose(center_t, seat_t)
