"""Will the table wobble? Mass, stiffness, sway frequency, tipping, the leg joint, wood movement,
rocking, and the Turn slab, all from spec/table.json.

    python3 sims/structure_check.py          # prints the numbers docs/structure.md quotes
    python3 sims/structure_check.py --figs   # also writes docs/figures/structure-*.svg

Units: mm, N, kg, s. Every model is a hand formula, named where it is used. ASSUMED marks a
value that is in neither the spec nor a cited source.
"""
import math
import sys

from structure_lib import (SPEC, G, CENTERS, SEATS, WALNUT_RHO, WALNUT_E, WALNUT_G, WALNUT_MOR,
                           WALNUT_CT, WALNUT_CR, STEEL_RHO, STEEL_E, STEEL_G, GLASS_RHO, GLASS_E,
                           BRONZE_RHO, rect_tube, rect_j, hbars, Card, MUTED, RED, GREEN,
                           W_PHONE, T_BODY, T_SMALL, head)

T = SPEC["table"]
L, W, H = T["length"], T["width"], T["height"]
TOP = T["top"]
TT = TOP["thickness"]
LEG = T["legs"]
AP = T["apron"]
SF = T["steel_frame"]
C = SPEC["center"]
GL = C["glass"]
TV = C["variants"]["turn"]
LV = C["variants"]["leaf"]
SV = SPEC["seats"]["variants"]

# ------------------------------------------------------------------ geometry derived from the spec
underside = H - TT                                    # 705
S_TOP, S_FLOOR = LEG["section_top"], LEG["section_floor"]
inset = LEG["inset_from_top_edge"]
leg_cx = L / 2 - inset - S_TOP / 2                    # leg center at the top, x
leg_cy = W / 2 - inset - S_TOP / 2
foot_x = L / 2 - inset - S_FLOOR / 2                  # outer faces are plumb
foot_y = W / 2 - inset - S_FLOOR / 2
leg_bottom = LEG["sabot_height"] + LEG["floor_gap"]   # wood ends where the sabot begins
taper_top = underside - 110                           # the inner faces start to taper here
tube_b, tube_h = SF["tube"]
tube_t = SF["wall"]
ring_in_x, ring_in_y = SF["ring_inner"]
ring_cl_x = ring_in_x + tube_b                        # centerline lengths 1294 x 764
ring_cl_y = ring_in_y + tube_b
ring_out = (ring_in_x / 2 + tube_b, ring_in_y / 2 + tube_b)
joint_z = underside - tube_h / 2                      # height of the ring's centroid
apron_long = L - 2 * inset - 2 * S_TOP
apron_short = W - 2 * inset - 2 * S_TOP
end_rail_w = (L - TOP["opening"]["length"]) / 2       # 344
opening_y = TOP["opening"]["width"]

A_T, I_T, I_TW, J_T = rect_tube(tube_b, tube_h, tube_t)
EI_T = STEEL_E * I_T
GJ_T = STEEL_G * J_T
CORE = tuple(LEG["steel_core"]["section"])
CORE_OFF = LEG["steel_core"]["offset_from_outer_faces"]
CORE_LEN = LEG["steel_core"]["length"]
bracket_len = math.hypot(leg_cx - ring_out[0], leg_cy - ring_out[1])

BORE_CLEAR = 1.0      # ASSUMED radial clearance of the core in its bore
MIN_WALL = 8.0        # ASSUMED least wood between a mortise or the bore and a face
# ASSUMED moisture swing: heated winter ~5 % EMC (Purdue FNR-163 gives 4.5 % at 20 % RH),
# humid summer ~10 %. https://www.extension.purdue.edu/extmedia/FNR/FNR-163.pdf
MC_SWING = 5.0
PLY_C = 0.0002        # ASSUMED in-plane change per % MC of a cross-banded or honeycomb panel

LINES = []


def out(s=""):
    LINES.append(s)


