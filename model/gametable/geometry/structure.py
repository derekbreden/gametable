"""The table's frame: the top's eight boards and bronze trim, four legs with tenons and sabots,
the aprons, and (in `hidden`) the steel ring, leg cores, electronics and cables."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from gametable import mat
from gametable.geometry import kit
from gametable.geometry.frames import ROT_Z90, Ctx
from gametable.geometry.kit import (box, cyl_z, finish, frame_matrix, frame_prism, place, prof_corners,
                                    prof_round, rbox, rrect, solid, loft)

LEG_DOWN = (0, 0, 1), (0, 1, 0), (-1, 0, 0)   # local X up: the grain of a leg runs vertically


# ---------------------------------------------------------------- top

def top_solid(ctx: Ctx):
    d = ctx.d
    corners = [(40, d.z_under), (d.chamfer, d.z_under), (0, d.z_under + d.chamfer), (0, d.z_top), (40, d.z_top)]
    prof = prof_corners(corners, [0, 1.5, 1.5, d.roundover, 0], [0, 3, 3, 7, 0])
    ob = solid("_top", rbox(d.hx, d.hy, d.corner_r, prof, seg=14), ctx.table)
    cutters = [solid("_hole", box(-d.wood_hx, d.wood_hx, -d.wood_hy, d.wood_hy, d.z_under - 20, d.z_top + 20),
                     ctx.table)]
    if ctx.center == "turn":
        # the stiles' inner faces are arcs about the axle, so the slab's gap stays even as it turns
        r_out, z_axis = turn_opening(ctx)
        cutters.append(solid("_arc", axle_cyl(r_out + d.trim, -d.wood_hx, d.wood_hx, z_axis), ctx.table))
    kit.boolean(ob, cutters)
    return ob


def turn_opening(ctx: Ctx):
    t = ctx.spec["center"]["variants"]["turn"]
    return t["opening_face"]["radius"], t["axis_z"]


def axle_cyl(r, x0, x1, z_axis, seg=720):
    verts, faces = kit.cyl_x(r, x0, x1, 0, seg)
    return [(x, y, z + z_axis) for x, y, z in verts], faces


def build_trim(ctx: Ctx):
    d = ctx.d
    if ctx.center == "turn":
        r_in, z_axis = turn_opening(ctx)
        trim = solid("trim_opening", box(-d.wood_hx, d.wood_hx, -d.wood_hy - 10, d.wood_hy + 10, d.z_under, d.z_top),
                     ctx.table)
        kit.boolean(trim, [solid("_arc_o", axle_cyl(r_in + d.trim, -d.wood_hx, d.wood_hx, z_axis), ctx.table)],
                    "INTERSECT")
        kit.boolean(trim, [solid("_arc_i", axle_cyl(r_in, -d.open_hx, d.open_hx, z_axis), ctx.table)])
    else:
        trim = solid("trim_opening", frame_prism(d.wood_hx, d.wood_hy, d.open_hx, d.open_hy, d.z_under, d.z_top),
                     ctx.table)
    kit.bevel(trim, 0.5, 2)
    finish(trim, "bronze")


def build_top(ctx: Ctx):
    d = ctx.d
    base = top_solid(ctx)
    for name, b in ctx.boards.items():
        ob = kit.duplicate(base, name, ctx.table)
        x0, x1, y0, y1 = b.region
        region = solid(f"_region_{name}", box(x0, x1, y0, y1, d.z_under - 30, d.z_top + 30), ctx.table)
        kit.boolean(ob, [region], "INTERSECT")
        kit.boolean(ob, ctx.cuts.get(name, []))
        finish(ob, "walnut", frame=b.frame, seed=b.seed)
    kit.remove(base)
    build_trim(ctx)


# ---------------------------------------------------------------- legs

def leg_loop(d, sx, sy, z, off=0.0, seg=4):
    w = d.leg_section(z)
    xo = sx * (d.hx - d.leg_inset)
    yo = sy * (d.hy - d.leg_inset)
    cx, cy = xo - sx * w / 2, yo - sy * w / 2
    return [(x, y, z) for x, y in rrect(w / 2 + off, w / 2 + off, d.leg_r + off, seg, cx, cy)]


def build_legs(ctx: Ctx):
    d = ctx.d
    z_taper = d.z_under - d.taper_drop
    for name, (sx, sy, cx, cy) in d.leg_c.items():
        zs = [10, z_taper * 0.5, z_taper, d.z_under]
        leg = solid(f"leg_{name}", loft([leg_loop(d, sx, sy, z) for z in zs]), ctx.table)
        leg_frame = frame_matrix((cx, cy, (10 + d.z_under) / 2), *LEG_DOWN)
        seed = mat.seed(leg.name)

        pockets = apron_tenons(ctx, name, sx, sy, cx, cy)
        kit.boolean(leg, pockets)
        finish(leg, "walnut", frame=leg_frame, seed=seed)

        # bronze sabot over the foot, 1.5 proud, and the leveler's puck in the floor gap
        z0, z1 = d.floor_gap, d.floor_gap + d.sabot_h
        prof = [(1.5 - (1 - math.sin(f)) * 1.0, z0 + (1 - math.cos(f)) * 1.0) for f in
                [math.pi / 2 * i / 3 for i in range(4)]]
        prof += [(1.5 - (1 - math.cos(f)) * 1.0, z1 - 1 + math.sin(f) * 1.0) for f in
                 [math.pi / 2 * i / 3 for i in range(4)]]
        prof.append((0.05, z1))
        sab = solid(f"sabot_{name}", loft([leg_loop(d, sx, sy, z, off) for off, z in prof]), ctx.table)
        finish(sab, "bronze")
        fx = sx * (d.hx - d.leg_inset - d.leg_floor / 2)
        fy = sy * (d.hy - d.leg_inset - d.leg_floor / 2)
        puck = solid(f"leveler_{name}", cyl_z(22, 0, d.floor_gap - 0.3, 0.6, 0.6, 40, fx, fy), ctx.table)
        finish(puck, "metal_dark")


def apron_tenons(ctx: Ctx, leg, sx, sy, cx, cy):
    """Each apron's tenon comes through the leg and shows on its outer face as wedged end grain.
    Returns the cutters for the leg's pockets."""
    d = ctx.d
    at = d.spec["table"]["legs"]["apron_tenons"]
    tw, th = at["size"]
    off = at["from_adjacent_face"]
    ww = at["wedge_width"]
    depth = 22.0
    z0, z1 = d.z_under - d.apron_h, d.z_under
    frames = apron_frames(ctx)
    cutters = []
    # the long apron's tenon shows on the leg's end face (x), the end apron's on its long face (y)
    for apron_side, upper in ((("north" if sy > 0 else "south"), True), (("east" if sx > 0 else "west"), False)):
        origin, ax, ay, half = frames[apron_side]
        zc = (z1 + (z0 + z1) / 2) / 2 if upper else (z0 + (z0 + z1) / 2) / 2
        along = Vector(ax) * (sx if apron_side in ("north", "south") else sy)
        if apron_side == "north":
            along = Vector((sx, 0, 0))
        if apron_side in ("east", "west"):
            along = Vector((0, sy, 0))
        face = Vector((sx * (d.hx - d.leg_inset), 0, 0)) if apron_side in ("north", "south") else \
            Vector((0, sy * (d.hy - d.leg_inset), 0))
        if apron_side in ("north", "south"):
            centre = Vector((face.x, sy * (d.hy - d.leg_inset - off), zc))
        else:
            centre = Vector((sx * (d.hx - d.leg_inset - off), face.y, zc))
        side = Vector((0, 0, 1)).cross(along)       # across the tenon's 12 mm
        frame = frame_matrix((origin[0], origin[1], (z0 + z1) / 2), ax, ay, (0, 0, 1))

        def mesh(w, h, dep, rim, out):
            v, f = rbox(dep / 2, w / 2, 0.3, [(0, -h / 2), (0, h / 2)] if rim is None else
                        prof_round(-h / 2, h / 2, 0, 0, 2), 2)
            # local x along the apron (into the leg is -x), y across, z up
            pts = [tuple(centre - along * (dep / 2 - out) + along * x + side * y + Vector((0, 0, z))) for x, y, z in v]
            return pts, f
        name = f"tenon_{leg}_{apron_side}"
        tenon = solid(name, mesh(tw, th, depth, None, 0.0), ctx.table)
        kit.bevel(tenon, 0.4, 2, 40)
        wedges = []
        for k, dz in enumerate((-th / 4, th / 4)):
            box_mesh = rbox(depth / 2 + 1, tw / 2 + 2, 0, [(0, dz - ww / 2), (0, dz + ww / 2)], 0)
            pts = [tuple(centre - along * (depth / 2) + along * x + side * y + Vector((0, 0, z))) for x, y, z in box_mesh[0]]
            wedge = kit.duplicate(tenon, f"wedge_{leg}_{apron_side}_{k + 1}", ctx.table)
            kit.boolean(wedge, [solid("_wb", (pts, box_mesh[1]), ctx.table)], "INTERSECT")
            wf = frame_matrix(tuple(centre + Vector((0, 0, dz))), tuple(side), tuple(along), (0, 0, 1)) \
                if side.cross(along).z > 0 else frame_matrix(tuple(centre + Vector((0, 0, dz))), tuple(side),
                                                             tuple(-along), (0, 0, 1))
            finish(wedge, "ebony", frame=wf, part="wedge")
            wedges.append(solid("_kerf", (pts, box_mesh[1]), ctx.table))
        kit.boolean(tenon, wedges)
        finish(tenon, "walnut", frame=frame, seed=mat.seed(apron_seed_name(apron_side)), part="tenon")
        pocket = rbox(depth / 2 + 2, tw / 2 + 0.2, 0.3, prof_round(-th / 2 - 0.2, th / 2 + 0.2, 0, 0, 2), 2)
        pts = [tuple(centre - along * (depth / 2 - 2) + along * x + side * y + Vector((0, 0, z))) for x, y, z in pocket[0]]
        cutters.append(solid("_pocket", (pts, pocket[1]), ctx.table))
    return cutters


