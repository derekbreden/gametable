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
import svg as S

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
    figure(data)
    return R, data


def figure(data):
    W, H = 1580, 600
    g = S.SVG(W, H)
    g.title("Privacy: who can see the south-west seat's screen",
            "Plan, to scale. Lines run from each other seat's eye to the screen's centre: what that viewer gets, seated and standing.")
    cw = 505
    tgt = gt.ALL_SEATS[0]
    col_of = {"behind": "#8c959f", "blocked": "#8c959f", "dark": S.AMBER, "read": S.RED}
    for k, variant in enumerate(gt.SEATS_V):
        ox = 20 + k * (cw + 12)
        M = 1000
        sc = (cw - 10) / (2 * gt.L2 + 2 * M)
        view = S.View(-gt.L2 - M, gt.W2 + 560, sc, ox, 100)
        g.text((ox + 8, 92), variant.capitalize(), 17, weight="600")
        S.plan_outline(g, view)
        boxes = gt.scene_boxes("turn", variant)
        # seat screens in plan
        for s in gt.ALL_SEATS:
            lit = gt.seat_parts(s, variant)[1]
            a = gt.lin((1, lit.c), (-lit.hr, lit.r))
            b = gt.lin((1, lit.c), (lit.hr, lit.r))
            g.line(view(a[0], a[1]), view(b[0], b[1]), stroke=S.BLUE if s.id == 0 else S.INK, sw=4 if s.id == 0 else 2.5)
        lit = gt.seat_parts(tgt, variant)[1]
        mat = data[variant]
        for v in gt.ALL_SEATS:
            if v.id == 0:
                continue
            for label, e in viewers(v, variant):
                if label not in ("seated", "standing"):
                    continue
                seen, read, hc, behind, hmin = mat[(0, v.id, label)]
                state = "read" if read > 0 else "dark" if seen > 0 else "behind" if behind else "blocked"
                g.line(view(e[0], e[1]), view(lit.c[0], lit.c[1]), stroke=col_of[state], sw=1.8 if state in ("read", "dark") else 1.1,
                       dash="5 4" if label == "standing" else None)
                g.circle(view(e[0], e[1]), 4, stroke=col_of[state], fill=col_of[state] if label == "seated" else "#ffffff")
                if not behind and seen > 0:
                    p = view(e[0], e[1])
                    right = e[0] > 0
                    g.text((p[0] + (8 if right else -8), p[1] + (16 if label == "seated" else -8)), "%.0f°" % abs(hc), 12.5,
                           anchor="start" if right else "end", fill=col_of[state], weight="600")
        g.text((ox + 8, H - 92), "%s" % summary_line(mat), 13, fill=S.INK, weight="600")
    g.legend(24, H - 52, [("line", S.RED, "can read it: in front, within the film's 30 deg, in clear view")])
    g.legend(24, H - 30, [("line", S.AMBER, "in clear view but beyond 30 deg: the film shows it dark (angle at the screen's centre)")])
    g.legend(820, H - 52, [("line", "#8c959f", "behind the screen, or the table blocks the line")])
    g.legend(820, H - 30, [("dash", S.INK, "standing behind the chair (open dot); solid: seated (filled dot)")])
    g.save("privacy-plan.svg")


def summary_line(mat):
    reads = sorted(set((t, v) for (t, v, l), r in mat.items() if r[1] > 0))
    if not reads:
        return "Nobody else reads any seat's screen."
    return "A tall neighbour standing reads the near end of the bar (%d pairs)" % len(reads)


if __name__ == "__main__":
    R, data = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"], "|", r["status"], "|", r["note"])
    for variant, mat in data.items():
        print(variant)
        for (t, v, l), (seen, read, hc, behind, hmin) in sorted(mat.items()):
            if seen > 0 and t == 0:
                print("  target %d viewer %d %-20s seen %.2f read %.2f h %.0f" % (t, v, l, seen, read, hc))
