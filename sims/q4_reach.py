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
import figs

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
        lean = data[(center, "adult", "leaning")][0]
        R.add("design text: leaning, a player touches about the nearest quarter", center,
              "leaning: long seat %.0f%%, end %.0f%%" % (100 * len(lean[0]) / n, 100 * len(lean[2]) / n),
              gt.status(min(len(lean[0]), len(lean[2])) / n, lambda v: v >= 0.20, lambda v: v >= 0.15))
        lean_union = set().union(*data[(center, "adult", "leaning")][0].values())
        R.add("points no seated player can touch, leaning", center,
              "%.0f%% of the screen, in the middle" % (100 - 100 * len(lean_union) / n), "INFO")
    figs.reach(data)
    return R, data


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
