"""The study's figures, laid out to read on a phone: 800 units wide, one variant per row, text no
smaller than 28 units (3.5 % of the width)."""
import math

import anthro as A
import gt
import svg as S

W = 800
F = 28          # body text
FT = 32         # titles
LINE = 40       # legend line pitch
X0 = 20         # left margin


def new(h, title):
    g = S.SVG(W, h)
    g.text((X0, 46), title, FT, weight="600")
    return g


def legend(g, x, y, entries):
    g.legend(x, y, entries, size=F, gap=LINE, swatch=30)


def lit_rect(g, view, fill=S.LIT, stroke=S.LIT_EDGE):
    g.poly([view(-gt.AL2, -gt.AW2), view(gt.AL2, -gt.AW2), view(gt.AL2, gt.AW2), view(-gt.AL2, gt.AW2)],
           stroke=stroke, sw=2, fill=fill)


# ------------------------------------------------------------------ 1. own view

def own_view(data):
    import q1_own_view as q1
    seat = gt.ALL_SEATS[0]
    sc = 0.76
    v0, v1, w_top, w_bot = -430, 560, 450, -80
    row = 50 + (w_top - w_bot) * sc + 30
    H = int(70 + 3 * row + 3 * LINE + 20)
    g = new(H, "What your own screen hides of the center")
    th = gt.T["top"]["thickness"]
    st_w = gt.W2 - gt.OW2
    lw = gt.LEAF["well_depth"]
    plate = gt.SPEC["center"]["display"]["reserved_strip"]["depth"]
    for k, variant in enumerate(gt.SEATS_V):
        y0 = 70 + k * row
        a = data[("leaf", variant, "adult")]["strip"][seat.id]
        b = data[("turn", variant, "adult")]["strip"][seat.id]
        g.text((X0, y0 + 30), variant.capitalize(), F + 2, weight="600")
        g.text((W - X0, y0 + 30), "hides %.0f mm (Leaf), %.0f mm (Turn)" % (a, b), F, anchor="end")
        view = S.View(v0, w_top, sc, X0, y0 + 50)
        g.poly([view(0, 0), view(st_w - gt.LEAF["well_lip"]["chamfer"], 0), view(st_w, -lw), view(st_w, -th), view(0, -th)],
               stroke=S.WOOD_EDGE, fill=S.WOOD)
        ap0, ap1 = gt.APRON_OUT_V, gt.APRON_OUT_V + gt.T["apron"]["thickness"]
        g.poly([view(ap0, -th), view(ap1, -th), view(ap1, -th - gt.T["apron"]["height"]), view(ap0, -th - gt.T["apron"]["height"])],
               stroke=S.WOOD_EDGE, fill=S.WOOD)
        for wz, dash in ((0.0, None), (-lw, "8 5")):
            near = seat.lit_near_v
            g.rect(*view(near, wz + 6), view.len(plate), view.len(12), stroke=None, fill="#f0b400", opacity=0.45)
            g.line(view(st_w, wz), view(v1, wz), stroke=S.LIT_EDGE, sw=3, dash=dash)
        polys, lit_seg = q1.section_profile(seat, variant)
        for p in polys:
            g.poly([view(x, y) for x, y in p], stroke=S.INK, sw=1, fill="#8c959f")
        g.line(view(*lit_seg[0]), view(*lit_seg[1]), stroke=S.BLUE, sw=5)
        e = gt.eye(seat, "adult", variant)
        ev, ew = seat.local(e)[1], e[2] - gt.TOP_Z
        g.circle(view(ev, ew), 9, stroke=S.INK, fill=S.INK)
        for center, wz, dash in (("turn", 0.0, None), ("leaf", -lw, "8 5")):
            strip = data[(center, variant, "adult")]["strip"][seat.id]
            vb = seat.lit_near_v + strip
            g.line(view(ev, ew), view(vb, wz), stroke=S.INK, sw=2, dash=dash)
            if strip > 0:
                g.line(view(seat.lit_near_v, wz), view(vb, wz), stroke=S.RED, sw=9)
    y = H - 3 * LINE + 6
    legend(g, X0, y, [("box", S.RED, "hidden from you"), ("box", "#f0b400", "your own plate: the nearest 70 mm")])
    legend(g, X0, y + 2 * LINE, [("line", S.INK, "to the Turn screen")])
    legend(g, 420, y + 2 * LINE, [("dash", S.INK, "to the Leaf screen")])
    g.save("own-view-section.svg")


