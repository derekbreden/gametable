"""Will the table wobble? Mass, stiffness, sway frequency, tipping, wood movement, rocking, and
the Turn slab, all from spec/table.json.

    python3 sims/structure_check.py          # prints the numbers docs/structure.md quotes
    python3 sims/structure_check.py --figs   # also writes docs/figures/structure-*.svg

Units: mm, N, kg, s. Every model is a hand formula, named where it is used. ASSUMED marks a
value that is in neither the spec nor a cited source.
"""
import math
import sys

from structure_lib import (SPEC, G, CENTERS, SEATS, WALNUT_RHO, WALNUT_E, WALNUT_G, WALNUT_MOR,
                           WALNUT_CT, WALNUT_CR, STEEL_RHO, STEEL_E, STEEL_G, GLASS_RHO, GLASS_E,
                           BRONZE_RHO, rect_tube, rect_j, hbars, Card, INK, MUTED, FAINT, RED,
                           GREEN, PALETTE)

T = SPEC["table"]
L, W, H = T["length"], T["width"], T["height"]
TOP = T["top"]
TT = TOP["thickness"]
LEG = T["legs"]
AP = T["apron"]
SF = T["steel_frame"]
C = SPEC["center"]
SV = SPEC["seats"]["variants"]
DISP = SPEC["seats"]["displays"]

# ------------------------------------------------------------------ geometry derived from the spec
underside = H - TT                                    # 705
leg_cx = L / 2 - LEG["inset_from_top_edge"] - LEG["section_top"] / 2   # leg center, x
leg_cy = W / 2 - LEG["inset_from_top_edge"] - LEG["section_top"] / 2   # leg center, y
foot_x = L / 2 - LEG["inset_from_top_edge"] - LEG["section_floor"] / 2  # outer faces are plumb
foot_y = W / 2 - LEG["inset_from_top_edge"] - LEG["section_floor"] / 2
tube_b, tube_h = SF["tube"]                           # 40 wide, 80 deep
tube_t = SF["wall"]
ring_in_x, ring_in_y = SF["ring_inner"]
ring_cl_x = ring_in_x + tube_b                        # centerline lengths 1294 x 764
ring_cl_y = ring_in_y + tube_b
ring_out = (ring_in_x / 2 + tube_b, ring_in_y / 2 + tube_b)   # outer corner (667, 402)
joint_z = underside - tube_h / 2                       # height of the ring's centroid
leg_wood_len = underside - (LEG["sabot_height"] + LEG["floor_gap"])
apron_long = L - 2 * LEG["inset_from_top_edge"] - 2 * LEG["section_top"]
apron_short = W - 2 * LEG["inset_from_top_edge"] - 2 * LEG["section_top"]
end_rail_w = (L - C["glass"]["size"][0]) / 2          # 344
opening_y = TOP["opening"]["width"]

A_T, I_T, I_TW, J_T = rect_tube(tube_b, tube_h, tube_t)   # 40x80x3
EI_T = STEEL_E * I_T
GJ_T = STEEL_G * J_T

# ASSUMED steel sizes the spec leaves open.
CORE_DRAWN = (50, 50, 4)      # a leg core that fits a 98 mm leg with 24 mm of wood around it
CORE_REC = (60, 60, 5)
CORE_LEN = leg_wood_len - 40  # stops short of the sabot
outrigger_len = math.hypot(leg_cx - ring_out[0], leg_cy - ring_out[1])
outrigger_ang = math.atan2(leg_cy - ring_out[1], leg_cx - ring_out[0])
# ASSUMED moisture swing: heated winter ~5 % EMC (Purdue FNR-163 gives 4.5 % at 20 % RH),
# humid summer ~10 %. https://www.extension.purdue.edu/extmedia/FNR/FNR-163.pdf
MC_SWING = 5.0

LINES = []


def out(s=""):
    LINES.append(s)


def kg(v):
    return "%.1f" % v


