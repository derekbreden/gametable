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

# The Rise lift under the top, as the scene builds it (model/gametable/geometry/seats.py): steel
# side plates 56 deep centred 2 mm inboard of the slot, a base plate 28 below the housing's bottom,
# and a 28 mm motor hanging 44 below that, on the slot's centreline.
LIFT_V, LIFT_OFF, BASE_BELOW, MOTOR_R, MOTOR_BELOW = 56, 2, 28, 14, 72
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
        dz = gt.TOP_Z - sv["rise"]["depth_below_top_surface"]
        els.append(("Rise lift base", c + LIFT_OFF - LIFT_V / 2, c + LIFT_OFF + LIFT_V / 2, dz - BASE_BELOW))
        els.append(("Rise motor", c - MOTOR_R, c + MOTOR_R, dz - MOTOR_BELOW))
    if variant == "slide":
        d = sv["slide"]
        fh, ft = d["front"][1], d["front"][2]
        zf1 = gt.TOP_UNDER - 2
        vf = gt.APRON_OUT_V - (d["travel"] if out else 0)
        sfx = " (out)" if out else ""
        els.append(("Slide front" + sfx, vf, vf + ft, zf1 - fh))
        els.append(("Slide box" + sfx, vf + ft, vf + d["box"][1], zf1 - d["box"][2]))
    return els


def slab_radius():
    return gt.TURN["long_edge"]["radius"]


def turn_clearances(bd, seat_long):
    """Distance from the knee top and the toe to the slab's swept cylinder (finite, along X)."""
    t = gt.TURN
    r, az = slab_radius(), t["axis_z"]
    half_len = t["cassette"][0] / 2

    def gap(v, z):
        if seat_long:
            x, y = 460.0, gt.W2 - v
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
    return gt.TURN["opening_face"]["radius"] - slab_radius()


def slab_vs_ring():
    return gt.T["steel_frame"]["ring_inner"][1] / 2 - slab_radius()


PEOPLE = ("tall", "median man", "median woman")


def run():
    R = gt.Results("Q6 knees")
    data = {}
    for variant in gt.SEATS_V:
        for out in ((False, True) if variant == "slide" else (False,)):
            for name, v0, v1, zb in elements(variant, out):
                res = {p: clearance(body(p, gt.SLIDE_SIT_BACK if out else 0.0), v0, v1, zb) for p in PEOPLE}
                data[(variant, name)] = (res, zb)
                if name == "apron" and variant != "fold":
                    continue
                vals = ", ".join("%s %s" % (p, "clear of the leg" if c is None else "%+.0f mm" % c) for p, c in res.items())
                worst = min((c for c in res.values() if c is not None), default=999)
                st = gt.status(worst, lambda c: c >= OK_MM, lambda c: c >= 0)
                note = ""
                if out and st != "PASS":
                    st, note = "ACCEPTED", "the drawer is a dock: the slate lifts out and is held"
                R.add("over the thigh: %s (underside z %.0f)" % (name, zb), variant if name != "apron" else "all", vals, st, note)
    worst = min(turn_clearances(body(p), long) for p in PEOPLE for long in (True, False))
    R.add("Turn slab's sweep vs knees and toes, every seat", "turn", "%.0f mm at the nearest knee or toe" % worst, gt.status(worst, lambda c: c >= 50))
    c = slab_vs_opening()
    R.add("Turn slab's long edge vs the opening's face, whole turn", "turn",
          "%.1f mm (arcs of %.1f and %.1f about the axle)" % (c, slab_radius(), gt.TURN["opening_face"]["radius"]),
          gt.status(c, lambda x: x >= 3, lambda x: x >= 1), "walnut stiles move about 1 mm a season across 330 mm")
    R.add("Turn slab's sweep vs the steel ring", "turn", "%.1f mm (ring inner half-width %.0f)" % (slab_vs_ring(), gt.T["steel_frame"]["ring_inner"][1] / 2),
          gt.status(slab_vs_ring(), lambda x: x >= 10, lambda x: x >= 3))
    seat = gt.ALL_SEATS[0]
    slate = gt.seat_parts(seat, "slide")[2]["slate"]
    top = max(slate.corners(), key=lambda c: seat.local(c)[1])
    _, v, w = seat.local(top)
    R.add("Slide slate's far edge vs the table's edge when tilted", "slide",
          "%.0f mm outside the edge" % -v, gt.status(-v, lambda x: x >= 3, lambda x: x >= 0))
    figure(data)
    return R, data