# ------------------------------------------------------------------ 2. privacy

def privacy(data):
    import q2_privacy as q2
    variant = "fold"
    M = 820
    sc = (W - 2 * X0) / (2 * gt.L2 + 2 * M)
    ph = (2 * gt.W2 + 2 * M) * sc
    H = int(70 + ph + 4 * LINE + 20)
    g = new(H, "Who can see the south-west seat's screen")
    view = S.View(-gt.L2 - M, gt.W2 + M, sc, X0, 70)
    S.plan_outline(g, view)
    for s in gt.ALL_SEATS:
        lit = gt.seat_parts(s, variant)[1]
        a = gt.lin((1, lit.c), (-lit.hr, lit.r))
        b = gt.lin((1, lit.c), (lit.hr, lit.r))
        g.line(view(a[0], a[1]), view(b[0], b[1]), stroke=S.BLUE if s.id == 0 else S.INK, sw=6 if s.id == 0 else 3)
    tgt = gt.ALL_SEATS[0]
    lit = gt.seat_parts(tgt, variant)[1]
    mat = data[variant]
    grey = "#8c959f"
    for v in gt.ALL_SEATS[1:]:
        for label, e in q2.viewers(v, variant):
            if label not in ("seated", "standing"):
                continue
            seen, read, hc, behind, hmin = mat[(0, v.id, label)]
            col = S.RED if read > 0 else S.AMBER if seen > 0 else grey
            g.line(view(e[0], e[1]), view(lit.c[0], lit.c[1]), stroke=col, sw=3 if seen else 2, dash="9 6" if label == "standing" else None)
            g.circle(view(e[0], e[1]), 8, stroke=col, fill=col if label == "seated" else "#ffffff", sw=3)
            if v.id == 1:
                p = view(e[0], e[1])
                g.text((p[0] + 14, p[1] + 10), "%.0f°" % abs(hc), F, fill=S.AMBER, weight="600", halo=True)
    y = 70 + ph + 36
    legend(g, X0, y, [("line", S.AMBER, "sees the face, but past the film's 30°: dark"),
                      ("line", grey, "behind the screen, or the table is in the way"),
                      ("line", S.INK, "seated (filled dot)"), ("dash", S.INK, "standing behind the chair")])
    g.save("privacy-plan.svg")


# ------------------------------------------------------------------ 3. reading your own screen

