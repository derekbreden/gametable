"""What lives under the top, for the explorer's x-ray view: the steel frame, the corners, the electronics,
the cable runs, and each variant's mechanism. Everything here is placed where docs/structure.md and
docs/hardware.md put it, and carries a `gt_label` a person can read."""
from __future__ import annotations

import math

import bpy
from mathutils import Euler, Vector

from gametable.geometry import kit, motion
from gametable.geometry.frames import Ctx, Seat
from gametable.geometry.kit import MM, box, cyl_x, cyl_z, finish, frame_prism, place, prof_round, rbox, solid

FINE = 0.6   # the small edge round on hidden blocks, so they read as parts, not boxes


def label(ob, text, part=None, seat=None):
    ob["gt_label"] = text
    if part:
        ob["gt_part"] = part
    if seat is not None:
        ob["gt_seat"] = seat
    return ob


def block(ctx, name, x0, x1, y0, y1, z0, z1, material, text, coll=None, r=FINE, part=None, seat=None):
    mesh = rbox((x1 - x0) / 2, (y1 - y0) / 2, max(r, 0.3), prof_round(z0, z1, r, r, 2), 2,
                (x0 + x1) / 2, (y0 + y1) / 2)
    ob = solid(name, mesh, coll or ctx.hidden)
    finish(ob, material, uv=False, weighted=False, part=part)
    return label(ob, text, seat=seat)


def mesh_part(ctx, name, mesh, material, text, coll=None, part=None, seat=None):
    ob = solid(name, mesh, coll or ctx.hidden)
    finish(ob, material, uv=False, weighted=False, part=part)
    return label(ob, text, seat=seat)


def tube_between(a, b, wide, tall):
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    az = Vector((0, 0, 1))
    ay = az.cross(ax)
    v, f = rbox((b - a).length / 2, wide / 2, 2.0, prof_round(-tall / 2, tall / 2, 1.5, 1.5, 2), 2,
                (b - a).length / 2, 0)
    return place(v, a, ax, ay, az), f


def hex_head(cx, cy, z0, z1, af=17.0):
    r = af / 2 / math.cos(math.pi / 6)
    return kit.loft([[(cx + r * math.cos(math.pi / 3 * i), cy + r * math.sin(math.pi / 3 * i), z)
                      for i in range(6)] for z in (z0, z1)])


def cable(ctx, name, points, text, radius=3.0, material="cable_black", seat=None):
    """A cable along straight runs with square corners (a poly spline, beveled round)."""
    clean = [Vector(points[0])]
    for p in points[1:]:
        if (Vector(p) - clean[-1]).length > 0.5:
            clean.append(Vector(p))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius * MM
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(clean) - 1)
    for pt, c in zip(sp.points, clean):
        pt.co = (c.x * MM, c.y * MM, c.z * MM, 1)
    tmp = bpy.data.objects.new(name, cu)
    ctx.hidden.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    ob = bpy.data.objects.new(name, me)
    ctx.hidden.objects.link(ob)
    finish(ob, material, uv=False, weighted=False)
    return label(ob, text, seat=seat)


# ---------------------------------------------------------------- steel

