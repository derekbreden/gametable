"""Q8. Seating: elbow room, chairs against legs, and the room around six seated people."""
import math

import anthro as A
import gt
import svg as S

CH = gt.CHAIR
SEAT_W, SEAT_D = CH["seat"]
LEG = gt.LEG
LEG_OUT = LEG["inset_from_top_edge"]
LEG_IN_TOP = LEG_OUT + LEG["section_top"]
LEG_IN_FLOOR = LEG_OUT + LEG["section_floor"]


def chair_rect(seat, out):
    """Chair seat footprint in plan (x0, y0, x1, y1), `out` = centre distance outside the edge."""
    c = seat.w(0, -out, 0)
    hw, hd = SEAT_W / 2, SEAT_D / 2
    if seat.long:
        return (c[0] - hw, c[1] - hd, c[0] + hw, c[1] + hd)
    return (c[0] - hd, c[1] - hw, c[0] + hd, c[1] + hw)


def leg_rects():
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * (gt.L2 - LEG_OUT), sx * (gt.L2 - LEG_IN_TOP)))
            y0, y1 = sorted((sy * (gt.W2 - LEG_OUT), sy * (gt.W2 - LEG_IN_TOP)))
            out.append((x0, y0, x1, y1))
    return out


def rect_gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0)
    dy = max(b[1] - a[3], a[1] - b[3], 0)
    if dx == 0 and dy == 0:
        return -1.0
    return math.hypot(dx, dy)


def run():
    R = gt.Results("Q8 seating")
    seats = gt.ALL_SEATS
    pitch = abs(seats[1].o[0] - seats[0].o[0])
    R.add("place width per diner, long side", "all", "%.0f mm centre to centre (NKBA asks %.0f; 95th-pct man's shoulders %.0f)" % (
        pitch, A.PLACE_WIDTH, A.ANSUR["shoulder_breadth_bideltoid"]["M"][2]), gt.status(pitch, lambda v: v >= A.PLACE_WIDTH))
    # places along the edge must not run into the corner or a neighbour's place
    corner_gaps = []
    for s in seats:
        a = s.w(-A.PLACE_WIDTH / 2, 0, 0)
        b = s.w(A.PLACE_WIDTH / 2, 0, 0)
        for p in (a, b):
            corner_gaps.append(gt.L2 - abs(p[0]) if s.long else gt.W2 - abs(p[1]))
    R.add("each 610 mm place stays clear of the corners", "all", "nearest place ends %.0f mm from a corner" % min(corner_gaps),
          gt.status(min(corner_gaps), lambda v: v >= 100, lambda v: v >= 0))
    knee_long = gt.T["length"] - 2 * LEG_IN_TOP
    knee_end = gt.T["width"] - 2 * LEG_IN_TOP
    R.add("knee room between legs", "all", "long side %.0f mm for two, end %.0f mm for one" % (knee_long, knee_end),
          gt.status(min(knee_long / 2, knee_end), lambda v: v >= A.PLACE_WIDTH))
    hip = max(A.ANSUR["hip_breadth"]["F"][2], A.ANSUR["hip_breadth"]["M"][2])
    gaps = []
    for s in seats:
        for out, label in ((CH["tucked_center_outside_edge"], "tucked"), (CH["seated_center_outside_edge"], "seated")):
            cr = chair_rect(s, out)
            for lr in leg_rects():
                gaps.append((rect_gap(cr, lr), s.name, label))
    g0 = min(gaps)
    R.add("chair seat to the nearest leg", "all", "%.0f mm (%s seat, %s)" % g0, gt.status(g0[0], lambda v: v >= 75, lambda v: v >= 25),
          "chairs are %d wide; widest hips in ANSUR II %.0f" % (SEAT_W, hip))
    cg = []
    for i, a in enumerate(seats):
        for b in seats[i + 1:]:
            cg.append((rect_gap(chair_rect(a, CH["seated_center_outside_edge"]), chair_rect(b, CH["seated_center_outside_edge"])), a.name, b.name))
    c0 = min(cg)
    R.add("seated chairs to each other", "all", "%.0f mm between %s and %s" % c0, gt.status(c0[0], lambda v: v >= 300, lambda v: v >= 150))
    # room
    back = CH["seated_center_outside_edge"] + SEAT_D / 2
    room = gt.ROOM
    sides = {"north wall": room["north_wall_y"] - gt.W2, "east wall": room["east_wall_x"] - gt.L2, "west island": 2038 - gt.L2}
    for name, d in sides.items():
        st = gt.status(d, lambda v: v >= A.EDGE_WALK_PAST, lambda v: v >= A.EDGE_EDGE_PAST)
        st, note = gt.accept(st, "walkway") if st == "MARGINAL" else (st, "")
        R.add("table edge to %s" % name, "all", "%.0f mm (NKBA: %.0f to edge past a seated diner, %.0f to walk past)" % (d, A.EDGE_EDGE_PAST, A.EDGE_WALK_PAST),
              st, note)
    caddy = gt.LEAF["caddy"]
    cx, cy = caddy["at"]
    fd, fw = caddy["footprint"]
    face = cx - fd / 2
    east_chair = chair_rect(gt.ALL_SEATS[2], CH["seated_center_outside_edge"])
    behind = cy - fw / 2 - east_chair[3]
    R.add("leaf caddy clear of the walk behind the east seat", "leaf",
          "caddy's south end %.0f mm north of the seated east chair" % behind, gt.status(behind, lambda v: v >= 300, lambda v: v >= 0))
    corner = math.hypot(face - gt.L2, cy - fw / 2 - gt.W2)
    st = gt.status(corner, lambda v: v >= A.EDGE_EDGE_PAST, lambda v: v >= A.EDGE_NO_TRAFFIC)
    st, note = gt.accept(st, "walkway") if st == "MARGINAL" else (st, "")
    R.add("table's north-east corner to the leaf caddy", "leaf", "%.0f mm (NKBA walkway %.0f)" % (corner, A.EDGE_EDGE_PAST), st, note)
    figure(sides, face)
    return R, None