def reading(data):
    import q1_own_view as q1
    seat = gt.ALL_SEATS[0]
    sc = 0.76
    v0, w_top, w_bot = -460, 450, -140
    row = 50 + (w_top - w_bot) * sc + 50
    H = int(70 + 3 * row + 2 * LINE)
    g = new(H, "Reading your own screen")
    th = gt.T["top"]["thickness"]
    for k, variant in enumerate(gt.SEATS_V):
        y0 = 70 + k * row
        m = data[(variant, "adult")]
        g.text((X0, y0 + 30), variant.capitalize(), F + 2, weight="600")
        view = S.View(v0, w_top, sc, X0, y0 + 50)
        g.poly([view(0, 0), view(330, 0), view(330, -th), view(0, -th)], stroke=S.WOOD_EDGE, fill=S.WOOD)
        ap0 = gt.APRON_OUT_V
        g.poly([view(ap0, -th), view(ap0 + 32, -th), view(ap0 + 32, -th - gt.T["apron"]["height"]), view(ap0, -th - gt.T["apron"]["height"])],
               stroke=S.WOOD_EDGE, fill=S.WOOD)
        for p in q1.section_profile(seat, variant)[0]:
            g.poly([view(a, b) for a, b in p], stroke=S.INK, sw=1, fill="#8c959f")
        boxes, lit, ex = gt.seat_parts(seat, variant)
        l0 = seat.local(gt.lin((1, lit.c), (-lit.hu, lit.u)))
        l1 = seat.local(gt.lin((1, lit.c), (lit.hu, lit.u)))
        g.line(view(l0[1], l0[2]), view(l1[1], l1[2]), stroke=S.BLUE, sw=5)
        e = gt.eye(seat, "adult", variant)
        _, ev, ew = seat.local(e)
        _, cv, cw = seat.local(lit.c)
        _, nv, nw = seat.local(gt.add(seat.o, lit.n))
        g.line(view(ev, ew), view(cv, cw), stroke=S.INK, sw=2.5)
        g.line(view(cv, cw), view(cv + 200 * nv, cw + 200 * nw), stroke=S.GREEN, sw=2.5, dash="9 6")
        g.circle(view(ev, ew), 9, stroke=S.INK, fill=S.INK)
        g.text((X0, y0 + 50 + (w_top - w_bot) * sc + 30),
               "%.0f° off its face, %.0f mm away, head bowed %.0f°" % (m["off"], m["dist"], m["head"]), F)
    legend(g, X0, H - LINE - 6, [("line", S.INK, "your eye to the screen")])
    legend(g, 420, H - LINE - 6, [("dash", S.GREEN, "its face's normal")])
    g.save("reading-own-screen.svg")


# ------------------------------------------------------------------ 4. reach

REACH_SHADES = ["#f2c4c4", "#c6e3cf", "#8cc79e", "#4f9d69", "#2d6e45", "#1a4d2e", "#0d3320"]


def reach(data):
    import q4_reach as q4
    M = 60
    sc = (W - 2 * X0) / (2 * gt.L2 + 2 * M)
    ph = (2 * gt.W2 + 2 * M) * sc
    row = 50 + ph + 20
    H = int(70 + 2 * row + 2 * LINE + 10)
    g = new(H, "How much of the center you can touch")
    for k, posture in enumerate(("leaning", "standing")):
        y0 = 70 + k * row
        per, (nx, ny, dx, dy) = data[("turn", "adult", posture)]
        n = nx * ny
        count = {}
        for cells in per.values():
            for c in cells:
                count[c] = count.get(c, 0) + 1
        nobody = 100 * (n - len(count)) / n
        txt = "%s: %.0f%% from your seat; %s" % (posture.capitalize(), 100 * len(per[0]) / n,
                                                  "%.0f%% nobody reaches" % nobody if nobody >= 0.5 else "all of it covered")
        g.text((X0, y0 + 30), txt, F, weight="600")
        view = S.View(-gt.L2 - M, gt.W2 + M, sc, X0, y0 + 50)
        S.plan_outline(g, view)
        for i in range(nx):
            for j in range(ny):
                c = min(count.get((i, j), 0), 3)
                p = view(-gt.AL2 + i * dx, -gt.AW2 + (j + 1) * dy)
                g.rect(p[0], p[1], view.len(dx) + 1.5, view.len(dy) + 1.5, stroke=None, fill=REACH_SHADES[c])
        lit_rect(g, view, fill="none")
        clip = "rclip%d" % k
        a, b = view(-gt.AL2, gt.AW2), view(gt.AL2, -gt.AW2)
        g.raw('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath><g clip-path="url(#%s)">' % (
            clip, a[0], a[1], b[0] - a[0], b[1] - a[1], clip))
        sh, R = q4.shoulders(gt.ALL_SEATS[0], "adult", posture)
        for s in sh:
            dz = s[2] - gt.glass_z("turn")
            g.circle(view(s[0], s[1]), view.len(math.sqrt(max(0, R * R - dz * dz))), stroke=S.INK, sw=2.5, dash="9 6")
        g.raw("</g>")
    y = H - 2 * LINE + 4
    legend(g, X0, y, [("box", REACH_SHADES[0], "nobody"), ("box", REACH_SHADES[2], "two seats")])
    legend(g, 290, y, [("box", REACH_SHADES[1], "one seat"), ("box", REACH_SHADES[3], "three or more")])
    legend(g, 560, y, [("dash", S.INK, "your reach")])
    g.save("reach-plan.svg")