def steel(ctx: Ctx):
    d = ctx.d
    sf = d.steel
    tw, th = sf["tube"]
    ihx, ihy = sf["ring_inner"][0] / 2, sf["ring_inner"][1] / 2
    z1 = d.z_under - 0.5
    ox, oy = ihx + tw, ihy + tw
    ring = solid("steel_ring", frame_prism(ox, oy, ihx, ihy, z1 - th, z1), ctx.hidden)
    kit.bevel(ring, 1.5, 2)
    finish(ring, "steel", uv=False, weighted=False)
    label(ring, f"Steel ring, {tw} x {th} tube, wall {sf['wall']}")
    ctx.ring = (ihx, ihy, ox, oy, z1 - th, z1)

    sc = d.spec["table"]["legs"]["steel_core"]
    cw = sc["section"][0]
    for name, (sx, sy, _, _) in d.leg_c.items():
        cx = sx * (d.hx - d.leg_inset - sc["offset_from_outer_faces"] - cw / 2)
        cy = sy * (d.hy - d.leg_inset - sc["offset_from_outer_faces"] - cw / 2)
        core = solid(f"steel_core_{name}", frame_prism(cw / 2, cw / 2, cw / 2 - sc["section"][2],
                                                       cw / 2 - sc["section"][2], d.z_under - sc["length"], z1 - 8.05,
                                                       cx, cy),
                     ctx.hidden)
        finish(core, "steel", uv=False, weighted=False, part="steel_core")
        label(core, f"Leg core, {cw} x {cw} x {sc['section'][2]} steel tube, floating in its bore")
        # two braces and a gusset from the ring's corner to the core's flange
        a1 = (sx * ox, sy * oy, z1 - th / 2)
        a2 = (sx * ox, sy * (oy - 170), z1 - th / 2)
        b1 = (cx - sx * cw / 2, cy, z1 - th / 2)
        b2 = (cx, cy - sy * cw / 2, z1 - th / 2)
        for k, (a, b) in enumerate(((a1, b1), (a2, b2))):
            mesh_part(ctx, f"steel_brace_{name}_{k + 1}", tube_between(a, b, tw, th), "steel",
                      f"Corner brace, {tw} x {th} tube", part="steel_brace")
        poly = [(a1[0], a1[1]), (a2[0], a2[1]), (b2[0], b2[1]), (cx + sx * cw / 2, cy + sy * cw / 2), (b1[0], b1[1])]
        if sx * sy < 0:
            poly = list(reversed(poly))
        mesh_part(ctx, f"steel_gusset_{name}", kit.prism(poly, z1 - 8, z1), "steel", "Corner gusset, 8 mm plate",
                  part="steel_gusset")
        # the core's flange under the gusset, four M10 bolts
        f0, f1 = z1 - 18, z1 - 8
        flange = solid(f"steel_flange_{name}", frame_prism(60, 60, cw / 2 + 0.05, cw / 2 + 0.05, f0, f1 - 0.05, cx, cy),
                       ctx.hidden)
        kit.bevel(flange, 0.8, 2)
        finish(flange, "steel", uv=False, weighted=False, part="steel_flange")
        label(flange, "Core flange: four M10 bolts up into the corner")
        for k, (bx, by) in enumerate(((-42, -42), (42, -42), (42, 42), (-42, 42))):
            mesh_part(ctx, f"bolt_{name}_{k + 1}", hex_head(cx + bx, cy + by, f0 - 6.4, f0 - 0.05), "steel",
                      "M10 bolt, class 8.8", part="bolt")
        # the leveler's threaded stud and lock nut inside the sabot
        fx = sx * (d.hx - d.leg_inset - d.leg_floor / 2)
        fy = sy * (d.hy - d.leg_inset - d.leg_floor / 2)
        mesh_part(ctx, f"leveler_stud_{name}", cyl_z(5, d.floor_gap - 0.4, 70, 0.5, 0.5, 20, fx, fy), "steel",
                  "Leveling foot, M10 stud", part="leveler_stud")
        mesh_part(ctx, f"leveler_nut_{name}", hex_head(fx, fy, 14, 22), "steel", "Leveling foot lock nut",
                  part="leveler_nut")


# ---------------------------------------------------------------- electronics

def pi_board(ctx, seat: Seat, centre, ax, ay, n):
    """A Raspberry Pi 5 mounted under the top, component side down."""
    parts = []
    def put(mesh):
        return place(mesh[0], centre, ax, ay, (0, 0, 1)), mesh[1]
    parts.append(mesh_part(ctx, f"seat_computer_{n}", put(rbox(42.5, 28, 3, prof_round(-1.6, 0, 0, 0, 1), 3)),
                           "pcb_green", f"Seat computer (Raspberry Pi 5), seat {n}", part="seat_computer", seat=n))
    for k, (x0, x1, y0, y1, h) in enumerate(((22, 43, -26, -10, 16), (22, 43, -6, 12, 14), (-20, 2, -12, 12, 8))):
        mesh = box(x0, x1, y0, y1, -1.6 - h, -1.6)
        parts.append(mesh_part(ctx, f"seat_computer_{n}_part_{k + 1}", put(mesh), "steel" if k < 2 else "housing_black",
                               ["USB ports", "Ethernet port", "Heat sink"][k], part="seat_computer_part", seat=n))
    for k, (sx, sy) in enumerate(((-39, -24), (19, -24), (-39, 24), (19, 24))):
        parts.append(mesh_part(ctx, f"seat_computer_{n}_standoff_{k + 1}", put(cyl_z(2.5, 0, 6, 0, 0, 10, sx, sy)),
                               "steel", "Standoff", part="seat_computer_part", seat=n))
    return parts


