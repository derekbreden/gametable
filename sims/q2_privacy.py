"""Q2. Can anyone else see or read a seat's screen?

A point of a seat screen's lit area is *seen* from an eye when the eye is in front of the screen
and the straight line between them misses every solid part of the table (top, lids, housings,
drawers, slates; people are not counted as occluders). It is *read* when it is seen, the horizontal
angle off the screen's normal is within the privacy film's 30 degrees, and the total angle off the
normal is at most 75 degrees (ASSUMED: past 75 degrees text is foreshortened to a quarter of its
height and is not legible at these sizes).
"""
import math

import anthro
import gt
import figs

FILM_DEG = 30
GRAZE_DEG = 75
NU, NV = 12, 4


def viewers(seat, variant):
    """(label, eye) for one viewing seat."""
    out = [("seated", gt.eye(seat, "adult", variant)), ("seated, tall", gt.eye(seat, "tall", variant))]
    if variant == "slide":
        out.append(("seated, leaning in", gt.eye(seat, "adult")))
    out.append(("standing", gt.standing_eye(seat, anthro.ANSUR["eye_height"]["F"][1])))
    out.append(("standing, tall", gt.standing_eye(seat, anthro.ANSUR["eye_height"]["M"][2])))
    return out


def look(lit, boxes, e):
    """Fractions (seen, read) of the lit area from eye e; and the horizontal angle at its centre."""
    seen = read = 0
    hmin = 180.0
    pts = lit.grid(NU, NV)
    for p in pts:
        d = gt.sub(e, p)
        dn = gt.dot(d, lit.n)
        if dn <= 0:
            continue
        if gt.hit_any(boxes, p, e):
            continue
        seen += 1
        h = math.degrees(math.atan2(abs(gt.dot(d, lit.r)), dn))
        hmin = min(hmin, h)
        tot = math.degrees(math.acos(min(1, dn / gt.norm(d))))
        if h <= FILM_DEG and tot <= GRAZE_DEG:
            read += 1
    d = gt.sub(e, lit.c)
    hc = math.degrees(math.atan2(gt.dot(d, lit.r), gt.dot(d, lit.n)))
    behind = gt.dot(d, lit.n) <= 0
    return seen / len(pts), read / len(pts), hc, behind, hmin


def relation(a, b):
    if a.long and b.long:
        if a.IN == b.IN:
            return "same side"
        return "across" if abs(a.o[0] - b.o[0]) < 1 else "diagonal"
    if not a.long and not b.long:
        return "end to end"
    return "end and long side"


def run():
    R = gt.Results("Q2 privacy")
    data = {}
    for variant in gt.SEATS_V:
        boxes = gt.scene_boxes("turn", variant)
        mat = {}
        for t in gt.ALL_SEATS:
            lit = gt.seat_parts(t, variant)[1]
            for v in gt.ALL_SEATS:
                if v.id == t.id:
                    continue
                for label, e in viewers(v, variant):
                    mat[(t.id, v.id, label)] = look(lit, boxes, e)
        data[variant] = mat
        for posture in ("seated", "standing"):
            worst = []
            for (tid, vid, label), (seen, read, hc, behind, hmin) in mat.items():
                if label.startswith(posture) and read > 0:
                    worst.append((read, tid, vid, label))
            seen_any = max((v[0] for (k, v) in mat.items() if k[2].startswith(posture)), default=0)
            hmins = [(v[4], k) for (k, v) in mat.items() if k[2].startswith(posture) and v[0] > 0]
            hm, hk = min(hmins)
            R.add("smallest film angle any %s eye sees" % posture, variant,
                  "%.0f deg (%s looking at %s, %s)" % (hm, gt.ALL_SEATS[hk[1]].name, gt.ALL_SEATS[hk[0]].name, hk[2]),
                  *((gt.status(hm, lambda a: a >= 45, lambda a: a >= FILM_DEG), "film is dark past 30 deg; real films leak to about 45 deg")
                    if posture == "seated" else gt.accept(gt.status(hm, lambda a: a >= 45), "standing")))
            if worst:
                worst.sort(reverse=True)
                r, tid, vid, label = worst[0]
                pairs = sorted(set("%s>%s" % (gt.ALL_SEATS[vid].name, gt.ALL_SEATS[tid].name) for _, tid, vid, _ in worst))
                R.add("others read a seat screen, %s" % posture, variant,
                      "%d viewer-screen pairs read; worst %s reads %.0f%% of %s's (%s)" % (len(pairs), gt.ALL_SEATS[vid].name, 100 * r, gt.ALL_SEATS[tid].name, relation(gt.ALL_SEATS[tid], gt.ALL_SEATS[vid])),
                      *(("FAIL", ", ".join(pairs)) if posture == "seated" else gt.accept("MARGINAL", "standing")))
            else:
                R.add("others read a seat screen, %s" % posture, variant,
                      "nobody; most seen by anyone %.0f%% (behind the film's 30 deg)" % (100 * seen_any), "PASS")
    figs.privacy(data)
    return R, data


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"], "|", r["note"])
    for variant, mat in data.items():
        print(variant)
        for (t, v, l), (seen, read, hc, behind, hmin) in sorted(mat.items()):
            if seen > 0 and t == 0:
                print("  target %d viewer %d %-20s seen %.2f read %.2f h %.0f" % (t, v, l, seen, read, hc))
