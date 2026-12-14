"""Q6. Knees and thighs under the table, and the Turn slab's swept cylinder.

Seated body (ASSUMED geometry on ANSUR II dimensions): buttocks against the chair back, whose
front face is the back of the spec's seat (seated centre 330 mm out, seat 430 deep). The knee's
front is one buttock-knee length forward of that; its top is at sitting knee height plus a 25 mm
heel. The top of the thigh runs straight from 60 mm behind the knee front (at knee height) back to
150 mm in front of the buttocks (at seat height plus thigh clearance). Toes are 230 mm past the knee
front, 120 mm off the floor.
"""
import math

import anthro as A
import gt
import svg as S

CASSETTE_V = 70   # ASSUMED: the Rise lift's housing under the top, 70 mm deep around the 30 mm slot
OK_MM = 25        # clearance wanted over a thigh or knee


def body(person, setback=0.0):
    sex, pct = {"tall": ("M", 2), "median man": ("M", 1), "median woman": ("F", 1)}[person]
    g = lambda k: A.ANSUR[k][sex][pct]
    v_back = -(gt.CHAIR["seated_center_outside_edge"] + gt.CHAIR["seat"][1] / 2) - setback
    v_knee = v_back + g("buttock_knee_length")
    knee_top = g("sitting_knee_height") + A.SHOE
    thigh_top = gt.SEAT_H + g("thigh_clearance")
    a = (v_back + 150, thigh_top)
    b = (v_knee - 60, knee_top)
    return dict(v_back=v_back, v_knee=v_knee, knee_top=knee_top, thigh=(a, b), toe=(v_knee + 230, 120),
                popliteal=g("popliteal_height") + A.SHOE,
                abdomen=v_back + g("abdominal_depth"))


def top_of_leg(bd, v):
    """Height of the top of thigh/knee at inboard distance v (None if no leg there)."""
    (va, za), (vb, zb) = bd["thigh"]
    if v < va - 150 or v > bd["v_knee"]:
        return None
    if v <= va:
        return za
    if v >= vb:
        return zb
    return za + (zb - za) * (v - va) / (vb - va)


def clearance(bd, v0, v1, z_bottom):
    worst = None
    n = 40
    for i in range(n + 1):
        v = v0 + (v1 - v0) * i / n
        t = top_of_leg(bd, v)
        if t is not None:
            c = z_bottom - t
            worst = c if worst is None else min(worst, c)
    return worst


def elements(variant, out):
    sv = gt.SV
    ab = gt.APRON_BOTTOM
    els = [("apron", gt.APRON_OUT_V, gt.APRON_OUT_V + gt.T["apron"]["thickness"], ab)]
    if variant == "rise":
        c = sv["rise"]["slot_center_v"]
        els.append(("rise cassette", c - CASSETTE_V / 2, c + CASSETTE_V / 2, gt.TOP_Z - sv["rise"]["depth_below_top_surface"]))
    if variant == "slide":
        d = sv["slide"]
        fh = d["front"][1]
        zf0 = ab + (gt.T["apron"]["height"] - fh) / 2
        vf = gt.APRON_OUT_V - (d["travel"] if out else 0)
        els.append(("slide front" + (" (out)" if out else ""), vf, vf + d["front"][2], zf0))
        els.append(("slide tray" + (" (out)" if out else ""), vf + d["front"][2], vf + d["front"][2] + d["box"][1], zf0 + fh - d["box"][2]))
    return els


def turn_clearances(bd, seat_long):
    """Distance from the knee top and the toe to the slab's swept cylinder (finite, along X)."""
    t = gt.TURN
    r, az = t["swept_radius"], t["axis_z"]
    half_len = t["cassette"][0] / 2

    def gap(v, z):
        if seat_long:
            x, y = 460.0, gt.W2 - v          # a long seat's centreline
        else:
            x, y = gt.L2 - v, 0.0
        dx = abs(x) - half_len
        dr = math.hypot(y, z - az) - r
        if dx <= 0:
            return dr
        if dr <= 0:
            return dx
        return math.hypot(dx, dr)
    return min(gap(bd["v_knee"], bd["knee_top"]), gap(*bd["toe"]))


def slab_vs_opening():
    """Turn slab corners sweep past the opening's side walls while turning."""
    t = gt.TURN
    w, h = t["cassette"][1] / 2, t["cassette"][2] / 2
    er = t["edge_radius"]
    r_corner = math.hypot(w - er, h - er) + er
    wall = gt.OW2
    # the wall spans the top's thickness; the axis is inside that span
    return wall - r_corner, r_corner, wall