# ------------------------------------------------------------------ 1. mass
def mass_parts(center, seat):
    p = []
    stile = L * TOP["stile_width"] * TT * WALNUT_RHO
    p.append(("wood", "stiles (2)", 2 * stile))
    p.append(("wood", "end rails (2)", 2 * end_rail_w * opening_y * TT * WALNUT_RHO))
    # Leg: full section for 110 mm, then the two inner faces taper to the floor section.
    taper_len = leg_wood_len - 110
    s0, s1 = LEG["section_top"], LEG["section_floor"]
    taper_vol = taper_len * s0 * (s0 + s1) / 2          # one side tapers: s0 x mean(s0, s1)
    taper_vol = taper_len * ((s0 + s1) / 2) ** 2        # both inner faces taper
    leg_vol = 110 * s0 ** 2 + taper_vol + LEG["through_tenon"]["size"] ** 2 * TT
    core_hole = (CORE_DRAWN[0] + 2) ** 2 * CORE_LEN
    p.append(("wood", "legs (4)", 4 * (leg_vol - core_hole) * WALNUT_RHO))
    aprons = 2 * (apron_long + apron_short) * AP["height"] * AP["thickness"] * WALNUT_RHO
    if seat == "slide":
        f = SV["slide"]["front"]
        aprons -= 6 * f[0] * f[1] * AP["thickness"] * WALNUT_RHO
    p.append(("wood", "aprons (4)", aprons))

    ring = A_T * (2 * ring_cl_x + 2 * ring_cl_y) * STEEL_RHO
    p.append(("steel", "ring 40x80x3", ring))
    p.append(("steel", "corner brackets (4)", 4 * 2 * outrigger_len * A_T * STEEL_RHO))
    a_core = rect_tube(*CORE_REC)[0]
    p.append(("steel", "leg cores 60x60x5 (4)", 4 * a_core * CORE_LEN * STEEL_RHO))
    p.append(("steel", "plates, bolts, levelers", 8.0))                       # ASSUMED

    gx, gy = C["glass"]["size"]
    glass = gx * gy * C["glass"]["thickness"] * GLASS_RHO
    p.append(("glass", "cover glass 6 mm", glass))
    # LG OLED55C5PUA without stand, 14.1 kg (LG spec, via displayspecifications.com)
    p.append(("display", "55-in OLED", 14.1))
    bronze_trim = 2 * (gx + gy) * TOP["trim"]["width"] * 10 * BRONZE_RHO        # ASSUMED 10 deep
    p.append(("bronze", "trim, sabots, pulls", bronze_trim + 4 * 0.45 + 0.5))

    if center == "leaf":
        lv = C["variants"]["leaf"]["leaves"]
        p.append(("wood", "leaves (3)", lv["count"] * lv["size"][0] * lv["size"][1] * lv["size"][2] * WALNUT_RHO))
        p.append(("steel", "glass seat + display tray", 2 * (gx + gy) * 1.36e-3 + 9.0))  # ASSUMED angle + 1.5 mm tray
        p.append(("bronze", "leaf ledge", 2 * (gx + gy) * 10 * 3 * BRONZE_RHO))
    else:
        p += [(k, n, m) for k, n, m in turn_slab()[0]]
        p.append(("mechanism", "trunnions, bearings, latches", 4.0))           # ASSUMED

    per_seat = {
        # (mechanism kg, display kg, wood kg) per seat, ASSUMED from parts in docs/hardware.md
        "fold": (0.3, 0.6, 0.0),
        "rise": (1.2, 0.6, 0.1),
        "slide": (0.7, 1.0, 1.3),
    }[seat]
    p.append(("mechanism", "seat mechanisms (6)", 6 * per_seat[0]))
    p.append(("display", "seat screens (6)", 6 * per_seat[1]))
    if per_seat[2]:
        p.append(("wood", "drawer boxes / caps (6)", 6 * per_seat[2]))
    p.append(("electronics", "computers, audio, wiring", 6.0))                  # ASSUMED
    p.append(("electronics", "battery 1 kWh LiFePO4", 11.3))                    # Anker SOLIX C1000 Gen 2
    return p


def turn_slab():
    """Parts of the Turn slab with their height above the axle (dining face up)."""
    tv = C["variants"]["turn"]
    cx, cy, cz = tv["cassette"]
    face_t = tv["dining_face"]["panel"]
    gt = C["glass"]["thickness"]
    parts = [
        # name, kg, z of its center above the axle (axle at the cassette's mid-depth)
        ("walnut face (veneer on core)", cx * cy * face_t * WALNUT_RHO, cz / 2 - face_t / 2),
        ("cover glass", cx * cy * gt * GLASS_RHO, -cz / 2 + gt / 2),
        ("OLED", 14.1, -cz / 2 + gt + 2 + 23),          # panel + back, ASSUMED center 25 mm below glass
        ("cassette frame", 8.0, 0.0),                    # ASSUMED aluminium perimeter + cross ribs
    ]
    m = sum(p[1] for p in parts)
    zc = sum(p[1] * p[2] for p in parts) / m
    rows = [("wood" if "walnut" in n else "glass" if "glass" in n else "display" if "OLED" in n else "steel",
             "slab: " + n, k) for n, k, _ in parts]
    rows = [r for r in rows if r[1] != "slab: OLED" and r[1] != "slab: cover glass"]   # counted above
    return rows, m, zc, parts


