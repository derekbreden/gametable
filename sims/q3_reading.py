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
import figs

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
    figs.reading(data)
    return R, data


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"])
    for k, m in data.items():
        print(k, {a: round(b, 1) for a, b in m.items()})
