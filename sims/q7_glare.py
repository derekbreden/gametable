"""Q7. Glare: where do the chandelier and the north door mirror in the center screen's glass?

The cover glass is treated as a flat mirror at its top surface. For an eye E and a point source L,
the reflection is where the line from E to L's mirror image crosses the glass plane. People and
chairs are not counted as blocking the door.
"""
import math

import gt
import figs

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
        R.add("design text: a lamp over 600 mm above the glass stays out for every seat", center,
              "needs %.0f mm for the worst eye (tall adult, end seat)" % (worst_crit - gz),
              "PASS" if worst_crit - gz <= 600 + 0.5 else "MARGINAL" if worst_crit - gz <= 650 else "FAIL",
              "the leaf's glass sits 25 mm lower, so 600 holds measured from the top" if center == "leaf" else "")
        md = gt.ROOM["chandelier"]["max_diameter"]
        R.add("chandelier no wider than %d at z %d stays out of the picture" % (md, LAMP[2]), center,
              "allowed radius %.0f mm, fixture radius %.0f: %.0f mm to spare" % (worst_rad, md / 2, worst_rad - md / 2),
              gt.status(worst_rad - md / 2, lambda v: v >= 0))
        shares = {}
        for seat in gt.ALL_SEATS:
            s, cells, grid = door_share(gt.eye(seat, "adult"), gz)
            shares[seat.id] = s
            data[(center, "door", seat.id)] = (s, cells, grid)
        worst = max(shares.items(), key=lambda kv: kv[1])
        R.add("north door's daylight mirrored in the picture", center,
              "; ".join("%s %.0f%%" % (gt.ALL_SEATS[k].name, 100 * v) for k, v in shares.items() if v > 0.005),
              *gt.accept(gt.status(worst[1], lambda v: v <= 0.05), "door"))
    figs.glare(data)
    return R, data


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
    for k, v in data.items():
        if isinstance(v, dict):
            print(k, round(v["margin"]), round(v["crit"]), round(v["rad"]))
