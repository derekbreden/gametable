"""Q1. How much of the center screen does each seat's own deployed screen (and the leaf well's
lip) hide from that seat's own eye?"""
import gt
import svg as S

GRID = 8          # mm between sample points on the lit area
# The nearest strip of the picture in front of each seat holds only that seat's own public plate
# (spec center.display.reserved_strip), so a hidden strip inside it costs its player nothing.
RESERVED = gt.SPEC["center"]["display"]["reserved_strip"]["depth"]
STRIP_PASS, STRIP_MARGINAL = RESERVED - 20, RESERVED   # PASS up to 50, MARG to 70, FAIL beyond


def hidden_cells(center, variant, person):
    """{seat id: set of (i, j) hidden cells}, plus the grid."""
    lit = gt.center_lit(center)
    nx, ny = int(round(2 * gt.AL2 / GRID)), int(round(2 * gt.AW2 / GRID))
    dx, dy = 2 * gt.AL2 / nx, 2 * gt.AW2 / ny
    boxes = gt.scene_boxes(center, variant)
    out = {}
    for seat in gt.ALL_SEATS:
        e = gt.eye(seat, person, variant)
        hid = set()
        for i in range(nx):
            x = -gt.AL2 + (i + 0.5) * dx
            for j in range(ny):
                y = -gt.AW2 + (j + 0.5) * dy
                p = (x, y, lit.c[2] + 0.01)
                if gt.hit_any(boxes, p, e):
                    hid.add((i, j))
        out[seat.id] = hid
    return out, (nx, ny, dx, dy)


def strip_on_centreline(center, variant, person, seat):
    """Depth (mm, inboard from the lit near edge) hidden on the seat's own centreline."""
    boxes = gt.scene_boxes(center, variant)
    e = gt.eye(seat, person, variant)
    z = gt.glass_z(center) + 0.01
    v0, v1 = seat.lit_near_v, seat.lit_far_v

    def hidden(v):
        p = seat.w(0, v, 0)
        return gt.hit_any(boxes, (p[0], p[1], z), e) is not None

    if not hidden(v0 + 0.01):
        return 0.0
    lo, hi = v0, v1
    if hidden(hi):
        return hi - v0
    for _ in range(40):
        m = (lo + hi) / 2
        if hidden(m):
            lo = m
        else:
            hi = m
    return lo - v0


def run():
    R = gt.Results("Q1 own view")
    data = {}
    for center, variant in gt.COMBOS:
        for person in ("adult", "child", "tall"):
            cells, (nx, ny, dx, dy) = hidden_cells(center, variant, person)
            share = {sid: len(c) / (nx * ny) for sid, c in cells.items()}
            strip = {s.id: strip_on_centreline(center, variant, person, s) for s in gt.ALL_SEATS}
            data[(center, variant, person)] = dict(cells=cells, grid=(nx, ny, dx, dy), share=share, strip=strip)
            long_strip = max(strip[s.id] for s in gt.ALL_SEATS if s.long)
            end_strip = max(strip[s.id] for s in gt.ALL_SEATS if not s.long)
            worst_share = max(share.values())
            st = gt.status(long_strip, lambda v: v <= STRIP_PASS, lambda v: v <= STRIP_MARGINAL)
            note = ""
            if person == "child":
                st, note = gt.accept(st, "child")
            R.add("hidden strip, %s" % gt.PEOPLE[person]["label"], "%s-%s" % (center, variant),
                  "long side %.0f mm, end %.0f mm; up to %.1f%% of the screen" % (long_strip, end_strip, 100 * worst_share), st, note)
    figure_section(data)
    figure_plan(data)
    return R, data


def section_profile(seat, variant):
    """(v, w) polygons of the seat screen at the seat's centreline."""
    boxes, lit, ex = gt.seat_parts(seat, variant)
    polys = []
    for b in boxes:
        pts = []
        for c in b.corners():
            u, v, w = seat.local(c)
            pts.append((v, w))
        polys.append(hull(pts))
    lu = [seat.local(gt.lin((1, lit.c), (k * lit.hu, lit.u))) for k in (-1, 1)]
    return polys, [(p[1], p[2]) for p in lu]


