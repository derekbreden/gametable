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

def top_solid(ctx: Ctx, setback=0.0):
    d = ctx.d
    corners = [(40, d.z_under), (d.chamfer, d.z_under), (0, d.z_under + d.chamfer), (0, d.z_top), (40, d.z_top)]
    prof = prof_corners(corners, [0, 1.5, 1.5, d.roundover, 0], [0, 3, 3, 7, 0])
    ob = solid("_top", rbox(d.hx - setback, d.hy, d.corner_r, prof, seg=14), ctx.table)
    if ctx.center == "leaf":
        cutters = [solid("_hole", leaf_well(ctx, "cut"), ctx.table)]
    else:
        cutters = [solid("_hole", box(-d.wood_hx, d.wood_hx, -d.wood_hy, d.wood_hy, d.z_under - 20, d.z_top + 20),
                         ctx.table)]
    if ctx.center == "turn":
        # the stiles' inner faces are arcs about the axle, so the slab's gap stays even as it turns
        r_out, z_axis = turn_opening(ctx)
        cutters.append(solid("_arc", axle_cyl(r_out + d.trim, -d.wood_hx, d.wood_hx, z_axis), ctx.table))
    kit.boolean(ob, cutters)
    return ob


def leaf_well(ctx: Ctx, what):
    """The Leaf well: every side slopes at 45 degrees from the top surface down to the glass, with the
    bronze line in the last few millimetres of the slope. `cut` is the hole in the wood, `trim` the
    bronze, `leaves` the solid the leaves are cut from (a hair inside the slopes)."""
    d = ctx.d
    lip = ctx.spec["center"]["variants"]["leaf"]["well_lip"]["chamfer"]
    fx, fy = d.open_hx, d.open_hy                # the foot of the slope, beside the glass
    z_foot = d.z_top - lip
    tw = d.trim
    if what == "cut":
        sec = [(tw + 3, d.z_under - 5), (tw + 3, z_foot + tw), (tw, z_foot + tw), (lip + 18, d.z_top + 18)]
        loops = [[(x, y, z) for x, y in rrect(fx + o, fy + o, 0, 0)] for o, z in sec]
        return loft(loops)
    if what == "trim":
        return kit.ring_sweep([(0, z_foot - 6), (0, z_foot), (tw, z_foot + tw), (tw + 3, z_foot + tw),
                               (tw + 3, z_foot - 6)], fx, fy)
    gx, gy = 2.0, 1.0
    loops = [[(x, y, z) for x, y in rrect(fx + (z - z_foot) - gx, fy + (z - z_foot) - gy, 0, 0)]
             for z in (z_foot + 1, d.z_top + 2)]
    return loft(loops)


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
        trim = solid("trim_opening", leaf_well(ctx, "trim"), ctx.table)
    kit.bevel(trim, 0.4, 2)
    finish(trim, "bronze")


def corner_ease(x, y, dx, dy, r, z0, z1):
    """A cutter that rounds the vertical corner at (x, y) of material lying toward -dx, -dy."""
    pts = [(-r, 1.0), (1.0, 1.0), (1.0, -r)]
    pts += [(-r + r * math.cos(a), -r + r * math.sin(a)) for a in [math.pi / 2 * i / 6 for i in range(7)]]
    return kit.prism([(x + a * dx, y + b * dy) for a, b in pts], z0, z1)


def build_top(ctx: Ctx):
    d = ctx.d
    stile_top = top_solid(ctx)
    rail_top = top_solid(ctx, d.rail_setback) if d.rail_setback > 0 else stile_top
    for name, b in ctx.boards.items():
        base = rail_top if name.startswith("end_rail") else stile_top
        ob = kit.duplicate(base, name, ctx.table)
        x0, x1, y0, y1 = b.region
        region = solid(f"_region_{name}", box(x0, x1, y0, y1, d.z_under - 30, d.z_top + 30), ctx.table)
        kit.boolean(ob, [region], "INTERSECT")
        cuts = ctx.cuts.get(name, [])
        if d.rail_setback > 0 and name.startswith("stile") and name.endswith("_b"):
            # the stile's end stands proud of the rail by the setback: ease its exposed corners
            s = 1 if "north" in name else -1
            for sx in (1, -1):
                cuts.append(solid("_ease", corner_ease(sx * d.hx, s * d.wood_hy, sx, -s, 1.5, d.z_under - 5,
                                                       d.z_top + 5), ctx.table))
        kit.boolean(ob, cuts)
        finish(ob, "walnut", frame=b.frame, seed=b.seed)
    kit.remove(stile_top)
    if rail_top is not stile_top:
        kit.remove(rail_top)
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

        pockets = apron_tenons(ctx, name, sx, sy)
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


