"""Q4. How much of the center screen can each seat touch?

A fingertip reaches any point within one upper-limb length (ANSUR II, acromion to fingertip) of
either shoulder. Shoulder positions per posture (ASSUMED geometry built on ANSUR II heights):
  upright  - back against the chair: shoulder 80 mm behind the eye, at sitting shoulder height;
  leaning  - trunk pitched 30 deg forward about the hip (100 mm above the seat, under the shoulder);
  standing - chair pushed back, hips at the table edge, shoulder 130 mm behind the edge, trunk
             pitched 45 deg forward about the hip joint.
"""
import math

import gt
import svg as S

GRID = 10
POSTURES = ("upright", "leaning", "standing")


def shoulders(seat, person, posture):
    P = gt.PEOPLE[person]
    half = P["biacromial"] / 2
    ev = -(gt.EYE["outside_edge"])
    if posture in ("upright", "leaning"):
        sv = ev - gt.SHOULDER_BEHIND_EYE
        sz = gt.SEAT_H + P["shoulder_sit"]
        if posture == "leaning":
            hip_z = gt.SEAT_H + 100
            L = sz - hip_z
            a = math.radians(30)
            sv, sz = sv + L * math.sin(a), hip_z + L * math.cos(a)
    else:
        hip_z = P["hip"]
        L = P["stand_shoulder"] - hip_z
        a = math.radians(45)
        sv, sz = -130 + L * math.sin(a), hip_z + L * math.cos(a)
    return [seat.w(u, sv, sz - gt.TOP_Z) for u in (-half, half)], P["limb"]


def reach_cells(center, person, posture):
    z = gt.glass_z(center)
    nx, ny = int(round(2 * gt.AL2 / GRID)), int(round(2 * gt.AW2 / GRID))
    dx, dy = 2 * gt.AL2 / nx, 2 * gt.AW2 / ny
    per_seat = {}
    for seat in gt.ALL_SEATS:
        sh, R = shoulders(seat, person, posture)
        cells = set()
        for i in range(nx):
            x = -gt.AL2 + (i + 0.5) * dx
            for j in range(ny):
                y = -gt.AW2 + (j + 0.5) * dy
                p = (x, y, z)
                if any(gt.norm(gt.sub(p, s)) <= R for s in sh):
                    cells.add((i, j))
        per_seat[seat.id] = cells
    return per_seat, (nx, ny, dx, dy)


def run():
    R = gt.Results("Q4 reach")
    data = {}
    for center in gt.CENTERS:
        for person in ("adult", "child", "tall"):
            for posture in POSTURES:
                per, grid = reach_cells(center, person, posture)
                n = grid[0] * grid[1]
                union = set().union(*per.values())
                data[(center, person, posture)] = (per, grid)
                long_share = per[0].__len__() / n
                end_share = per[2].__len__() / n
                if center == "turn" or person == "adult":
                    R.add("reach, %s, %s" % (gt.PEOPLE[person]["label"], posture), center,
                          "long seat %.0f%%, end seat %.0f%%; all six together %.0f%%" % (100 * long_share, 100 * end_share, 100 * len(union) / n),
                          "INFO")
        per, grid = data[(center, "adult", "upright")]
        n = grid[0] * grid[1]
        R.add("design claim: each seat touches about two fifths, seated", center,
              "upright: long seat %.0f%%, end %.0f%%; leaning: long %.0f%%, end %.0f%%" % (
                  100 * len(per[0]) / n, 100 * len(per[2]) / n,
                  100 * len(data[(center, "adult", "leaning")][0][0]) / n, 100 * len(data[(center, "adult", "leaning")][0][2]) / n),
              gt.status(len(per[0]) / n, lambda v: v >= 0.35, lambda v: v >= 0.25))
        lean_union = set().union(*data[(center, "adult", "leaning")][0].values())
        R.add("points no seated player can touch, leaning", center,
              "%.0f%% of the screen, in the middle" % (100 - 100 * len(lean_union) / n), "INFO")
    figure(data)
    return R, data


def figure(data):
    pw = 505
    W, H = 3 * (pw + 10) + 30, 590
    g = S.SVG(W, H)
    g.title("Reach: how much of the center screen each seat can touch (spec adult, turn)",
            "Plan, to scale. Shading counts the seats that can touch each point; circles are one seat's fingertip limit at the glass.")
    shades = ["#ffffff", "#c6e3cf", "#8cc79e", "#4f9d69", "#2d6e45", "#1a4d2e", "#0d3320"]
    for k, posture in enumerate(POSTURES):
        ox = 20 + k * (pw + 10)
        M = 40
        sc = (pw - 10) / (2 * gt.L2 + 2 * M)
        view = S.View(-gt.L2 - M, gt.W2 + M, sc, ox, 110)
        g.text((ox + 8, 100), posture.capitalize(), 17, weight="600")
        S.plan_outline(g, view)
        per, (nx, ny, dx, dy) = data[("turn", "adult", posture)]
        count = {}
        for cells in per.values():
            for c in cells:
                count[c] = count.get(c, 0) + 1
        for i in range(nx):
            for j in range(ny):
                c = count.get((i, j), 0)
                x0, y1 = -gt.AL2 + i * dx, -gt.AW2 + (j + 1) * dy
                p = view(x0, y1)
                g.rect(p[0], p[1], view.len(dx) + 0.3, view.len(dy) + 0.3, stroke=None,
                       fill=shades[c] if c else "#f2c4c4")
        g.poly([view(-gt.AL2, -gt.AW2), view(gt.AL2, -gt.AW2), view(gt.AL2, gt.AW2), view(-gt.AL2, gt.AW2)], stroke=S.LIT_EDGE, sw=1.2)
        clip = "clip%d" % k
        a, b = view(-gt.AL2, gt.AW2), view(gt.AL2, -gt.AW2)
        g.raw('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (clip, a[0], a[1], b[0] - a[0], b[1] - a[1]))
        g.raw('<g clip-path="url(#%s)">' % clip)
        for sid in (0, 2):
            sh, R = shoulders(gt.ALL_SEATS[sid], "adult", posture)
            for s in sh:
                dz = s[2] - gt.glass_z("turn")
                r = math.sqrt(max(0, R * R - dz * dz))
                g.circle(view(s[0], s[1]), view.len(r), stroke=S.INK, sw=1.3, dash="5 3")
        g.raw("</g>")
        n = nx * ny
        g.text((ox + 8, 110 + (gt.W2 * 2 + 2 * M) * sc + 22), "south-west seat %.0f%%   east seat %.0f%%   nobody %.0f%%" % (
            100 * len(per[0]) / n, 100 * len(per[2]) / n, 100 * (n - len(count)) / n), 13, weight="600")
    y = H - 50
    g.rect(24, y - 10, 18, 12, stroke=S.INK, sw=0.6, fill="#f2c4c4")
    g.text((50, y + 1), "nobody", 12.5)
    for c in range(1, 5):
        g.rect(120 + (c - 1) * 70, y - 10, 18, 12, stroke=S.INK, sw=0.6, fill=shades[c])
        g.text((146 + (c - 1) * 70, y + 1), "%d seat%s" % (c, "s" if c > 1 else ""), 12.5)
    g.legend(420, y + 1, [("dash", S.INK, "fingertip limit of the south-west and east seats (each shoulder)")])
    g.text((24, y + 26), "Upper limb, shoulder heights and breadth: ANSUR II median woman; posture geometry assumed (see sims/q4_reach.py).", 12, fill=S.MUTED)
    g.save("reach-plan.svg")


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