def hull(pts):
    pts = sorted(set((round(a, 3), round(b, 3)) for a, b in pts))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def figure_section(data):
    seat = gt.ALL_SEATS[0]
    sc = 0.40
    pw = 500
    W, H = 3 * pw + 40, 560
    g = S.SVG(W, H)
    g.title("Own view: what each seat screen hides of the center screen",
            "Section through a long-side seat's centreline, to scale. Dashed brown: the Leaf well's 45° slope. Red: the lit strip the spec adult cannot see.")
    cols = {"adult": S.INK, "child": S.AMBER, "tall": S.PURPLE}
    lw = gt.LEAF["well_depth"]
    th = gt.T["top"]["thickness"]
    st_w = gt.W2 - gt.OW2
    for k, variant in enumerate(gt.SEATS_V):
        ox = 20 + k * pw
        v_min, v_max = -640, 560
        view = S.View(v_min, 600, sc, ox, 80)
        g.text((ox + 10, 100), variant.capitalize(), 18, weight="600")
        g.poly([view(0, 0), view(st_w, 0), view(st_w, -th), view(0, -th)], stroke=S.WOOD_EDGE, fill=S.WOOD)
        a0 = gt.APRON_OUT_V
        a1 = a0 + gt.T["apron"]["thickness"]
        g.poly([view(a0, -th), view(a1, -th), view(a1, -th - gt.T["apron"]["height"]), view(a0, -th - gt.T["apron"]["height"])], stroke=S.WOOD_EDGE, fill=S.WOOD)
        ch = gt.LEAF["well_lip"]["chamfer"]
        g.line(view(st_w - ch, 0), view(st_w, -ch), stroke=S.WOOD_EDGE, sw=1.6, dash="4 2")
        g.line(view(st_w, -lw), view(v_max, -lw), stroke=S.LIT_EDGE, sw=2.5, dash="7 4")
        g.line(view(st_w, 0.0), view(v_max, 0.0), stroke=S.LIT_EDGE, sw=2.5)
        polys, lit_seg = section_profile(seat, variant)
        for p in polys:
            g.poly([view(a, b) for a, b in p], stroke=S.INK, sw=0.8, fill="#8c959f", opacity=0.9)
        g.line(view(*lit_seg[0]), view(*lit_seg[1]), stroke=S.BLUE, sw=3.5)
        for person in ("child", "adult", "tall"):
            e = gt.eye(seat, person, variant)
            ev, ew = seat.local(e)[1], e[2] - gt.TOP_Z
            g.circle(view(ev, ew), 5, stroke=cols[person], fill=cols[person])
            for center, wz in (("leaf", -lw), ("turn", 0.0)):
                strip = data[(center, variant, person)]["strip"][seat.id]
                vb = seat.lit_near_v + strip
                g.line(view(ev, ew), view(vb, wz), stroke=cols[person], sw=1, dash=None if center == "turn" else "4 3", opacity=0.85)
                if person == "adult" and strip > 0:
                    g.line(view(seat.lit_near_v, wz), view(vb, wz), stroke=S.RED, sw=7, opacity=0.85)
        g.text(view(0, 22), "edge", 11, anchor="middle", fill=S.MUTED)
        g.text(view(v_max, 8), "turn", 11.5, anchor="end", fill=S.LIT_EDGE)
        g.text(view(v_max, -lw - 30), "leaf", 11.5, anchor="end", fill=S.LIT_EDGE)
        y = 80 + (600 + 190) * sc + 20
        g.text((ox + 10, y), "hidden strip of the lit area   leaf / turn", 12.5, fill=S.MUTED)
        for i, person in enumerate(("adult", "child", "tall")):
            la = data[("leaf", variant, person)]["strip"][seat.id]
            lb = data[("turn", variant, person)]["strip"][seat.id]
            g.circle((ox + 16, y + 21 + 22 * i), 4.5, stroke=cols[person], fill=cols[person])
            g.text((ox + 28, y + 26 + 22 * i), "%s" % gt.PEOPLE[person]["label"], 13.5)
            g.text((ox + 230, y + 26 + 22 * i), "%3.0f mm  /  %3.0f mm" % (la, lb), 13.5, fill=cols[person], weight="600")
        if k == 0:
            S.scale_bar(g, view, ox + 20, 80 + (600 + 160) * sc, 200)
    g.legend(24, H - 22, [("line", S.INK, "sightline to the turn screen")])
    g.legend(300, H - 22, [("dash", S.INK, "sightline to the leaf screen (25 mm down)")])
    g.legend(700, H - 22, [("line", S.BLUE, "seat screen's lit face")])
    g.legend(960, H - 22, [("box", S.RED, "hidden strip, spec adult")])
    g.save("own-view-section.svg")