def apron_tenons(ctx: Ctx, leg, sx, sy):
    """Each apron's tenon comes through the leg and shows on its outer face as wedged end grain, its own
    object in the apron's frame and seed. The long apron's tenon sits in the upper half of the apron's
    height, the end apron's in the lower. Returns the cutters for the leg's pockets."""
    d = ctx.d
    at = d.spec["table"]["legs"]["apron_tenons"]
    tw = at["size"][0]
    th = at["size"][1]
    proud = at.get("proud", 0.0)
    shoulder = max(0.0, (d.apron_h - 2 * th) / 2)
    off = at["from_adjacent_face"]
    ww = at["wedge_width"]
    depth = 22.0
    z0, z1 = d.z_under - d.apron_h, d.z_under
    zm = (z0 + z1) / 2
    frames = apron_frames(ctx)
    up = Vector((0, 0, 1))
    cutters = []
    for apron_side, upper in ((("north" if sy > 0 else "south"), True), (("east" if sx > 0 else "west"), False)):
        origin, ax, ay, half = frames[apron_side]
        zc = z1 - shoulder - th / 2 if upper else z0 + shoulder + th / 2
        if apron_side in ("north", "south"):
            along = Vector((sx, 0, 0))
            centre = Vector((sx * (d.hx - d.leg_inset), sy * (d.hy - d.leg_inset - off), zc))
        else:
            along = Vector((0, sy, 0))
            centre = Vector((sx * (d.hx - d.leg_inset - off), sy * (d.hy - d.leg_inset), zc))
        side = up.cross(along)

        def put(mesh):
            # local (a, b, c): a across the tenon, b up, c out of the leg's face (0 at the face)
            return [tuple(centre + side * a + up * b + along * c) for a, b, c in mesh[0]], mesh[1]
        shape = rbox(tw / 2, th / 2, 0.4, prof_round(-depth, proud, 0, 0.5, 2), 2)
        tenon = solid(f"tenon_{leg}_{apron_side}", put(shape), ctx.table)
        kerfs = []
        for k, dz in enumerate((-th / 4, th / 4)):
            kerf = rbox(tw / 2 + 2, ww / 2, 0, [(0, -depth - 1), (0, proud + 1)], 0, cy=dz)
            wedge = solid(f"wedge_{leg}_{apron_side}_{k + 1}", put(shape), ctx.table)
            kit.boolean(wedge, [solid("_wb", put(kerf), ctx.table)], "INTERSECT")
            finish(wedge, "ebony", frame=frame_matrix(tuple(centre + up * dz), tuple(side), tuple(up), tuple(along)),
                   part="wedge")
            kerfs.append(solid("_kerf", put(kerf), ctx.table))
        kit.boolean(tenon, kerfs)
        frame = frame_matrix((origin[0], origin[1], (z0 + z1) / 2), ax, ay, (0, 0, 1))
        finish(tenon, "walnut", frame=frame, seed=mat.seed(apron_seed_name(apron_side)), part="tenon")
        pocket = rbox(tw / 2 + 0.2, th / 2 + 0.2, 0.5, kit.prof_cut(-depth - 2, 0, 0.4), 2)
        cutters.append(solid("_pocket", put(pocket), ctx.table))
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
        "west": ((-(d.hx - mid), 0, 0), (0, -1, 0), (1, 0, 0), d.hy - leg_in),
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
    sc = d.spec["table"]["legs"]["steel_core"]
    cw = sc["section"][0]
    for name, (sx, sy, cx, cy) in d.leg_c.items():
        # the core sits toward the leg's outer corner, its outer faces this far in from the leg's
        ox0 = sx * (d.hx - d.leg_inset - sc["offset_from_outer_faces"])
        oy0 = sy * (d.hy - d.leg_inset - sc["offset_from_outer_faces"])
        cx, cy = ox0 - sx * cw / 2, oy0 - sy * cw / 2
        core = solid(f"steel_core_{name}", box(cx - cw / 2, cx + cw / 2, cy - cw / 2, cy + cw / 2,
                                               z1 - sc["length"], z1), H)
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
        z_glass = d.z_top - ctx.spec["center"]["variants"]["leaf"]["well_depth"] - ctx.spec["center"]["glass"]["thickness"]
        tray = solid("display_tray", frame_prism(d.open_hx - 2, d.open_hy - 2, d.open_hx - 40, d.open_hy - 40,
                                                 z_glass - 18, z_glass - 15), H)
        finish(tray, "steel", uv=False)
        # the panel's back is what a look under the table finds, so it is part of the visible table
        panel = solid("display_panel", rbox(d.open_hx - 8, d.open_hy - 8, 4, prof_round(z_glass - 15, z_glass - 3,
                                                                                         1, 1, 2), 3), ctx.table)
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
        mid.z = min(src.z, end.z) - 15
        cable(f"cable_{name}", [tuple(src), tuple(src + Vector((0, 0, -20))), tuple(mid), tuple(end)], ctx.hidden)