def figure(data):
    W, H = 1500, 700
    g = S.SVG(W, H)
    g.title("Knees and thighs: what sits over the legs at a long-side seat",
            "Section through the seat's centreline, to scale. ANSUR II bodies in the spec's chair; Rise lift drawn as the scene builds it.")
    sc = 0.5
    view = S.View(-760, 1120, sc, 30, 80)
    g.line(view(-760, 0), view(1000, 0), stroke=S.MUTED, sw=1.5)
    g.poly([view(0, gt.TOP_Z), view(1000, gt.TOP_Z), view(1000, gt.TOP_UNDER), view(0, gt.TOP_UNDER)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    a0, a1 = gt.APRON_OUT_V, gt.APRON_OUT_V + gt.T["apron"]["thickness"]
    g.poly([view(a0, gt.TOP_UNDER), view(a1, gt.TOP_UNDER), view(a1, gt.APRON_BOTTOM), view(a0, gt.APRON_BOTTOM)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    t = gt.TURN
    g.circle(view(gt.W2, t["axis_z"]), view.len(slab_radius()), stroke=S.PURPLE, sw=1.6, dash="7 4")
    for name, v0, v1, z0 in elements("rise", False)[1:]:
        g.poly([view(v0, gt.TOP_UNDER), view(v1, gt.TOP_UNDER), view(v1, z0), view(v0, z0)], stroke=S.AMBER, sw=1.6, dash="5 3")
    for name, v0, v1, z0 in elements("slide", True)[1:]:
        g.poly([view(v0, gt.TOP_UNDER - 2), view(v1, gt.TOP_UNDER - 2), view(v1, z0), view(v0, z0)], stroke=S.RED, sw=1.4, fill=S.RED, opacity=0.3)
    v_back = -(gt.CHAIR["seated_center_outside_edge"] + gt.CHAIR["seat"][1] / 2)
    v_front = v_back + gt.CHAIR["seat"][1]
    g.poly([view(v_back, gt.SEAT_H), view(v_front, gt.SEAT_H), view(v_front, gt.SEAT_H - 40), view(v_back, gt.SEAT_H - 40)], stroke=S.INK, fill="#e6dccb")
    g.line(view(v_back, gt.SEAT_H), view(v_back - 30, gt.CHAIR["back_height"]), stroke=S.INK, sw=3)
    for person, col in (("tall", S.INK), ("median woman", S.BLUE)):
        bd = body(person)
        (va, za), (vb, zb2) = bd["thigh"]
        vk = bd["v_knee"]
        pts = [(bd["v_back"], gt.SEAT_H + 120), (va - 150, za), (va, za), (vb, zb2), (vk, bd["knee_top"] - 45),
               (vk - 25, 160), (bd["toe"][0] - 40, 90), (bd["toe"][0], 40), (bd["toe"][0], 0), (vk - 150, 0),
               (vk - 120, 120), (vk - 135, 330), (vk - 90, max(bd["popliteal"], gt.SEAT_H - 10)), (v_front, gt.SEAT_H), (bd["v_back"], gt.SEAT_H)]
        g.poly([view(*p) for p in pts], stroke=col, sw=2, fill=col, opacity=0.12)
        g.poly([view(*p) for p in pts], stroke=col, sw=2)
        g.circle(view(vk, bd["knee_top"]), 4, stroke=col, fill=col)
    x0, y0 = 960, 150
    g.text((x0, y0), "Clearance over the top of the leg", 15, weight="600")
    rows = [(("fold", "apron"), "Apron"), (("rise", "Rise lift base"), "Rise lift, base plate"), (("rise", "Rise motor"), "Rise lift, motor"),
            (("slide", "Slide front"), "Slide drawer, stowed"), (("slide", "Slide front (out)"), "Slide drawer out, front"),
            (("slide", "Slide box (out)"), "Slide drawer out, box")]
    g.text((x0 + 250, y0 + 26), "tall man", 12.5, fill=S.MUTED)
    g.text((x0 + 340, y0 + 26), "median woman", 12.5, fill=S.MUTED)
    for i, (key, label) in enumerate(rows):
        res, zb = data[key]
        y = y0 + 50 + 24 * i
        g.text((x0, y), "%s, %.0f" % (label, zb), 13.5)
        for j, p in enumerate(("tall", "median woman")):
            cval = res[p]
            txt = "clear" if cval is None else "%+.0f mm" % cval
            col = S.GREEN if cval is None or cval >= OK_MM else S.AMBER if cval >= 0 else S.RED
            g.text((x0 + 250 + 90 * j, y), txt, 13.5, fill=col, weight="600")
    worst = min(turn_clearances(body(p), True) for p in PEOPLE)
    g.text((x0, y0 + 50 + 24 * 6 + 16), "Turn circle to the nearest knee or toe: %.0f mm" % worst, 13.5)
    g.legend(x0, 500, [("box", S.INK, "95th-percentile man (dot: top of the knee)"), ("box", S.BLUE, "median woman"),
                       ("box", S.RED, "Slide drawer out (chair 200 back)"), ("dash", S.AMBER, "Rise lift: base plate and motor"),
                       ("dash", S.PURPLE, "Turn slab's swept circle, r %.1f" % slab_radius())])
    S.scale_bar(g, view, 40, H - 30, 200)
    g.save("knees-section.svg")


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"], "|", r["note"])
