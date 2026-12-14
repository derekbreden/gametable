"""The two centers: `leaf` (a fixed screen in a well under three lift-out leaves, and their caddy)
and `turn` (one slab on a lengthwise axle, walnut on one face and the screen on the other)."""
from __future__ import annotations

import math

from mathutils import Euler, Matrix, Vector

from gametable import mat
from gametable.geometry import kit, motion
from gametable.geometry.frames import ROT_Z90, Ctx
from gametable.geometry.kit import (MM, box, cyl_x, cyl_z, finish, frame_matrix, frame_prism, place, plane,
                                    prism, prof_corners, prof_round, rbox, solid, torus)

GRAIN_UP = (0, 0, 1), (0, 1, 0), (-1, 0, 0)


def screen_stack(ctx: Ctx, names, hx, hy, active, z_glass_top, glass_t, xform=None, seat=None):
    """Cover glass, the black border printed under it, and the lit area: in a local frame whose +Z faces the
    viewer and whose +X, +Y are the image's right and up. xform maps local mm points to world mm."""
    xform = xform or (lambda p: p)
    ahx, ahy = active[0] / 2, active[1] / 2
    zg0 = z_glass_top - glass_t
    glass_mesh = rbox(hx, hy, 1.0, prof_round(zg0, z_glass_top, 0.4, 0.5, 2), seg=3)
    frit_mesh = frame_prism(hx - 0.3, hy - 0.3, ahx, ahy, zg0 - 0.1, zg0 - 0.05)
    out = {}
    for key, mesh, material in (("glass", glass_mesh, "glass_cover"), ("frit", frit_mesh, "frit_black")):
        ob = solid(names[key], ([xform(p) for p in mesh[0]], mesh[1]), ctx.table)
        finish(ob, material, uv=False, weighted=key == "glass", seat=seat)
        out[key] = ob
    zs = zg0 - 0.2
    corners = [xform((-ahx, -ahy, zs)), xform((ahx, -ahy, zs)), xform((ahx, ahy, zs)), xform((-ahx, ahy, zs))]
    return out, corners


# ---------------------------------------------------------------- leaf

def leaf_path(d, x0, xt, yt, z_rest, z_stand, z_above):
    """The leaf's center and its turn about Y, as functions of its own time s in 0…1."""
    z_lift = z_rest + 60
    z_high = d.z_top + 520

    def at(s):
        if s < 0.12:
            k = motion.ease(s / 0.12)
            return Vector((x0, 0, z_rest + (z_lift - z_rest) * k)), 0.0
        if s < 0.88:
            u = motion.ease((s - 0.12) / 0.76)
            p = [Vector((x0, 0, z_lift)), Vector((x0, 0, z_high)), Vector((xt, yt, z_high)), Vector((xt, yt, z_above))]
            b = ((1 - u) ** 3) * p[0] + 3 * ((1 - u) ** 2) * u * p[1] + 3 * (1 - u) * u * u * p[2] + u ** 3 * p[3]
            return b, motion.smooth((u - 0.12) / 0.45)
        k = motion.ease((s - 0.88) / 0.12)
        return Vector((xt, yt, z_above + (z_stand - z_above) * k)), 1.0
    return at


