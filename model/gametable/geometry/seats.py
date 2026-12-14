"""The three seat screens, six of each: `fold` (a hinged lid of the top), `rise` (a bar that comes up out
of a slot), `slide` (a slate in a drawer in the apron). Built in each seat's (u, v, w) frame."""
from __future__ import annotations

import math

from mathutils import Euler, Vector

from gametable import mat
from gametable.geometry import kit, motion
from gametable.geometry.center import screen_stack
from gametable.geometry.frames import Ctx, Seat
from gametable.geometry.kit import (MM, cyl_x, finish, frame_matrix, frame_prism, plane, prism, prof_cut, prof_round, rbox,
                                    solid)
from gametable.geometry.structure import apron_frames, apron_profile, apron_seed_name


def _uv_prism(poly_vw, u0, u1):
    """Extrude a (v, w) polygon along u; returns a mesh in seat (u, v, w)."""
    verts, faces = prism(poly_vw, u0, u1)
    return [(c, a, b) for a, b, c in verts], faces


def _screen(ctx, seat, kind, xform, prefix):
    disp = ctx.spec["seats"]["displays"][kind]
    gu, gv = disp["glass"]
    n = seat.id
    parts, corners = screen_stack(ctx, {"glass": f"{prefix}_glass_{n}", "frit": f"{prefix}_frit_{n}"},
                                  gu / 2, gv / 2, disp["active"], 0.0, 1.5, xform=xform, seat=n)
    scr = plane(f"screen_seat_{n}", corners, ctx.table, f"screen_seat_{n}")
    kit.tag(scr, seat=n)
    parts["screen"] = scr
    return parts, gu / 2, gv / 2


def _board_width(ctx, seat):
    return ctx.d.stile_board if seat.side in ("south", "north") else ctx.d.rail_board


# ---------------------------------------------------------------- fold