def figure(sides, caddy_face):
    W, H = 1130, 1180
    g = S.SVG(W, H)
    g.title("Seating: six chairs, the legs, and the room around them",
            "Plan of the dining zone, to scale. Solid chairs: seated position. Dashed: tucked in. Bars along the edge: a 610 mm place (NKBA).")
    room = gt.ROOM
    sc = 0.24
    view = S.View(-2150, 2060, sc, 40, 90)
    g.text(view(0, -1900), "open to the living room", 12.5, anchor="middle", fill=S.MUTED)
    zx, zy = room["east_wall_x"], room["north_wall_y"]
    g.line(view(-2150, zy), view(zx, zy), stroke=S.INK, sw=3)
    g.line(view(zx, zy), view(zx, -zy), stroke=S.INK, sw=3)
    d = room["door"]
    g.line(view(d["center_x"] - d["width"] / 2, zy), view(d["center_x"] + d["width"] / 2, zy), stroke="#f0b400", sw=7)
    g.text(view(0, zy + 60), "north sliding door", 12.5, anchor="middle", fill=S.AMBER)
    g.poly([view(-2400, -1200), view(-2038, -1200), view(-2038, 1200), view(-2400, 1200)], stroke=S.MUTED, fill="#e8e3dc")
    g.text(view(-2100, 1260), "kitchen island", 12, fill=S.MUTED)
    S.plan_outline(g, view)
    for lr in leg_rects():
        g.rect(*view(lr[0], lr[3]), view.len(lr[2] - lr[0]), view.len(lr[3] - lr[1]), stroke=S.INK, fill="#5b3a26")
    for s in gt.ALL_SEATS:
        for out, dash in ((CH["tucked_center_outside_edge"], "4 3"), (CH["seated_center_outside_edge"], None)):
            cr = chair_rect(s, out)
            p = view(cr[0], cr[3])
            if dash:
                g.raw('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="none" stroke="%s" stroke-width="1" stroke-dasharray="4 3"/>' % (
                    p[0], p[1], view.len(cr[2] - cr[0]), view.len(cr[3] - cr[1]), S.MUTED))
            else:
                g.rect(p[0], p[1], view.len(cr[2] - cr[0]), view.len(cr[3] - cr[1]), stroke=S.INK, fill="#e6dccb")
        a = s.w(-A.PLACE_WIDTH / 2, 12, 0)
        b = s.w(A.PLACE_WIDTH / 2, 12, 0)
        g.line(view(a[0], a[1]), view(b[0], b[1]), stroke=S.GREEN, sw=4)
    caddy = gt.LEAF["caddy"]
    cx, cy = caddy["at"]
    fd, fw = caddy["footprint"]
    g.rect(*view(cx - fd / 2, cy + fw / 2), view.len(fd), view.len(fw), stroke=S.INK, fill="#8a6a4a")
    g.text(view(cx - fd / 2 - 30, cy + fw / 2 + 50), "leaf caddy", 12, anchor="end", halo=True)

    def dim(p, q, label, col=S.INK, off=(0, 0)):
        g.line(view(*p), view(*q), stroke=col, sw=1.2)
        for r in (p, q):
            g.circle(view(*r), 2.5, stroke=col, fill=col)
        m = view((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        g.text((m[0] + off[0], m[1] + off[1]), label, 12.5, anchor="middle", fill=col, weight="600", halo=True)
    stat = lambda v: S.GREEN if v >= A.EDGE_WALK_PAST else S.AMBER if v >= A.EDGE_EDGE_PAST else S.RED
    dim((300, gt.W2), (300, zy), "%.0f" % sides["north wall"], stat(sides["north wall"]), (30, 0))
    dim((gt.L2, -600), (zx, -600), "%.0f" % sides["east wall"], stat(sides["east wall"]), (0, -8))
    c_end = gt.LEAF["caddy"]["at"][1] - gt.LEAF["caddy"]["footprint"][1] / 2
    corner = math.hypot(caddy_face - gt.L2, c_end - gt.W2)
    dim((gt.L2, gt.W2), (caddy_face, c_end), "%.0f" % corner, stat(corner), (0, 22))
    dim((-gt.L2, -600), (-2038, -600), "%.0f" % sides["west island"], stat(sides["west island"]), (0, -8))
    dim((-460, -gt.W2 - 60), (460, -gt.W2 - 60), "920 between places", S.INK, (0, 18))
    g.legend(40, H - 70, [("line", S.GREEN, "610 mm place at the edge (NKBA)"), ("box", "#5b3a26", "leg, 130 mm square at the top")])
    g.legend(420, H - 70, [("line", S.GREEN, "edge to wall: room to walk behind a seated diner (44 in)"), ("line", S.AMBER, "only room to edge past a seated diner (36 in)"), ("line", S.RED, "less than 36 in")])
    g.save("seating-plan.svg")


if __name__ == "__main__":
    R, _ = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"], "|", r["note"])
