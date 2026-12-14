"""Q3. Reading one's own seat screen: angle off the screen's normal, distance, and the neck
flexion the gaze implies.

Gaze declination is the angle of the eye-to-screen-centre line below horizontal. With the head
upright the eyes alone cover a gaze about 15-20 deg down (OSHA monitor guidance), so the head
inclination needed is taken as gaze - 17.5 deg, compared with ISO 11226 (0-25 deg acceptable for
long holds, 25-85 deg for short ones). These are the same rules office monitors are checked with.
"""
import math

import anthro as A
import gt
import svg as S

SEAT = gt.ALL_SEATS[0]


def measure(variant, eye):
    lit = gt.seat_parts(SEAT, variant)[1]
    d = gt.sub(eye, lit.c)
    dist = gt.norm(d)
    off = math.degrees(math.acos(gt.dot(d, lit.n) / dist))
    horiz = math.hypot(d[0], d[1])
    gaze = math.degrees(math.atan2(d[2], horiz))
    low = gt.lin((1, lit.c), (-lit.hu, lit.u))
    dl = gt.sub(eye, low)
    gaze_low = math.degrees(math.atan2(dl[2], math.hypot(dl[0], dl[1])))
    head = max(0.0, gaze - A.NEUTRAL_GAZE_DOWN)
    char = 2 * dist * math.tan(math.radians(A.CHAR_MIN_ARCMIN / 60 / 2)) / max(0.05, math.cos(math.radians(off)))
    return dict(dist=dist, off=off, gaze=gaze, gaze_low=gaze_low, head=head, char=char)


def own_visible(variant, person):
    """Share of the owner's own lit area the owner can see. Below the top surface (the Rise bar's
    lowest edge in its slot) a point shows only if the sightline clears the slot's near lip."""
    boxes = gt.scene_boxes("turn", variant)
    tops = gt.top_boxes("turn")
    others = [b for b in boxes if b not in tops]
    lit = gt.seat_parts(SEAT, variant)[1]
    e = gt.eye(SEAT, person, variant)
    _, ev, ew = SEAT.local(e)
    pts = lit.grid(8, 98)
    ok = 0
    for p in pts:
        _, pv, pw = SEAT.local(p)
        if pw < 0 and variant == "rise":
            lip = gt.SV["rise"]["slot_center_v"] - gt.SV["rise"]["slot"][1] / 2
            w_at = pw + (ew - pw) * (pv - lip) / (pv - ev)
            if w_at < 0 or gt.hit_any(others, p, e):
                continue
        elif gt.hit_any(boxes, p, e):
            continue
        ok += 1
    return ok / len(pts)


def run():
    R = gt.Results("Q3 own reading")
    data = {}
    for variant in gt.SEATS_V:
        for person in ("adult", "child", "tall"):
            m = measure(variant, gt.eye(SEAT, person, variant))
            data[(variant, person)] = m
        if variant == "slide":
            data[("slide", "adult leaning in")] = measure(variant, gt.eye(SEAT, "adult"))
        a = data[(variant, "adult")]
        heads = [data[(variant, p)]["head"] for p in ("adult", "child", "tall")]
        R.add("angle off the screen's normal", variant, "%.0f deg (child %.0f, tall %.0f)" % (a["off"], data[(variant, "child")]["off"], data[(variant, "tall")]["off"]),
              gt.status(max(data[(variant, p)]["off"] for p in ("adult", "child", "tall")), lambda v: v <= 20, lambda v: v <= 35))
        R.add("viewing distance", variant, "%.0f mm (child %.0f, tall %.0f)" % (a["dist"], data[(variant, "child")]["dist"], data[(variant, "tall")]["dist"]),
              gt.status(min(data[(variant, p)]["dist"] for p in ("adult", "child", "tall")), lambda v: v >= A.VIEW_DIST_MIN, lambda v: v >= 350))
        R.add("neck: head inclination needed", variant,
              "gaze %.0f deg down -> head %.0f deg (child %.0f, tall %.0f)" % (a["gaze"], a["head"], heads[1], heads[2]),
              *gt.accept(gt.status(max(heads), lambda v: v <= A.HEAD_OK, lambda v: v <= 40), "neck"))
        vis = min(own_visible(variant, p) for p in ("adult", "child", "tall"))
        R.add("own screen's lit area in clear view of its owner", variant, "%.0f%% (worst of the three people)" % (100 * vis),
              gt.status(vis, lambda v: v >= 0.999, lambda v: v >= 0.95))
    figure(data)
    return R, data