def slab_vs_ring():
    ring_half = gt.T["steel_frame"]["ring_inner"][1] / 2
    return ring_half - gt.TURN["swept_radius"]


def run():
    R = gt.Results("Q6 knees")
    data = {}
    for variant in gt.SEATS_V:
        for out in ((False, True) if variant == "slide" else (False,)):
            for name, v0, v1, zb in elements(variant, out):
                res = {}
                for person in ("tall", "median man", "median woman"):
                    setbacks = (0.0, float(gt.SLIDE_SIT_BACK)) if (variant == "slide" and out) else (0.0,)
                    res[person] = max((clearance(body(person, sb), v0, v1, zb) for sb in setbacks), key=lambda c: 1e9 if c is None else c)
                data[(variant, name)] = res
                if name == "apron" and variant != "fold":
                    continue
                vals = ", ".join("%s %s" % (p, "clear of the leg" if c is None else "%+.0f mm" % c) for p, c in res.items())
                worst = min((c for c in res.values() if c is not None), default=999)
                R.add("clearance over the thigh: %s (bottom z %.0f)" % (name, zb), variant if name != "apron" else "all", vals,
                      gt.status(worst, lambda c: c >= OK_MM, lambda c: c >= 0))
    # turn
    worst = min(turn_clearances(body(p), long) for p in ("tall", "median man", "median woman") for long in (True, False))
    R.add("Turn swept cylinder vs knees and toes, every seat", "turn", "%.0f mm at the nearest knee or toe" % worst, gt.status(worst, lambda c: c >= 50))
    c, rc, wall = slab_vs_opening()
    R.add("Turn slab corner vs the opening's side wall while turning", "turn",
          "corner sweeps r = %.1f mm, wall at %.1f mm: %.1f mm clear" % (rc, wall, c), gt.status(c, lambda x: x >= 3, lambda x: x >= 1),
          "wood movement across a 330 mm walnut stile is about 1 mm a season")
    R.add("Turn swept cylinder vs the steel ring", "turn", "%.0f mm clear (ring inner half-width %.0f)" % (slab_vs_ring(), gt.T["steel_frame"]["ring_inner"][1] / 2),
          gt.status(slab_vs_ring(), lambda x: x >= 10, lambda x: x >= 3))
    # slide slate vs the top's edge when tilted
    seat = gt.ALL_SEATS[0]
    slate = gt.seat_parts(seat, "slide")[2]["slate"]
    worst_v, worst_z = None, None
    for c in slate.corners():
        _, v, w = seat.local(c)
        if worst_z is None or w > worst_z:
            worst_v, worst_z = v, w
    chamfer = gt.T["top"]["bottom_edge_chamfer"]
    under = gt.TOP_UNDER - gt.TOP_Z + max(0.0, chamfer - worst_v)
    clear = under - worst_z if worst_v > 0 else 999
    R.add("Slide slate's back edge vs the top's edge when tilted", "slide",
          "back edge at %.0f mm inboard, %.0f mm above the top's underside%s" % (worst_v, worst_z - (gt.TOP_UNDER - gt.TOP_Z),
                                                                                  "" if worst_v <= 0 else " (inside the top)"),
          gt.status(clear, lambda x: x >= 3, lambda x: x >= 0),
          "slate position in the drawer is not in the spec; modelled against the front")
    figure(data)
    return R, data


