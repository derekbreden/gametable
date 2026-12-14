"""Q7. Glare: where do the chandelier and the north door mirror in the center screen's glass?

The cover glass is treated as a flat mirror at its top surface. For an eye E and a point source L,
the reflection is where the line from E to L's mirror image crosses the glass plane. People and
chairs are not counted as blocking the door.
"""
import math

import gt
import svg as S

ROOM = gt.ROOM
LAMP = (ROOM["chandelier"]["at"][0], ROOM["chandelier"]["at"][1], ROOM["chandelier"]["bottom_z"])
DOOR = ROOM["door"]
DOOR_Y = ROOM["north_wall_y"]
DOOR_X = (DOOR["center_x"] - DOOR["width"] / 2, DOOR["center_x"] + DOOR["width"] / 2)
DOOR_Z = (0.0, DOOR["height"])


def reflect_point(e, l, gz):
    he, hl = e[2] - gz, l[2] - gz
    t = he / (he + hl)
    return (e[0] + (l[0] - e[0]) * t, e[1] + (l[1] - e[1]) * t, gz)


def inside(p, m=0.0):
    return abs(p[0]) <= gt.AL2 + m and abs(p[1]) <= gt.AW2 + m


def rect_distance(p):
    """Signed distance from p (xy) to the lit rectangle: + outside, - inside."""
    dx, dy = abs(p[0]) - gt.AL2, abs(p[1]) - gt.AW2
    if dx > 0 or dy > 0:
        return math.hypot(max(dx, 0), max(dy, 0))
    return max(dx, dy)


def critical_lamp_z(e, gz):
    """Lowest point of a lamp over the centre whose reflection just reaches the lit area."""
    he = e[2] - gz
    lo, hi = 1e-3, 1.0
    # t: fraction from eye toward the lamp's plan position where the lit area begins
    f = lambda t: inside((e[0] * (1 - t), e[1] * (1 - t)))
    for _ in range(60):
        m = (lo + hi) / 2
        if f(m):
            hi = m
        else:
            lo = m
    t = hi
    return gz + he * (1 / t - 1)


def max_lamp_radius(e, gz, lz):
    """Largest horizontal radius about the centre that a lamp at height lz may reach without
    mirroring into the lit area (distance from the centre to the lit area mapped to that height)."""
    he, hl = e[2] - gz, lz - gz
    k = (he + hl) / he
    best = 1e9
    n = 200
    for i in range(n + 1):
        for (x, y) in ((-gt.AL2 + 2 * gt.AL2 * i / n, -gt.AW2), (-gt.AL2 + 2 * gt.AL2 * i / n, gt.AW2),
                       (-gt.AL2, -gt.AW2 + 2 * gt.AW2 * i / n), (gt.AL2, -gt.AW2 + 2 * gt.AW2 * i / n)):
            mx, my = e[0] + (x - e[0]) * k, e[1] + (y - e[1]) * k
            best = min(best, math.hypot(mx, my))
    # the mapped rectangle contains the lamp axis only if the reflection of the axis is inside
    if inside(reflect_point(e, (0, 0, lz), gz)):
        return 0.0
    return best