# ---------------------------------------------------------------- aprons

def apron_frames(ctx: Ctx):
    """Per side: origin (mid-thickness, on the floor), along-length axis, inboard axis, half length."""
    d = ctx.d
    mid = d.apron_out + d.apron_t / 2
    leg_in = d.leg_top + d.leg_inset
    return {
        "south": ((0, -(d.hy - mid), 0), (1, 0, 0), (0, 1, 0), d.hx - leg_in),
        "north": ((0, d.hy - mid, 0), (-1, 0, 0), (0, -1, 0), d.hx - leg_in),
        "east": ((d.hx - mid, 0, 0), (0, 1, 0), (-1, 0, 0), d.hy - leg_in),
        "west": (-(d.hx - mid), 0, 0), (0, -1, 0), (1, 0, 0), d.hy - leg_in),
    }


def apron_profile(ctx: Ctx, z0, z1):
    corners = [(10, z0), (4, z0), (0, z0 + 4), (0, z1), (10, z1)]
    return prof_corners(corners, [0, 1.0, 1.0, 0.8, 0], [0, 2, 2, 3, 0])


def apron_seed_name(side):
    return f"apron_{side}"


def build_aprons(ctx: Ctx):
    d = ctx.d
    z0, z1 = d.z_under - d.apron_h, d.z_under
    for side, (origin, ax, ay, half) in apron_frames(ctx).items():
        frame = frame_matrix((origin[0], origin[1], (z0 + z1) / 2), ax, ay, (0, 0, 1))
        gaps = sorted(ctx.apron_gaps.get(side, []))
        spans, s = [], -half
        for g0, g1 in gaps:
            spans.append((s, g0))
            s = g1
        spans.append((s, half))
        for k, (s0, s1) in enumerate(spans):
            name = f"apron_{side}" if len(spans) == 1 else f"apron_{side}_{'abcdef'[k]}"
            ends_in_leg = (abs(s0 + half) < 1e-6, abs(s1 - half) < 1e-6)
            mesh = rbox((s1 - s0) / 2, d.apron_t / 2, 1.0, apron_profile(ctx, z0, z1), seg=3, cx=(s0 + s1) / 2)
            ob = solid(name, (place(mesh[0], origin, ax, ay), mesh[1]), ctx.table)
            finish(ob, "walnut", frame=frame, seed=mat.seed(apron_seed_name(side)), part=f"apron_{side}")
            ob["gt_ends_in_leg"] = str(ends_in_leg)