def figure(data):
    W, H = 1500, 700
    g = S.SVG(W, H)
    g.title("Knees and thighs: what sits over the legs at a long-side seat",
            "Section through the seat's centreline, to scale. A 95th-percentile man (ANSUR II) in the spec's chair, slide drawer out.")
    sc = 0.5
    view = S.View(-760, 1120, sc, 30, 80)
    # floor, top, apron
    g.line(view(-760, 0), view(1000, 0), stroke=S.MUTED, sw=1.5)
    th = gt.T["top"]["thickness"]
    g.poly([view(0, gt.TOP_Z), view(1000, gt.TOP_Z), view(1000, gt.TOP_UNDER), view(0, gt.TOP_UNDER)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    a0, a1 = gt.APRON_OUT_V, gt.APRON_OUT_V + gt.T["apron"]["thickness"]
    g.poly([view(a0, gt.TOP_UNDER), view(a1, gt.TOP_UNDER), view(a1, gt.APRON_BOTTOM), view(a0, gt.APRON_BOTTOM)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    # turn cylinder
    t = gt.TURN
    g.circle(view(gt.W2, t["axis_z"]), view.len(t["swept_radius"]), stroke=S.PURPLE, sw=1.6, dash="7 4")
    # rise cassette
    c = gt.SV["rise"]["slot_center_v"]
    zb = gt.TOP_Z - gt.SV["rise"]["depth_below_top_surface"]
    g.poly([view(c - 35, gt.TOP_UNDER), view(c + 35, gt.TOP_UNDER), view(c + 35, zb), view(c - 35, zb)], stroke=S.AMBER, sw=1.6, dash="5 3")
    # slide out
    for name, v0, v1, z0 in elements("slide", True)[1:]:
        top = gt.TOP_UNDER - 2 if "front" in name else z0 + gt.SV["slide"]["box"][2]
        g.poly([view(v0, top), view(v1, top), view(v1, z0), view(v0, z0)], stroke=S.RED, sw=1.4, fill=S.RED, opacity=0.35)
    # chair seat
    v_back = -(gt.CHAIR["seated_center_outside_edge"] + gt.CHAIR["seat"][1] / 2)
    v_front = v_back + gt.CHAIR["seat"][1]
    g.poly([view(v_back, gt.SEAT_H), view(v_front, gt.SEAT_H), view(v_front, gt.SEAT_H - 40), view(v_back, gt.SEAT_H - 40)], stroke=S.INK, fill="#e6dccb")
    g.line(view(v_back, gt.SEAT_H), view(v_back - 30, gt.CHAIR["back_height"]), stroke=S.INK, sw=3)
    # people
    for person, col in (("tall", S.INK), ("median woman", S.BLUE)):
        bd = body(person)
        (va, za), (vb, zb2) = bd["thigh"]
        vk = bd["v_knee"]
        pts = [(bd["v_back"], gt.SEAT_H + 120), (va - 150, za), (va, za), (vb, zb2), (vk, bd["knee_top"] - 45),
               (vk - 25, 160), (bd["toe"][0] - 40, 90), (bd["toe"][0], 40), (bd["toe"][0], 0), (vk - 150, 0),
               (vk - 120, 120), (vk - 135, 330), (vk - 90, max(bd["popliteal"], gt.SEAT_H - 10)), (v_front, gt.SEAT_H), (bd["v_back"], gt.SEAT_H)]
        g.poly([view(*p) for p in pts], stroke=col, sw=2, fill=col, opacity=0.12)
        g.poly([view(*p) for p in pts], stroke=col, sw=2)
        g.circle(view(bd["v_knee"], bd["knee_top"]), 4, stroke=col, fill=col)
    g.legend(960, 470, [("box", S.INK, "95th-percentile man (dot: top of the knee)"), ("box", S.BLUE, "median woman"),
                        ("box", S.RED, "Slide drawer, out"), ("dash", S.AMBER, "Rise cassette (assumed 70 deep)"), ("dash", S.PURPLE, "Turn slab's swept circle, r 357")])
    # numbers
    x0, y0 = 960, 150
    g.text((x0, y0), "Clearance over the top of the leg", 15, weight="600")
    rows = []
    for key, label in ((("fold", "apron"), "apron, bottom at 629"), (("rise", "rise cassette"), "Rise cassette, bottom at 622"),
                       (("slide", "slide front"), "Slide drawer stowed, 631"), (("slide", "slide front (out)"), "Slide drawer out, front 631"),
                       (("slide", "slide tray (out)"), "Slide drawer out, tray 653")):
        rows.append((label, data[key]))
    g.text((x0 + 250, y0 + 26), "tall man", 12.5, fill=S.MUTED)
    g.text((x0 + 340, y0 + 26), "median woman", 12.5, fill=S.MUTED)
    for i, (label, res) in enumerate(rows):
        y = y0 + 50 + 24 * i
        g.text((x0, y), label, 13.5)
        for j, p in enumerate(("tall", "median woman")):
            cval = res[p]
            txt = "clear" if cval is None else "%+.0f mm" % cval
            col = S.GREEN if cval is None or cval >= OK_MM else S.AMBER if cval >= 0 else S.RED
            g.text((x0 + 250 + 90 * j, y), txt, 13.5, fill=col, weight="600")
    worst = min(turn_clearances(body(p), True) for p in ("tall", "median man", "median woman"))
    g.text((x0, y0 + 50 + 24 * 5 + 16), "Turn circle to the nearest knee or toe: %.0f mm" % worst, 13.5)
    S.scale_bar(g, view, 40, H - 30, 200)
    g.save("knees-section.svg")


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"], "|", r["note"])