def build_leaf(ctx: Ctx):
    d = ctx.d
    v = ctx.spec["center"]["variants"]["leaf"]
    glass = ctx.spec["center"]["glass"]
    active = ctx.spec["center"]["display"]["active"]
    z_glass = d.z_top - v["well_depth"]
    ghx, ghy = glass["size"][0] / 2, glass["size"][1] / 2
    parts, corners = screen_stack(ctx, {"glass": "glass_center", "frit": "frit_center"}, ghx, ghy, active,
                                  z_glass, glass["thickness"])
    plane("screen_center", corners, ctx.table, "screen_center")
    kit.tag(ctx.table.objects["screen_center"])

    # the leaves: square joints between them, 45-degree bevels wherever they meet the well's slopes
    from gametable.geometry.structure import leaf_well
    lv = v["leaves"]
    count = lv["count"]
    sizes = lv.get("sizes_top") or [lv["size"]] * count
    gap = lv["gap"]
    leaf_w, leaf_t = sizes[0][1], sizes[0][2]
    z_leaf0 = d.z_top - leaf_t
    total = sum(sz[0] for sz in sizes) + gap * (count - 1)

    # the leaf case, and where each leaf stands in it
    caddy = v["caddy"]
    slots = build_case(ctx, caddy, sizes, leaf_t, leaf_w)
    pull = lv["pull"]
    pl, pw = pull["plate"]
    x_left = -total / 2
    for k in range(count):
        name = f"leaf_{k + 1}"
        leaf_l = sizes[k][0]
        x0 = x_left + leaf_l / 2
        xa, xb = x_left, x_left + leaf_l
        x_left += leaf_l + gap
        if k == 0:
            xa -= 20
        if k == count - 1:
            xb += 20
        z_rest = d.z_top - leaf_t / 2
        leaf = solid(name, box(xa, xb, -leaf_w / 2 - 20, leaf_w / 2 + 20, z_leaf0, d.z_top), ctx.table)
        kit.boolean(leaf, [solid("_well", leaf_well(ctx, "leaves"), ctx.table)], "INTERSECT")
        # a flush campaign pull, centred across the leaf, near its south end
        py = -(leaf_w / 2 - pull["from_end"])
        kit.boolean(leaf, [solid("_pull", rbox(pl / 2 + 0.15, pw / 2 + 0.15, 2.65, [(0, d.z_top - 6.5), (0, d.z_top + 3)],
                                               4, x0, py), ctx.table)])
        frame = frame_matrix((x0, 0, z_rest), *ROT_Z90)
        kit.bevel(leaf, 0.5, 2, 40)
        finish(leaf, "walnut", frame=frame)
        plate = solid(f"leaf_pull_{k + 1}", rbox(pl / 2, pw / 2, 2.5, prof_round(d.z_top - 6, d.z_top, 0, 0.4, 2), 4,
                                                  x0, py), ctx.table)
        kit.boolean(plate, [solid("_rec", rbox(pl / 2 - 4, pw / 2 - 4, 1.5, [(0, d.z_top - 3.5), (0, d.z_top + 1)], 4,
                                               x0, py), ctx.table)])
        kit.bevel(plate, 0.3, 2, 40)
        finish(plate, "bronze", part="leaf_pull", uv=False)
        plate["gt_label"] = "Flush campaign pull"
        # the bail lies folded in the recess, pivoting at the plate's north side
        zb = d.z_top - 3.5 + 1.25
        bx, by0, by1 = pl / 2 - 6.5, py + pw / 2 - 6, py - pw / 2 + 6
        path2 = kit.fillet([(x0 - bx, by0), (x0 - bx, by1), (x0 + bx, by1), (x0 + bx, by0)], [0, 2.5, 2.5, 0], 4)
        bail = kit.tube_path(f"leaf_bail_{k + 1}", [(x, y, zb) for x, y in path2], 1.2, ctx.table)
        finish(bail, "bronze", part="leaf_bail", uv=False, weighted=False)
        bail["gt_label"] = "Folding bail of the pull"
        pins = []
        for sx in (-1, 1):
            pv, pf = cyl_x(1.8, -2.5, 2.5, 0.3, 16)
            pin = solid(f"leaf_bail_pivot_{k + 1}_{'ab'[sx > 0]}",
                        ([(x + x0 + sx * bx, y + by0, z + zb) for x, y, z in pv], pf), ctx.table)
            finish(pin, "bronze", part="leaf_bail_pivot", uv=False)
            pins.append(pin)
        mover = kit.empty(f"leaf_motion_{k + 1}", ctx.table, frame_matrix((x0, 0, z_rest)))
        for ob in [leaf, plate, bail] + pins:
            kit.parent(ob, mover)
        sx_, sy_, z_stand, z_above = slots[k]   # the east leaf goes first, to the slot nearest the wall
        path = leaf_path(d, x0, sx_, sy_, z_rest, z_stand, z_above)
        # strictly one at a time, east end first, with a short rest between leaves
        windows = [(0.0, 0.30), (0.34, 0.64), (0.68, 1.0)]
        start, end = windows[min(count - 1 - k, len(windows) - 1)]

        def fn(t, path=path, start=start, end=end):
            s = motion.clamp((t - start) / (end - start))
            p, turn = path(s)
            return {"location": p * MM, "rotation_euler": Euler((0, -math.pi / 2 * turn, 0))}
        motion.animate(mover, "center", fn)


