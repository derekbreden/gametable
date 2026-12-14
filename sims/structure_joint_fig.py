"""Plan of one corner of the table (north-east quarter, seen from above through the top): the
steel ring, the braced corner, the leg with its core and the aprons' through-tenons, and where the
wood is fixed to the steel. Writes docs/figures/structure-corner.svg, sized for a phone.
"""
from structure_check import leg_fit
from structure_lib import SPEC, Card, INK, MUTED, FAINT, RED, GREEN, W_PHONE, T_BODY, T_SMALL, head, wrap

T = SPEC["table"]
L, W = T["length"], T["width"]
LEG = T["legs"]
SF = T["steel_frame"]
OP = T["top"]["opening"]
tube = SF["tube"][0]
rix, riy = SF["ring_inner"][0] / 2, SF["ring_inner"][1] / 2
rox, roy = rix + tube, riy + tube
lcx = L / 2 - LEG["inset_from_top_edge"] - LEG["section_top"] / 2
lcy = W / 2 - LEG["inset_from_top_edge"] - LEG["section_top"] / 2
s = LEG["section_top"] / 2

X0, Y1, K, OX, OY = 380.0, 696.0, 0.94, 24.0, 0.0


def P(x, y):
    return OX + (x - X0) * K, OY + (Y1 - y) * K


def poly(c, pts, fill, stroke=INK, sw=1.2, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    c.items.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%.1f"%s/>'
                   % (" ".join("%.1f,%.1f" % P(*p) for p in pts), fill, stroke, sw, d))


def seg(c, a, b, stroke, sw, dash=None):
    x1, y1 = P(*a)
    x2, y2 = P(*b)
    c.line(x1, y1, x2, y2, stroke=stroke, sw=sw, dash=dash)


def main():
    global OY
    c = Card(W_PHONE, 10)
    OY = head(c, "How each leg is held", "One corner seen from above, through the top, to scale. The other three mirror it.")
    ex, ey = L / 2, W / 2
    ox, oy = OP["length"] / 2, OP["width"] / 2
    yb = 200.0
    poly(c, [(X0, oy), (ex, oy), (ex, ey), (X0, ey)], "#e9dcc9", "#8a6a4a")
    poly(c, [(ox, yb), (ex, yb), (ex, oy), (ox, oy)], "#efe4d4", "#8a6a4a")
    poly(c, [(X0, yb), (ox, yb), (ox, oy), (X0, oy)], "#f6f8fa", "#8a6a4a")
    c.text(*P(395, 240), "opening", T_SMALL, fill=MUTED)
    c.text(*P(395, 560), "stile", T_SMALL, fill="#6b4f33")
    c.text(*P(760, 240), "end rail", T_SMALL, fill="#6b4f33")
    poly(c, [(X0, riy), (rix, riy), (rix, yb), (rox, yb), (rox, roy), (X0, roy)], "#8c959f", "#57606a")
    seg(c, (X0, riy + 8), (rix + 20, riy + 8), GREEN, 4.0)
    seg(c, (rix + 8, yb), (rix + 8, riy + 8), GREEN, 4.0)
    for x in (450, 560):
        for y in (490, 620):
            xa, ya = P(x, y)
            c.rect(xa - 4, ya - 12, 8, 24, "#ffffff", stroke=INK, rx=4)
    fit = leg_fit()
    xo, yo = lcx + s, lcy + s
    poly(c, [(lcx - s, lcy - s), (xo, lcy - s), (xo, yo), (lcx - s, yo)], "#c8a97e", "#6b4f33")
    t0, t1 = fit["t_far"] - LEG["apron_tenons"]["size"][0], fit["t_far"]
    poly(c, [(lcx - s, yo - t1), (xo, yo - t1), (xo, yo - t0), (lcx - s, yo - t0)], "#6b4f33", "#3d2b1a", 0.8)
    poly(c, [(xo - t1, lcy - s), (xo - t0, lcy - s), (xo - t0, yo), (xo - t1, yo)], "#6b4f33", "#3d2b1a", 0.8)
    core = LEG["steel_core"]["section"][0]
    c0, c1 = fit["off"] + 1, fit["off"] + 1 + core
    poly(c, [(xo - c1, yo - c1), (xo - c0, yo - c1), (xo - c0, yo - c0), (xo - c1, yo - c0)], "#57606a", "#24292f")
    cc = (xo - (c0 + c1) / 2, yo - (c0 + c1) / 2)
    poly(c, [(rox, roy), (cc[0] - 20, cc[1] - 20), (rox, roy - 170)], "#b7d8bf", GREEN, 1.5)
    seg(c, (rox, roy), cc, GREEN, 8)
    seg(c, (rox, roy - 170), cc, GREEN, 8)
    y = P(0, yb)[1] + 34
    items = [
        (GREEN, "bar", "Braced corner: two steel tubes and a steel plate tie the ring to the leg's core."),
        ("#57606a", "box", "Steel core in the leg, bolted to the brace with four bolts, so the legs come off for moving."),
        ("#6b4f33", "box", "The aprons' wedged tenons pass through the leg beside the core, 8 mm of wood between."),
        (GREEN, "line", "The only line where the wood is screwed tight to the steel: the edge of the opening."),
        (INK, "slot", "Everywhere else the screws sit in slots, so the outer wood can move with the seasons."),
        ("#8c959f", "box", "The steel ring under the top, around the opening."),
    ]
    for col, kind, txt in items:
        if kind == "bar":
            c.line(24, y - 7, 64, y - 7, stroke=col, sw=8)
        elif kind == "line":
            c.line(24, y - 7, 64, y - 7, stroke=col, sw=4)
        elif kind == "slot":
            c.rect(40, y - 20, 8, 24, "#ffffff", stroke=INK, rx=4)
        else:
            c.rect(32, y - 19, 24, 24, col)
        for ln in wrap(txt, T_SMALL, W_PHONE - 100):
            c.text(80, y, ln, T_SMALL)
            y += 28
        y += 14
    c.h = y
    c.items[0] = '<rect x="0" y="0" width="%d" height="%d" rx="10" fill="#ffffff"/>' % (c.w, c.h)
    c.save("structure-corner.svg")


if __name__ == "__main__":
    main()
