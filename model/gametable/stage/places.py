"""Where the props go: plain Python (no Blender), so the layout can be checked anywhere.

Each seat has module coordinates from the spec: u along the edge to the sitter's right, v in
from the edge. Every prop's footprint is kept off the seat screens' lids, slots and swing
(`KEEP`), off the center screen when it is uncovered, and off every other prop.
Item positions are world millimetres; `turn` is degrees about Z with the item's local +Y
pointing in from its seat's edge.
"""
from __future__ import annotations

import math

MARGIN = 6.0


def keep(spec: dict) -> dict:
    """(half width along u, v from, v to) of each seat mechanism, stowed and open, from the spec.

    Stowed is the lid or cap in the top. Open adds where it swings or rises: the Fold lid folds
    back over its inboard hinge, the Rise screen comes up out of its slot and leans.
    """
    var = spec["seats"]["variants"]
    f = var["fold"]
    lw, ld = f["lid"][0], f["lid"][1]
    f0, f1 = f["near_edge_v"], f["near_edge_v"] + ld
    swing = f1 + ld * abs(math.cos(math.radians(180 - f["open_angle_deg"])))
    r = var["rise"]
    sw, sd = r["slot"]
    r0, r1 = r["slot_center_v"] - sd / 2, r["slot_center_v"] + sd / 2
    lean = (r["travel"] + 10) * math.sin(math.radians(r["recline_deg"]))
    m = MARGIN
    return {
        "fold": {"stowed": (lw / 2 + m, f0 - m, f1 + m), "open": (lw / 2 + m, f0 - m, swing + m)},
        "rise": {"stowed": (sw / 2 + m, r0 - m, r1 + m), "open": (sw / 2 + m, r0 - lean - m, r1 + lean + m)},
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


def keepout(spec: dict, variant: str | None, state: str):
    k = keep(spec)
    if variant is None:
        rects = [k[v][state] for v in k if k[v][state]]
        if not rects:
            return None
        return (max(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects))
    return k[variant][state]


def center_hole(spec: dict, center: str | None):
    """Half length and half width of what is open in the top when the center is uncovered."""
    if center == "turn":
        o = spec["table"]["top"]["opening"]
        return o["length"] / 2, o["width"] / 2
    lip = spec["center"]["variants"]["leaf"].get("well_lip", {})
    o = spec["table"]["top"]["opening"]
    grow = lip.get("chamfer", 0)
    return o["length"] / 2 + grow, o["width"] / 2 + grow


PLATE_EDGE = 32.0  # a place setting's normal distance from the table's edge, where nothing is cut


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


def dinner(spec: dict, seat_variant: str | None = None, center_covered: bool = True,
           center: str | None = None) -> list[dict]:
    """Six places and a low centerpiece. Plates sit past any stowed lid or slot; glasses keep
    their feet off the seam round the covered center."""
    items = []
    hl, hw = center_hole(spec, center)
    zones = seam_lines(spec, center)
    seam = {True: spec["table"]["width"] / 2 - hw, False: spec["table"]["length"] / 2 - hl}
    ko = keepout(spec, seat_variant, "stowed")
    pr = FOOTPRINT["plate"][1]
    vp = PLATE_EDGE + pr if ko is None else ko[2] + pr + 4.0
    for p in spec["seats"]["positions"]:
        s = Seat(p)
        items.append(_item("plate", s, 0.0, vp))
        items.append(_item("napkin", s, -6.0, vp, turn=4.0 - s.id))
        items.append(_item("fork", s, -158.0, vp - 6, turn=-1.0 + 0.4 * s.id))
        items.append(_item("knife", s, 150.0, vp - 14, turn=0.6))
        items.append(_item("spoon", s, 192.0, vp - 18, turn=-0.8 + 0.3 * s.id))
        vb = seam[s.iy != 0]
        for kind, u, v, r, extra in (("wine_glass", 176.0, vp + 152, 45.0, dict(liquid="wine_red", level=0.38)),
                                     ("water_glass", 62.0, vp + 206, 41.0, dict(liquid="water", level=0.72))):
            v = _off_seam(v, r, vb)
            items.append(_step_aside(_side_seams(_item(kind, s, u, v, **extra), s, r, hl, hw), s, zones, items))
    if center_covered:
        items.append(dict(kind="centerpiece", seat=None, x=0.0, y=0.0, turn=12.0))
    return items


def _off_seam(v, r, vb, gap=6.0):
    """Move a round foot at v inboard, off the seam line vb, if it would stand across it."""
    if abs(v - vb) >= r + gap:
        return v
    return vb + r + gap


def _step_aside(item, seat, zones, placed=()):
    """If a glass stands on a joint or a pull, step it along its seat's edge until it is clear
    of those and of everything already placed."""
    others = [pg for pg in (polygon(o) for o in placed) if pg]

    def clear():
        pg = polygon(item)
        return not any(_overlap(pg, z) for z in zones) and not any(_overlap(pg, o) for o in others)

    if clear():
        return item
    x0, y0 = item["x"], item["y"]
    steps = sorted(((du, dv) for du in range(-88, 89, 22) for dv in (0, 30, -30, 60)),
                   key=lambda s: abs(s[0]) + abs(s[1]))
    for du, dv in steps:
        item["x"] = x0 + seat.rx * du + seat.ix * dv
        item["y"] = y0 + seat.ry * du + seat.iy * dv
        if clear():
            return item
    item["x"], item["y"] = x0, y0
    return item


def _side_seams(item, seat, r, hl, hw, gap=6.0):
    """Slide a round foot along its seat's edge, away from the center, off a seam that runs
    toward the seat (the covered center's other two sides)."""
    x, y = item["x"], item["y"]
    if seat.iy != 0 and abs(y) < hw and abs(abs(x) - hl) < r + gap:
        item["x"] = math.copysign(hl + r + gap, x)
    if seat.ix != 0 and abs(x) < hl and abs(abs(y) - hw) < r + gap:
        item["y"] = math.copysign(hw + r + gap, y)
    return item


def game(spec: dict, seat_variant: str | None = None) -> list[dict]:
    """Drinks on coasters beside the seat screens, two bowls of snacks, a phone, a score pad."""
    items = []
    ko = keepout(spec, seat_variant, "open")
    side = 256.0 if ko is None else max(ko[0], 150.0) + 62.0
    seats = {p["id"]: Seat(p) for p in spec["seats"]["positions"]}
    drinks = {0: ("drink_amber", 0.55), 1: ("water", 0.7), 2: ("drink_amber", 0.38), 3: ("drink_amber", 0.62),
              4: ("water", 0.45), 5: ("drink_amber", 0.3)}
    for sid, (liquid, level) in drinks.items():
        s = seats[sid]
        u = -side if sid == 5 else side  # the scorekeeper's pad takes their right hand
        items.append(_item("coaster", s, u, 112.0, turn=7.0 * sid))
        items.append(_item("water_glass", s, u, 112.0, liquid=liquid, level=level, on="coaster"))
    s4 = seats[4]
    items.append(_item("phone", s4, -side - 4, 124.0, turn=-11.0))
    s5 = seats[5]
    items.append(_item("score_pad", s5, side + 10, 116.0, turn=6.0))
    items.append(_item("pencil", s5, side + 100, 112.0, turn=-9.0))
    # a bowl within reach of each pair of players: the south pair, the north-east, the north-west
    half_w = spec["table"]["width"] / 2
    for k, (x, y) in enumerate(((0.0, -half_w + 168.0), (782.0, 430.0), (-800.0, 412.0))):
        items.append(dict(kind="snack_bowl", seat=None, x=x, y=y, turn=0.0, bowl=k))
    return items


def _seed(*keys) -> float:
    value = 2166136261
    for byte in "/".join(str(k) for k in keys).encode():
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value / 0xFFFFFFFF


# per kind: (offset sigma mm, turn sigma degrees); fixed per item, so every render agrees
LIFE = {
    "plate": (3.0, 40.0), "napkin": (4.0, 4.0), "fork": (3.0, 2.5), "knife": (3.0, 2.0), "spoon": (3.0, 3.0),
    "wine_glass": (6.0, 30.0), "water_glass": (6.0, 30.0), "coaster": (5.0, 25.0), "phone": (12.0, 10.0),
    "score_pad": (10.0, 9.0), "pencil": (10.0, 16.0), "snack_bowl": (14.0, 40.0), "centerpiece": (10.0, 30.0),
}


def liven(spec, items, seat_variant, state, center_uncovered, center, amount=1.0):
    """Nudge each prop by a small fixed offset and turn, keeping a nudge only if nothing new conflicts.

    A glass on a coaster sits off the coaster's center by up to 9 mm instead."""
    import random

    if amount <= 0:
        return items
    base = len(check(spec, items, seat_variant, state, center_uncovered, center))
    for i, it in enumerate(items):
        life = LIFE.get(it["kind"])
        if life is None:
            continue
        rng = random.Random(_seed("life", it["kind"], it["seat"], i))
        old = (it["x"], it["y"], it["turn"])
        if it.get("on") == "coaster":
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(3, 9) * amount
            it["x"] += r * math.cos(a)
            it["y"] += r * math.sin(a)
            it["turn"] += rng.gauss(0, life[1]) * amount
            continue
        it["x"] += rng.gauss(0, life[0]) * amount
        it["y"] += rng.gauss(0, life[0]) * amount
        it["turn"] += rng.gauss(0, life[1]) * amount
        if it["kind"] == "coaster":
            # its glass follows, so the pair moves together
            glass = next(g for g in items if g.get("on") == "coaster" and g["seat"] == it["seat"])
            glass["x"] += it["x"] - old[0]
            glass["y"] += it["y"] - old[1]
        now = len(check(spec, items, seat_variant, state, center_uncovered, center))
        if now > base:
            if it["kind"] == "coaster":
                glass["x"] -= it["x"] - old[0]
                glass["y"] -= it["y"] - old[1]
            it["x"], it["y"], it["turn"] = old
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


SEAM_SHY = {"wine_glass", "water_glass", "coaster"}  # small feet that should not straddle a joint


def seam_lines(spec, center, margin=4.0):
    """The joints in a covered top, as thin rectangles: the outline of the covered center and, on
    the Leaf, the two joints between its three leaves."""
    hl, hw = center_hole(spec, center)
    m = margin
    rects = [[(-hl - m, hw - m), (hl + m, hw - m), (hl + m, hw + m), (-hl - m, hw + m)],
             [(-hl - m, -hw - m), (hl + m, -hw - m), (hl + m, -hw + m), (-hl - m, -hw + m)],
             [(hl - m, -hw - m), (hl + m, -hw - m), (hl + m, hw + m), (hl - m, hw + m)],
             [(-hl - m, -hw - m), (-hl + m, -hw - m), (-hl + m, hw + m), (-hl - m, hw + m)]]
    if center != "turn":
        leaves = spec["center"]["variants"]["leaf"]["leaves"]
        sizes = [s[0] for s in leaves.get("sizes_top", [leaves["size"]] * leaves["count"])]
        gap = leaves["gap"]
        x = -(sum(sizes) + gap * (len(sizes) - 1)) / 2
        pull = leaves.get("pull", {})
        pl, pw = pull.get("plate", (0, 0))
        py = -(leaves["size"][1] / 2 - pull.get("from_end", 0))
        for k, size in enumerate(sizes):
            if k:
                rects.append([(x - gap / 2 - m, -hw), (x - gap / 2 + m, -hw), (x - gap / 2 + m, hw),
                              (x - gap / 2 - m, hw)])
            cx = x + size / 2
            if pl:  # the leaf's flush pull and the bail in its recess
                rects.append([(cx - pl / 2 - m, py - pw / 2 - m), (cx + pl / 2 + m, py - pw / 2 - m),
                              (cx + pl / 2 + m, py + pw / 2 + m), (cx - pl / 2 - m, py + pw / 2 + m)])
            x += size + gap
    return rects


def _crosses(pg, rect):
    return _overlap(pg, rect)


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
          center_uncovered: bool, center: str | None = None) -> list[str]:
    """Every overlap between props, with a seat mechanism, off the table, or on the center screen."""
    problems = []
    polys = [(it, polygon(it)) for it in items]
    polys = [(it, pg) for it, pg in polys if pg]
    on_coaster = {(it["x"], it["y"]) for it in items if it["kind"] == "coaster"}
    for i in range(len(polys)):
        for j in range(i + 1, len(polys)):
            a, b = polys[i][0], polys[j][0]
            pair = {a["kind"], b["kind"]}
            if pair == {"water_glass", "coaster"} and a["seat"] == b["seat"]:
                continue
            if _overlap(polys[i][1], polys[j][1]):
                problems.append(f"{a['kind']}@{a['seat']} overlaps {b['kind']}@{b['seat']}")
    seats = [Seat(p) for p in spec["seats"]["positions"]]
    ko = keepout(spec, seat_variant, state)
    hl, hw = spec["table"]["length"] / 2, spec["table"]["width"] / 2
    gl, gw = center_hole(spec, center)
    gl, gw = gl + 4, gw + 4
    seams = seam_lines(spec, center) if not center_uncovered else []
    for it, pg in polys:
        if it["kind"] in SEAM_SHY and any(_crosses(pg, line) for line in seams):
            problems.append(f"{it['kind']}@{it['seat']} stands across a seam")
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
    print(keep(spec))
    for variant in (None, "fold", "rise", "slide"):
        for center in ("leaf", "turn"):
            d = check(spec, dinner(spec, variant, center=center), variant, "stowed", False, center)
            g = check(spec, game(spec, variant), variant, "open", True, center)
            vp = next(i for i in dinner(spec, variant, center=center) if i["kind"] == "plate" and i["seat"] == 0)["y"] + 686
            print(variant, center, f"plate center v={vp:.0f}", "dinner:", d or "clear", "| game:", g or "clear")
