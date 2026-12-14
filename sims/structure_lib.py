"""Shared constants and a small bar-chart writer for the structure and cost studies.

Every table dimension comes from spec/table.json. Material values carry their source here.
Anything else is a modelling assumption and is marked ASSUMED where it is set.
"""
import json
import os
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(os.path.join(ROOT, "spec", "table.json")))
FIG_DIR = os.path.join(ROOT, "docs", "figures")
G = 9.81

CENTERS = ("leaf", "turn")
SEATS = ("fold", "rise", "slide")

# Black walnut, 12 % MC. https://www.wood-database.com/black-walnut/
WALNUT_RHO = 610e-9          # kg/mm^3
WALNUT_E = 11_590.0          # N/mm^2 (MPa), along the grain
WALNUT_MOR = 101.0           # MPa
# Shear modulus about 0.07 E_L (Wood Handbook ch. 5, elastic ratios for black walnut, G_LR/E_L
# 0.085, G_LT/E_L 0.062). https://research.fs.usda.gov/treesearch/62243
WALNUT_G = 0.07 * WALNUT_E
# Dimensional change per 1 % moisture content, flat-sawn and quarter-sawn (Wood Handbook ch. 4,
# reproduced in https://www.thesolidwoodflooringcompany.com/wp-content/uploads/2023/02/WoodMovement.pdf)
WALNUT_CT = 0.00274
WALNUT_CR = 0.00190

STEEL_RHO = 7.85e-6
STEEL_E = 210_000.0
STEEL_G = 81_000.0
GLASS_RHO = 2.5e-6
GLASS_E = 70_000.0
BRONZE_RHO = 8.8e-6

INK = "#1f2328"
MUTED = "#57606a"
FAINT = "#d0d7de"
PALETTE = ["#8a6a4a", "#57606a", "#0969da", "#1a7f37", "#b35900", "#8250df", "#bf3989", "#cf222e", "#1b7c83", "#9a6700"]
RED = "#cf222e"
GREEN = "#1a7f37"


def rect_tube(b, h, t):
    """Area, I about the axis parallel to b (h vertical), I about the other axis, torsion J."""
    area = b * h - (b - 2 * t) * (h - 2 * t)
    i_strong = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12
    i_weak = (h * b ** 3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12
    am = (b - t) * (h - t)
    j = 4 * am ** 2 * t / (2 * ((b - t) + (h - t)))
    return area, i_strong, i_weak, j


def rect_j(b, t):
    """Saint-Venant torsion constant of a solid rectangle b wide, t thick (b >= t)."""
    return b * t ** 3 / 3 * (1 - 0.63 * t / b)


class Card:
    """A white card SVG, so it reads the same in light and dark GitHub themes."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.items = ['<rect x="0" y="0" width="%d" height="%d" rx="10" fill="#ffffff"/>' % (w, h)]

    def text(self, x, y, s, size=14, anchor="start", fill=INK, weight=None):
        wt = ' font-weight="%s"' % weight if weight else ""
        self.items.append('<text x="%.1f" y="%.1f" font-size="%.1f" text-anchor="%s" fill="%s"%s>%s</text>'
                          % (x, y, size, anchor, fill, wt, escape(str(s))))

    def rect(self, x, y, w, h, fill, stroke=None, rx=0):
        st = ' stroke="%s" stroke-width="1"' % stroke if stroke else ""
        self.items.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"%s/>'
                          % (x, y, w, h, rx, fill, st))

    def line(self, x1, y1, x2, y2, stroke=FAINT, sw=1.0, dash=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.items.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"%s/>'
                          % (x1, y1, x2, y2, stroke, sw, d))

    def save(self, name):
        os.makedirs(FIG_DIR, exist_ok=True)
        path = os.path.join(FIG_DIR, name)
        with open(path, "w") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" '
                    'font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif">\n' % (self.w, self.h, self.w, self.h))
            f.write("\n".join(self.items))
            f.write("\n</svg>\n")
        return path


def wrap(s, size, width):
    """Split s into lines that fit width px at font size (about 0.55 em per character)."""
    per = max(8, int(width / (0.55 * size)))
    lines, line = [], ""
    for w in s.split():
        if line and len(line) + 1 + len(w) > per:
            lines.append(line)
            line = w
        else:
            line = (line + " " + w).strip()
    if line:
        lines.append(line)
    return lines


# Phone-sized cards: 600 px wide, so the smallest text (21 px) is 3.5 % of the width.
W_PHONE = 600
T_TITLE, T_BODY, T_SMALL = 30, 23, 21


def head(c, title, subtitle, y=0):
    """Title and subtitle at the top of a card; returns the y below them."""
    y += 46
    for ln in wrap(title, T_TITLE, c.w - 48):
        c.text(24, y, ln, T_TITLE, weight="600")
        y += 38
    y += 4
    for ln in wrap(subtitle, T_SMALL, c.w - 48):
        c.text(24, y, ln, T_SMALL, fill=MUTED)
        y += 28
    return y + 14


def hbars(name, title, subtitle, rows, unit, fmt="%.0f", threshold=None, threshold_label=None,
          stacked_keys=None, xmax=None, **_):
    """Horizontal bars for a phone: each label on its own line above its bar, the value after it.
    rows: [(label, value)] or, with stacked_keys, [(label, {key: value})]."""
    W = W_PHONE
    tmp = Card(W, 10)
    y = head(tmp, title, subtitle)
    items_head = tmp.items[1:]
    totals = [sum(v.values()) if stacked_keys else v for _, v in rows]
    vmax = xmax or max(totals + ([threshold] if threshold else [])) * 1.0
    x0, plot_w = 24, W - 24 - 150
    body = Card(W, 10)
    if stacked_keys:
        lx, ly = 24, y
        for i, k in enumerate(stacked_keys):
            wk = 30 + 0.55 * T_SMALL * len(k) + 22
            if lx + wk > W - 10:
                lx, ly = 24, ly + 34
            body.rect(lx, ly - 18, 20, 20, PALETTE[i % len(PALETTE)])
            body.text(lx + 28, ly, k, T_SMALL, fill=MUTED)
            lx += wk
        y = ly + 30
    bar_ys = []
    bar_h = 30
    for (label, v), tot in zip(rows, totals):
        body.text(x0, y + 22, label, T_BODY)
        y += 32
        bar_ys.append(y)
        if stacked_keys:
            xx = x0
            for i, k in enumerate(stacked_keys):
                w = plot_w * v.get(k, 0) / vmax
                if w > 0:
                    body.rect(xx, y, w, bar_h, PALETTE[i % len(PALETTE)])
                xx += w
        else:
            body.rect(x0, y, max(plot_w * v / vmax, 3), bar_h, PALETTE[2])
        lab = "${:,.0f}".format(tot) if fmt == "money" else (fmt % tot) + (" " + unit if unit else "")
        lx = x0 + max(plot_w * tot / vmax, 3) + 10
        if threshold:
            tx = x0 + plot_w * threshold / vmax
            if lx - 14 < tx < lx + 0.6 * T_BODY * len(lab):
                lx = tx + 12
        body.text(lx, y + 23, lab, T_BODY, weight="600")
        y += bar_h + 24
    if threshold:
        tx = x0 + plot_w * threshold / vmax
        for by in bar_ys:
            body.line(tx, by - 6, tx, by + bar_h + 6, stroke=RED, sw=3, dash="6 4")
        body.text(tx, y + 6, threshold_label, T_SMALL, anchor="middle", fill=RED)
        y += 24
    c = Card(W, y + 16)
    c.items += items_head + body.items[1:]
    return c.save(name)
