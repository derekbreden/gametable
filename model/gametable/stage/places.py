"""Where the props go: plain Python (no Blender), so the layout can be checked anywhere.

Each seat has module coordinates from the spec: u along the edge to the sitter's right, v in
from the edge. Every prop's footprint is kept off the seat screens' lids, slots and swing
(`KEEP`), off the center screen when it is uncovered, and off every other prop.
Item positions are world millimetres; `turn` is degrees about Z with the item's local +Y
pointing in from its seat's edge.
"""
from __future__ import annotations

import math

# (half width along u, v from, v to) of each seat mechanism, with a few mm of margin
KEEP = {
    "fold": {"stowed": (194.0, 24.0, 160.0), "open": (196.0, 22.0, 252.0)},
    "rise": {"stowed": (194.0, 91.0, 133.0), "open": (196.0, 60.0, 180.0)},
    "slide": {"stowed": None, "open": None},
}

# footprints in the item's own frame: ("circle", r) or ("rect", width_u, length_v)
FOOTPRINT = {
    "plate": ("circle", 131.0),
    "fork": ("rect", 26.0, 192.0),
    "knife": ("rect", 22.0, 226.0),
    "spoon": ("rect", 44.0, 186.0),
    "wine_glass": ("circle", 45.0),
    "water_glass": ("circle", 41.0),
    "centerpiece": ("circle", 172.0),
    "coaster": ("circle", 51.0),
    "snack_bowl": ("circle", 106.0),
    "phone": ("rect", 73.0, 151.0),
    "score_pad": ("rect", 102.0, 152.0),
    "pencil": ("rect", 9.0, 176.0),
}


def keepout(variant: str | None, state: str):
    if variant is None:
        rects = [KEEP[v][state] for v in KEEP if KEEP[v][state]]
        if not rects:
            return None
        return (max(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects))
    return KEEP[variant][state]


class Seat:
    def __init__(self, p: dict):
        self.id = p["id"]
        self.ax, self.ay = p["at"]
        self.ix, self.iy = p["in"]
        self.rx, self.ry = self.iy, -self.ix  # the sitter's right
        self.heading = math.degrees(math.atan2(self.iy, self.ix)) - 90.0

    def world(self, u, v):
        return (self.ax + self.rx * u + self.ix * v, self.ay + self.ry * u + self.iy * v)

    def local(self, x, y):
        dx, dy = x - self.ax, y - self.ay
        return (dx * self.rx + dy * self.ry, dx * self.ix + dy * self.iy)


def _item(kind, seat, u, v, turn=0.0, **extra):
    x, y = seat.world(u, v)
    return dict(kind=kind, seat=seat.id, x=x, y=y, turn=seat.heading + turn, **extra)


def dinner(spec: dict, seat_variant: str | None = None, center_covered: bool = True) -> list[dict]:
    """Six places and a low centerpiece. Plates sit past any stowed lid or slot."""
    items = []
    ko = keepout(seat_variant, "stowed")
    vp = 205.0 if ko is None else max(205.0, ko[2] + 131.0 + 10.0)
    for p in spec["seats"]["positions"]:
        s = Seat(p)
        items.append(_item("plate", s, 0.0, vp))
        items.append(_item("napkin", s, -6.0, vp, turn=4.0 - s.id))
        items.append(_item("fork", s, -158.0, vp - 6, turn=-1.0 + 0.4 * s.id))
        items.append(_item("knife", s, 150.0, vp - 14, turn=0.6))
        items.append(_item("spoon", s, 192.0, vp - 18, turn=-0.8 + 0.3 * s.id))
        items.append(_item("wine_glass", s, 176.0, vp + 152, liquid="wine_red", level=0.38))
        items.append(_item("water_glass", s, 62.0, vp + 206, liquid="water", level=0.72))
    if center_covered:
        items.append(dict(kind="centerpiece", seat=None, x=0.0, y=0.0, turn=12.0))
    return items