def build_case(ctx: Ctx, caddy, sizes, leaf_t, leaf_w):
    """The leaf case: a low walnut case by the east wall on four bronze feet, its top slotted three times
    with bronze-lined slots. The leaves slide down through them and stand on felt, their top edges showing.
    Returns, per leaf, its slot's (x, y), the leaf centre's height standing, and its height just above."""
    cx, cy = caddy["at"]
    dx, dy = caddy["footprint"]
    height = caddy["height"]
    pitch = caddy["slot_pitch"]
    n = caddy["slots"]
    show = caddy.get("leaf_shows", 35)
    foot_h, side_t, end_t, top_t, bottom_t, over = 16.0, 16.0, 18.0, 22.0, 10.0, 5.0
    hx, hy = dx / 2 - over, dy / 2 - over          # the carcass, under the top's overhang
    z_c0, z_c1 = foot_h, height - top_t
    parts = []

    line_z = height - top_t - 36                   # a bronze line let in round the case, echoing the table's
    def wood(name, mesh, frame, part, inlay=False):
        ob = solid(name, mesh, ctx.table)
        if inlay:
            kit.boolean(ob, [solid("_groove", frame_prism(hx + 2, hy + 2, hx - 1.5, hy - 1.5, line_z - 1.5, line_z + 1.5,
                                                          cx, cy), ctx.table)])
        kit.bevel(ob, 0.6, 2, 40)
        finish(ob, "walnut", frame=frame, part=part)
        parts.append(ob)
        return ob
    # two long sides (grain along the case), two ends (grain up), a bottom
    for side, sx in (("room", -1), ("wall", 1)):
        xo = cx + sx * hx
        xa, xb = sorted((xo, xo - sx * side_t))
        wood(f"leaf_case_side_{side}", rbox((xb - xa) / 2, hy, 2.5, prof_round(z_c0, z_c1, 1.0, 0, 2), 3, (xa + xb) / 2, cy),
             frame_matrix(((xa + xb) / 2, cy, (z_c0 + z_c1) / 2), *ROT_Z90), "leaf_case_side", inlay=True)
    for end, sy in (("south", -1), ("north", 1)):
        yo = cy + sy * hy
        ya, yb = sorted((yo, yo - sy * end_t))
        wood(f"leaf_case_end_{end}", box(cx - hx + side_t + 0.05, cx + hx - side_t - 0.05, ya, yb, z_c0, z_c1),
             frame_matrix((cx, (ya + yb) / 2, (z_c0 + z_c1) / 2), *GRAIN_UP), "leaf_case_end", inlay=True)
    iy = hy - end_t - 0.05
    ix = hx - side_t - 0.05
    wood("leaf_case_bottom", box(cx - ix, cx + ix, cy - iy, cy + iy, z_c0, z_c0 + bottom_t),
         frame_matrix((cx, cy, z_c0 + bottom_t / 2), *ROT_Z90), "leaf_case_bottom")
    # the top, slotted, with a bronze liner in each slot
    slot_xs = [cx + (i - (n - 1) / 2) * pitch for i in range(n)]
    sw, sl = leaf_t + 4 + 2, leaf_w + 4 + 2        # the cut; the liner leaves 2 mm round each leaf
    top = solid("leaf_case_top", rbox(dx / 2, dy / 2, 5, prof_round(z_c1, height, 1.0, 2.0, 3), 4, cx, cy), ctx.table)
    kit.boolean(top, [solid("_slot", rbox(sw / 2, sl / 2, 1.0, kit.prof_cut(z_c1 - 5, height, 0.4), 3, x, cy), ctx.table)
                      for x in slot_xs])
    finish(top, "walnut", frame=frame_matrix((cx, cy, (z_c1 + height) / 2), *ROT_Z90), part="leaf_case_top")
    parts.append(top)
    line = solid("leaf_case_line", frame_prism(hx, hy, hx - 1.5, hy - 1.5, line_z - 1.5, line_z + 1.5, cx, cy, 2.5, 1.0, 3),
                 ctx.table)
    kit.bevel(line, 0.3, 2, 40)
    finish(line, "bronze", part="leaf_case_line", uv=False)
    parts.append(line)
    floor = z_c0 + bottom_t
    slots = []
    for k, x in enumerate(slot_xs):
        liner = solid(f"leaf_case_slot_{k + 1}", frame_prism(sw / 2, sl / 2, sw / 2 - 1, sl / 2 - 1, z_c1 - 3, height,
                                                             x, cy, 1.0, 0.3, 3), ctx.table)
        kit.bevel(liner, 0.3, 2, 40)
        finish(liner, "bronze", part="leaf_case_slot", uv=False)
        parts.append(liner)
    for k, sz in enumerate(sizes):
        x = slot_xs[k]
        stand_bottom = height + show - sz[0]       # every leaf's top edge shows the same height
        felt_top = stand_bottom - 0.5
        if felt_top - 1 > floor + 0.5:
            riser = solid(f"leaf_case_riser_{k + 1}", box(x - sw / 2 + 1, x + sw / 2 - 1, cy - sl / 2 + 1, cy + sl / 2 - 1,
                                                          floor, felt_top - 1), ctx.table)
            kit.bevel(riser, 0.5, 2, 40)
            finish(riser, "walnut", frame=frame_matrix((x, cy, (floor + felt_top) / 2), *ROT_Z90), part="leaf_case_riser")
            parts.append(riser)
        felt = solid(f"leaf_case_felt_{k + 1}", box(x - sw / 2 + 1, x + sw / 2 - 1, cy - sl / 2 + 1, cy + sl / 2 - 1,
                                                    felt_top - 1, felt_top), ctx.table)
        finish(felt, "felt", part="leaf_case_felt")
        parts.append(felt)
        slots.append((x, cy, stand_bottom + sz[0] / 2, height + sz[0] / 2 + 25))
    # four small bronze feet, tapered like the table's sabots
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        fx, fy = cx + sx * (hx - 22), cy + sy * (hy - 22)
        loops = []
        for half, z in ((15.0, 0.0), (15.5, 1.0), (18.0, foot_h - 1.0), (17.5, foot_h + 0.5)):
            loops.append([(x, y, z) for x, y in kit.rrect(half, half, 4.0, 4, fx, fy)])
        foot = solid(f"leaf_case_foot_{k + 1}", kit.loft(loops), ctx.table)
        finish(foot, "bronze", part="leaf_case_foot", uv=False)
        parts.append(foot)
    for ob in parts:
        ob["gt_caddy"] = 1
    return slots