def lane_points(ctx, a, b, z):
    """The cable lane along the ring's inner face: a rectangle walked from point a to point b, the short way."""
    hx, hy = ctx.lane
    per = 4 * (hx + hy)

    def s_of(p):
        x, y = p
        if abs(y + hy) < 1e-6:
            return (x + hx) % per
        if abs(x - hx) < 1e-6:
            return 2 * hx + (y + hy)
        if abs(y - hy) < 1e-6:
            return 2 * hx + 2 * hy + (hx - x)
        return 4 * hx + 2 * hy + (hy - y)

    def p_of(s):
        s %= per
        if s < 2 * hx:
            return (-hx + s, -hy)
        s -= 2 * hx
        if s < 2 * hy:
            return (hx, -hy + s)
        s -= 2 * hy
        if s < 2 * hx:
            return (hx - s, hy)
        s -= 2 * hx
        return (-hx, hy - s)
    sa, sb = s_of(a), s_of(b)
    fwd = (sb - sa) % per
    step = 1 if fwd <= per / 2 else -1
    corners = [0, 2 * hx, 2 * hx + 2 * hy, 4 * hx + 2 * hy]
    pts = [a]
    span = fwd if step > 0 else per - fwd
    for c in sorted(corners, key=lambda c: ((c - sa) * step) % per):
        dist = ((c - sa) * step) % per
        if 0 < dist < span:
            pts.append(p_of(c))
    pts.append(b)
    return [(x, y, z) for x, y in pts]


def onto_lane(ctx, x, y):
    """The nearest lane point straight inboard from (x, y)."""
    hx, hy = ctx.lane
    if abs(y) / hy >= abs(x) / hx and abs(x) <= hx:
        return (x, math.copysign(hy, y))
    return (math.copysign(hx, x), max(-hy, min(hy, y)))


def clips(ctx, z_lo, z_hi, ends=True):
    """Saddle clips holding the bundle to the ring's inner face, every 300 mm or so."""
    hx, hy = ctx.lane
    k = 0
    for x in (-450.0, 0.0, 450.0):
        for s in (-1, 1):
            k += 1
            y0 = s * (hy - 4.5)
            block(ctx, f"cable_clip_{k}", x - 6, x + 6, *sorted((y0, y0 - s * 1.5)), z_lo, z_hi, "steel", "Cable clip",
                  part="cable_clip", r=0.3)
    for y in ((0.0,) if ends else ()):
        for s in (-1, 1):
            k += 1
            x0 = s * (hx - 4.5)
            block(ctx, f"cable_clip_{k}", *sorted((x0, x0 - s * 1.5)), y - 6, y + 6, z_lo, z_hi, "steel", "Cable clip",
                  part="cable_clip", r=0.3)


