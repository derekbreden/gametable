"""Plan of one corner of the table (north-east quarter, seen from below the top) showing the
steel ring, the leg core, the outrigger as drawn and the braced corner recommended in
docs/structure.md, and where the wood is fixed to the steel. Writes docs/figures/structure-corner.svg.
"""
from structure_check import leg_fit
from structure_lib import SPEC, Card, INK, MUTED, FAINT, RED, GREEN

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

X0, Y1, K, OX, OY = 230.0, 730.0, 0.92, 40.0, 70.0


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
    c = Card(1180, 640)
    c.text(24, 34, "One corner, seen from above through the top: how the leg is held", 20, weight="600")
    c.text(24, 58, "North-east quarter to scale. The other three corners mirror it.", 14, fill=MUTED)
    ex, ey = L / 2, W / 2
    ox, oy = OP["length"] / 2, OP["width"] / 2
    # Top: stile and end rail.
    poly(c, [(X0, oy), (ex, oy), (ex, ey), (X0, ey)], "#e9dcc9", "#8a6a4a")
    poly(c, [(ox, 150), (ex, 150), (ex, oy), (ox, oy)], "#efe4d4", "#8a6a4a")
    # Opening.
    poly(c, [(X0, 150), (ox, 150), (ox, oy), (X0, oy)], "#f6f8fa", "#8a6a4a")
    c.text(*P(300, 250), "opening", 14, fill=MUTED)
    c.text(*P(300, 560), "stile, grain along the table", 13, fill="#6b4f33")
    c.text(*P(745, 230), "end rail,", 13, fill="#6b4f33")
    c.text(*P(745, 205), "grain across", 13, fill="#6b4f33")
    # Ring.
    poly(c, [(X0, riy), (rix, riy), (rix, 150), (rox, 150), (rox, roy), (X0, roy)], "#8c959f", "#57606a")
    c.text(*P(250, riy + 17), "steel ring %d x %d under the top" % tuple(SF["tube"]), 12, fill="#ffffff")
    # Fixed line: the stile and end rail are screwed tight along the opening edge only.
    seg(c, (X0, riy + 8), (rix + 20, riy + 8), GREEN, 3.0)
    seg(c, (rix + 8, 150), (rix + 8, riy + 8), GREEN, 3.0)
    # Slotted screws elsewhere.
    for x in (330, 480):
        for y in (500, 620):
            xa, ya = P(x, y)
            c.rect(xa - 3, ya - 9, 6, 18, "#ffffff", stroke=INK, rx=3)
    # Leg, its two apron through-tenons, and the core set in from the outer faces.
    fit = leg_fit()
    xo, yo = lcx + s, lcy + s                      # the leg's outer faces
    poly(c, [(lcx - s, lcy - s), (xo, lcy - s), (xo, yo), (lcx - s, yo)], "#c8a97e", "#6b4f33")
    t0, t1 = fit["t_far"] - LEG["apron_tenons"]["size"][0], fit["t_far"]
    poly(c, [(lcx - s, yo - t1), (xo, yo - t1), (xo, yo - t0), (lcx - s, yo - t0)], "#6b4f33", "#3d2b1a", 0.8)
    poly(c, [(xo - t1, lcy - s), (xo - t0, lcy - s), (xo - t0, yo), (xo - t1, yo)], "#6b4f33", "#3d2b1a", 0.8)
    c0, c1 = fit["off"] + 1, fit["off"] + 1 + LEG["steel_core"]["section"][0]
    poly(c, [(xo - c1, yo - c1), (xo - c0, yo - c1), (xo - c0, yo - c0), (xo - c1, yo - c0)], "#57606a", "#24292f")
    cc = (xo - (c0 + c1) / 2, yo - (c0 + c1) / 2)
    # Braced corner: two tubes and a gusset from the ring to the core.
    poly(c, [(rox, roy), (cc[0] - 20, cc[1] - 20), (rox, roy - 170)], "#1a7f3733", GREEN, 1.5)
    seg(c, (rox, roy), cc, GREEN, 7)
    seg(c, (rox, roy - 170), cc, GREEN, 7)
    # Labels in the side panel.
    px = 720
    y = 100
    items = [
        (GREEN, "bar", "Braced corner: two %d x %d tubes and an 8 mm gusset from the ring to the leg core. Every load is carried in bending." % tuple(SF["tube"])),
        ("#57606a", "box", "Leg core 60 x 60 x 5, set %d mm in from the leg's outer faces so it clears the tenons, bolted to the bracket through a flange with four M10." % fit["off"]),
        ("#6b4f33", "box", "The two aprons' through-tenons, stacked, %d to %d mm in from the outer faces: %d mm of wood between them and the core's bore." % (t0, t1, fit["off"] - t1)),
        (GREEN, "line", "The only line where wood is screwed tight to steel: the opening edge. The opening never changes size."),
        (INK, "slot", "Everywhere else, screws in slots across the grain, so the outer 300 mm of each stile can move 3 to 4 mm a year."),
    ]
    for col, kind, txt in items:
        if kind == "bar":
            c.line(px, y + 2, px + 34, y + 2, stroke=col, sw=6)
        elif kind == "line":
            c.line(px, y + 2, px + 34, y + 2, stroke=col, sw=3)
        elif kind == "slot":
            c.rect(px + 14, y - 8, 6, 18, "#ffffff", stroke=INK, rx=3)
        else:
            c.rect(px + 8, y - 9, 20, 20, col)
        words, line, ly = txt.split(), "", y + 7
        for wd in words:
            if len(line) + len(wd) > 46:
                c.text(px + 46, ly, line.strip(), 13)
                line, ly = "", ly + 18
            line += wd + " "
        c.text(px + 46, ly, line.strip(), 13)
        y = ly + 34
    c.save("structure-corner.svg")


if __name__ == "__main__":
    main()
