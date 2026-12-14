"""A tiny SVG writer. Every figure sits on its own white card so it reads the same in light and
dark GitHub themes."""
import os
from xml.sax.saxutils import escape

import gt

INK = "#1f2328"
MUTED = "#57606a"
FAINT = "#d0d7de"
WOOD = "#d9c3a5"
WOOD_EDGE = "#8a6a4a"
LIT = "#cfe0fb"
LIT_EDGE = "#2f6fdf"
RED = "#cf222e"
GREEN = "#1a7f37"
AMBER = "#b35900"
PURPLE = "#8250df"
BLUE = "#0969da"
SEAT_COL = ["#0969da", "#1a7f37", "#b35900", "#8250df", "#bf3989", "#57606a"]


class View:
    """Maps world (a, b) in mm to canvas pixels; b grows upward."""

    def __init__(self, a0, b1, scale, ox, oy):
        self.a0, self.b1, self.s, self.ox, self.oy = a0, b1, scale, ox, oy

    def __call__(self, a, b):
        return (self.ox + (a - self.a0) * self.s, self.oy + (self.b1 - b) * self.s)

    def len(self, d):
        return d * self.s


class SVG:
    def __init__(self, w, h):
        self.w, self.h, self.items = w, h, []

    def raw(self, s):
        self.items.append(s)

    @staticmethod
    def _style(stroke=None, sw=1.0, fill="none", dash=None, opacity=None, cap=None):
        s = 'fill="%s"' % fill
        if stroke:
            s += ' stroke="%s" stroke-width="%.2f"' % (stroke, sw)
        if dash:
            s += ' stroke-dasharray="%s"' % dash
        if opacity is not None:
            s += ' opacity="%.2f"' % opacity
        if cap:
            s += ' stroke-linecap="%s"' % cap
        return s

    def line(self, p, q, stroke=INK, sw=1.0, dash=None, opacity=None):
        self.raw('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" %s/>' % (p[0], p[1], q[0], q[1], self._style(stroke, sw, dash=dash, opacity=opacity, cap="round")))

    def poly(self, pts, stroke=INK, sw=1.0, fill="none", dash=None, opacity=None, closed=True):
        tag = "polygon" if closed else "polyline"
        self.raw('<%s points="%s" %s/>' % (tag, " ".join("%.1f,%.1f" % p for p in pts), self._style(stroke, sw, fill, dash, opacity)))

    def rect(self, x, y, w, h, stroke=INK, sw=1.0, fill="none", opacity=None, rx=0):
        self.raw('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" %s/>' % (x, y, w, h, rx, self._style(stroke, sw, fill, opacity=opacity)))

    def circle(self, p, r, stroke=INK, sw=1.0, fill="none", dash=None, opacity=None):
        self.raw('<circle cx="%.1f" cy="%.1f" r="%.1f" %s/>' % (p[0], p[1], r, self._style(stroke, sw, fill, dash, opacity)))

    def path(self, d, stroke=INK, sw=1.0, fill="none", dash=None, opacity=None):
        self.raw('<path d="%s" %s/>' % (d, self._style(stroke, sw, fill, dash, opacity)))

    def text(self, p, s, size=13, anchor="start", fill=INK, weight=None, italic=False, halo=False):
        extra = ' font-weight="%s"' % weight if weight else ""
        if halo:
            extra += ' stroke="#ffffff" stroke-width="4" stroke-linejoin="round" paint-order="stroke"' 
        if italic:
            extra += ' font-style="italic"'
        self.raw('<text x="%.1f" y="%.1f" font-size="%.1f" text-anchor="%s" fill="%s"%s>%s</text>' % (p[0], p[1], size, anchor, fill, extra, escape(s)))

    def title(self, s, sub=None):
        self.text((24, 34), s, 19, weight="600")
        if sub:
            self.text((24, 56), sub, 13, fill=MUTED)

    def legend(self, x, y, entries, size=12.5, gap=20, swatch=18):
        """entries: (kind, color, label) with kind in line, dash, box, dot."""
        for i, (kind, col, label) in enumerate(entries):
            yy = y + i * gap
            mid = yy - size * 0.35
            if kind == "box":
                self.rect(x, mid - swatch * 0.33, swatch, swatch * 0.66, stroke=INK, sw=0.6, fill=col)
            elif kind == "dot":
                self.circle((x + swatch / 2, mid), swatch / 4, stroke=col, fill=col)
            else:
                self.line((x, mid), (x + swatch, mid), stroke=col, sw=max(2.2, swatch / 10), dash="7 4" if kind == "dash" else None)
            self.text((x + swatch + 10, yy), label, size)

    def save(self, name):
        os.makedirs(gt.FIG_DIR, exist_ok=True)
        body = "\n".join(self.items)
        doc = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" '
               'font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif">\n'
               '<rect x="0" y="0" width="%d" height="%d" rx="10" fill="#ffffff"/>\n%s\n</svg>\n'
               % (self.w, self.h, self.w, self.h, self.w, self.h, body))
        path = os.path.join(gt.FIG_DIR, name)
        with open(path, "w") as f:
            f.write(doc)
        return path


def plan_outline(svg, view, center=None, opening=True, fill=WOOD):
    """The tabletop in plan: outline, opening, lit area."""
    L2, W2 = gt.L2, gt.W2
    svg.poly([view(-L2, -W2), view(L2, -W2), view(L2, W2), view(-L2, W2)], stroke=WOOD_EDGE, sw=1.2, fill=fill)
    if opening:
        svg.poly([view(-gt.OL2, -gt.OW2), view(gt.OL2, -gt.OW2), view(gt.OL2, gt.OW2), view(-gt.OL2, gt.OW2)], stroke=WOOD_EDGE, sw=1, fill="#f6f8fa")
        svg.poly([view(-gt.AL2, -gt.AW2), view(gt.AL2, -gt.AW2), view(gt.AL2, gt.AW2), view(-gt.AL2, gt.AW2)], stroke=LIT_EDGE, sw=1.2, fill=LIT)


def scale_bar(svg, view, x, y, mm=500):
    px = view.len(mm)
    svg.line((x, y), (x + px, y), stroke=INK, sw=2)
    svg.line((x, y - 5), (x, y + 5), stroke=INK, sw=1.5)
    svg.line((x + px, y - 5), (x + px, y + 5), stroke=INK, sw=1.5)
    svg.text((x + px / 2, y - 8), "%d mm" % mm, 11.5, anchor="middle", fill=MUTED)