def build_fold(ctx: Ctx, seat: Seat):
    d = ctx.d
    f = ctx.spec["seats"]["variants"]["fold"]
    n = seat.id
    lu, lv, lt = f["lid"]
    v0 = f["near_edge_v"]
    v1 = v0 + lv
    vc = (v0 + v1) / 2
    rh = f["hinge"]["diameter"] / 2
    gap = 0.5
    # the hinge axis lies in the top surface; the knuckles are half barrels whose flat tops are flush,
    # so shut, the hinge reads as one fine bronze line and the lid needs no relief to open past 90 degrees
    va, wa = v1 + rh + gap, 0.0
    reveal = 1.0
    pd = f["pocket_depth"]
    pv0, pv1 = v0 - reveal, va + rh + gap
    board = ctx.boards[seat.board()]
    assert pv1 < _board_width(ctx, seat) - 3, "the fold pocket must sit inside one board"

    pocket = rbox(lu / 2 + reveal, (pv1 - pv0) / 2, 2.5, prof_cut(-pd, 0, 0.3, floor_r=1.0), seg=4, cy=(pv0 + pv1) / 2)
    ctx.cut(board.name, solid("_pocket", seat.map(pocket), ctx.table))

    # the lid: cut from the board around it, so it keeps that board's frame and seed
    lid = solid(f"fold_lid_{n}", seat.map(rbox(lu / 2, lv / 2, 1.5, prof_round(-lt, 0, 0.6, 0.4, 3), 4, cy=vc)),
                ctx.table)
    bar = ctx.spec["seats"]["displays"]["bar"]
    gu, gv = bar["glass"]
    recess = rbox(gu / 2 + 1.5, gv / 2 + 1.5, 1.0, [(0, -lt - 1), (0, -lt + 9.5)], 3, cy=vc)
    # opening, the lid's bottom outboard edge swings out before it rises: a chamfer on that hidden edge keeps
    # every point of the lid inside the pocket wall's radius about the axis
    r_wall = va - pv0 - 0.15
    w_c = -math.sqrt(r_wall ** 2 - (va - v0) ** 2) + 0.1
    dv, dw = 4.5, (-lt - 0 - w_c)
    slope = dw / dv
    tri = [(v0 - 3, w_c - 3 * slope), (v0 + dv + 3, -lt + 3 * slope), (v0 - 3, -lt + 3 * slope)]
    kit.boolean(lid, [solid("_recess", seat.map(recess), ctx.table),
                      solid("_chamfer", seat.map(_uv_prism(tri, -lu / 2 - 5, lu / 2 + 5)), ctx.table)])
    kit.bevel(lid, 0.4, 2, 40)
    finish(lid, "walnut", frame=board.frame, seed=board.seed, seat=n)

    hinge = kit.empty(f"fold_hinge_{n}", ctx.table, seat.matrix(0, va, wa))
    moving = [lid]
    span = lu - 8
    count, kgap = 5, 0.5
    klen = (span - (count - 1) * kgap) / count
    half = [(va + rh * math.cos(a), wa + rh * math.sin(a)) for a in [math.pi + math.pi * i / 16 for i in range(17)]]
    for k in range(count):
        x0 = -span / 2 + k * (klen + kgap)
        kn = solid(f"fold_knuckle_{n}_{k + 1}", seat.map(_uv_prism(half, x0, x0 + klen)), ctx.table)
        kit.bevel(kn, 0.3, 2, 40)
        finish(kn, "bronze", seat=n, part="fold_knuckle", uv=False)
        kn["gt_label"] = "Bronze barrel hinge knuckle"
        if k % 2 == 0:
            moving.append(kn)
    # the stop lives in two constant-torque hinges behind the barrel
    for k, s in enumerate((-1, 1)):
        unit = rbox(12, (pv1 - 0.3 - v1 - 0.6) / 2, 1, prof_round(-pd + 0.5, -rh - 0.6, 0.5, 0.5, 2), 2,
                    cx=s * (lu / 2 - 40), cy=(v1 + 0.6 + pv1 - 0.3) / 2)
        ob = finish(solid(f"fold_torque_hinge_{n}_{k + 1}", seat.map(unit), ctx.hidden), "housing_black", uv=False,
                    seat=n, part="fold_torque_hinge")
        ob["gt_label"] = f"Constant-torque hinge with a {f['open_angle_deg']} degree stop"

    # the bar screen on the lid's inner face: image right along +u, image up toward the outboard edge
    w0 = -lt + 0.5

    def xform(p):
        return seat.pt(p[0], vc - p[1], w0 - p[2])
    parts, ghx, ghy = _screen(ctx, seat, "bar", xform, "fold")
    hv, hf = rbox(ghx + 1, ghy + 1, 1.0, prof_round(-8.8, -0.05, 0, 0.4, 2), 3)
    housing = solid(f"fold_housing_{n}", ([xform(p) for p in hv], hf), ctx.table)
    cv, cf = rbox(ghx + 0.2, ghy + 0.2, 1.0, [(0, -1.95), (0, 1.0)], 3)
    kit.boolean(housing, [solid("_cav", ([xform(p) for p in cv], cf), ctx.table)])
    finish(housing, "housing_black", seat=n, uv=False)
    moving += [housing, parts["glass"], parts["frit"], parts["screen"]]
    for ob in moving:
        kit.parent(ob, hinge)

    angle = math.radians(f["open_angle_deg"])

    def lid_angle(t):
        return angle * motion.ease(t)

    def fn(t):
        return {"rotation_euler": Euler((-lid_angle(t), 0, seat.yaw))}
    motion.animate(hinge, "seat", fn)

    # the leather pad: on the pocket floor under the shut lid, it follows the lid up on its springs and
    # lies flush with the top when the lid is open, so the player's wrists rest on leather, not in a hole
    pad_t, leather_t = 4.5, 2.0
    pu, pv_a, pv_b = lu / 2 + reveal - 0.7, pv0 + 0.7, v1       # a 0.7 mm reveal to the pocket
    phy, pcy = (pv_b - pv_a) / 2, (pv_a + pv_b) / 2
    top_rest = -lt - 0.4                          # the crown's peak, shut: 0.4 under the lid
    # a leather desk inlay: rolled edge, a slight pillow (0.8 mm of crown), a tooled line 7 mm in
    crown = [(0.0, -leather_t), (0.0, -1.6), (0.15, -1.25), (0.45, -1.0), (0.9, -0.86), (2.0, -0.76), (4.0, -0.66),
             (7.0, -0.52), (11.0, -0.38), (18.0, -0.22), (28.0, -0.1), (40.0, -0.03), (min(55.0, phy - 2), 0.0)]
    pad = solid(f"fold_pad_{n}", seat.map(rbox(pu, phy, 2.2, [(d_, top_rest + z_) for d_, z_ in crown], 4, cy=pcy)),
                ctx.table)
    tool_in, tool_w, tool_z = 7.0, 0.7, top_rest - 0.52
    groove = frame_prism(pu - tool_in + tool_w / 2 + 0.05, phy - tool_in + tool_w / 2 + 0.05,
                         pu - tool_in - tool_w / 2 - 0.05, phy - tool_in - tool_w / 2 - 0.05,
                         tool_z - 0.3, tool_z + 2, 0, pcy, 2.2 - tool_in + 0.4, 0.3, 4)
    kit.boolean(pad, [solid("_groove", seat.map(groove), ctx.table)])
    finish(pad, "leather", seat=n)
    pad["gt_label"] = "Leather wrist pad, on springs"
    tooling = solid(f"fold_pad_tooling_{n}", seat.map(frame_prism(pu - tool_in + tool_w / 2, phy - tool_in + tool_w / 2,
                                                                 pu - tool_in - tool_w / 2, phy - tool_in - tool_w / 2,
                                                                 tool_z - 0.28, tool_z - 0.15, 0, pcy,
                                                                 2.2 - tool_in + 0.35, 0.3, 4)), ctx.table)
    finish(tooling, "leather_tooling", seat=n, part="fold_pad_tooling", uv=False, weighted=False)
    plat_mesh = rbox(pu - 0.3, phy - 0.3, 1.9, prof_round(top_rest - pad_t, top_rest - leather_t - 0.02, 0.3, 0.3, 2), 3,
                     cy=pcy)
    plat = solid(f"fold_pad_platform_{n}", seat.map(plat_mesh), ctx.table)
    finish(plat, "metal_dark", seat=n, uv=False)
    plat["gt_label"] = "Spring-lifted pad platform"
    lifter = kit.empty(f"fold_pad_lift_{n}", ctx.table, seat.matrix(0, (pv_a + pv_b) / 2, top_rest))
    for ob in (pad, tooling, plat):
        kit.parent(ob, lifter)
    # the lid's section, sampled every millimetre, rotated about the axis, gives the lowest lid point
    # over the pad at every frame; the pad stays 0.4 mm under it and never rises past flush
    outline = []
    for (a0, b0), (a1, b1) in zip([(v0, -lt), (v1, -lt), (v1, 0), (v0, 0)], [(v1, -lt), (v1, 0), (v0, 0), (v0, -lt)]):
        steps = max(2, int(math.hypot(a1 - a0, b1 - b0)))
        outline += [(a0 + (a1 - a0) * i / steps, b0 + (b1 - b0) * i / steps) for i in range(steps)]

    def pad_top(t):
        th = lid_angle(t)
        c, sn = math.cos(th), math.sin(th)
        low = 1e9
        for pv, pw in outline:
            x, y = pv - va, pw - wa
            vv, ww = va + x * c + y * sn, wa - x * sn + y * c
            if pv_a - 2 <= vv <= pv_b + 2:
                low = min(low, ww)
        rise = top_rest * (1 - motion.ease(motion.span(t, 0.62, 1.0)))   # it comes up in the lid's last third
        return max(top_rest, min(rise, low - 0.4))
    rest_loc = Vector(seat.pt(0, (pv_a + pv_b) / 2, top_rest)) * MM

    def lift(t):
        return {"location": rest_loc + Vector((0, 0, (pad_top(t) - top_rest) * MM))}
    motion.animate(lifter, "seat", lift)


