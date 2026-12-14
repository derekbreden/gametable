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
import svg as S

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
        R.add("design claim: center seen 40-70 deg off straight-on", center,
              "%.0f to %.0f deg over all seats and points" % (lo, hi), "PASS" if lo >= 39.5 and hi <= 70.5 else "FAIL",
              "claim's range is too narrow; OLED is the right call regardless")
        for sid in (0, 2):
            d = data[(center, sid, "far edge")]
            c = data[(center, sid, "far corner")]
            m = data[(center, sid, "middle")]
            R.add("text needed, %s seat" % gt.ALL_SEATS[sid].name, center,
                  "middle %.0f mm, far edge %.0f mm, far corner %.0f mm (20 arcmin; %.0f px at the far edge)" % (m["h20"], d["h20"], c["h20"], d["px"]),
                  "INFO")
    figure(data)
    return R, data


def figure(data):
    pw, M = 760, 240
    sc = (pw - 20) / (2 * gt.L2 + 2 * M)
    W, H = 2 * pw + 50, int(100 + (2 * gt.W2 + 2 * M) * sc + 24 + 4 * 21 + 50)
    g = S.SVG(W, H)
    g.title("Reading the center: smallest legible text height, by where it sits on the screen (turn)",
            "Plan, to scale. Each cell: the printed height a character needs to subtend 20 arc-minutes at the seated eye (marked).")
    for k, sid in enumerate((0, 2)):
        seat = gt.ALL_SEATS[sid]
        e = gt.eye(seat, "adult")
        ox = 20 + k * (pw + 10)
        view = S.View(-gt.L2 - M, gt.W2 + M, sc, ox, 100)
        g.text((ox + 8, 96), "From the %s seat" % seat.name, 16, weight="600")
        S.plan_outline(g, view)
        step = 20
        z = gt.glass_z("turn")
        nx, ny = int(2 * gt.AL2 // step), int(2 * gt.AW2 // step)
        dx, dy = 2 * gt.AL2 / nx, 2 * gt.AW2 / ny
        for i in range(nx):
            for j in range(ny):
                x, y = -gt.AL2 + (i + 0.5) * dx, -gt.AW2 + (j + 0.5) * dy
                h = text_h(e, (x, y, z), A.CHAR_PREF_ARCMIN)[0]
                col = next(c for a, b, c in BINS if a <= h < b)
                p = view(x - dx / 2, y + dy / 2)
                g.rect(p[0], p[1], view.len(dx) + 0.4, view.len(dy) + 0.4, stroke=None, fill=col)
        g.poly([view(-gt.AL2, -gt.AW2), view(gt.AL2, -gt.AW2), view(gt.AL2, gt.AW2), view(-gt.AL2, gt.AW2)], stroke=S.LIT_EDGE, sw=1.2)
        g.circle(view(e[0], e[1]), 6, stroke=S.INK, fill=S.INK)
        for name in ("near edge", "middle", "far edge"):
            d = data[("turn", sid, name)]
            p = seat.w(0, {"near edge": seat.lit_near_v, "middle": seat.lit_near_v + (seat.lit_far_v - seat.lit_near_v) / 2, "far edge": seat.lit_far_v}[name], 0)
            q = view(p[0], p[1])
            g.circle(q, 3.5, stroke="#ffffff", fill=S.INK)
        y = 100 + (2 * gt.W2 + 2 * M) * sc + 24
        for i, name in enumerate(("near edge", "middle", "far edge", "far corner")):
            d = data[("turn", sid, name)]
            g.text((ox + 10, y + 21 * i), name, 13.5)
            g.text((ox + 120, y + 21 * i), "%4.0f° off normal" % d["theta"], 13.5)
            g.text((ox + 290, y + 21 * i), "%5.0f mm away" % d["dist"], 13.5)
            g.text((ox + 440, y + 21 * i), "text %4.1f mm (%2.0f px)" % (d["h20"], d["px"]), 13.5, weight="600")
    x = 24
    yy = H - 26
    for a, b, c in BINS:
        g.rect(x, yy - 10, 20, 12, stroke=S.INK, sw=0.5, fill=c)
        lab = ("%d-%d mm" % (a, b)) if b < 999 else ("over %d mm" % a)
        g.text((x + 26, yy + 1), lab, 12.5)
        x += 110
    g.text((x + 10, yy + 1), "pixel = %.3f mm" % gt.PIX_PITCH, 12.5, fill=S.MUTED)
    g.save("center-legibility.svg")


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
    for k, v in sorted(data.items()):
        if k[0] == "turn":
            print(k, {a: round(b, 1) for a, b in v.items()})