def game(spec: dict, seat_variant: str | None = None) -> list[dict]:
    """Drinks on coasters beside the seat screens, two bowls of snacks, a phone, a score pad."""
    items = []
    ko = keepout(seat_variant, "open")
    side = 256.0 if ko is None else max(ko[0], 150.0) + 62.0
    seats = {p["id"]: Seat(p) for p in spec["seats"]["positions"]}
    drinks = {0: "drink_amber", 1: "water", 2: "drink_amber", 3: "drink_amber", 5: "water"}
    for sid, liquid in drinks.items():
        s = seats[sid]
        items.append(_item("coaster", s, side, 112.0, turn=7.0 * sid))
        items.append(_item("water_glass", s, side, 112.0, liquid=liquid,
                           level=0.55 if liquid == "drink_amber" else 0.7, on="coaster"))
    s4 = seats[4]
    items.append(_item("phone", s4, -side - 4, 124.0, turn=-11.0))
    s5 = seats[5]
    items.append(_item("score_pad", s5, -side - 10, 116.0, turn=6.0))
    items.append(_item("pencil", s5, -side - 100, 112.0, turn=-9.0))
    half_w = spec["table"]["width"] / 2
    for y in (-half_w + 168.0, half_w - 168.0):
        items.append(dict(kind="snack_bowl", seat=None, x=0.0, y=y, turn=0.0))
    return items


# ---- checks -----------------------------------------------------------------------------------

def polygon(item, segs=24):
    """The item's footprint as a world polygon (mm)."""
    fp = FOOTPRINT.get(item["kind"])
    if fp is None:
        return None
    a = math.radians(item["turn"])
    ca, sa = math.cos(a), math.sin(a)
    if fp[0] == "circle":
        pts = [(fp[1] * math.cos(2 * math.pi * k / segs), fp[1] * math.sin(2 * math.pi * k / segs))
               for k in range(segs)]
    else:
        hu, hv = fp[1] / 2, fp[2] / 2
        pts = [(hu, hv), (-hu, hv), (-hu, -hv), (hu, -hv)]
    return [(item["x"] + x * ca - y * sa, item["y"] + x * sa + y * ca) for x, y in pts]


def _overlap(p, q):
    for poly in (p, q):
        n = len(poly)
        for i in range(n):
            x0, y0 = poly[i]
            x1, y1 = poly[(i + 1) % n]
            nx, ny = y1 - y0, x0 - x1
            pa = [x * nx + y * ny for x, y in p]
            qa = [x * nx + y * ny for x, y in q]
            if max(pa) <= min(qa) or max(qa) <= min(pa):
                return False
    return True


def check(spec: dict, items: list[dict], seat_variant: str | None, state: str,
          center_uncovered: bool) -> list[str]:
    """Every overlap between props, with a seat mechanism, off the table, or on the center screen."""
    problems = []
    polys = [(it, polygon(it)) for it in items]
    polys = [(it, pg) for it, pg in polys if pg]
    on_coaster = {(it["x"], it["y"]) for it in items if it["kind"] == "coaster"}
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            a, b = polys[i][0], polys[j][0]
            pair = {a["kind"], b["kind"]}
            if pair == {"water_glass", "coaster"} and (a["x"], a["y"]) == (b["x"], b["y"]):
                continue
            if _overlap(polys[i][1], polys[j][1]):
                problems.append(f"{a['kind']}@{a['seat']} overlaps {b['kind']}@{b['seat']}")
    seats = [Seat(p) for p in spec["seats"]["positions"]]
    ko = keepout(seat_variant, state)
    hl, hw = spec["table"]["length"] / 2, spec["table"]["width"] / 2
    gl, gw = (spec["center"]["glass"]["size"][0] / 2 + 4, spec["center"]["glass"]["size"][1] / 2 + 4)
    for it, pg in polys:
        if any(abs(x) > hl - 15 or abs(y) > hw - 15 for x, y in pg):
            problems.append(f"{it['kind']}@{it['seat']} is off the table")
        if center_uncovered and _overlap(pg, [(gl, gw), (-gl, gw), (-gl, -gw), (gl, -gw)]):
            problems.append(f"{it['kind']}@{it['seat']} is on the center screen")
        if ko is None:
            continue
        for s in seats:
            hu, v0, v1 = ko
            rect = [s.world(hu, v0), s.world(-hu, v0), s.world(-hu, v1), s.world(hu, v1)]
            if _overlap(pg, rect):
                problems.append(f"{it['kind']}@{it['seat']} is on seat {s.id}'s {seat_variant or 'any'} mechanism")
    del on_coaster
    return problems


if __name__ == "__main__":
    import json
    import pathlib

    spec = json.loads((pathlib.Path(__file__).parents[3] / "spec" / "table.json").read_text())
    for variant in (None, "fold", "rise", "slide"):
        d = check(spec, dinner(spec, variant), variant, "stowed", False)
        g = check(spec, game(spec, variant), variant, "open", True)
        print(variant, "dinner:", d or "clear", "| game:", g or "clear")