# ------------------------------------------------------------------ 5. reading the center

LEG_BINS = [(0, 6, "#e8f1fb"), (6, 12, "#9cc3f0"), (12, 20, "#3d84d9"), (20, 30, "#1f5aa6"), (30, 999, "#0f2f5c")]


def legibility(data):
    import q5_center_reading as q5
    sc = (W - 2 * X0) / (2 * gt.AL2)
    ph = 2 * gt.AW2 * sc
    row = 50 + ph + 30
    H = int(70 + 2 * row + 3 * LINE + 10)
    g = new(H, "Smallest readable text on the center")
    for k, (sid, label) in enumerate(((0, "From a long side (you sit below)"), (2, "From an end (you sit to the right)"))):
        y0 = 70 + k * row
        g.text((X0, y0 + 30), label, F, weight="600")
        seat = gt.ALL_SEATS[sid]
        e = gt.eye(seat, "adult")
        view = S.View(-gt.AL2, gt.AW2, sc, X0, y0 + 50)
        step = 20
        z = gt.glass_z("turn")
        nx, ny = int(2 * gt.AL2 // step), int(2 * gt.AW2 // step)
        dx, dy = 2 * gt.AL2 / nx, 2 * gt.AW2 / ny
        for i in range(nx):
            for j in range(ny):
                x, y = -gt.AL2 + (i + 0.5) * dx, -gt.AW2 + (j + 0.5) * dy
                h = q5.text_h(e, (x, y, z), A.CHAR_PREF_ARCMIN)[0]
                col = next(c for a, b, c in LEG_BINS if a <= h < b)
                p = view(x - dx / 2, y + dy / 2)
                g.rect(p[0], p[1], view.len(dx) + 1.5, view.len(dy) + 1.5, stroke=None, fill=col)
        lit_rect(g, view, fill="none")
    y = H - 3 * LINE + 4
    ents = [("box", c, ("%d-%d mm" % (a, b)) if b < 999 else "over %d mm" % a) for a, b, c in LEG_BINS]
    legend(g, X0, y, ents[:3])
    legend(g, 300, y, ents[3:])
    g.save("center-legibility.svg")


# ------------------------------------------------------------------ 6. knees

def knees(data):
    import q6_knees as q6
    sc = (W - 2 * X0) / 1400
    v0, z_top = -640, 1100
    ph = z_top * sc
    rows = [(("fold", "apron"), "Apron"), (("rise", "Rise well"), "Rise well"),
            (("slide", "Slide front"), "Slide drawer, closed"), (("slide", "Slide front (out)"), "Slide drawer, out")]
    H = int(70 + ph + 30 + (len(rows) + 2) * LINE + 3 * LINE + 50)
    g = new(H, "Knees under the table")
    view = S.View(v0, z_top, sc, X0, 70)
    g.line(view(v0, 0), view(760, 0), stroke=S.MUTED, sw=2)
    g.poly([view(0, gt.TOP_Z), view(760, gt.TOP_Z), view(760, gt.TOP_UNDER), view(0, gt.TOP_UNDER)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    a0, a1 = gt.APRON_OUT_V, gt.APRON_OUT_V + gt.T["apron"]["thickness"]
    g.poly([view(a0, gt.TOP_UNDER), view(a1, gt.TOP_UNDER), view(a1, gt.APRON_BOTTOM), view(a0, gt.APRON_BOTTOM)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    clip_a, clip_b = view(v0, z_top), view(760, 0)
    g.raw('<clipPath id="kclip"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath><g clip-path="url(#kclip)">' % (
        clip_a[0], clip_a[1], clip_b[0] - clip_a[0], clip_b[1] - clip_a[1]))
    g.circle(view(gt.W2, gt.TURN["axis_z"]), view.len(q6.sweep_radius()), stroke=S.PURPLE, sw=2.5, dash="10 6")
    g.raw("</g>")
    for name, v_0, v_1, z0 in q6.elements("rise", False)[1:]:
        g.poly([view(v_0, gt.TOP_UNDER), view(v_1, gt.TOP_UNDER), view(v_1, z0), view(v_0, z0)], stroke=S.AMBER, sw=2.5, dash="7 4")
    for name, v_0, v_1, z0 in q6.elements("slide", True)[1:]:
        g.poly([view(v_0, gt.TOP_UNDER - 2), view(v_1, gt.TOP_UNDER - 2), view(v_1, z0), view(v_0, z0)], stroke=S.RED, sw=2, fill=S.RED, opacity=0.3)
    v_back = -(gt.CHAIR["seated_center_outside_edge"] + gt.CHAIR["seat"][1] / 2)
    v_front = v_back + gt.CHAIR["seat"][1]
    g.poly([view(v_back, gt.SEAT_H), view(v_front, gt.SEAT_H), view(v_front, gt.SEAT_H - 40), view(v_back, gt.SEAT_H - 40)], stroke=S.INK, fill="#e6dccb")
    g.line(view(v_back, gt.SEAT_H), view(v_back - 30, gt.CHAIR["back_height"]), stroke=S.INK, sw=4)
    for person, col in (("tall", S.INK), ("median woman", S.BLUE)):
        bd = q6.body(person)
        (va, za), (vb, zb2) = bd["thigh"]
        vk = bd["v_knee"]
        pts = [(bd["v_back"], gt.SEAT_H + 120), (va - 150, za), (va, za), (vb, zb2), (vk, bd["knee_top"] - 45),
               (vk - 25, 160), (bd["toe"][0] - 40, 90), (bd["toe"][0], 40), (bd["toe"][0], 0), (vk - 150, 0),
               (vk - 120, 120), (vk - 135, 330), (vk - 90, max(bd["popliteal"], gt.SEAT_H - 10)), (v_front, gt.SEAT_H), (bd["v_back"], gt.SEAT_H)]
        g.poly([view(*p) for p in pts], stroke=col, sw=2.5, fill=col, opacity=0.12)
        g.poly([view(*p) for p in pts], stroke=col, sw=2.5)
    y = 70 + ph + 50
    g.text((X0, y), "Room over the knee", F, weight="600")
    g.text((470, y), "tall man", F, fill=S.MUTED, anchor="middle")
    g.text((680, y), "woman", F, fill=S.MUTED, anchor="middle")
    for i, (key, label) in enumerate(rows):
        res, zb = data[key]
        yy = y + LINE * (i + 1)
        g.text((X0, yy), label, F)
        for j, p in enumerate(("tall", "median woman")):
            c = res[p]
            txt = "clear" if c is None else "%+.0f mm" % c
            col = S.GREEN if c is None or c >= q6.OK_MM else S.AMBER if c >= 0 else S.RED
            if c is None and key[1] == "Rise well":
                v_0 = next(e[1] for e in q6.elements("rise", False) if e[0] == "Rise well")
                gap = v_0 - q6.body(p)["v_knee"]
                if gap < q6.OK_MM:
                    txt, col = "%.0f mm short" % gap, S.AMBER
            g.text((470 + 210 * j, yy), txt, F, fill=col, weight="600", anchor="middle")
    yy = y + LINE * (len(rows) + 1)
    g.text((X0, yy), "Turn slab's swing", F)
    g.text((575, yy), "%+.0f mm" % q6.turn_worst(), F, fill=S.GREEN, weight="600", anchor="middle")
    y = H - 3 * LINE + 4
    legend(g, X0, y, [("box", S.INK, "95th-percentile man"), ("dash", S.AMBER, "Rise well"), ("dash", S.PURPLE, "Turn slab's swing")])
    legend(g, 420, y, [("box", S.BLUE, "median woman"), ("box", S.RED, "Slide drawer, out")])
    g.save("knees-section.svg")


# ------------------------------------------------------------------ 7. glare

def glare(data):
    import q7_glare as q7
    gz = gt.glass_z("turn")
    sc = (W - 2 * X0) / 3200
    y_lo, y_hi, z_lo, z_hi = -1150, 2050, -260, 2150
    sh = (z_hi - z_lo) * sc
    psc = (W - 2 * X0) / (2 * gt.AL2)
    ph = 2 * gt.AW2 * psc
    H = int(70 + sh + 60 + ph + 2 * LINE + 30)
    g = new(H, "Reflections in the center glass")
    view = S.View(y_lo, z_hi, sc, X0, 70)
    g.line(view(y_lo, 0), view(q7.DOOR_Y, 0), stroke=S.MUTED, sw=2)
    g.line(view(q7.DOOR_Y, 0), view(q7.DOOR_Y, z_hi - 60), stroke=S.MUTED, sw=2)
    g.line(view(q7.DOOR_Y, 0), view(q7.DOOR_Y, q7.DOOR_Z[1]), stroke="#f0b400", sw=9)
    g.poly([view(-gt.W2, gt.TOP_Z), view(gt.W2, gt.TOP_Z), view(gt.W2, gt.TOP_UNDER), view(-gt.W2, gt.TOP_UNDER)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    g.line(view(-gt.AW2, gz), view(gt.AW2, gz), stroke=S.LIT_EDGE, sw=6)
    L = q7.LAMP
    g.circle(view(L[1], L[2]), 11, stroke=S.INK, fill="#3d2b1f")
    seat = gt.ALL_SEATS[0]
    e = gt.eye(seat, "adult")
    e = (-460.0, e[1], e[2])
    p = q7.reflect_point(e, (-460.0, 0.0, L[2]), gz)
    g.circle(view(e[1], e[2]), 9, stroke=S.INK, fill=S.INK)
    g.line(view(e[1], e[2]), view(p[1], p[2]), stroke=S.INK, sw=2.5)
    g.line(view(p[1], p[2]), view(0, L[2]), stroke=S.INK, sw=2.5)
    g.circle(view(p[1], p[2]), 8, stroke=S.GREEN, fill=S.GREEN)
    for y in (-200.0, 300.0):
        d = (0, y - e[1], -(gz - e[2]))
        t = (q7.DOOR_Y - y) / d[1]
        g.line(view(e[1], e[2]), view(y, gz), stroke=S.AMBER, sw=2.5)
        g.line(view(y, gz), view(q7.DOOR_Y, gz + d[2] * t), stroke=S.AMBER, sw=2.5, dash="9 6")
    g.text(view(L[1] + 90, L[2] + 60), "chandelier", F, halo=True)
    g.text(view(q7.DOOR_Y - 60, q7.DOOR_Z[1] + 40), "north door", F, anchor="end", fill=S.AMBER, halo=True)
    g.text(view(-1100, gt.TOP_UNDER - 130), "lamp reflects on the wood", F, fill=S.GREEN, halo=True)
    y0 = 70 + sh + 50
    s, cells, (nx, ny) = data[("turn", "door", 0)]
    g.text((X0, y0), "Daylight on the picture, south-west seat: %.0f%%" % (100 * s), F, weight="600")
    pv = S.View(-gt.AL2, gt.AW2, psc, X0, y0 + 20)
    lit_rect(g, pv)
    dx, dy = 2 * gt.AL2 / nx, 2 * gt.AW2 / ny
    for (i, j) in cells:
        q = pv(-gt.AL2 + i * dx, -gt.AW2 + (j + 1) * dy)
        g.rect(q[0], q[1], pv.len(dx) + 1.5, pv.len(dy) + 1.5, stroke=None, fill="#f0b400", opacity=0.9)
    y = H - 2 * LINE + 4
    legend(g, X0, y, [("line", S.INK, "eye to the chandelier, via the glass"), ("line", S.AMBER, "eye to the door, via the glass")])
    g.save("glare.svg")


# ------------------------------------------------------------------ 8. seating

def seating(sides, caddy_face):
    import q8_seating as q8
    room = gt.ROOM
    x_lo, x_hi, y_lo, y_hi = -2100, 2080, -1960, 2000
    sc = (W - 2 * X0) / (x_hi - x_lo)
    ph = (y_hi - y_lo) * sc
    H = int(70 + ph + 3 * LINE + 20)
    g = new(H, "Six chairs and the room around them")
    view = S.View(x_lo, y_hi, sc, X0, 70)
    zx, zy = room["east_wall_x"], room["north_wall_y"]
    g.line(view(x_lo, zy), view(zx, zy), stroke=S.INK, sw=4)
    g.line(view(zx, zy), view(zx, y_lo), stroke=S.INK, sw=4)
    d = room["door"]
    g.line(view(d["center_x"] - d["width"] / 2, zy), view(d["center_x"] + d["width"] / 2, zy), stroke="#f0b400", sw=9)
    g.poly([view(-2400, -1200), view(-2038, -1200), view(-2038, 1200), view(-2400, 1200)], stroke=S.MUTED, fill="#e8e3dc")
    S.plan_outline(g, view)
    for lr in q8.leg_rects():
        g.rect(*view(lr[0], lr[3]), view.len(lr[2] - lr[0]), view.len(lr[3] - lr[1]), stroke=S.INK, fill="#5b3a26")
    for s in gt.ALL_SEATS:
        cr = q8.chair_rect(s, gt.CHAIR["seated_center_outside_edge"])
        p = view(cr[0], cr[3])
        g.rect(p[0], p[1], view.len(cr[2] - cr[0]), view.len(cr[3] - cr[1]), stroke=S.INK, sw=1.5, fill="#e6dccb")
    caddy = gt.LEAF["caddy"]
    cx, cy = caddy["at"]
    fd, fw = caddy["footprint"]
    g.rect(*view(cx - fd / 2, cy + fw / 2), view.len(fd), view.len(fw), stroke=S.INK, fill="#8a6a4a")
    stat = lambda v: S.GREEN if v >= A.EDGE_WALK_PAST else S.AMBER

    def dim(p, q, label, col, off):
        g.line(view(*p), view(*q), stroke=col, sw=2.5)
        m = view((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        g.text((m[0] + off[0], m[1] + off[1]), label, F, anchor="middle", fill=col, weight="600", halo=True)
    dim((300, gt.W2), (300, zy), "%.0f" % sides["north wall"], stat(sides["north wall"]), (50, 10))
    dim((gt.L2, -600), (zx, -600), "%.0f" % sides["east wall"], stat(sides["east wall"]), (0, -12))
    dim((-gt.L2, -600), (-2038, -600), "%.0f" % sides["west island"], stat(sides["west island"]), (0, -12))
    y = H - 3 * LINE + 4
    legend(g, X0, y, [("line", S.GREEN, "room to walk behind a seated diner"), ("line", S.AMBER, "room to edge past one"),
                      ("box", "#8a6a4a", "leaf caddy (Leaf only)")])
    g.save("seating-plan.svg")