def figure_plan(data):
    cw, ch, M = 500, 430, 440
    W, H = 3 * (cw + 12) + 30, 80 + 2 * (ch + 10) + 50
    g = S.SVG(W, H)
    g.title("Own view in plan: the lit area two seats cannot see from their own eyes, spec adult",
            "Each seat's own screen, and with Leaf the well's sloped sides, cast these shadows. Percentages are shares of the whole lit area.")
    for k, (center, variant) in enumerate(gt.COMBOS):
        col, row = k % 3, k // 3
        sc = (cw - 10) / (2 * gt.L2 + 2 * M)
        ox, oy = 24 + col * (cw + 12), 80 + row * (ch + 10)
        view = S.View(-gt.L2 - M, gt.W2 + M, sc, ox, oy + 20)
        S.plan_outline(g, view)
        d = data[(center, variant, "adult")]
        nx, ny, dx, dy = d["grid"]
        for sid, colr in ((0, S.RED), (2, S.AMBER)):
            cells = d["cells"][sid]
            for i in range(nx):
                run = []
                for jj in sorted(jj for (ii, jj) in cells if ii == i):
                    if run and jj == run[-1] + 1:
                        run.append(jj)
                    else:
                        if run:
                            _cell_run(g, view, i, run, dx, dy, colr)
                        run = [jj]
                if run:
                    _cell_run(g, view, i, run, dx, dy, colr)
        for sid in (0, 2):
            seat = gt.ALL_SEATS[sid]
            e = gt.eye(seat, "adult", variant)
            g.circle(view(e[0], e[1]), 4, stroke=S.RED if sid == 0 else S.AMBER, fill=S.RED if sid == 0 else S.AMBER)
        g.text((ox, oy + 12), "%s + %s" % (center.capitalize(), variant.capitalize()), 15, weight="600")
        g.text((ox + cw - 20, oy + 12), "south-west %.1f%%   east %.1f%%" % (100 * d["share"][0], 100 * d["share"][2]), 12.5, anchor="end", fill=S.MUTED)
    g.legend(24, H - 40, [("box", S.RED, "hidden from the south-west seat (eye marked)")])
    g.legend(420, H - 40, [("box", S.AMBER, "hidden from the east seat (eye marked)")])
    g.save("own-view-plan.svg")


def _cell_run(g, view, i, run, dx, dy, colr):
    x0 = -gt.AL2 + i * dx
    y0 = -gt.AW2 + run[0] * dy
    y1 = -gt.AW2 + (run[-1] + 1) * dy
    p0, p1 = view(x0, y1), view(x0 + dx, y0)
    g.rect(p0[0], p0[1], p1[0] - p0[0] + 0.3, p1[1] - p0[1], stroke=None, fill=colr, opacity=0.9)


if __name__ == "__main__":
    import time
    t = time.time()
    R, data = run()
    for r in R.rows:
        print(r["variant"], r["check"], r["value"], r["status"])
    print("%.1fs" % (time.time() - t))
