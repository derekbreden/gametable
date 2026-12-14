"""Q5. Reading the center screen from each seat: angle off the screen's normal, distance, and the
smallest legible text.

Rule: a character must subtend at least 16 arc-minutes at the eye, 20-22 preferred (ANSI/HFES
100-2007 as quoted in anthro.SRC["char_height"]). On a screen seen obliquely the character's
height along the line of sight shrinks by cos(angle off normal), so the printed height must be
h = 2 d tan(alpha / 2) / cos(theta). This assumes the text's height runs toward the viewer, as
board text that faces the nearest edge does.
"""
import math

import anthro as A
import gt
import figs

BINS = [(0, 6, "#e8f1fb"), (6, 9, "#bcd6f5"), (9, 12, "#7fb0ec"), (12, 18, "#3d84d9"), (18, 30, "#1f5aa6"), (30, 999, "#0f2f5c")]


def text_h(eye, p, arcmin):
    d = gt.sub(eye, p)
    dist = gt.norm(d)
    cos_t = d[2] / dist
    return 2 * dist * math.tan(math.radians(arcmin / 60 / 2)) / cos_t, dist, math.degrees(math.acos(cos_t))


def run():
    R = gt.Results("Q5 reading the center")
    data = {}
    for center in gt.CENTERS:
        z = gt.glass_z(center)
        lo, hi = 90, 0
        for seat in gt.ALL_SEATS:
            e = gt.eye(seat, "adult")
            pts = {"near edge": seat.w(0, seat.lit_near_v, 0), "middle": (0.0, 0.0, 0.0),
                   "far edge": seat.w(0, seat.lit_far_v, 0)}
            far_corner = max(((sx * gt.AL2, sy * gt.AW2, 0.0) for sx in (-1, 1) for sy in (-1, 1)),
                             key=lambda p: math.hypot(p[0] - e[0], p[1] - e[1]))
            pts["far corner"] = far_corner
            for name, p in pts.items():
                p = (p[0], p[1], z)
                h16, dist, th = text_h(e, p, A.CHAR_MIN_ARCMIN)
                h20 = text_h(e, p, A.CHAR_PREF_ARCMIN)[0]
                data[(center, seat.id, name)] = dict(dist=dist, theta=th, h16=h16, h20=h20, px=h20 / gt.PIX_PITCH)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    th = text_h(e, (sx * gt.AL2, sy * gt.AW2, z), 16)[2]
                    lo, hi = min(lo, th), max(hi, th)
            near = gt.ALL_SEATS[0]
        # nearest point overall: the near edge at the seat's own centreline
        for seat in gt.ALL_SEATS:
            th = data[(center, seat.id, "near edge")]["theta"]
            lo = min(lo, th)
        R.add("design text: center seen 52 to 77 deg off straight-on", center,
              "%.0f to %.0f deg over all seats and points" % (lo, hi), "PASS" if lo >= 49.5 and hi <= 77.5 else "FAIL")
        for sid in (0, 2):
            d = data[(center, sid, "far edge")]
            c = data[(center, sid, "far corner")]
            m = data[(center, sid, "middle")]
            R.add("text needed, %s seat" % gt.ALL_SEATS[sid].name, center,
                  "middle %.0f mm, far edge %.0f mm, far corner %.0f mm (20 arcmin; %.0f px at the far edge)" % (m["h20"], d["h20"], c["h20"], d["px"]),
                  "INFO")
    figs.legibility(data)
    return R, data


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
    for k, v in sorted(data.items()):
        if k[0] == "turn":
            print(k, {a: round(b, 1) for a, b in v.items()})