def electronics(ctx: Ctx):
    d = ctx.d
    z1 = d.z_under - 0.5
    ihx, ihy, ox, oy, zr0, zr1 = ctx.ring
    ctx.lane = (ihx - 4, ihy - 4)
    z_under_ring = zr0 - 4.5
    lane_z = [zr0 + 8 + 7 * k for k in range(8)]

    # the center computer, the network switch and (for Turn) the touch controller, in the south bay
    cy0, cy1 = -(d.hy - d.apron_out - d.apron_t - 6), -(d.hy - d.apron_out - d.apron_t - 6 - 150)
    block(ctx, "center_computer", -75, 75, cy0, cy1, z1 - 50, z1 - 0.5, "housing_black",
          "Center computer (mini PC): runs the game, drives the 55-inch panel")
    block(ctx, "network_switch", 95, 225, cy0 + 10, cy0 + 70, z1 - 28, z1 - 0.5, "housing_black",
          "8-port Ethernet switch")
    block(ctx, "inverter", 95, 225, cy0 + 80, cy0 + 194, z1 - 55, z1 - 0.5, "battery_case",
          "300 W pure-sine inverter for the center panel", r=2)
    comp_drop = (0.0, cy1 - 10, z1 - 50)
    # the battery and its charger, in the north bay between the two north seats
    by0, by1 = ihy + tw_of(ctx) + 25, d.hy - d.apron_out - d.apron_t - 6
    bat = d.spec["power"]["battery"]
    bl, bw_, bh = bat["box"]
    bx0 = -55 - bl / 2
    block(ctx, "battery", bx0, bx0 + bl, by0, by0 + bw_, z1 - bh, z1 - 0.5, "battery_case",
          f"{bat['capacity_kwh']:g} kWh battery, about {bat['play_hours']:g} hours of play", r=3)
    block(ctx, "battery_charger", 140, 230, by0 + 30, by0 + 140, z1 - 40, z1 - 0.5, "housing_black",
          "Battery charger (plugs into the east wall after a game)")

    # the trunk: computer and battery up onto the lane at the middle of each long side
    entry_s = (0.0, -ctx.lane[1])
    entry_n = (0.0, ctx.lane[1])

    def run_to_computer(name, start, lane_entry, k, text, seat=None):
        x, y, z = start
        pts = [start, (x, y, z_under_ring)]
        pts += [(x, lane_entry[1], z_under_ring), (lane_entry[0], lane_entry[1], z_under_ring),
                (lane_entry[0], lane_entry[1], lane_z[k])]
        pts += lane_points(ctx, lane_entry, entry_s, lane_z[k])[1:]
        pts += [(entry_s[0] + (k - 3) * 7, entry_s[1], lane_z[k]), (entry_s[0] + (k - 3) * 7, entry_s[1], z_under_ring),
                (comp_drop[0] + (k - 3) * 7, comp_drop[1], z_under_ring), (comp_drop[0] + (k - 3) * 7, comp_drop[1], comp_drop[2])]
        cable(ctx, name, pts, text, seat=seat)

    for seat in ctx.seats():
        n = seat.id
        su = -1 if seat.side == "north" else 1
        centre = Vector(seat.pt(su * 290, 102, -d.T - 0.5))
        pi_board(ctx, seat, centre, tuple(seat.U), tuple(seat.IN), n)
        start = Vector(seat.pt(su * 290, 102, -d.T - 20))
        entry = onto_lane(ctx, start.x, start.y)
        run_to_computer(f"cable_seat_{n}", tuple(start), entry, n,
                        f"Ethernet and power to seat {n}, bundled along the ring", seat=n)
    run_to_computer("cable_battery", (-50.0, by0 - 4, z1 - 30), entry_n, 6, "Power from the battery (USB-C PD and AC)")
    cable(ctx, "cable_charger", [(120.0, by0 + 80, z1 - 30), (140.0, by0 + 80, z1 - 30)], "Charger lead", radius=2.5)
    clips(ctx, zr0 + 3, lane_z[6] + 5, ends=ctx.center != "turn")   # the Turn slab sweeps past the ring's ends
    return comp_drop, lane_z, z_under_ring


def tw_of(ctx):
    return ctx.d.steel["tube"][0]


# ---------------------------------------------------------------- the centers