# ------------------------------------------------------------------ 2. sway
def leg_column_compliance(core):
    """Leg as a column pinned at the leveler and held by the joint at the top. The core carries the
    bending; the wood sleeve is not bonded to it (see wood movement), so it is ignored."""
    _, i, _, _ = rect_tube(*core)
    h = joint_z - 10
    return h, h ** 3 / (3 * STEEL_E * i)


def corner_joint(case, direction):
    """Rotational stiffness at a leg top, N mm/rad, for sway along 'x' or 'y'."""
    a = outrigger_ang
    L_o = outrigger_len
    # Ring member that bends when every corner turns the same way: antisymmetric, 6EI/L.
    ring_len = ring_cl_x if direction == "x" else ring_cl_y
    k_ring = 6 * EI_T / ring_len
    if case == "drawn":
        # One straight 40x80 tube from the ring corner to the leg: part bending, part torsion.
        cb, ct = (math.cos(a), math.sin(a)) if direction == "x" else (math.sin(a), math.cos(a))
        c_out = cb ** 2 * L_o / EI_T + ct ** 2 * L_o / GJ_T
        k = 1 / (c_out + 1 / k_ring)
    elif case in ("rec", "rec_perim"):
        # Triangulated corner bracket: two 40x80 legs + 8 mm gusset, the moment carried in bending.
        k_br = 2 * EI_T / L_o
        k = 1 / (1 / k_br + 1 / k_ring)
        if case == "rec_perim":
            # A 30x60x3 steel tube behind each whole apron, welded to the cores: a portal frame.
            _, i_p, _, _ = rect_tube(30, 60, 3)
            span = 2 * leg_cx if direction == "x" else 2 * leg_cy
            k += 6 * STEEL_E * i_p / span
    return k


def sway(case, core, mass):
    h, c_col = leg_column_compliance(core)
    res = {}
    for d in ("x", "y"):
        kj = corner_joint(case, d)
        k_leg = 1 / (c_col + h ** 2 / kj)
        res[d] = (4 * k_leg, kj)
    k = min(res["x"][0], res["y"][0])
    f = math.sqrt(k * 1000 / mass) / (2 * math.pi)
    return res, k, f


def ordinary_table():
    """A good solid four-leg dining table for comparison, ASSUMED: 1830 x 1000 x 30 mm walnut top,
    75 mm square legs inset 50 mm, 100 x 22 mm aprons, glued mortise and tenon joints."""
    top = 1830 * 1000 * 30 * WALNUT_RHO
    legs = 4 * 75 ** 2 * 720 * WALNUT_RHO
    aprons = 2 * (1580 + 750) * 100 * 22 * WALNUT_RHO
    mass = top + legs + aprons
    k_mt = 10e6   # N mm/rad per apron joint, ASSUMED: glued 100 mm deep mortise and tenon
    h = 720 - 50
    ei_leg = WALNUT_E * 75 ** 4 / 12
    k_leg = 1 / (h ** 3 / (3 * ei_leg) + h ** 2 / k_mt)
    k = 4 * k_leg
    eff = top + aprons + 0.25 * legs
    f = math.sqrt(k * 1000 / eff) / (2 * math.pi)
    # Edge load at mid-length: apron + a 300 mm strip of top, simply supported between legs.
    ei_edge = WALNUT_E * (22 * 100 ** 3 / 12 + 300 * 30 ** 3 / 12)
    span = 1830 - 2 * 50 - 75
    return dict(mass=mass, k=k, f=f, ei_edge=ei_edge, span=span, k_joint=k_mt)


# ------------------------------------------------------------------ 3. plates and beams
def ss_point(P, span, ei):
    return P * span ** 3 / (48 * ei)