def figure(data):
    pw, sc = 500, 0.42
    W, H = 3 * pw + 40, 600
    g = S.SVG(W, H)
    g.title("Reading your own screen: angle, distance and neck",
            "Section through a long-side seat, to scale, spec adult. Grey arc: the eyes alone cover 15-20° below horizontal; the head does the rest.")
    for k, variant in enumerate(gt.SEATS_V):
        ox = 20 + k * pw
        view = S.View(-650, 520, sc, ox, 90)
        g.text((ox + 10, 100), variant.capitalize(), 18, weight="600")
        th = gt.T["top"]["thickness"]
        g.poly([view(0, 0), view(330, 0), view(330, -th), view(0, -th)], stroke=S.WOOD_EDGE, fill=S.WOOD)
        a0 = gt.APRON_OUT_V
        g.poly([view(a0, -th), view(a0 + 32, -th), view(a0 + 32, -th - 76), view(a0, -th - 76)], stroke=S.WOOD_EDGE, fill=S.WOOD)
        boxes, lit, ex = gt.seat_parts(SEAT, variant)
        import q1_own_view as q1
        for p in q1.section_profile(SEAT, variant)[0]:
            g.poly([view(a, b) for a, b in p], stroke=S.INK, sw=0.8, fill="#8c959f")
        l0 = SEAT.local(gt.lin((1, lit.c), (-lit.hu, lit.u)))
        l1 = SEAT.local(gt.lin((1, lit.c), (lit.hu, lit.u)))
        g.line(view(l0[1], l0[2]), view(l1[1], l1[2]), stroke=S.BLUE, sw=4)
        e = gt.eye(SEAT, "adult", variant)
        _, ev, ew = SEAT.local(e)
        _, cv, cw = SEAT.local(lit.c)
        _, nv, nw = SEAT.local(gt.add(SEAT.o, lit.n))
        g.line(view(ev, ew), view(cv, cw), stroke=S.INK, sw=1.6)
        g.line(view(cv, cw), view(cv + 160 * nv, cw + 160 * nw), stroke=S.GREEN, sw=1.6, dash="6 4")
        g.circle(view(ev, ew), 6, stroke=S.INK, fill=S.INK)
        # neutral gaze band
        r = 120
        p0 = view(ev, ew)
        for ang, col in ((15, "#8c959f"), (20, "#8c959f")):
            q = view(ev + r * math.cos(math.radians(ang)), ew - r * math.sin(math.radians(ang)))
            g.line(p0, q, stroke=col, sw=1)
        g.line(p0, view(ev + 150, ew), stroke=S.FAINT, sw=1)
        m = data[(variant, "adult")]
        y = 90 + (520 + 220) * sc + 22
        col = {"PASS": S.GREEN, "MARGINAL": S.AMBER, "FAIL": S.RED, "ACCEPTED": S.MUTED}
        hs = gt.accept(gt.status(m["head"], lambda v: v <= 25, lambda v: v <= 40), "neck")[0]
        os_ = gt.status(m["off"], lambda v: v <= 20, lambda v: v <= 35)
        ds = gt.status(m["dist"], lambda v: v >= 500, lambda v: v >= 350)
        rows = [("gaze below horizontal", "%.0f°" % m["gaze"], None),
                ("head inclination needed", "%.0f°" % m["head"], hs),
                ("angle off the screen's normal", "%.0f°" % m["off"], os_),
                ("eye to screen centre", "%.0f mm" % m["dist"], ds)]
        if variant == "slide":
            li = data[("slide", "adult leaning in")]
            rows.append(("leaning in to the edge: head", "%.0f°" % li["head"], gt.accept(gt.status(li["head"], lambda v: v <= 25), "neck")[0]))
        for i, (lab, val, st) in enumerate(rows):
            g.text((ox + 14, y + 22 * i), lab, 13.5)
            g.text((ox + 300, y + 22 * i), val, 13.5, weight="600", fill=col[st] if st else S.INK)
            if st:
                g.text((ox + 370, y + 22 * i), st.lower(), 12.5, fill=col[st])
        if k == 0:
            S.scale_bar(g, view, ox + 20, 90 + (520 + 150) * sc, 200)
    g.legend(24, H - 28, [("line", S.INK, "eye to the screen's centre")])
    g.legend(300, H - 28, [("dash", S.GREEN, "the screen's normal")])
    g.legend(560, H - 28, [("line", S.BLUE, "lit face")])
    g.save("reading-own-screen.svg")


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
    for k, m in data.items():
        print(k, {a: round(b, 1) for a, b in m.items()})
