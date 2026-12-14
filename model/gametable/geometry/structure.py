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
    hole = solid("_hole", box(-d.wood_hx, d.wood_hx, -d.wood_hy, d.wood_hy, d.z_under - 20, d.z_top + 20), ctx.table)
    kit.boolean(ob, [hole])
    return ob


def tenon_cutters(ctx: Ctx):
    d = ctx.d
    for name, (sx, sy, cx, cy) in d.leg_c.items():
        h = d.tenon / 2 + 0.3
        cutter = solid(f"_tenon_hole_{name}", rbox(h, h, 0.3, kit.prof_cut(d.z_under - 10, d.z_top, 0.6), seg=2,
                                                   cx=cx, cy=cy), ctx.table)
        ctx.cut(f"stile_{'north' if sy > 0 else 'south'}_a", cutter)


def build_top(ctx: Ctx):
    d = ctx.d
    tenon_cutters(ctx)
    base = top_solid(ctx)
    for name, b in ctx.boards.items():
        ob = kit.duplicate(base, name, ctx.table)
        x0, x1, y0, y1 = b.region
        region = solid(f"_region_{name}", box(x0, x1, y0, y1, d.z_under - 30, d.z_top + 30), ctx.table)
        kit.boolean(ob, [region], "INTERSECT")
        kit.boolean(ob, ctx.cuts.get(name, []))
        finish(ob, "walnut", frame=b.frame, seed=b.seed)
    kit.remove(base)
    # the bronze line around the opening, flush with the top
    trim = solid("trim_opening", frame_prism(d.wood_hx, d.wood_hy, d.open_hx, d.open_hy, d.z_under, d.z_top),
                 ctx.table)
    kit.bevel(trim, 0.5, 2)
    finish(trim, "bronze")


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
        finish(leg, "walnut", frame=leg_frame, seed=seed)

        # the through tenon: end grain in the top with two ebony wedges across the top's grain
        h = d.tenon / 2
        shape = rbox(h, h, 0.4, prof_round(d.z_under + 0.5, d.z_top, 0, 0.6, 2), seg=2, cx=cx, cy=cy)
        tenon = solid(f"tenon_{name}", shape, ctx.table)
        wedges = []
        for k, off in enumerate((-h / 2, h / 2)):
            wx0, wx1 = cx + off - d.wedge_w / 2, cx + off + d.wedge_w / 2
            wedge = solid(f"wedge_{name}_{k + 1}", shape, ctx.table)
            kit.boolean(wedge, [solid("_wbox", box(wx0, wx1, cy - h - 2, cy + h + 2, d.z_top - 30, d.z_top + 5),
                                      ctx.table)], "INTERSECT")
            finish(wedge, "ebony", frame=frame_matrix((cx + off, cy, d.z_top - 15), *ROT_Z90), part="wedge")
            wedges.append(solid("_kerf", box(wx0, wx1, cy - h - 2, cy + h + 2, d.z_top - 30, d.z_top + 5), ctx.table))
        kit.boolean(tenon, wedges)
        finish(tenon, "walnut", frame=leg_frame, seed=seed)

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
    for name, (sx, sy, cx, cy) in d.leg_c.items():
        core = solid(f"steel_core_{name}", box(cx - 20, cx + 20, cy - 20, cy + 20, 120, z1), H)
        finish(core, "steel", uv=False)
        a = (sx * (ihx + tw / 2), sy * (ihy + tw / 2), z1 - 30)
        b = (cx - sx * 20, cy - sy * 20, z1 - 30)
        out = tube_between(f"steel_outrigger_{name}", a, b, tw, 60, H)
        finish(out, "steel", uv=False)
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
