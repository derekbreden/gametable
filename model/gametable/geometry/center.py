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

def leaf_path(d, x0, xt, yt, z_rest, z_stand):
    """The leaf's center and its turn about Y, as functions of its own time s in 0…1."""
    z_lift = z_rest + 60
    z_high = d.z_top + 420
    z_above = z_stand + 300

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

    # the caddy, and where each leaf stands in it
    caddy = v["caddy"]
    slots = build_caddy(ctx, caddy, leaf_t, leaf_w)
    pull_r = lv["pull"]["diameter"] / 2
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
        cup_cut = solid("_cup", cyl_z(pull_r + 0.15, d.z_top - 8, d.z_top + 3, 0, 0, 48, x0, 0), ctx.table)
        kit.boolean(leaf, [cup_cut])
        frame = frame_matrix((x0, 0, z_rest), *ROT_Z90)
        kit.bevel(leaf, 0.5, 2, 40)
        finish(leaf, "walnut", frame=frame)
        # flush ring pull: a bronze cup with a ring lying in it
        cup = solid(f"leaf_pull_{k + 1}", cyl_z(pull_r, d.z_top - 8, d.z_top, 0.4, 0.4, 48, x0, 0), ctx.table)
        kit.boolean(cup, [solid("_rec", cyl_z(pull_r - 3, d.z_top - 6, d.z_top + 2, 0.6, 0, 40, x0, 0), ctx.table)])
        kit.bevel(cup, 0.4, 2, 40)
        finish(cup, "bronze", part="leaf_pull")
        rv, rf = torus(pull_r - 6.5, 1.6, 40, 10)
        ring = solid(f"leaf_ring_{k + 1}", ([(x + x0, y, z + d.z_top - 4.3) for x, y, z in rv], rf), ctx.table)
        finish(ring, "bronze", part="leaf_ring", uv=False)

        mover = kit.empty(f"leaf_motion_{k + 1}", ctx.table, frame_matrix((x0, 0, z_rest)))
        for ob in (leaf, cup, ring):
            kit.parent(ob, mover)
        slot_x = slots[k]   # the east leaf goes first, to the slot nearest the wall
        path = leaf_path(d, x0, slot_x[0], slot_x[1], z_rest, slot_x[2] + leaf_l / 2 + 0.5)
        # strictly one at a time, east end first, with a short rest between leaves
        windows = [(0.0, 0.30), (0.34, 0.64), (0.68, 1.0)]
        start, end = windows[min(count - 1 - k, len(windows) - 1)]

        def fn(t, path=path, start=start, end=end):
            s = motion.clamp((t - start) / (end - start))
            p, turn = path(s)
            return {"location": p * MM, "rotation_euler": Euler((0, -math.pi / 2 * turn, 0))}
        motion.animate(mover, "center", fn)