# ---------------------------------------------------------------- turn

def slab_section(hx, ht, big_r, r, fseg=6, aseg=16):
    """The slab: its long edges are arcs about the axle, filleted into both faces; extruded along X."""
    yc = math.sqrt((big_r - r) ** 2 - (ht - r) ** 2)
    phi = math.atan2(ht - r, yc)

    def arc(cx, cy, rad, a0, a1, n):
        return [(cx + rad * math.cos(a0 + (a1 - a0) * i / n), cy + rad * math.sin(a0 + (a1 - a0) * i / n))
                for i in range(n + 1)]
    right = arc(yc, -(ht - r), r, -math.pi / 2, -phi, fseg) + arc(0, 0, big_r, -phi, phi, aseg)[1:-1] + \
        arc(yc, ht - r, r, phi, math.pi / 2, fseg)
    left = [(-y, z) for y, z in reversed(right)]
    poly = right + left
    verts, faces = prism(poly, -hx, hx)
    return [(c, a, b) for a, b, c in verts], faces


def build_turn(ctx: Ctx):
    d = ctx.d
    v = ctx.spec["center"]["variants"]["turn"]
    active = ctx.spec["center"]["display"]["active"]
    cl, cw, ct = v["cassette"]
    hx, hy, ht = cl / 2, cw / 2, ct / 2
    r = v.get("edge_radius", 6.0)
    z_axis = v["axis_z"]
    band = 8.0
    # game-up local coordinates: the axle on X at the origin, the screen face at +Z
    rest = Matrix.Translation((0, 0, z_axis * MM)) @ Matrix.Rotation(math.pi, 4, "X")

    def to_world(p):
        q = Vector(p)
        return (q.x, -q.y, z_axis - q.z)       # the rest pose: game face down, dining face up

    def make(name, mesh):
        return solid(name, ([to_world(p) for p in mesh[0]], mesh[1]), ctx.table)

    def game_frame(origin, ax=(1, 0, 0), ay=(0, 1, 0), az=(0, 0, 1)):
        return Matrix.Translation((0, 0, z_axis * MM)) @ Matrix.Rotation(math.pi, 4, "X") @ frame_matrix(origin, ax, ay, az)

    ihx, ihy = hx - band, hy - band
    pieces = []
    big_r = v["long_edge"]["radius"]
    mitre = ihx - ihy
    regions = {
        "east": [(mitre, 0), (mitre + 900, 900), (900 + hx, 900), (900 + hx, -900), (mitre + 900, -900)],
        "north": [(-mitre, 0), (mitre, 0), (mitre + 900, 900), (-mitre - 900, 900)],
        "west": [(-mitre, 0), (-mitre - 900, -900), (-900 - hx, -900), (-900 - hx, 900), (-mitre - 900, 900)],
        "south": [(mitre, 0), (-mitre, 0), (-mitre - 900, -900), (mitre + 900, -900)],
    }
    outer = make("_slab", slab_section(hx, ht, big_r, r))
    kit.bevel(outer, r, 5, 40)
    kit.boolean(outer, [make("_hole", box(-ihx, ihx, -ihy, ihy, -ht - 5, ht + 5))])
    for side, poly in regions.items():
        piece = kit.duplicate(outer, f"turn_band_{side}", ctx.table)
        kit.boolean(piece, [make("_reg", prism(poly, -ht - 10, ht + 10))], "INTERSECT")
        if side in ("east", "west"):
            frame = game_frame(((1 if side == "east" else -1) * (hx - band / 2), 0, 0), *ROT_Z90)
        else:
            frame = game_frame((0, (1 if side == "north" else -1) * (hy - band / 2), 0))
        finish(piece, "walnut", frame=frame, part="turn_band")
        pieces.append(piece)
    kit.remove(outer)

    # the dining face: one figured panel, a bronze line let into it
    panel_t = v["dining_face"]["panel"]
    inl = v["dining_face"]["inlay"]
    o_hx, o_hy = hx - inl["inset"], hy - inl["inset"]
    i_hx, i_hy = o_hx - inl["width"], o_hy - inl["width"]
    panel = make("turn_panel", box(-ihx, ihx, -ihy, ihy, -ht, -ht + panel_t))
    kit.boolean(panel, [make("_groove", frame_prism(o_hx, o_hy, i_hx, i_hy, -ht - 1, -ht + 3))])
    finish(panel, "walnut_figured", frame=game_frame((0, 0, -ht + panel_t / 2)))
    inlay = make("turn_inlay", frame_prism(o_hx, o_hy, i_hx, i_hy, -ht, -ht + 3))
    finish(inlay, "bronze", uv=False)
    glass_t = ctx.spec["center"]["glass"]["thickness"]
    # the housing stays wholly below the lit area, which sits 0.2 mm under the glass
    core = make("turn_core", box(-ihx + 0.2, ihx - 0.2, -ihy + 0.2, ihy - 0.2, -ht + panel_t, ht - glass_t - 0.5))
    finish(core, "housing_black", uv=False)

    # the game face
    glass_t = ctx.spec["center"]["glass"]["thickness"]
    parts, corners = screen_stack(ctx, {"glass": "turn_glass", "frit": "turn_frit"}, ihx - 0.5, ihy - 0.5, active,
                                  ht, glass_t, xform=to_world)
    plane("screen_center", corners, ctx.table, "screen_center")
    kit.tag(ctx.table.objects["screen_center"])

    # trunnion bosses on the slab's ends; the pins bridging the reveal belong to the frame
    bosses = []
    for side, s in (("east", 1), ("west", -1)):
        # a bronze boss let into the slab's end round the axle: a flange, a raised collar, four screws
        def along(x0, x1):
            return (x0, x1) if s > 0 else (-x1, -x0)
        flange = cyl_x(34, *along(hx - 4, hx + 0.4), 0.3, 64)
        collar = cyl_x(21, *along(hx, hx + 0.85), 0.3, 48)
        boss = make(f"turn_boss_{side}", kit.joined(flange, collar))
        finish(boss, "bronze", part="turn_boss", uv=False)
        boss["gt_label"] = "Trunnion boss on the slab's end"
        bosses.append(boss)
        for k in range(4):
            a_ = math.pi / 4 + k * math.pi / 2
            sv_, sf_ = cyl_x(2.4, *along(hx + 0.3, hx + 0.55), 0.15, 12)
            screw = make(f"turn_boss_screw_{side}_{k + 1}",
                         ([(x, y + 28 * math.cos(a_), z + 28 * math.sin(a_)) for x, y, z in sv_], sf_))
            finish(screw, "bronze", part="turn_boss_screw", uv=False)
            bosses.append(screw)
        # the bearing block's face, let into the end rail's edge behind the trim
        face = cyl_x(36, *along(d.open_hx - 0.6, d.open_hx + 0.5), 0.3, 64)
        face_ob = solid(f"turn_bearing_face_{side}", ([(x, y, z + z_axis) for x, y, z in face[0]], face[1]), ctx.table)
        finish(face_ob, "bronze", part="turn_bearing_face", uv=False)
        face_ob["gt_label"] = "Trunnion bearing face"
        for k in range(2):
            a_ = math.pi / 2 + k * math.pi
            sv_, sf_ = cyl_x(2.6, *along(d.open_hx - 0.85, d.open_hx - 0.5), 0.15, 12)
            screw = solid(f"turn_bearing_screw_{side}_{k + 1}",
                          ([(x, y + 29 * math.cos(a_), z + z_axis + 29 * math.sin(a_)) for x, y, z in sv_], sf_), ctx.table)
            finish(screw, "bronze", part="turn_bearing_screw", uv=False)
        # the hollow stub axle: it shows in the reveal, and the display cable runs through the west one
        ax = v.get("axle", {"stub_diameter": 30, "bore": 22})
        a0, a1 = sorted((s * (hx + 0.9), s * (d.wood_hx + 50)))
        outer = cyl_x(ax["stub_diameter"] / 2, a0, a1, 0.6, 48)
        bore = cyl_x(ax["bore"] / 2, a0 - 5, a1 + 5, 0, 40)
        axle = solid(f"turn_axle_{side}", ([(x, y, z + z_axis) for x, y, z in outer[0]], outer[1]), ctx.table)
        kit.boolean(axle, [solid("_bore", ([(x, y, z + z_axis) for x, y, z in bore[0]], bore[1]), ctx.table)])
        kit.bevel(axle, 0.5, 2, 40)
        finish(axle, "steel", part="turn_axle", uv=False)
        axle["gt_label"] = f"Hollow stub axle, {ax['stub_diameter']} mm with a {ax['bore']} mm bore"

    build_guard(ctx, v, z_axis, big_r)
    axis = kit.empty("turn_axis", ctx.table, Matrix.Translation((0, 0, z_axis * MM)))
    slab_parts = pieces + [panel, inlay, core, parts["glass"], parts["frit"], ctx.table.objects["screen_center"]] + bosses
    for ob in slab_parts:
        kit.parent(ob, axis)
    for ob in slab_parts:
        ob["gt_turn"] = 1

    def turn(t):
        k = motion.ease(motion.span(t, 0.15, 0.85))
        return {"rotation_euler": Euler((math.pi * k, 0, 0))}
    motion.animate(axis, "center", turn)
    build_latches(ctx, v)