def leaf_hw(ctx: Ctx, comp_drop, lane_z, z_under_ring):
    d = ctx.d
    glass = ctx.spec["center"]["glass"]
    z_gb = d.z_top - ctx.spec["center"]["variants"]["leaf"]["well_depth"] - glass["thickness"]
    fx, fy = d.open_hx, d.open_hy
    # the glass seats on a steel angle inside the ring
    angle = kit.ring_sweep([(-12, z_gb - 3.2), (-12, z_gb - 0.2), (7.8, z_gb - 0.2), (7.8, d.z_under + 0.2),
                            (4.8, d.z_under + 0.2), (4.8, z_gb - 3.2)], fx, fy)
    mesh_part(ctx, "glass_seat_angle", angle, "steel", "Glass seat: a steel angle inside the ring")
    # the 55-inch panel; its back is what a look under the table finds, so it belongs to the visible table
    pz1, pz0 = z_gb - 3, z_gb - 15
    panel = solid("display_panel", rbox(d.open_hx - 8, d.open_hy - 8, 4, prof_round(pz0, pz1, 1, 1, 2), 3), ctx.table)
    finish(panel, "housing_black", uv=False)
    label(panel, "55-inch OLED panel (LG C6), lying face up")
    tray = solid("display_tray", frame_prism(d.open_hx - 4, d.open_hy - 4, d.open_hx - 60, d.open_hy - 60,
                                             pz0 - 3, pz0 - 0.05), ctx.hidden)
    finish(tray, "steel", uv=False, weighted=False)
    label(tray, "Hinged steel display tray: four screws drop it from below")
    for k, x in enumerate((-300.0, 300.0)):
        block(ctx, f"display_tray_strap_{k + 1}", x - 20, x + 20, -d.open_hy + 55, d.open_hy - 55, pz0 - 3, pz0 - 0.05,
              "steel", "Tray cross strap", part="display_tray_strap")
    block(ctx, "display_electronics", 40, 460, -230, 30, pz0 - 24, pz0 - 0.05, "housing_black",
          "Panel electronics (the TV's main board and power supply)", r=2)
    fan_x, fan_y = -380.0, 120.0
    block(ctx, "display_fan", fan_x - 60, fan_x + 60, fan_y - 60, fan_y + 60, pz0 - 25, pz0 - 0.05 - 3, "housing_black",
          "120 mm fan: draws air through the display bay", r=2)
    mesh_part(ctx, "display_fan_hub", cyl_z(20, pz0 - 26, pz0 - 3.2, 1, 1, 32, fan_x, fan_y), "steel", "Fan hub")
    block(ctx, "touch_controller", d.open_hx - 58, d.open_hx - 8, -45, 45, pz0 - 8, pz0 - 3.05, "pcb_green",
          "Touch controller for the foil under the glass", r=0.4)
    cable(ctx, "touch_flex", [(d.open_hx - 33, 0, pz0 - 3), (d.open_hx - 33, 0, z_gb - 1.5), (d.open_hx - 15, 0, z_gb - 1.5)],
          "Touch foil flex cable", radius=1.0)
    # display cable from the computer up into the tray
    x = comp_drop[0] - 40
    cable(ctx, "cable_display", [(x, comp_drop[1], comp_drop[2]), (x, comp_drop[1], z_under_ring),
                                 (x, -d.open_hy + 70, z_under_ring), (x, -d.open_hy + 70, pz0 - 24)],
          "HDMI 2.1 and touch USB to the panel")


