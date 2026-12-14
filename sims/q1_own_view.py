"""Q1. How much of the center screen does each seat's own deployed screen (and the leaf well's
lip) hide from that seat's own eye?"""
import gt
import figs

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
    figs.own_view(data)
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


if __name__ == "__main__":
    import time
    t = time.time()
    R, data = run()
    for r in R.rows:
        print(r["variant"], r["check"], r["value"], r["status"])
    print("%.1fs" % (time.time() - t))