def build_guard(ctx: Ctx, v, z_axis, slab_r):
    """The guard under the slab: a coopered half barrel of walnut staves a few millimetres outside the slab's
    swing, held by bronze bands and hung from the ring's sides. Looking down through the open center you see
    it, not the floor, and from below it reads as the underside of a made piece."""
    d = ctx.d
    g = v.get("guard", {})
    r_in = slab_r + g.get("clearance", 3.8)
    r_out = r_in + g.get("thickness", 12.0)
    stave_w = g.get("stave_width", 60.0)
    ring_in = d.steel["ring_inner"][1] / 2
    half_len = d.steel["ring_inner"][0] / 2 - 2
    # the rims stop where the outside of the barrel is just inside the ring's inner face
    y_rim = ring_in - 1.5
    a_top = math.acos(y_rim / r_out)               # below horizontal, on each side
    a0, a1 = math.pi + a_top, 2 * math.pi - a_top
    r_mid = (r_in + r_out) / 2
    n = max(3, round(r_mid * (a1 - a0) / stave_w))
    joint = 0.4 / r_mid                             # a hairline between staves
    for k in range(n):
        s0 = a0 + (a1 - a0) * k / n + (joint / 2 if k else 0)
        s1 = a0 + (a1 - a0) * (k + 1) / n - (joint / 2 if k < n - 1 else 0)
        arc = [s0 + (s1 - s0) * i / 6 for i in range(7)]
        poly = [(r_out * math.cos(a), r_out * math.sin(a)) for a in arc] + \
               [(r_in * math.cos(a), r_in * math.sin(a)) for a in reversed(arc)]
        verts, faces = prism(poly, -half_len, half_len)
        stave = solid(f"turn_guard_stave_{k + 1}", ([(c, a, b + z_axis) for a, b, c in verts], faces), ctx.table)
        kit.bevel(stave, 0.8, 2, 40)
        am = (s0 + s1) / 2
        mid = (0.0, r_mid * math.cos(am), z_axis + r_mid * math.sin(am))
        frame = frame_matrix(mid, (1, 0, 0), (0, -math.sin(am), math.cos(am)), (0, -math.cos(am), -math.sin(am)))
        finish(stave, "walnut", frame=frame, part="turn_guard_stave")
        stave["gt_label"] = "Guard under the turning slab: a coopered walnut stave"
    # a head closes each end of the barrel, outside the slab's ends and below the trunnion
    slab_hx = v["cassette"][0] / 2
    head_r = r_in + 3.0
    hz = r_in * math.sin(a0)                       # the barrel's rim height, relative to the axle
    hy = math.sqrt(head_r ** 2 - hz ** 2)
    h_s, h_e = math.atan2(hz, -hy), math.atan2(hz, hy)     # round the bottom, from one rim to the other
    harc = [h_s + (h_e - h_s) * i / 64 for i in range(65)]
    head_poly = [(head_r * math.cos(a), head_r * math.sin(a)) for a in harc]
    for side in (-1, 1):
        x0, x1 = sorted((side * (slab_hx + 1.2), side * half_len))
        verts, faces = prism(head_poly, x0, x1)
        head = solid(f"turn_guard_head_{'west' if side < 0 else 'east'}",
                     ([(c, a, b + z_axis) for a, b, c in verts], faces), ctx.table)
        kit.bevel(head, 0.6, 2, 40)
        finish(head, "walnut", frame=frame_matrix(((x0 + x1) / 2, 0, z_axis + hz - 60), (0, 1, 0), (-1, 0, 0), (0, 0, 1)),
               part="turn_guard_head")
        head["gt_label"] = "Guard head closing the barrel's end"
    # bronze bands round the barrel
    b0, b1 = a0 + 0.012, a1 - 0.012                # the bands stop just short of the ring's face
    arc = [b0 + (b1 - b0) * i / 96 for i in range(97)]
    band_r0, band_r1 = r_out + 0.05, r_out + 2.0
    poly = [(band_r1 * math.cos(a), band_r1 * math.sin(a)) for a in arc] + \
           [(band_r0 * math.cos(a), band_r0 * math.sin(a)) for a in reversed(arc)]
    for k, x in enumerate((-half_len + 90, 0.0, half_len - 90)):
        verts, faces = prism(poly, x - 16, x + 16)
        band = solid(f"turn_guard_band_{k + 1}", ([(c, a, b + z_axis) for a, b, c in verts], faces), ctx.table)
        kit.bevel(band, 0.4, 2, 40)
        finish(band, "bronze", uv=False, part="turn_guard_band")
        band["gt_label"] = "Bronze band round the guard"
        # each band ends in a bronze hanger lug bolted to the ring's inner face
        z_rim = z_axis + band_r1 * math.sin(b0)
        for side in (-1, 1):
            y0, y1 = sorted((side * (math.sqrt(band_r1 ** 2 - (z_rim - z_axis) ** 2) - 3), side * (ring_in - 0.1)))
            lug = solid(f"turn_guard_hanger_{k + 1}_{'sn'[side > 0]}", box(x - 16, x + 16, y0, y1, z_rim - 4, z_rim + 14),
                        ctx.table)
            kit.bevel(lug, 0.5, 2, 40)
            finish(lug, "bronze", uv=False, part="turn_guard_hanger")
            lug["gt_label"] = "Guard hanger, bolted to the ring"