def glass_center_load(P, a_long, b_short, t, r0=25.0, nu=0.22):
    """Roark, simply supported rectangular plate, load on a small central circle: deflection and
    stress coefficients (Roark's Formulas, 7th ed., table 11.4 case 1b)."""
    ratios = [1.0, 1.2, 1.4, 1.6, 1.8, 2.0]
    alpha = [0.1267, 0.1478, 0.1621, 0.1715, 0.1770, 0.1805]
    beta = [0.435, 0.650, 0.789, 0.875, 0.927, 0.958]
    r = a_long / b_short

    def interp(tab):
        for i in range(len(ratios) - 1):
            if ratios[i] <= r <= ratios[i + 1]:
                f = (r - ratios[i]) / (ratios[i + 1] - ratios[i])
                return tab[i] + f * (tab[i + 1] - tab[i])
        return tab[-1]

    y = interp(alpha) * P * b_short ** 2 / (GLASS_E * t ** 3)
    sig = 3 * P / (2 * math.pi * t ** 2) * ((1 + nu) * math.log(2 * b_short / (math.pi * r0)) + interp(beta))
    return y, sig


def main(figs):
    out("# structure_check.py output")
    # ---- mass
    totals = {}
    out("\n## Mass by part (kg)")
    for cen in CENTERS:
        for seat in SEATS:
            parts = mass_parts(cen, seat)
            totals[(cen, seat)] = parts
        parts = totals[(cen, "fold")]
        out("\n### center=%s (seat=fold)" % cen)
        for k, n, m in parts:
            out("| %s | %s | %s |" % (k, n, kg(m)))
        out("| | **total** | **%s** |" % kg(sum(m for _, _, m in parts)))
    out("\n## Totals per combination (kg), load per foot (N)")
    mass_tot = {}
    for (cen, seat), parts in totals.items():
        m = sum(x[2] for x in parts)
        mass_tot[(cen, seat)] = m
        out("| %s-%s | %.0f kg | %.0f N per foot |" % (cen, seat, m, m * G / 4))
    m_min, m_max = min(mass_tot.values()), max(mass_tot.values())

    # Floor pressure: a leveler pad 50 mm across (ASSUMED) vs a chair glide 25 mm across carrying
    # a 100 kg sitter on an 8 kg chair.
    foot_n = m_max * G / 4
    p_foot = foot_n / (math.pi * 25 ** 2)
    p_chair = (108 * G / 4) / (math.pi * 12.5 ** 2)
    out("\nfoot pressure %.2f MPa (50 mm pad) vs chair glide %.2f MPa" % (p_foot, p_chair))

    # ---- sway
    out("\n## Sway (side shove at the top)")
    out("ring tube A=%.0f mm2 I=%.3g mm4 J=%.3g mm4; outrigger %.0f mm at %.0f deg"
        % (A_T, I_T, J_T, outrigger_len, math.degrees(outrigger_ang)))
    parts = totals[("leaf", "fold")]
    legs_m = sum(m for k, n, m in parts if n.startswith("legs") or n.startswith("leg cores"))
    m_eff = m_min - 0.75 * legs_m - 11.3 * 0     # legs move less than the top
    F = 100.0   # N, ASSUMED: a firm hand push or a hip bump when someone stands up
    cases = [
        ("As drawn: one diagonal outrigger, 50x50x4 core", "drawn", CORE_DRAWN),
        ("Recommended: braced corner, 60x60x5 core", "rec", CORE_REC),
        ("Recommended + steel inside whole aprons", "rec_perim", CORE_REC),
    ]
    sway_rows = []
    for label, case, core in cases:
        res, k, f = sway(case, core, m_eff)
        out("| %s | kx %.0f N/mm, ky %.0f N/mm | joint %.0f / %.0f kN m/rad | %.3f mm at 100 N | %.1f Hz |"
            % (label, res["x"][0], res["y"][0], res["x"][1] / 1e6, res["y"][1] / 1e6, F / k, f))
        sway_rows.append((label, F / k, f, k))
    ot = ordinary_table()
    out("| Ordinary good table | k %.0f N/mm | joint %.0f kN m/rad | %.3f mm at 100 N | %.1f Hz | mass %.0f kg |"
        % (ot["k"], ot["k_joint"] / 1e6, F / ot["k"], ot["f"], ot["mass"]))
    sway_rows.append(("Ordinary good walnut table", F / ot["k"], ot["f"], ot["k"]))
    out("effective sway mass %.0f kg" % m_eff)

    # Bolted leg flange: moment per leg under a 300 N shove vs bolt preload.
    M_leg = 300 / 4 * (joint_z - 10)
    t_bolt = M_leg / (2 * 80)
    out("leg flange: %.0f N m per leg at 300 N; bolt tension from moment %.0f N vs M10 8.8 preload ~25 kN"
        % (M_leg / 1000, t_bolt))

    # Sliding and tipping
    for cen in CENTERS:
        m = mass_tot[(cen, "fold")]
        Wt = m * G
        f_slide = 0.3 * Wt     # ASSUMED friction, leveler pad on a plank floor
        f_tip_side = Wt * foot_y / H
        P_edge = Wt * foot_y / (W / 2 - foot_y)
        out("%s: slides at %.0f N, tips sideways at %.0f N (push at top height); a downward load on the long edge must exceed %.0f N (%.0f kg) to lift the far feet"
            % (cen, f_slide, f_tip_side, P_edge, P_edge / G))
        corner_over = math.hypot(L / 2 - TOP["plan_corner_radius"] * 0.3 - foot_x, 0)
        P_end = Wt * foot_x / (L / 2 - foot_x)
        out("   end edge: %.0f kg" % (P_end / G))

    # ---- vertical deflection
    out("\n## Vertical deflection")
    span_long = 2 * leg_cx
    ei_stile = WALNUT_E * TOP["stile_width"] * TT ** 3 / 12
    ei_apron = WALNUT_E * AP["thickness"] * AP["height"] ** 3 / 12
    defl = {}
    for P, what in ((400.0, "push up to stand (400 N)"), (981.0, "100 kg person sits on the edge")):
        d_long = ss_point(P, span_long, ei_stile + ei_apron)
        d_long_slide = ss_point(P, span_long, ei_stile)
        d_open = 1 / (1 / ss_point(P, ring_cl_x, EI_T) + 1 / ss_point(P, span_long, ei_stile))
        ei_er = WALNUT_E * end_rail_w * TT ** 3 / 12
        d_end = ss_point(P, opening_y, ei_er)
        d_ord = ss_point(P, ot["span"], ot["ei_edge"])
        defl[P] = dict(long=d_long, long_slide=d_long_slide, opening=d_open, end=d_end, ordinary=d_ord)
        out("| %s | long edge %.2f (Slide %.2f) | opening edge %.2f | end edge %.2f | ordinary table %.2f mm |"
            % (what, d_long, d_long_slide, d_open, d_end, d_ord))
    out("(simply supported between legs: an upper bound; the steel-held leg tops make it stiffer)")

    # Leaves
    lv = C["variants"]["leaf"]["leaves"]
    bl, sl, tl = lv["size"]
    ei_leaf = WALNUT_E * bl * tl ** 3 / 12
    gap_below = C["variants"]["leaf"]["ledge"]["thickness"]
    for P in (300.0, 981.0):
        d = ss_point(P, sl, ei_leaf)
        s = (P * sl / 4) / (bl * tl ** 2 / 6)
        out("leaf: %.0f N at its middle -> %.2f mm sag (gap to glass %.0f mm), %.1f MPa vs MOR %.0f"
            % (P, d, gap_below, s, WALNUT_MOR))
    leaf_sag = ss_point(981.0, sl, ei_leaf)

    # Glass
    gx, gy = C["glass"]["size"]
    out("\n## Center glass, simply supported on its edges, load on a 50 mm patch")
    glass_rows = {}
    for t in (6, 8, 10):
        for P in (200.0, 981.0):
            y, s = glass_center_load(P, gx, gy, t)
            glass_rows[(t, P)] = (y, s)
            out("| %d mm | %.0f N | %.2f mm | %.0f MPa |" % (t, P, y, s))
    for t in (6, 10):
        th = math.asin(math.sin(math.radians(60)) / 1.5)
        out("parallax at 60 deg: %d mm glass %.1f mm, plus %.1f mm per mm of air gap"
            % (t, t * math.tan(th), math.tan(math.radians(60))))

    # ---- Turn slab
    out("\n## Turn slab")
    tv = C["variants"]["turn"]
    cx, cy, cz = tv["cassette"]
    _, m_slab, zc, sparts = turn_slab()
    for n, m, z in sparts:
        out("| %s | %.1f kg | z %.0f mm from axle |" % (n, m, z))
    out("slab %.1f kg, CG %.1f mm from the axle (toward %s)" % (m_slab, abs(zc), "screen" if zc < 0 else "walnut"))
    T_unbal = m_slab * G * abs(zc) / 1000
    I_rot = m_slab * ((cy ** 2 + cz ** 2) / 12 + zc ** 2) / 1e6
    out("unbalance torque at 90 deg %.1f N m; hand force at the edge %.0f N; rotational inertia %.2f kg m2"
        % (T_unbal, T_unbal / (cy / 2 / 1000), I_rot))
    # Sitting on the slab's edge, latched.
    P = 981.0
    M_sit = P * cy / 2 / 1000
    pin_r = 250.0     # ASSUMED latch pin 250 mm off the axle, one each side of it at each end
    out("person on the slab's long edge: %.0f N m about the axle; pins at %.0f mm off the axle, two per end: %.0f N each"
        % (M_sit, pin_r, M_sit * 1000 / pin_r / 4 * 2))
    out("trunnion load each: %.0f N (slab + person)" % ((m_slab * G + P) / 2))
    # Clearance of the corner as it passes the stile face.
    r_e = tv["edge_radius"]
    far = math.hypot(cy / 2 - r_e, cz / 2 - r_e) + r_e
    half_open = opening_y / 2
    out("corner reach %.2f mm vs opening half-width %.1f: clearance %.2f mm as it passes (spec swept_radius %s)"
        % (far, half_open, half_open - far, tv["swept_radius"]))
    turn_clear = half_open - far
    # Damping
    shove = 30.0
    T_shove = shove * cy / 2 / 1000 + T_unbal
    c_need = T_shove / 1.0
    out("a 30 N shove at the edge: %.1f N m; to keep it under 1 rad/s (a half turn in 3 s) the damper needs %.0f N m s/rad"
        % (T_shove, c_need))
    out("kinetic energy at 1 rad/s %.2f J; undamped from a 30 N shove over 45 deg: %.2f rad/s"
        % (0.5 * I_rot, math.sqrt(2 * T_shove * math.pi / 4 / I_rot)))

    # ---- warp and rocking
    out("\n## Warp and rocking")
    j_stile = rect_j(TOP["stile_width"], TT)
    j_er = rect_j(end_rail_w, TT)
    C_ring = GJ_T * (2 * ring_cl_x + 2 * ring_cl_y)
    C_wood = WALNUT_G * (2 * j_stile * L + 2 * j_er * opening_y)
    a_f, b_f = 2 * foot_x, 2 * foot_y
    k_w_open = (C_ring + C_wood) / (a_f * b_f) ** 2
    C_cross = GJ_T * ring_cl_y   # one removable cross member at mid-length (Leaf only)
    k_w_cross = (C_ring + C_wood + C_cross) / (a_f * b_f) ** 2
    for cen in CENTERS:
        Wt = mass_tot[(cen, "fold")] * G
        kw = k_w_open
        d_rock = Wt / 4 / kw
        out("%s: warp stiffness %.0f N/mm at a foot; feet stay loaded on a floor out of plane by up to %.1f mm"
            % (cen, kw, d_rock))
    out("Leaf with one cross member: %.0f N/mm (+%.0f %%)" % (k_w_cross, 100 * (k_w_cross / k_w_open - 1)))
    # Vertical bounce of a long side: stile + apron spanning the legs, carrying half of everything
    # above the legs (beam formula f1 = pi / (2 L^2) sqrt(EI / mu)).
    legs_m = sum(m for k, n, m in totals[("leaf", "fold")] if n.startswith("leg"))
    mu = (m_min - legs_m) / 2 / (2 * leg_cx / 1000)
    ei_si = WALNUT_E * (TOP["stile_width"] * TT ** 3 + AP["thickness"] * AP["height"] ** 3) / 12 * 1e-6
    f_bounce = math.pi / (2 * (2 * leg_cx / 1000) ** 2) * math.sqrt(ei_si / mu)
    out("vertical bounce of a long side: about %.0f Hz" % f_bounce)
    # Floor: ASSUMED 3/16 in over 10 ft flatness, scaled to the foot rectangle's diagonal.
    diag = math.hypot(a_f, b_f)
    floor_dev = 4.8 * diag / 3048
    out("floor out of plane across the feet, typical floating-floor tolerance: up to %.1f mm" % floor_dev)

    # ---- wood movement
    out("\n## Seasonal movement for a %.0f %% MC swing (flat-sawn / quarter-sawn)" % MC_SWING)
    mv = {}
    items = [
        ("stile width 330 (opening edge to outer edge)", TOP["stile_width"]),
        ("stile, opening edge to leg tenon", leg_cy - opening_y / 2),
        ("end rail across its grain 344", end_rail_w),
        ("leaf width 412", lv["size"][0]),
        ("three leaves together", 3 * lv["size"][0]),
        ("Turn face across 708", cy),
        ("fold lid depth 124", SV["fold"]["lid"][1]),
        ("leg section 130", LEG["section_top"]),
    ]
    for n, d in items:
        mv[n] = (d * WALNUT_CT * MC_SWING, d * WALNUT_CR * MC_SWING)
        out("| %s | %.1f mm | %.1f mm |" % (n, *mv[n]))
    leaf_clear = C["glass"]["size"][0] - 3 * lv["size"][0] - 2 * lv["gap"]
    out("leaf clearance in the opening today: %.0f mm total" % leaf_clear)

    # ---- frequencies of the sway table, for the doc
    print("\n".join(LINES))

    if figs:
        write_figs(totals, mass_tot, sway_rows, defl, glass_rows, mv, leaf_clear, turn_clear)