def turn_hw(ctx: Ctx, comp_drop, lane_z, z_under_ring):
    d = ctx.d
    v = ctx.spec["center"]["variants"]["turn"]
    z_axis = v["axis_z"]
    hx = v["cassette"][0] / 2
    for side, s in (("east", 1), ("west", -1)):
        x0, x1 = sorted((s * (d.wood_hx + 6), s * (d.wood_hx + 56)))
        block(ctx, f"trunnion_block_{side}", x0, x1, -45, 45, z_axis - 32, z_axis + 30, "steel",
              "Trunnion bearing block", part="trunnion_block", r=1.5)
        bx0, bx1 = sorted((s * (d.wood_hx + 1), s * (d.wood_hx + 6)))
        mesh_part(ctx, f"trunnion_bearing_{side}", ([(x, y, z + z_axis) for x, y, z in cyl_x(30, bx0, bx1, 0.5, 40)[0]],
                                                    cyl_x(30, bx0, bx1, 0.5, 40)[1]), "bronze",
                  "Flange bearing (igus igubal)", part="trunnion_bearing")
        for k, py in enumerate((-250.0, 250.0)):
            body = cyl_x(8, *sorted((s * (d.open_hx + 6), s * (d.open_hx + 46))), 0.5, 20)
            mesh_part(ctx, f"latch_plunger_{side}_{k + 1}", ([(x, y + py, z + z_axis) for x, y, z in body[0]], body[1]),
                      "steel", "Index plunger (GN 617), worked by the bronze lever", part="latch_plunger")
            pin = cyl_x(3, *sorted((s * (hx + 0.5), s * (d.open_hx + 6.5))), 0.4, 16)
            ob = mesh_part(ctx, f"latch_pin_{side}_{k + 1}", ([(x, y + py, z + z_axis) for x, y, z in pin[0]], pin[1]),
                           "steel", "Latch pin, 6 mm, 250 mm off the axle", part="latch_pin")
            rest = ob.matrix_world.translation.copy()

            def fn(t, s=s, rest=rest):
                out = motion.ease(motion.span(t, 0.0, 0.13)) - motion.ease(motion.span(t, 0.87, 1.0))
                return {"location": rest + Vector((s * 9 * MM * out, 0, 0))}
            motion.animate(ob, "center", fn)
    damper = cyl_x(32, d.wood_hx + 56, d.wood_hx + 100, 1.5, 40)
    mesh_part(ctx, "turn_damper", ([(x, y, z + z_axis) for x, y, z in damper[0]], damper[1]), "housing_black",
              "Rotary damper, about 16 N m s/rad")
    # the cable comes out of the hollow west trunnion in a loose loop, then down to the lane
    x0 = -(d.wood_hx + 50)
    loop = []
    for i in range(0, 37):
        a = math.radians(10 * i)
        loop.append((x0 - 10 - i * 0.8, 22 * math.sin(a), z_axis - 22 * math.cos(a)))
    end = loop[-1]
    lane_x = -ctx.lane[0]
    through = [(-(hx - 10), 0, z_axis), (x0 - 4, 0, z_axis)]    # along the axle's bore, out of the slab
    pts = through + loop + [(end[0], end[1], z_under_ring), (lane_x, 0, z_under_ring), (lane_x, 0, lane_z[7])]
    pts += lane_points(ctx, (lane_x, 0), (0.0, -ctx.lane[1]), lane_z[7])[1:]
    pts += [(-28.0, -ctx.lane[1], lane_z[7]), (-28.0, -ctx.lane[1], z_under_ring), (-28.0, comp_drop[1], z_under_ring),
            (-28.0, comp_drop[1], comp_drop[2])]
    cable(ctx, "cable_display", [tuple(p) for p in pts], "HDMI, touch and power to the slab, through the hollow trunnion")
    block(ctx, "touch_controller", -230, -150, comp_drop[1] - 40, comp_drop[1] + 20, d.z_under - 12, d.z_under - 0.5,
          "pcb_green", "Touch controller for the slab's foil", r=0.4)


# ---------------------------------------------------------------- the seats

def fold_hw(ctx: Ctx, seat: Seat):
    """The flat cable that loops round the hinge axis and down to the seat's computer."""
    d = ctx.d
    f = ctx.spec["seats"]["variants"]["fold"]
    n = seat.id
    va = f["near_edge_v"] + f["lid"][1] + f["hinge"]["diameter"] / 2 + 0.5
    su = -1 if seat.side == "north" else 1
    u0 = su * 150
    w_top = -f["hinge"]["diameter"] - 1
    path = [(u0, va, w_top), (u0, va, -d.T - 6), (u0 + su * 140, va, -d.T - 6), (u0 + su * 140, 102, -d.T - 6)]
    cable(ctx, f"fold_flat_cable_{n}", [seat.pt(*p) for p in path], f"Flat HDMI and USB cable through the hinge, seat {n}",
          radius=1.2, seat=n)


def build(ctx: Ctx):
    steel(ctx)
    comp_drop, lane_z, z_under_ring = electronics(ctx)
    if ctx.center == "leaf":
        leaf_hw(ctx, comp_drop, lane_z, z_under_ring)
    else:
        turn_hw(ctx, comp_drop, lane_z, z_under_ring)
    if ctx.seat == "fold":
        for seat in ctx.seats():
            fold_hw(ctx, seat)
    for ob in ctx.hidden.objects:
        if "gt_label" not in ob:
            ob["gt_label"] = ob.get("gt_part", ob.name).replace("_", " ").capitalize()