def build_latches(ctx: Ctx, v):
    d = ctx.d
    ll, lw = v["latches"]["size"]
    at_x = v["latches"]["at_x"]
    depth = 6
    end_r = 3.0
    for side, s in (("east", 1), ("west", -1)):
        inner, outer = at_x - ll / 2, at_x + ll / 2
        pivot_x = outer - end_r
        zc = d.z_top - end_r
        # lever profile in (x, z), drawn for the east side then mirrored
        arc = [(pivot_x + end_r * math.cos(a), zc + end_r * math.sin(a))
               for a in [-math.pi / 2 + math.pi * i / 10 for i in range(11)]]
        poly = [(inner, d.z_top - depth)] + arc + [(inner, d.z_top)]
        mesh = prism(poly, -lw / 2, lw / 2)             # (x, z) extruded along y
        lever = solid(f"turn_latch_{side}", ([(s * a, c, b) for a, b, c in mesh[0]], mesh[1]), ctx.table)
        kit.bevel(lever, 0.5, 2, 40)
        finish(lever, "bronze", part="turn_latch")
        cutter = solid("_mortise", rbox(ll / 2 + 0.5, lw / 2 + 0.5, 1.0,
                                        kit.prof_cut(d.z_top - depth - 2, d.z_top, 0.5), 3, s * at_x, 0), ctx.table)
        ctx.cut(f"end_rail_{side}_b", cutter)
        piv = kit.empty(f"turn_latch_pivot_{side}", ctx.table, Matrix.Translation((s * pivot_x * MM, 0, zc * MM)))
        kit.parent(lever, piv)

        def fn(t, s=s):
            up = motion.ease(motion.span(t, 0.0, 0.13)) - motion.ease(motion.span(t, 0.87, 1.0))
            return {"rotation_euler": Euler((0, s * math.radians(25) * up, 0))}
        motion.animate(piv, "center", fn)