def build_caddy(ctx: Ctx, caddy, leaf_t, leaf_w):
    """A walnut stand by the east wall: two cheeks on bronze shoes, a slotted base, bronze rails.
    Returns each slot's (x, y, z of the slot floor) from the room side to the wall."""
    cx, cy = caddy["at"]
    dx, dy = caddy["footprint"]
    height = caddy["height"]
    pitch = caddy["slot_pitch"]
    n = caddy["slots"]
    x0, x1 = cx - dx / 2, cx + dx / 2
    cheek_t = (dy - leaf_w - 2) / 2
    shoe_h = 18
    # cheeks: an arch between two feet, rounded shoulders
    poly = kit.fillet([(x0 + 40, shoe_h), (x0, shoe_h), (x0, height), (x1, height), (x1, shoe_h), (x1 - 40, shoe_h)],
                      [0, 0, 30, 30, 0, 0], 8)
    arch = [(cx + (x1 - x0 - 80) / 2 * math.cos(a), shoe_h + 22 * math.sin(a))
            for a in [math.pi * i / 12 for i in range(1, 12)]]
    outline = poly + arch   # counter-clockwise in (x, z)
    slot_xs = [cx + (i - (n - 1) / 2) * pitch for i in range(n)]
    base_z0, base_z1 = 42, 80
    groove_d = 16
    for side, s in (("south", -1), ("north", 1)):
        yo = cy + s * dy / 2
        yi = yo - s * cheek_t
        ya, yb = sorted((yo, yi))
        mesh = prism(outline, ya, yb)
        # prism gives (x, z, y); map so x stays x, local y becomes world z
        verts = [(x, z, y) for x, y, z in mesh[0]]
        faces = [tuple(reversed(f)) for f in mesh[1]]
        cheek = solid(f"caddy_cheek_{side}", (verts, faces), ctx.table)
        grooves = []
        for sx in slot_xs:
            g = box(sx - leaf_t / 2 - 2, sx + leaf_t / 2 + 2, yi - 4 if s > 0 else yi - 1, yi + 1 if s > 0 else yi + 4,
                    base_z1 - 2, height + 5)
            grooves.append(solid("_g", g, ctx.table))
        kit.boolean(cheek, grooves)
        kit.bevel(cheek, 1.2, 3, 40)
        finish(cheek, "walnut", frame=frame_matrix((cx, (ya + yb) / 2, height / 2), *GRAIN_UP))
        for foot, (fa, fb) in (("a", (x0, x0 + 40)), ("b", (x1 - 40, x1))):
            shoe = solid(f"caddy_shoe_{side}_{foot}",
                         rbox((fb - fa) / 2 + 1, (yb - ya) / 2 + 1, 1.5, prof_round(0, shoe_h + 0.5, 0.6, 0.6, 2), 3,
                              (fa + fb) / 2, (ya + yb) / 2), ctx.table)
            finish(shoe, "bronze", part="caddy_shoe")
        for k, sx in enumerate(slot_xs):
            felt = solid(f"caddy_felt_{side}_{k + 1}",
                         box(sx - leaf_t / 2 - 1.9, sx + leaf_t / 2 + 1.9,
                             *(sorted((yi + s * 3.0, yi + s * 3.9))), base_z1, height - 1), ctx.table)
            finish(felt, "felt", part="caddy_felt")
    # the base between the cheeks, with three felt-lined grooves
    yi0, yi1 = cy - dy / 2 + cheek_t, cy + dy / 2 - cheek_t
    base = solid("caddy_base", rbox(dx / 2 - 5, (yi1 - yi0) / 2, 1, prof_round(base_z0, base_z1, 1.5, 1.5, 3), 3, cx, cy),
                 ctx.table)
    kit.boolean(base, [solid("_bg", box(sx - leaf_t / 2 - 2, sx + leaf_t / 2 + 2, yi0 - 5, yi1 + 5,
                                        base_z1 - groove_d, base_z1 + 5), ctx.table) for sx in slot_xs])
    kit.bevel(base, 0.8, 2, 40)
    finish(base, "walnut", frame=frame_matrix((cx, cy, (base_z0 + base_z1) / 2), *ROT_Z90))
    floor_z = base_z1 - groove_d
    slots = []
    for k, sx in enumerate(slot_xs):
        lining = solid(f"caddy_felt_base_{k + 1}",
                       box(sx - leaf_t / 2 - 1.95, sx + leaf_t / 2 + 1.95, yi0 + 0.2, yi1 - 0.2, floor_z, floor_z + 1.0),
                       ctx.table)
        finish(lining, "felt", part="caddy_felt")
        slots.append((sx, cy, floor_z + 1.2))
    # bronze rails along the top, front and back
    for side, rx in (("front", x0 + 9), ("back", x1 - 9)):
        mesh = cyl_x(6, yi0 - 6, yi1 + 6, 0.8, 32)
        verts = [(rx - z, x, y + height - 14) for x, y, z in mesh[0]]
        rail = solid(f"caddy_rail_{side}", ([(p[0], p[1], p[2]) for p in verts], mesh[1]), ctx.table)
        # (x, y, z) -> (−z, x, y) is a proper rotation, so faces keep their winding
        finish(rail, "bronze", part="caddy_rail", uv=False)
    for ob in ctx.table.objects:
        if ob.name.startswith("caddy"):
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
        mesh = cyl_x(25, hx - 6, hx + 0.8, 0.4, 48) if s > 0 else cyl_x(25, -hx - 0.8, -hx + 6, 0.4, 48)
        boss = make(f"turn_boss_{side}", mesh)
        finish(boss, "bronze", part="turn_boss", uv=False)
        bosses.append(boss)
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