def leg_section(z):
    """Leg side length at height z (both inner faces taper below taper_top)."""
    if z >= taper_top:
        return S_TOP
    f = (taper_top - z) / (taper_top - leg_bottom)
    return S_TOP - (S_TOP - S_FLOOR) * f


# ------------------------------------------------------------------ the leg: core and apron tenons
def leg_fit():
    """Where the core can sit beside the two through-tenons, and how far down it can run."""
    at = LEG["apron_tenons"]
    t_thick = at["size"][0]
    t_far = at["from_adjacent_face"] + t_thick / 2          # tenon's far side from the outer face
    bore = CORE[0] + 2 * BORE_CLEAR
    centred_off = (S_TOP - bore) / 2                        # bore's near side, core centred
    wall_centred = centred_off - t_far
    off = CORE_OFF
    z_end = underside - CORE_LEN                            # the core runs down from the top's underside
    inner_wall = leg_section(z_end) - (off + bore)          # wood left at the core's lowest point
    return dict(t_far=t_far, bore=bore, wall_centred=wall_centred, off=off, z_end=z_end,
                wall_tenon=off - t_far, inner_wall=inner_wall,
                apron_h=AP["height"], tenons_h=2 * at["size"][1])


def column_compliance(core, z_end, off):
    """Lateral compliance of a leg pinned at the floor, load at the joint: integral of x^2/EI.
    Core and wood bend together (forced to the same curve by the snug bore), so their EI add."""
    h = joint_z
    _, i_core, _, _ = rect_tube(*core)
    bore = core[0] + 2 * BORE_CLEAR
    c, n = 0.0, 400
    for k in range(n):
        x = (k + 0.5) * h / n
        s = leg_section(max(x, leg_bottom))
        e = off + bore / 2 - s / 2                          # bore centre from the leg's centre
        ei = WALNUT_E * s ** 4 / 12
        if x >= z_end:
            ei += STEEL_E * i_core - WALNUT_E * (bore ** 4 / 12 + bore ** 2 * e ** 2)
        c += x ** 2 / ei * h / n
    return h, c


def corner_joint(direction):
    """Rotational stiffness at a leg top, N mm/rad: braced corner (two 40x80 tubes + gusset, in
    bending) in series with the ring member that bends when every corner turns the same way (6EI/L)."""
    ring_len = ring_cl_x if direction == "x" else ring_cl_y
    k_ring = 6 * EI_T / ring_len
    k_br = 2 * EI_T / bracket_len
    return 1 / (1 / k_br + 1 / k_ring)


def sway(core, z_end, off, mass):
    h, c_col = column_compliance(core, z_end, off)
    ks = {}
    for d in ("x", "y"):
        kj = corner_joint(d)
        ks[d] = (4 / (c_col + h ** 2 / kj), kj)
    k = min(ks["x"][0], ks["y"][0])
    return ks, k, math.sqrt(k * 1000 / mass) / (2 * math.pi)


def ordinary_table():
    """A good solid four-leg dining table for comparison, ASSUMED: 1830 x 1000 x 30 mm walnut top,
    75 mm square legs inset 50 mm, 100 x 22 mm aprons, glued mortise and tenon joints."""
    top = 1830 * 1000 * 30 * WALNUT_RHO
    legs = 4 * 75 ** 2 * 720 * WALNUT_RHO
    aprons = 2 * (1580 + 750) * 100 * 22 * WALNUT_RHO
    k_mt = 10e6   # N mm/rad per leg, ASSUMED: glued 100 mm deep mortise and tenon
    h = 720 - 50
    k = 4 / (h ** 3 / (3 * WALNUT_E * 75 ** 4 / 12) + h ** 2 / k_mt)
    f = math.sqrt(k * 1000 / (top + aprons + 0.25 * legs)) / (2 * math.pi)
    ei_edge = WALNUT_E * (22 * 100 ** 3 / 12 + 300 * 30 ** 3 / 12)
    return dict(mass=top + legs + aprons, k=k, f=f, ei_edge=ei_edge, span=1830 - 2 * 50 - 75, k_joint=k_mt)