def door_share(e, gz, step=10):
    nx, ny = int(2 * gt.AL2 // step), int(2 * gt.AW2 // step)
    hit = 0
    cells = set()
    for i in range(nx):
        x = -gt.AL2 + (i + 0.5) * 2 * gt.AL2 / nx
        for j in range(ny):
            y = -gt.AW2 + (j + 0.5) * 2 * gt.AW2 / ny
            d = (x - e[0], y - e[1], -(gz - e[2]))     # reflected direction (z flipped)
            if d[1] <= 0:
                continue
            t = (DOOR_Y - y) / d[1]
            dx, dz = x + d[0] * t, gz + d[2] * t
            if DOOR_X[0] <= dx <= DOOR_X[1] and DOOR_Z[0] <= dz <= DOOR_Z[1]:
                hit += 1
                cells.add((i, j))
    return hit / (nx * ny), cells, (nx, ny)


def run():
    R = gt.Results("Q7 glare")
    data = {}
    for center in gt.CENTERS:
        gz = gt.glass_z(center)
        worst_margin, worst_crit, worst_rad = 1e9, 0, 1e9
        for seat in gt.ALL_SEATS:
            for person in ("adult", "child", "tall"):
                e = gt.eye(seat, person)
                p = reflect_point(e, LAMP, gz)
                m = rect_distance(p)
                crit = critical_lamp_z(e, gz)
                rad = max_lamp_radius(e, gz, LAMP[2])
                data[(center, seat.id, person)] = dict(p=p, margin=m, crit=crit, rad=rad)
                worst_margin = min(worst_margin, m)
                worst_crit = max(worst_crit, crit)
                worst_rad = min(worst_rad, rad)
        R.add("chandelier's lowest point mirrors outside the lit area", center,
              "outside by %.0f mm at the nearest seat; enters the picture below z %.0f (%.0f above the glass)" % (worst_margin, worst_crit, worst_crit - gz),
              gt.status(worst_margin, lambda v: v >= 50, lambda v: v >= 0))
        spec_crit = data[(center, 0, "adult")]["crit"] - gz
        R.add("design claim: any lamp over 250 mm above the glass stays out of the picture", center,
              "true for the spec adult at a long seat (%.0f mm); not for an end seat or a tall adult (up to %.0f mm)" % (spec_crit, worst_crit - gz),
              "PASS" if worst_crit - gz <= 250 else "FAIL", "the spec's lamp at 1700 still passes; the sentence in design.md does not")
        R.add("how wide the chandelier may be at z %d" % LAMP[2], center,
              "parts at that height within %.0f mm of the centre stay out of the picture (a %.0f mm wide fixture)" % (worst_rad, 2 * worst_rad),
              "INFO", "the spec gives no diameter for the chandelier")
        shares = {}
        for seat in gt.ALL_SEATS:
            s, cells, grid = door_share(gt.eye(seat, "adult"), gz)
            shares[seat.id] = s
            data[(center, "door", seat.id)] = (s, cells, grid)
        worst = max(shares.items(), key=lambda kv: kv[1])
        R.add("north door's daylight mirrored in the picture", center,
              "; ".join("%s %.0f%%" % (gt.ALL_SEATS[k].name, 100 * v) for k, v in shares.items() if v > 0.005),
              gt.status(worst[1], lambda v: v <= 0.05, lambda v: v <= 0.5),
              "south seats see the open doorway across much of the screen")
    figure(data)
    return R, data


def figure(data):
    W, H = 1560, 660
    g = S.SVG(W, H)
    g.title("Glare: where the chandelier and the north door mirror in the center glass",
            "Left: section through the south-west and north-west seats (x = -460), to scale. Right: plan of the lit area.")
    gz = gt.glass_z("turn")
    sc = 0.17
    view = S.View(-1300, 2500, sc, 40, 80)
    # floor, wall, door, top
    g.line(view(-1300, 0), view(DOOR_Y, 0), stroke=S.MUTED, sw=1.2)
    g.line(view(DOOR_Y, 0), view(DOOR_Y, 2440), stroke=S.MUTED, sw=1.2)
    g.line(view(DOOR_Y, 0), view(DOOR_Y, DOOR_Z[1]), stroke="#f0b400", sw=6)
    g.text(view(DOOR_Y - 30, DOOR_Z[1] + 80), "north door (glass)", 12, anchor="end", fill=S.AMBER)
    g.poly([view(-gt.W2, gt.TOP_Z), view(gt.W2, gt.TOP_Z), view(gt.W2, gt.TOP_UNDER), view(-gt.W2, gt.TOP_UNDER)], stroke=S.WOOD_EDGE, fill=S.WOOD)
    g.line(view(-gt.AW2, gz), view(gt.AW2, gz), stroke=S.LIT_EDGE, sw=4)
    # lamp and its image
    g.circle(view(LAMP[1], LAMP[2]), 7, stroke=S.INK, fill="#3d2b1f")
    g.text(view(LAMP[1] + 70, LAMP[2] + 40), "chandelier, lowest point z %d" % LAMP[2], 12)
    img = (LAMP[0], LAMP[1], 2 * gz - LAMP[2])
    g.circle(view(img[1], img[2]), 6, stroke=S.MUTED, fill="#ffffff", dash="3 2")
    g.text(view(img[1] + 70, img[2]), "its mirror image", 12, fill=S.MUTED)
    seat = gt.ALL_SEATS[0]
    e = gt.eye(seat, "adult")
    e = (-460.0, e[1], e[2])
    p = reflect_point(e, (-460.0, 0.0, LAMP[2]), gz)
    g.circle(view(e[1], e[2]), 6, stroke=S.INK, fill=S.INK)
    g.line(view(e[1], e[2]), view(p[1], p[2]), stroke=S.INK, sw=1.4)
    g.line(view(p[1], p[2]), view(0, LAMP[2]), stroke=S.INK, sw=1.4)
    g.line(view(p[1], p[2]), view(img[1], img[2]), stroke=S.MUTED, sw=1, dash="4 3")
    g.circle(view(p[1], p[2]), 4.5, stroke=S.GREEN, fill=S.GREEN)
    g.text(view(p[1] - 40, p[2] - 120), "reflection lands on wood", 12, anchor="end", fill=S.GREEN, halo=True)
    # door rays from the same eye
    for y in (-200.0, 300.0):
        d = (0, y - e[1], -(gz - e[2]))
        t = (DOOR_Y - y) / d[1]
        g.line(view(e[1], e[2]), view(y, gz), stroke=S.AMBER, sw=1.2)
        g.line(view(y, gz), view(DOOR_Y, gz + d[2] * t), stroke=S.AMBER, sw=1.2, dash="6 3")
    crit = data[("turn", 0, "adult")]["crit"]
    g.line(view(-150, crit), view(150, crit), stroke=S.RED, sw=1.5, dash="5 3")
    g.text(view(170, crit + 40), "a lamp this low (z %.0f) would mirror into the picture" % crit, 12, fill=S.RED, halo=True)
    S.scale_bar(g, view, 50, H - 30, 500)
    # plan of door reflections
    ox = 830
    psc = 0.5
    pv = S.View(-gt.AL2 - 40, gt.AW2 + 40, psc, ox, 120)
    g.text((ox, 108), "Plan of the lit area, turn: daylight from the door, seen from the south-west seat", 13.5, weight="600")
    g.poly([pv(-gt.AL2, -gt.AW2), pv(gt.AL2, -gt.AW2), pv(gt.AL2, gt.AW2), pv(-gt.AL2, gt.AW2)], stroke=S.LIT_EDGE, sw=1.2, fill=S.LIT)
    s, cells, (nx, ny) = data[("turn", "door", 0)]
    dx, dy = 2 * gt.AL2 / nx, 2 * gt.AW2 / ny
    for (i, j) in cells:
        x0, y1 = -gt.AL2 + i * dx, -gt.AW2 + (j + 1) * dy
        q = pv(x0, y1)
        g.rect(q[0], q[1], pv.len(dx) + 0.4, pv.len(dy) + 0.4, stroke=None, fill="#f0b400", opacity=0.85)
    g.text((ox, 120 + 2 * (gt.AW2 + 40) * psc + 22), "Yellow: %.0f%% of the picture shows the open doorway to the south-west seat (to scale)." % (100 * s), 13)
    g.text((ox, 120 + 2 * (gt.AW2 + 40) * psc + 42), "The chandelier's reflections for all six seats fall outside the lit area (off this plan).", 13)
    g.legend(ox, H - 50, [("line", S.INK, "eye to the chandelier, via the glass"), ("line", S.AMBER, "eye to the door, via the glass")])
    g.save("glare.svg")


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
    for k, v in data.items():
        if isinstance(v, dict):
            print(k, round(v["margin"]), round(v["crit"]), round(v["rad"]))