def write_figs(totals, mass_tot, sway_rows, defl, glass_rows, mv, leaf_clear, turn_clear):
    keys = ["wood", "steel", "glass", "display", "bronze", "mechanism", "electronics"]
    rows = []
    for (cen, seat), parts in sorted(totals.items()):
        d = {}
        for k, n, m in parts:
            d[k] = d.get(k, 0) + m
        rows.append(("%s center, %s seats" % (cen.capitalize(), seat), d))
    hbars("structure-mass.svg", "Mass of the table, by material",
          "Each of the six combinations, kg. A good solid four-leg dining table of this size is about 50 kg.",
          rows, "kg", stacked_keys=keys, label_w=250)

    srows = [(lab, s) for lab, s, f, k in sway_rows]
    hbars("structure-sway.svg", "Sideways movement of the top under a 100 N shove",
          "mm at the top's edge. Lower is stiffer. The ordinary table is a well made solid walnut table with aprons.",
          srows, "mm", fmt="%.2f", label_w=390)
    frows = [(lab, f) for lab, s, f, k in sway_rows]
    hbars("structure-frequency.svg", "First sway frequency",
          "Hz. Below about 9 Hz the steps of someone walking past can set a structure swaying (AISC Design Guide 11).",
          frows, "Hz", fmt="%.1f", threshold=9.0, threshold_label="9 Hz", label_w=390)

    # Wood movement: needed vs available clearances.
    c = Card(1100, 410)
    c.text(24, 36, "Seasonal wood movement against the room the design gives it", 20, weight="600")
    c.text(24, 62, "mm, for a 5 % swing in moisture content (dry winter to humid summer), flat-sawn walnut.", 14, fill=MUTED)
    rows = [
        ("Three leaves in the opening", mv["three leaves together"][0], leaf_clear),
        ("Turn face, solid walnut, in its reveal", mv["Turn face across 708"][0], 2 * C["variants"]["turn"]["reveal_gap"]),
        ("Stile at the wedged leg tenon", mv["stile, opening edge to leg tenon"][0], 0.0),
        ("End rail end face vs stile ends", mv["end rail across its grain 344"][0], 0.0),
    ]
    x0, pw, y = 380, 560, 100
    vmax = 20.0
    c.rect(x0, y - 22, 14, 14, RED)
    c.text(x0 + 20, y - 10, "movement to absorb", 13, fill=MUTED)
    c.rect(x0 + 190, y - 22, 14, 14, GREEN)
    c.text(x0 + 210, y - 10, "clearance drawn", 13, fill=MUTED)
    y += 10
    for lab, need, have in rows:
        c.text(x0 - 12, y + 26, lab, 14, anchor="end")
        c.rect(x0, y, pw * need / vmax, 16, RED)
        c.text(x0 + pw * need / vmax + 6, y + 13, "%.1f" % need, 13)
        c.rect(x0, y + 20, max(pw * have / vmax, 1.5), 16, GREEN)
        c.text(x0 + max(pw * have / vmax, 1.5) + 6, y + 33, "%.1f" % have, 13)
        y += 62
    c.line(x0, 100, x0, y, stroke=MUTED)
    c.text(24, y + 20, "Every red bar longer than its green bar is a joint that will open, jam or split. The fixes are in docs/structure.md.", 13, fill=MUTED)
    c.save("structure-movement.svg")


if __name__ == "__main__":
    main("--figs" in sys.argv)