# ------------------------------------------------------------------ mass
def turn_slab():
    """Parts of the Turn slab with their height above the axle (dining face up)."""
    cx, cy, cz = TV["cassette"]
    face_t = TV["dining_face"]["panel"]
    veneer = 6.0
    gx, gy = GL["size"]
    gt = GL["thickness"]
    parts = [
        ("walnut face, 6 mm", cx * cy * veneer * WALNUT_RHO, cz / 2 - veneer / 2),
        ("honeycomb core", cx * cy * 1e-6 * 4.0, cz / 2 - veneer - (face_t - veneer) / 2),  # ASSUMED 4 kg/m2
        ("cover glass", gx * gy * gt * GLASS_RHO, -cz / 2 + gt / 2),
        ("OLED", 14.1, -cz / 2 + gt + 3 + 22),            # ASSUMED panel + back centred 25 mm under glass
        ("cassette frame", 8.0, 0.0),                     # ASSUMED aluminium perimeter + ribs
    ]
    m = sum(p[1] for p in parts)
    zc = sum(p[1] * p[2] for p in parts) / m
    return m, zc, parts


def battery_bay():
    """Check the spec's battery: how many LiFePO4 cells fit its box. Cells ASSUMED: 32700 size,
    32 mm across, 70 mm long, 19.2 Wh, 0.14 kg, lying flat, with 5 mm of case on every side."""
    b = SPEC["power"]["battery"]
    dx, dy, dz = b["box"]
    n = int((dx - 10) // 70) * int((dy - 10) // 32) * int((dz - 10) // 32)
    wh = n * 19.2
    return dict(dims=(dx, dy, dz), cells=n, wh=wh, kg=b["mass_kg"], hours=wh * 0.9 / SPEC["power"]["load_w"])


GUARD = TV["guard"]
TURN_GUARD_T = GUARD["thickness"]
TURN_GUARD_R = TV["long_edge"]["radius"] + GUARD["clearance"] + GUARD["thickness"] / 2


def turn_guard():
    """Coopered walnut half barrel about the axle, from just under the top on one side round to the
    other, with three bronze bands (ASSUMED 25 x 3 mm) and a thin walnut head at each end (ASSUMED
    6 mm). Returns (walnut kg, bronze kg, arc length mm, stave count at the spec's width)."""
    a0 = math.asin((TV["axis_z"] - (underside - 2)) / TURN_GUARD_R)
    arc = TURN_GUARD_R * (math.pi - 2 * a0)
    length = SF["ring_inner"][0] - 4
    staves = arc * length * TURN_GUARD_T * WALNUT_RHO
    heads = 2 * (math.pi * TURN_GUARD_R ** 2 / 2) * 6 * WALNUT_RHO
    bands = 3 * 25 * 3 * (arc + 20) * BRONZE_RHO + 6 * 0.08      # + six bronze lugs
    return staves + heads, bands, arc, arc / GUARD["stave_width"]


def mass_parts(center, seat, fit):
    p = []
    p.append(("wood", "stiles (2)", 2 * L * TOP["stile_width"] * TT * WALNUT_RHO))
    p.append(("wood", "end rails (2)", 2 * end_rail_w * opening_y * TT * WALNUT_RHO))
    core_len = underside - fit["z_end"]
    leg_vol = sum(leg_section(z + 0.5) ** 2 for z in range(int(leg_bottom), int(underside)))
    p.append(("wood", "legs (4)", 4 * (leg_vol - fit["bore"] ** 2 * core_len) * WALNUT_RHO))
    aprons = 2 * (apron_long + apron_short) * AP["height"] * AP["thickness"] * WALNUT_RHO
    if seat == "slide":
        f = SV["slide"]["front"]
        aprons -= 6 * f[0] * f[1] * AP["thickness"] * WALNUT_RHO
    p.append(("wood", "aprons (4)", aprons))

    p.append(("steel", "ring %dx%dx%d" % (tube_b, tube_h, tube_t), A_T * (2 * ring_cl_x + 2 * ring_cl_y) * STEEL_RHO))
    p.append(("steel", "braced corners (4)", 4 * (2 * bracket_len * A_T * STEEL_RHO + 1.0)))
    p.append(("steel", "leg cores %dx%dx%d (4)" % CORE, 4 * rect_tube(*CORE)[0] * core_len * STEEL_RHO))
    p.append(("steel", "flanges, bolts, levelers", 8.0))                       # ASSUMED

    gx, gy = GL["size"]
    p.append(("glass", "cover glass %d mm" % GL["thickness"], gx * gy * GL["thickness"] * GLASS_RHO))
    p.append(("display", "55-in OLED", 14.1))   # LG OLED55C5PUA without stand
    p.append(("bronze", "trim, sabots, pulls", 2 * (gx + gy) * TOP["trim"]["width"] * 10 * BRONZE_RHO + 4 * 0.45 + 0.5))

    if center == "leaf":
        p.append(("wood", "leaves (3), veneer on core", sum(a * b * c for a, b, c in LV["leaves"]["sizes_top"]) * WALNUT_RHO))
        p.append(("steel", "glass seat angle + display tray", 2 * (gx + gy) * 1.36e-3 + 9.0))   # ASSUMED
    else:
        _, _, parts = turn_slab()
        p.append(("wood", "slab face: veneer + honeycomb", parts[0][1] + parts[1][1]))
        p.append(("steel", "slab cassette", 8.0))
        p.append(("mechanism", "trunnions, bearings, latches, damper", 4.0))   # ASSUMED
        gw, gb, _, _ = turn_guard()
        p.append(("wood", "guard: coopered walnut half barrel", gw))
        p.append(("bronze", "guard: three bands and lugs", gb))

    # per seat: mechanism (Fold includes its sprung leather pad), screen, wood (Rise: cap and walnut back)
    per_seat = {"fold": (0.4, 0.6, 0.0), "rise": (1.2, 0.6, 0.2), "slide": (0.7, 1.0, 1.3)}[seat]   # ASSUMED
    p.append(("mechanism", "seat mechanisms (6)", 6 * per_seat[0]))
    p.append(("display", "seat screens (6)", 6 * per_seat[1]))
    if per_seat[2]:
        p.append(("wood", "drawer boxes / caps (6)", 6 * per_seat[2]))
    p.append(("electronics", "computers, audio, wiring", 6.0))                   # ASSUMED
    p.append(("electronics", "battery, %g kWh" % SPEC["power"]["battery"]["capacity_kwh"], battery_bay()["kg"]))
    p.append(("electronics", "inverter", 1.5))                                    # ASSUMED
    return p


# ------------------------------------------------------------------ plates and beams
def ss_point(P, span, ei):
    return P * span ** 3 / (48 * ei)


def glass_center_load(P, a_long, b_short, t, r0=25.0, nu=0.22):
    """Roark, simply supported rectangular plate, load on a small central circle (Roark's
    Formulas, 7th ed., table 11.4 case 1b)."""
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
    R = {}

    # ---- the leg joint
    fit = leg_fit()
    out("\n## Leg: apron through-tenons beside the 60 x 60 x 5 core")
    out("tenon's far side %.0f mm from the outer face; bore %.0f mm" % (fit["t_far"], fit["bore"]))
    out("core centred in the 130 leg: %.0f mm of wood between mortise and bore" % fit["wall_centred"])
    out("core %.0f mm in from both outer faces: %.0f mm of wood beside the tenons; it ends %.0f mm above the floor with %.0f mm of wood on its inner side"
        % (fit["off"], fit["wall_tenon"], fit["z_end"], fit["inner_wall"]))
    out("two stacked tenons %.0f mm of the apron's %.0f mm, shoulders %.0f mm each" % (fit["tenons_h"], fit["apron_h"], (fit["apron_h"] - fit["tenons_h"]) / 2))
    R["fit"] = fit

    # ---- mass
    totals, mass_tot = {}, {}
    out("\n## Mass by part (kg)")
    for cen in CENTERS:
        for seat in SEATS:
            totals[(cen, seat)] = mass_parts(cen, seat, fit)
            mass_tot[(cen, seat)] = sum(x[2] for x in totals[(cen, seat)])
        out("\n### center=%s (seat=fold)" % cen)
        for k, n, m in totals[(cen, "fold")]:
            out("| %s | %s | %.1f |" % (k, n, m))
        out("| | **total** | **%.1f** |" % mass_tot[(cen, "fold")])
    out("\n## Totals per combination")
    for (cen, seat), m in mass_tot.items():
        out("| %s-%s | %.0f kg | %.0f N per foot |" % (cen, seat, m, m * G / 4))
    m_min, m_max = min(mass_tot.values()), max(mass_tot.values())
    out("foot pressure %.2f MPa (50 mm pad, ASSUMED) vs chair glide %.2f MPa (100 kg sitter, 8 kg chair, 25 mm glides)"
        % (m_max * G / 4 / (math.pi * 25 ** 2), 108 * G / 4 / (math.pi * 12.5 ** 2)))

    # ---- sway
    out("\n## Sway (100 N side shove at the top, ASSUMED)")
    legs_m = sum(m for k, n, m in totals[("leaf", "fold")] if n.startswith("leg"))
    m_eff = m_max - 0.75 * legs_m          # the heaviest version sways slowest
    F = 100.0
    ks, k, f = sway(CORE, fit["z_end"], fit["off"], m_eff)
    out("| This table: 60x60x5 core offset %.0f, to %.0f mm above floor | kx %.0f, ky %.0f N/mm | joint %.0f / %.0f kN m/rad | %.3f mm | %.1f Hz |"
        % (fit["off"], fit["z_end"], ks["x"][0], ks["y"][0], ks["x"][1] / 1e6, ks["y"][1] / 1e6, F / k, f))
    ks2, k2, f2 = sway((50, 50, 4), leg_bottom + 40, fit["off"], m_eff)
    out("| alternative: 50x50x4 core, same offset, full length | %.3f mm | %.1f Hz |" % (F / k2, f2))
    ks3, k3, f3 = sway(CORE, underside + 1, fit["off"], m_eff)
    out("| no core at all (wood leg, steel corner) | %.3f mm | %.1f Hz |" % (F / k3, f3))
    ot = ordinary_table()
    out("| ordinary good table | %.0f N/mm | %.3f mm | %.1f Hz | mass %.0f kg |" % (ot["k"], F / ot["k"], ot["f"], ot["mass"]))
    out("effective sway mass %.0f kg" % m_eff)
    R["sway"] = [("This table", F / k, f), ("Ordinary good walnut table", F / ot["k"], ot["f"])]
    M_leg = 300 / 4 * joint_z
    out("leg flange: %.0f N m per leg at 300 N; bolt tension from moment %.0f N vs M10 8.8 preload ~25 kN"
        % (M_leg / 1000, M_leg / (2 * 80)))
    for cen in CENTERS:
        Wt = mass_tot[(cen, "fold")] * G
        out("%s: slides at %.0f N (friction 0.3, ASSUMED), tips sideways at %.0f N; lifting the far feet by pressing a long edge needs %.0f kg"
            % (cen, 0.3 * Wt, Wt * foot_y / H, Wt * foot_y / (W / 2 - foot_y) / G))

    # ---- vertical deflection
    out("\n## Vertical deflection (simply supported between legs: upper bounds)")
    span_long = 2 * leg_cx
    ei_stile = WALNUT_E * TOP["stile_width"] * TT ** 3 / 12
    ei_apron = WALNUT_E * AP["thickness"] * AP["height"] ** 3 / 12
    for P, what in ((400.0, "push up to stand (400 N)"), (981.0, "100 kg person sits on the edge")):
        d_long = ss_point(P, span_long, ei_stile + ei_apron)
        d_slide = ss_point(P, span_long, ei_stile)
        d_open = 1 / (1 / ss_point(P, ring_cl_x, EI_T) + 1 / ss_point(P, span_long, ei_stile))
        d_end = ss_point(P, opening_y, WALNUT_E * end_rail_w * TT ** 3 / 12)
        d_ord = ss_point(P, ot["span"], ot["ei_edge"])
        out("| %s | long edge %.2f (Slide %.2f) | opening edge %.2f | end edge %.2f | ordinary %.2f mm |"
            % (what, d_long, d_slide, d_open, d_end, d_ord))
    legs_all = sum(m for kk, n, m in totals[("leaf", "fold")] if n.startswith("leg"))
    mu = (m_min - legs_all) / 2 / (span_long / 1000)
    ei_si = (ei_stile + ei_apron) * 1e-6
    out("vertical bounce of a long side: about %.0f Hz" % (math.pi / (2 * (span_long / 1000) ** 2) * math.sqrt(ei_si / mu)))

    # Leaves: 6 mm walnut faces on a cross-banded core; the core's stiffness is ignored.
    bl, _, tl = LV["leaves"]["size"]
    sl = TOP["opening"]["width"] + 2 * LV["well_lip"]["chamfer"] - tl      # bearing at mid-bevel on the slopes
    ei_leaf = WALNUT_E * bl * (tl ** 3 - (tl - 12) ** 3) / 12
    gap = LV["well_depth"] - tl
    out("leaf span between its bevel bearings: %.0f mm" % sl)
    for P in (300.0, 981.0):
        s = (P * sl / 4) * (tl / 2) / (ei_leaf / WALNUT_E)
        out("leaf: %.0f N at its middle -> %.2f mm sag (room below %.0f mm), face stress %.1f MPa vs MOR %.0f"
            % (P, ss_point(P, sl, ei_leaf), gap, s, WALNUT_MOR))

    # Glass
    gx, gy = GL["size"]
    gt = GL["thickness"]
    out("\n## Center glass %d mm, %s, simply supported on the steel angle, 50 mm load patch" % (gt, GL["size"]))
    for P in (200.0, 981.0):
        y, s = glass_center_load(P, gx, gy, gt)
        out("| %.0f N | %.2f mm | %.0f MPa | air gap 3 mm |" % (P, y, s))
    th = math.asin(math.sin(math.radians(60)) / 1.5)
    out("parallax at 60 deg: %.1f mm through the glass, plus %.1f mm per mm of air gap"
        % (gt * math.tan(th), math.tan(math.radians(60))))
    out("glass in the wood opening: %.0f mm each side; the opening is fixed to the ring, so this does not change"
        % ((TOP["opening"]["length"] - gx) / 2))

    # ---- Turn slab
    out("\n## Turn slab")
    cx, cy, cz = TV["cassette"]
    m_slab, zc, sparts = turn_slab()
    for n, m, z in sparts:
        out("| %s | %.1f kg | z %+.0f mm |" % (n, m, z))
    T_unbal = m_slab * G * abs(zc) / 1000
    I_rot = m_slab * ((cy ** 2 + cz ** 2) / 12 + zc ** 2) / 1e6
    out("slab %.1f kg, CG %.1f mm off the axle toward the %s: %.1f N m at 90 deg, %.0f N at the edge; inertia %.2f kg m2"
        % (m_slab, abs(zc), "screen" if zc < 0 else "walnut", T_unbal, T_unbal / (cy / 2000), I_rot))
    out("ballast to balance: %.2f kg at 30 mm above the axle" % (m_slab * abs(zc) / 30))
    P = 981.0
    M_sit = P * cy / 2000
    pin_r = 250.0      # spec: latch pins 250 from the axle
    out("person on the slab's long edge: %.0f N m; two pins per end at %.0f mm: %.0f N each; trunnion %.0f N each"
        % (M_sit, pin_r, M_sit * 1000 / pin_r / 2, (m_slab * G + P) / 2))
    r_edge = TV["long_edge"]["radius"]
    r_face = TV["opening_face"]["radius"]
    out("arc gap %.1f mm at every angle; slab width at its faces %.1f, opening at the top %.1f"
        % (r_face - r_edge, 2 * math.sqrt(r_edge ** 2 - (cz / 2) ** 2), 2 * math.sqrt(r_face ** 2 - (cz / 2) ** 2)))
    out("end gaps %.1f mm" % ((TOP["opening"]["length"] - cx) / 2))
    out("swept volume reaches %.0f mm above the floor" % (TV["axis_z"] - r_edge))
    ax = TV["axle"]
    out("stub axle %d mm, bore %d mm (an HDMI plug is about 21 x 11 mm)" % (ax["stub_diameter"], ax["bore"]))
    T_shove = 30.0 * cy / 2000 + T_unbal
    out("a 30 N shove at the edge: %.1f N m; under 1 rad/s needs %.0f N m s/rad; undamped over 45 deg: %.1f rad/s"
        % (T_shove, T_shove, math.sqrt(2 * T_shove * math.pi / 4 / I_rot)))
    R["turn"] = dict(m=m_slab, zc=zc)

    # ---- warp and rocking
    out("\n## Warp and rocking")
    C_ring = GJ_T * (2 * ring_cl_x + 2 * ring_cl_y)
    C_wood = WALNUT_G * (2 * rect_j(TOP["stile_width"], TT) * L + 2 * rect_j(end_rail_w, TT) * opening_y)
    a_f, b_f = 2 * foot_x, 2 * foot_y
    k_w = (C_ring + C_wood) / (a_f * b_f) ** 2
    for cen in CENTERS:
        Wt = mass_tot[(cen, "fold")] * G
        out("%s: warp stiffness %.0f N/mm at a foot; all four feet stay loaded on a floor out of plane by up to %.1f mm"
            % (cen, k_w, Wt / 4 / k_w))
    out("Leaf with a bolt-in cross member: +%.0f %%" % (100 * GJ_T * ring_cl_y / (C_ring + C_wood)))
    out("floor out of plane across the feet (3/16 in per 10 ft, ASSUMED): %.1f mm" % (4.8 * math.hypot(a_f, b_f) / 3048))

    # ---- battery
    b = battery_bay()
    out("\n## Battery: box %.0f x %.0f x %.0f mm holds %d cells, %.0f Wh; %.1f h at %d W (90 %% conversion); spec says %g kWh"
        % (*b["dims"], b["cells"], b["wh"], b["hours"], SPEC["power"]["load_w"], SPEC["power"]["battery"]["capacity_kwh"]))
    R["battery"] = b
    gw, gb, arc, n = turn_guard()
    out("Turn guard: walnut %.1f kg + bronze %.1f kg; arc %.0f mm = %.1f staves of %d mm; slab edge to guard %.1f mm; lowest point %.0f mm above the floor"
        % (gw, gb, arc, n, GUARD["stave_width"], GUARD["clearance"], TV["axis_z"] - TURN_GUARD_R - TURN_GUARD_T / 2))

    # ---- clearances below the top
    out("\n## Below the top")
    apron_line = underside - AP["height"]
    out("apron knee line %.0f; ring underside %.0f; Rise mechanism bottom %.0f" %
        (apron_line, underside - tube_h, H - SV["rise"]["depth_below_top_surface"]))
    apron_face = W / 2 - inset - AP["setback_from_leg_face"]
    box_rear = apron_face - SV["slide"]["front"][2] - SV["slide"]["box"][1]
    out("Slide box rear at y=%.0f, ring outer face at %.0f: %.0f mm clear" % (box_rear, ring_out[1], box_rear - ring_out[1]))

    # ---- wood movement
    out("\n## Seasonal movement for a %.0f %% MC swing (flat-sawn / quarter-sawn)" % MC_SWING)
    mv = {}
    for n, d in (("stile width 330", TOP["stile_width"]), ("end rail across its grain 344", end_rail_w),
                 ("leg section 130", S_TOP), ("apron height %d" % AP["height"], AP["height"]), ("fold lid depth 124", SV["fold"]["lid"][1])):
        mv[n] = (d * WALNUT_CT * MC_SWING, d * WALNUT_CR * MC_SWING)
        out("| %s | %.1f | %.1f |" % (n, *mv[n]))
    lv = LV["leaves"]
    leaves_mv = sum(a for a, _, _ in lv["sizes_top"]) * PLY_C * MC_SWING
    face_mv = cy * PLY_C * MC_SWING
    leaf_clear = TOP["opening"]["length"] + 2 * LV["well_lip"]["chamfer"] - sum(a for a, _, _ in lv["sizes_top"]) - 2 * lv["gap"]
    out("three veneered leaves %.1f mm vs %.0f mm room; Turn face %.1f mm vs %.0f mm reveal" % (leaves_mv, leaf_clear, face_mv, TV["reveal_gap"]))
    out("end rail face: +/- %.1f mm about its mean against a %.0f mm setback" % (mv["end rail across its grain 344"][0] / 2, TOP["end_rail_setback"]))
    out("apron tenon ends on the leg face: +/- %.1f mm" % (mv["leg section 130"][0] / 2))

    print("\n".join(LINES))
    if figs:
        write_figs(totals, R, mv, leaves_mv, leaf_clear, face_mv)


def write_figs(totals, R, mv, leaves_mv, leaf_clear, face_mv):
    keys = ["wood", "steel", "glass", "display", "bronze", "mechanism", "electronics"]
    rows = []
    for (cen, seat), parts in sorted(totals.items()):
        d = {}
        for k, n, m in parts:
            d[k] = d.get(k, 0) + m
        rows.append(("%s center, %s seats" % (cen.capitalize(), seat), d))
    hbars("structure-mass.svg", "How heavy it is",
          "kg, for each of the six versions. A good solid walnut dining table weighs about 50 kg.",
          rows, "kg", stacked_keys=keys)
    hbars("structure-sway.svg", "How far the top moves when shoved",
          "mm, under a firm 100 N push at the edge. Hand calculation, good to a factor of two.",
          [(a, b) for a, b, c in R["sway"]], "mm", fmt="%.2f")
    hbars("structure-frequency.svg", "How fast it sways back",
          "Hz. Below about 9 Hz, footsteps can set a structure swaying (AISC Design Guide 11).",
          [(a, c) for a, b, c in R["sway"]], "Hz", fmt="%.1f", threshold=9.0, threshold_label="9 Hz")

    W = W_PHONE
    tmp = Card(W, 10)
    y = head(tmp, "Room for the seasons",
             "mm, for a 5 % swing in moisture from dry winter to humid summer. Red: how far the part moves. Green: the room it has.")
    rows = [
        ("Three leaves in their opening", leaves_mv, leaf_clear),
        ("Turn face in its gap", face_mv, TV["reveal_gap"]),
        ("End rail, either way", mv["end rail across its grain 344"][0] / 2, TOP["end_rail_setback"]),
        ("Glass in the opening", 0.0, GL["clearance_to_wood"]),
    ]
    x0, pw, vmax = 24, W - 24 - 90, 4.5
    for lab, need, have in rows:
        tmp.text(x0, y + 22, lab, T_BODY)
        y += 34
        wn = max(pw * need / vmax, 3)
        tmp.rect(x0, y, wn, 24, RED)
        tmp.text(x0 + wn + 10, y + 20, "%.1f" % need, T_SMALL)
        tmp.rect(x0, y + 30, pw * have / vmax, 24, GREEN)
        tmp.text(x0 + pw * have / vmax + 10, y + 50, "%.1f" % have, T_SMALL)
        y += 78
    c = Card(W, y + 10)
    c.items += tmp.items[1:]
    c.save("structure-movement.svg")


if __name__ == "__main__":
    main("--figs" in sys.argv)