# ---------------------------------------------------------------- rise

def build_rise(ctx: Ctx, seat: Seat):
    d = ctx.d
    r = ctx.spec["seats"]["variants"]["rise"]
    n = seat.id
    su, sv = r["slot"]
    vc = r["slot_center_v"]
    cap_t = r["cap_thickness"]
    bar_glass_h = ctx.spec["seats"]["displays"]["bar"]["glass"][1]
    limit = r["depth_below_top_surface"]           # nothing of the lift goes deeper than this
    depth = max(limit - 4, cap_t + 0.3 + bar_glass_h + 1.0)
    sv0 = vc - sv / 2
    board = ctx.boards[seat.board()]
    assert vc + sv / 2 < _board_width(ctx, seat) - 3, "the rise slot must sit inside one board"

    reveal = 0.75                                 # shut, the cap reads as a hairline in the top
    slot = rbox(su / 2, sv / 2, 2.0, prof_cut(-d.T - 5, 0, 0.3), 3, cy=vc)
    ctx.cut(board.name, solid("_slot", seat.map(slot), ctx.table))
    cap = solid(f"rise_cap_{n}", seat.map(rbox(su / 2 - reveal, sv / 2 - reveal, 2.0 - reveal,
                                               prof_round(-cap_t, 0, 0.5, 0.4, 3), 3, cy=vc)), ctx.table)
    finish(cap, "walnut", frame=board.frame, seed=board.seed, seat=n)

    v_glass = sv0 + 3                              # the glass's front face, toward the sitter
    hv0, hv1 = v_glass + 1.85, vc + 3
    housing = solid(f"rise_housing_{n}", seat.map(rbox(su / 2 - 3, (hv1 - hv0) / 2, 1.5,
                                                       prof_round(-depth, -cap_t - 0.2, 1.0, 0.5, 2), 3,
                                                       cy=(hv0 + hv1) / 2)), ctx.table)
    finish(housing, "housing_black", seat=n)
    # the back the other players see: a walnut panel from the same board as the cap, in a fine bronze edge
    wb0, wb1 = -depth + 1.0, -cap_t - 0.3
    bu, edge, bt = su / 2 - 3, 0.8, 3.5

    def back_map(mesh):
        return [seat.pt(x, hv1 + 0.05 + z, (wb0 + wb1) / 2 + y) for x, y, z in mesh[0]], mesh[1]
    hb = (wb1 - wb0) / 2
    rim = solid(f"rise_back_edge_{n}", back_map(frame_prism(bu, hb, bu - edge, hb - edge, 0, bt, orc=1.0, irc=0.3,
                                                             seg=3)), ctx.table)
    kit.bevel(rim, 0.3, 2, 40)
    finish(rim, "bronze", seat=n, uv=False)
    back = solid(f"rise_back_{n}", back_map(rbox(bu - edge - 0.05, hb - edge - 0.05, 0.3,
                                                  prof_round(0, bt - 0.1, 0, 0.4, 2), 3)), ctx.table)
    finish(back, "walnut", frame=frame_matrix(seat.pt(0, hv1 + 2, (wb0 + wb1) / 2), tuple(seat.U), (0, 0, 1),
                                               tuple(-seat.IN)), seed=board.seed, seat=n)
    bar = ctx.spec["seats"]["displays"]["bar"]
    w_center = -cap_t - 0.3 - bar["glass"][1] / 2

    def xform(p):
        return seat.pt(p[0], v_glass - p[2], w_center + p[1])
    parts, ghx, ghy = _screen(ctx, seat, "bar", xform, "rise")

    lift = kit.empty(f"rise_lift_{n}", ctx.table, seat.matrix(0, v_glass, -depth))
    tilt = kit.empty(f"rise_tilt_{n}", ctx.table, seat.matrix(0, v_glass, -depth))
    kit.parent(tilt, lift)
    for ob in (cap, housing, rim, back, parts["glass"], parts["frit"], parts["screen"]):
        kit.parent(ob, tilt)
    rest = Vector(seat.pt(0, v_glass, -depth)) * MM
    travel, recline = r["travel"], math.radians(r["recline_deg"])

    def up(t):
        return {"location": rest + Vector((0, 0, travel * MM * motion.ease(motion.span(t, 0, 0.65))))}

    def lean(t):
        return {"rotation_euler": Euler((-recline * motion.ease(motion.span(t, 0.65, 1.0)), 0, seat.yaw))}
    motion.animate(lift, "seat", up)
    motion.animate(tilt, "seat", lean)

    # the lift: guides and drive at the two ends of the slot, beside the screen, no lower than the limit
    for k, s in enumerate((-1, 1)):
        guide = rbox(6, 16, 1, [(0, -limit + 2), (0, -d.T - 0.5)], 2, cx=s * (su / 2 + 7), cy=vc)
        ob = finish(solid(f"rise_guide_{n}_{k + 1}", seat.map(guide), ctx.hidden), "steel", uv=False, seat=n,
                    part="rise_guide")
        ob["gt_label"] = f"Lift guide rail, seat {n}"
    drive = kit.cyl_z(9, -limit + 2, -d.T - 4, 1, 1, 24, su / 2 + 24, vc)
    ob = finish(solid(f"rise_drive_{n}", seat.map(drive), ctx.hidden), "housing_black", uv=False, seat=n)
    ob["gt_label"] = f"Lift drive (140 mm linear actuator), seat {n}"
    # a slim black well under the slot: the stowed screen is enclosed on every side but the slot
    wu, wv, wall = su / 2 + 36, 27.0, 2.0
    well = solid(f"rise_well_{n}", seat.map(rbox(wu, wv, 3, prof_round(-limit, -d.T - 0.2, 1, 0, 2), 3, cy=vc)),
                 ctx.table)
    kit.boolean(well, [solid("_wcav", seat.map(rbox(wu - wall, wv - wall, 1, [(0, -limit + wall), (0, -d.T + 5)], 3,
                                                    cy=vc)), ctx.table)])
    finish(well, "housing_black", seat=n)
    well["gt_label"] = f"Rise well: encloses the stowed screen, seat {n}"