# ---------------------------------------------------------------- hidden: steel, electronics, cables

def tube_between(name, a, b, wide, tall, coll):
    """A rectangular tube from a to b (mm), level."""
    a, b = Vector(a), Vector(b)
    axis = (b - a)
    length = axis.length
    ax = axis.normalized()
    az = Vector((0, 0, 1))
    ay = az.cross(ax)
    mesh = box(0, length, -wide / 2, wide / 2, -tall / 2, tall / 2)
    return solid(name, (place(mesh[0], a, ax, ay, az), mesh[1]), coll)


def build_hidden(ctx: Ctx):
    d = ctx.d
    H = ctx.hidden
    tw, th = d.steel["tube"]
    ihx, ihy = d.steel["ring_inner"][0] / 2, d.steel["ring_inner"][1] / 2
    z1 = d.z_under - 0.5
    ring = solid("steel_ring", frame_prism(ihx + tw, ihy + tw, ihx, ihy, z1 - th, z1), H)
    finish(ring, "steel", uv=False)
    cw = d.spec["table"]["legs"]["steel_core"][0]
    for name, (sx, sy, cx, cy) in d.leg_c.items():
        core = solid(f"steel_core_{name}", box(cx - cw / 2, cx + cw / 2, cy - cw / 2, cy + cw / 2, 120, z1), H)
        finish(core, "steel", uv=False)
        ox, oy = sx * (ihx + tw), sy * (ihy + tw)           # the ring's outer corner
        a1 = (sx * (ihx - 120), oy, z1 - 40)
        b1 = (cx - sx * cw / 2, cy - sy * cw / 4, z1 - 40)
        a2 = (ox, sy * (ihy - 80), z1 - 40)
        b2 = (cx - sx * cw / 4, cy - sy * cw / 2, z1 - 40)
        for k, (a, b) in enumerate(((a1, b1), (a2, b2))):
            tube = tube_between(f"steel_brace_{name}_{k + 1}", a, b, tw, 60, H)
            finish(tube, "steel", uv=False, part="steel_brace")
        gusset = kit.prism([(ox, oy), (a1[0], a1[1]), (b1[0], b1[1]), (b2[0], b2[1]), (a2[0], a2[1])], z1 - 8, z1)
        g = solid(f"steel_gusset_{name}", gusset, H)
        finish(g, "steel", uv=False, part="steel_gusset")
    # electronics in the long bays, clear of every seat module and of the Turn slab's sweep
    comp = solid("computer", rbox(110, 70, 6, prof_round(z1 - 45, z1 - 2, 2, 2), 3, 0, -(d.hy - 140)), H)
    finish(comp, "housing_black", uv=False)
    batt = solid("battery", rbox(140, 75, 6, prof_round(z1 - 70, z1 - 2, 2, 2), 3, 0, d.hy - 140), H)
    finish(batt, "housing_black", uv=False)
    if ctx.center == "leaf":
        tray = solid("display_tray", frame_prism(d.open_hx - 2, d.open_hy - 2, d.open_hx - 40, d.open_hy - 40,
                                                 d.z_top - 47, d.z_top - 44), H)
        finish(tray, "steel", uv=False)
        panel = solid("display_panel", box(-d.open_hx + 8, d.open_hx - 8, -d.open_hy + 8, d.open_hy - 8,
                                           d.z_top - 44, d.z_top - 32), H)
        finish(panel, "housing_black", uv=False)


def cable(name, points, coll, radius=4.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius * kit.MM
    cu.bevel_resolution = 2
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, c in zip(sp.points, points):
        p.co = (c[0] * kit.MM, c[1] * kit.MM, c[2] * kit.MM, 1)
    sp.use_endpoint_u = True
    sp.order_u = 3
    sp.resolution_u = 6
    tmp = bpy.data.objects.new(name, cu)
    coll.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    finish(ob, "housing_black", uv=False, weighted=False)
    return ob


def build_cables(ctx: Ctx, ends):
    """Cables from the computer to each named end point (mm), slung under the top."""
    d = ctx.d
    src = Vector((0, -(d.hy - 140), d.z_under - 30))
    for name, end in ends:
        end = Vector(end)
        mid = (src + end) / 2
        mid.z = min(src.z, end.z) - 60
        cable(f"cable_{name}", [tuple(src), tuple(src + Vector((0, 0, -20))), tuple(mid), tuple(end)], ctx.hidden)