# ---------------------------------------------------------------- slide

def build_slide(ctx: Ctx, seat: Seat):
    d = ctx.d
    sl = ctx.spec["seats"]["variants"]["slide"]
    n = seat.id
    fw, fh, ft = sl["front"]
    bw, bd, bh = sl["box"]
    reveal = 1.5
    origin, ax, ay, half = apron_frames(ctx)[seat.side]
    s_c = (Vector(seat.at) - Vector(origin)).dot(Vector(ax))
    ctx.apron_gaps.setdefault(seat.side, []).append((s_c - fw / 2 - reveal, s_c + fw / 2 + reveal))
    z0, z1 = d.z_under - d.apron_h, d.z_under
    fz0, fz1 = z1 - reveal - fh, z1 - reveal
    apron_frame = frame_matrix((origin[0], origin[1], (z0 + z1) / 2), ax, ay, (0, 0, 1))
    fm = rbox(fw / 2, ft / 2, 1.0, apron_profile(ctx, fz0, fz1), 3, cx=s_c, cy=-d.apron_t / 2 + ft / 2)
    front = solid(f"slide_front_{n}", (kit.place(fm[0], origin, ax, ay), fm[1]), ctx.table)
    finish(front, "walnut", frame=apron_frame, seed=mat.seed(apron_seed_name(seat.side)), seat=n)

    vf0 = d.apron_out                              # the front's outer face
    vf1 = vf0 + ft
    wf0, wf1 = fz0 - d.z_top, fz1 - d.z_top
    wb0, wb1 = fz1 - d.z_top - bh, fz1 - d.z_top    # the box hangs from the top of the front
    vb1 = vf0 + bd
    floor = 6.0
    wall = 10.0
    box_o = rbox(bw / 2, (vb1 - vf1 - 0.05) / 2, 1.5, prof_round(wb0, wb1, 1.0, 0.8, 2), 3, cy=(vf1 + 0.05 + vb1) / 2)
    box_i = rbox(bw / 2 - wall, (vb1 - wall - vf1 + 10) / 2, 1.0, [(0, wb0 + floor), (0, wb1 + 5)], 3,
                 cy=(vb1 - wall + vf1 - 10) / 2)
    box = solid(f"slide_box_{n}", seat.map(box_o), ctx.table)
    kit.boolean(box, [solid("_cav", seat.map(box_i), ctx.table)])
    kit.bevel(box, 0.6, 2, 40)
    finish(box, "walnut", frame=seat.matrix(0, (vf1 + vb1) / 2, (wb0 + wb1) / 2), seat=n)

    fi = 0.3
    felt_o = rbox(bw / 2 - wall - fi, (vb1 - wall - fi - vf1 - 0.3) / 2, 0.8, [(0, wb0 + floor), (0, wb1 - 14)], 3,
                  cy=(vb1 - wall - fi + vf1 + 0.3) / 2)
    felt_i = rbox(bw / 2 - wall - fi - 1.5, (vb1 - wall - fi - 1.5 - vf1 + 10) / 2, 0.5,
                  [(0, wb0 + floor + 1.5), (0, wb1 + 5)], 3, cy=(vb1 - wall - fi - 1.5 + vf1 - 10) / 2)
    felt = solid(f"slide_felt_{n}", seat.map(felt_o), ctx.table)
    kit.boolean(felt, [solid("_fcav", seat.map(felt_i), ctx.table)])
    kit.bevel(felt, 0.3, 2, 40)
    finish(felt, "felt", seat=n)

    pw = sl["pull"]["width"]
    p_top = min(wf0 + 19, wb0 - 0.4)
    pull_poly = [(vf1 + 0.05, p_top), (vf1 + 1.6, p_top), (vf1 + 1.6, wf0 - 8), (vf0 + 6, wf0 - 8),
                 (vf0 + 6, wf0 - 6.5), (vf1 + 0.05, wf0 - 6.5)]
    pull = solid(f"slide_pull_{n}", seat.map(_uv_prism(pull_poly, -pw / 2, pw / 2)), ctx.table)
    kit.bevel(pull, 0.4, 2, 40)
    finish(pull, "bronze", seat=n, uv=False)

    # the slate lies on the felt, its near edge 3 mm behind the front
    slate = ctx.spec["seats"]["displays"]["slate"]
    gu, gv = slate["glass"]
    thick = slate["thickness"]
    w_bed = wb0 + floor + 1.5 + 0.1
    v_near = vf1 + 3
    v_mid = v_near + gv / 2
    w_glass = w_bed + thick

    def xform(p):
        return seat.pt(p[0], v_mid + p[1], w_glass + p[2])
    parts, ghx, ghy = _screen(ctx, seat, "slate", xform, "slide")
    body = solid(f"slide_slate_{n}", seat.map(rbox(gu / 2, gv / 2, 4.0, prof_round(w_bed, w_glass - 1.5 - 0.3, 0.8, 0.4, 2),
                                                   4, cy=v_mid)), ctx.table)
    finish(body, "housing_black", seat=n)
    body["gt_label"] = f"13.3-inch slate, seat {n}"
    # the tilting cradle: a U round the slate's sides and far edge, hinged at the near edge
    co = rbox(gu / 2 + 4, (gv + 4) / 2, 2, prof_round(w_bed, w_bed + 6, 0.5, 0.5, 2), 3, cy=v_near + (gv + 4) / 2)
    ci = rbox(gu / 2 + 0.5, (gv + 5.5) / 2, 1, [(0, w_bed - 1), (0, w_bed + 7)], 3, cy=v_near - 5 + (gv + 5.5) / 2)
    cradle = solid(f"slide_cradle_{n}", seat.map(co), ctx.table)
    kit.boolean(cradle, [solid("_ccav", seat.map(ci), ctx.table)])
    finish(cradle, "housing_black", seat=n)
    cradle["gt_label"] = f"Tilting cradle, seat {n}"
    pivots = []
    for k, s in enumerate((-1, 1)):
        bv, bf = cyl_x(2.5, -5, 5, 0.3, 16)
        pv = solid(f"slide_cradle_hinge_{n}_{k + 1}",
                   seat.map(([(x + s * (gu / 2 + 2), y + v_near, z + w_bed + 2.6) for x, y, z in bv], bf)), ctx.table)
        finish(pv, "bronze", seat=n, part="slide_cradle_hinge", uv=False)
        pv["gt_label"] = "Cradle friction hinge"
        pivots.append(pv)

    # full-extension runners on hanging walnut cleats
    rw0, rw1 = wb0 + 6, wb1 - 6
    runners = {"inner": (bw / 2 + 0.05, bw / 2 + 2.5, vf1 + 2, vb1 - 14),
               "middle": (bw / 2 + 2.8, bw / 2 + 5.8, vf1 + 6, vb1 - 10),
               "fixed": (bw / 2 + 6.1, bw / 2 + 9.0, vf1 + 16, vb1)}
    made = {}
    for key, (a, b, c, e) in runners.items():
        made[key] = []
        for k, s in enumerate((-1, 1)):
            u0, u1 = sorted((s * a, s * b))
            ob = solid(f"slide_runner_{key}_{n}_{k + 1}", seat.map(rbox((u1 - u0) / 2, (e - c) / 2, 0.3,
                                                                     prof_round(rw0, rw1, 0.4, 0.4, 2), 2,
                                                                     cx=(u0 + u1) / 2, cy=(c + e) / 2)), ctx.table)
            finish(ob, "steel", seat=n, part=f"slide_runner_{key}", uv=False)
            ob["gt_label"] = f"Over-travel drawer runner ({key} member)"
            made[key].append(ob)
        for k, s in enumerate((-1, 1)):
            if key != "fixed":
                continue
            u0, u1 = sorted((s * (bw / 2 + 9.05), s * (bw / 2 + 29)))
            cleat = solid(f"slide_cleat_{n}_{k + 1}", seat.map(rbox((u1 - u0) / 2, (vb1 + 6 - (d.apron_out + d.apron_t + 0.5)) / 2,
                                                                  1.0, prof_round(wb0, -d.T, 1.0, 0, 2), 3, cx=(u0 + u1) / 2,
                                                                  cy=(vb1 + 6 + d.apron_out + d.apron_t + 0.5) / 2)),
                          ctx.table)
            finish(cleat, "walnut", frame=frame_matrix(seat.pt((u0 + u1) / 2, 0, wb0), tuple(seat.IN), tuple(-seat.U), (0, 0, 1)),
                   seat=n, part="slide_cleat")

    slide = kit.empty(f"slide_motion_{n}", ctx.table, seat.matrix(0, vf0, wb0))
    mid = kit.empty(f"slide_middle_{n}", ctx.table, seat.matrix(0, vf0, wb0))
    tilt = kit.empty(f"slide_tilt_{n}", ctx.table, seat.matrix(0, v_near, w_bed))
    kit.parent(tilt, slide)
    for ob in [front, box, felt, pull] + made["inner"]:
        kit.parent(ob, slide)
    for ob in made["middle"]:
        kit.parent(ob, mid)
    for ob in [body, cradle, parts["glass"], parts["frit"], parts["screen"]] + pivots:
        kit.parent(ob, tilt)

    travel = sl["travel"] * MM
    tilt_a = math.radians(sl["tilt_deg"])
    rest = Vector(seat.pt(0, vf0, wb0)) * MM
    out_dir = -seat.IN

    def go(t):
        return {"location": rest + out_dir * travel * motion.ease(motion.span(t, 0, 0.7))}

    def go_half(t):
        return {"location": rest + out_dir * travel * 0.5 * motion.ease(motion.span(t, 0, 0.7))}

    def lean(t):
        return {"rotation_euler": Euler((tilt_a * motion.ease(motion.span(t, 0.7, 1.0)), 0, seat.yaw))}
    motion.animate(slide, "seat", go)
    motion.animate(mid, "seat", go_half)
    motion.animate(tilt, "seat", lean)


BUILDERS = {"fold": build_fold, "rise": build_rise, "slide": build_slide}
