"""The dining zone and the great room around it, in world millimetres.

North (+Y) is the patio wall with the sliding door, east (+X) a plain wall with art and an
outlet, west the kitchen island, south the open living room under a vaulted ceiling.
"""
from __future__ import annotations

import math

from mathutils import Vector

from gametable.stage import mesh
from gametable.stage.mesh import Shape, box, cbox, frame, lathe, make

T = 150.0           # wall thickness
BASE_H, BASE_T = 100.0, 14.0
CASING_W, CASING_T = 70.0, 18.0


class Room:
    """Every dimension of the room, from the spec, in mm."""

    def __init__(self, spec: dict):
        r = spec["room"]
        self.north = float(r["north_wall_y"])
        self.east = float(r["east_wall_x"])
        self.island_edge = -self.east
        self.south_zone = self.north - r["zone"][1]
        self.south = self.south_zone - 5400.0
        self.west = -5200.0
        c = r["ceiling"]
        self.h_north = float(c["height_at_north_wall"])
        self.tan = math.tan(math.radians(c["pitch_deg"]))
        self.ridge = (self.north + self.south) / 2
        d = r["door"]
        self.door_w, self.door_h, self.door_x = float(d["width"]), float(d["height"]), float(d["center_x"])
        ch = r["chandelier"]
        self.chandelier_at = tuple(ch["at"])
        self.chandelier_bottom = float(ch["bottom_z"])
        # the fridge enclosure's east face, from the site brief's "north clear width" of 11'-6"
        self.fridge_east = self.east - 3505.0
        self.island = (-3058.0, self.island_edge, -1600.0, 457.0)  # x0, x1, y0, y1

    def ceiling_z(self, y: float) -> float:
        if y >= self.ridge:
            return self.h_north + (self.north - y) * self.tan
        return self.h_north + (y - self.south) * self.tan

    @property
    def ridge_z(self) -> float:
        return self.ceiling_z(self.ridge)


# ---- shell ------------------------------------------------------------------------------------

def shell(rm: Room, ceiling: bool = True):
    x0, x1 = rm.west - T, rm.east + T
    y0, y1 = rm.south - T, rm.north + T
    floor = Shape([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)])
    make("floor", floor, "floor_plank", bevel=0, smooth=False, recalc=False, uv_world=True)

    top = rm.h_north + 400
    half = rm.door_w / 2
    north = Shape()
    north.add(box(x0, rm.door_x - half, rm.north, y1, 0, top))
    north.add(box(rm.door_x + half, x1, rm.north, y1, 0, top))
    north.add(box(rm.door_x - half, rm.door_x + half, rm.north, y1, rm.door_h, top))
    make("wall_north", north, "wall_paint", bevel=0, smooth=False)

    wy0, wy1, wz0, wz1 = WINDOW
    east = Shape()
    east.add(mesh.extrude(_gable(rm, wy1, y1, 0), 0, T))
    east.add(mesh.extrude(_gable(rm, y0, wy0, 0), 0, T))
    east.add(mesh.extrude([(wy0, 0), (wy1, 0), (wy1, wz0), (wy0, wz0)], 0, T))
    east.add(mesh.extrude(_gable(rm, wy0, wy1, wz1), 0, T))
    make("wall_east", east, "wall_paint", bevel=0, smooth=False,
         frame_mm=frame((rm.east, 0, 0), (0, 1, 0), (0, 0, 1)), local=True)
    make("wall_west", mesh.extrude(_gable(rm, y0, y1, 0), 0, T), "wall_paint", bevel=0, smooth=False,
         frame_mm=frame((rm.west - T, 0, 0), (0, 1, 0), (0, 0, 1)), local=True)
    make("wall_south", box(x0, x1, y0, rm.south, 0, rm.h_north + 400), "wall_paint", bevel=0, smooth=False)

    if ceiling:
        thick = 180.0
        shape = Shape()
        for ya, yb in ((y1, rm.ridge), (rm.ridge, y0)):
            za, zb = rm.ceiling_z(ya), rm.ceiling_z(yb)
            rings = [[(x, ya, za), (x, yb, zb), (x, yb, zb + thick), (x, ya, za + thick)] for x in (x0, x1)]
            shape.add(mesh.loft(rings))
        make("ceiling", shape, "ceiling_paint", bevel=0, smooth=False)


WINDOW = (-5700.0, -4100.0, 850.0, 2250.0)  # the living room's east window: y0, y1, z0, z1


def _gable(rm: Room, ya, yb, z0):
    """A wall outline in (y, z) from ya to yb, from z0 up past the ceiling."""
    pts = [(ya, z0), (yb, z0), (yb, rm.ceiling_z(yb) + 300)]
    if ya < rm.ridge < yb:
        pts.append((rm.ridge, rm.ridge_z + 300))
    pts.append((ya, rm.ceiling_z(ya) + 300))
    return pts


def window(rm: Room):
    """A double-hung window in the living room's east wall."""
    y0, y1, z0, z1 = WINDOW
    x = rm.east
    fr = Shape()
    jamb = 40.0
    fr.add(box(x - 2, x + T - 30, y0, y0 + jamb, z0, z1))
    fr.add(box(x - 2, x + T - 30, y1 - jamb, y1, z0, z1))
    fr.add(box(x - 2, x + T - 30, y0, y1, z1 - jamb, z1))
    fr.add(box(x - 2, x + T - 30, y0, y1, z0, z0 + jamb))
    # sashes: two frames, the upper one a little further out
    for (za, zb, xa) in ((z0 + jamb, (z0 + z1) / 2 + 18, x + 50), ((z0 + z1) / 2 - 18, z1 - jamb, x + 86)):
        for b in ((y0 + jamb, y0 + jamb + 55, za, zb), (y1 - jamb - 55, y1 - jamb, za, zb),
                  (y0 + jamb, y1 - jamb, za, za + 55), (y0 + jamb, y1 - jamb, zb - 55, zb)):
            fr.add(box(xa, xa + 34, b[0], b[1], b[2], b[3]))
    make("window_frame", fr, "trim_paint", bevel=1.5)
    glass = Shape()
    for (za, zb, xa) in ((z0 + jamb, (z0 + z1) / 2 + 18, x + 50), ((z0 + z1) / 2 - 18, z1 - jamb, x + 86)):
        glass.add(box(xa + 15, xa + 19, y0 + jamb + 45, y1 - jamb - 45, za + 45, zb - 45))
    make("window_glass", glass, "window_glass", bevel=0.5, segments=1)
    cas = Shape()
    cas.add(box(x - CASING_T, x + 2, y0 - CASING_W, y0, z0 - 10, z1 + CASING_W))
    cas.add(box(x - CASING_T, x + 2, y1, y1 + CASING_W, z0 - 10, z1 + CASING_W))
    cas.add(box(x - CASING_T, x + 2, y0, y1, z1, z1 + CASING_W))
    cas.add(box(x - 40, x + 2, y0 - CASING_W - 20, y1 + CASING_W + 20, z0 - 22, z0))   # stool
    cas.add(box(x - CASING_T, x + 2, y0 - CASING_W, y1 + CASING_W, z0 - 90, z0 - 22))  # apron
    make("window_casing", cas, "trim_paint", bevel=2.0)


def trim(rm: Room):
    """Baseboards, door casing, a switch plate, and the outlet."""
    runs = Shape()

    def run_x(xa, xb, y_wall, inward):
        y_in = y_wall + inward * BASE_T
        runs.add(_baseboard(xa, xb, min(y_wall, y_in), max(y_wall, y_in), axis="x", inward=inward))

    def run_y(ya, yb, x_wall, inward):
        x_in = x_wall + inward * BASE_T
        runs.add(_baseboard(ya, yb, min(x_wall, x_in), max(x_wall, x_in), axis="y", inward=inward))

    half = rm.door_w / 2
    run_x(rm.fridge_east, rm.door_x - half - CASING_W, rm.north, -1)
    run_x(rm.door_x + half + CASING_W, rm.east - BASE_T, rm.north, -1)
    run_y(rm.south, rm.north - BASE_T, rm.east, -1)
    run_x(rm.west, rm.east, rm.south, +1)
    run_y(rm.south + BASE_T, -1500.0, rm.west, +1)
    make("baseboard", runs, "trim_paint", bevel=2.0, segments=2)

    # interior door casing
    xa, xb = rm.door_x - half, rm.door_x + half
    casing = Shape()
    casing.add(box(xa - CASING_W, xa, rm.north - CASING_T, rm.north + 2, 0, rm.door_h + CASING_W))
    casing.add(box(xb, xb + CASING_W, rm.north - CASING_T, rm.north + 2, 0, rm.door_h + CASING_W))
    casing.add(box(xa - CASING_W - 6, xb + CASING_W + 6, rm.north - CASING_T - 2, rm.north + 2,
                   rm.door_h + CASING_W - 2, rm.door_h + CASING_W + 22))
    casing.add(box(xa, xb, rm.north - CASING_T, rm.north + 2, rm.door_h, rm.door_h + CASING_W))
    make("door_casing", casing, "trim_paint", bevel=2.5, segments=2)

    # a light switch left of the door, at the height in the photo
    sw = frame((xa - CASING_W - 260, rm.north, 1220), (1, 0, 0), (0, 0, 1))
    plate = mesh.extrude(mesh.rounded_rect(72, 116, 3), 0, 6)
    make("switch_plate", plate, "trim_paint", frame_mm=sw, local=True, bevel=1.2)
    rocker = mesh.extrude(mesh.rounded_rect(34, 66, 2), 6, 13)
    make("switch_rocker", rocker, "trim_paint", frame_mm=sw, local=True, bevel=1.5)

    # the duplex outlet on the east wall, clear of the leaf caddy and of the end chair
    out = frame((rm.east, -760.0, 330.0), (0, -1, 0), (0, 0, 1))
    plate = mesh.extrude(mesh.rounded_rect(70, 115, 3), 0, 5.5)
    make("outlet_plate", plate, "trim_paint", frame_mm=out, local=True, bevel=1.0)
    recept = Shape()
    slots = Shape()
    for zc in (-24.0, 24.0):
        face = mesh.fillet([(17, zc + 15), (-17, zc + 15), (-17, zc - 11), (-9, zc - 15), (9, zc - 15),
                            (17, zc - 11)], [3, 3, 3, 2, 2, 3], n=3)
        recept.add(mesh.extrude(face, 5.5, 8.0))
        slots.add(cbox(-6.5, zc + 4, 8.0, 2.2, 8.0, 0.8))
        slots.add(cbox(6.5, zc + 4, 8.0, 2.2, 10.0, 0.8))
        slots.add(mesh.extrude(mesh.fillet([(2.4, zc - 4), (-2.4, zc - 4), (-2.4, zc - 7), (0, zc - 9.4),
                                            (2.4, zc - 7)], 0.6, n=2), 7.6, 8.4))
    make("outlet_receptacles", recept, "trim_paint", frame_mm=out, local=True, bevel=0.8)
    make("outlet_slots", slots, "housing_black", frame_mm=out, local=True, bevel=0)
    screw = lathe([(0, 5.5), (3.4, 5.5), (3.4, 6.2), (2.6, 7.0), (0, 7.0)], segs=16)
    make("outlet_screw", screw, "cutlery_steel", frame_mm=out, local=True, bevel=0)


def _baseboard(a0, a1, c0, c1, axis, inward):
    """A baseboard run with a small eased cap, from a0 to a1 along `axis`."""
    t = c1 - c0
    wall = c1 if inward < 0 else c0
    face = c0 if inward < 0 else c1
    prof = [(wall, 0), (face, 0), (face, BASE_H - 12), (face + (wall - face) * 0.45, BASE_H - 3),
            (wall, BASE_H)]
    rings = []
    for a in (a0, a1):
        if axis == "x":
            rings.append([(a, c, z) for c, z in prof])
        else:
            rings.append([(c, a, z) for c, z in prof])
    return mesh.loft(rings)


# ---- the sliding door and what is beyond it ----------------------------------------------------

def door(rm: Room):
    half = rm.door_w / 2
    xa, xb = rm.door_x - half, rm.door_x + half
    n = rm.north
    jamb, head, sill = 45.0, 45.0, 38.0
    fr = Shape()
    fr.add(box(xa, xa + jamb, n - 2, n + T - 8, 0, rm.door_h))
    fr.add(box(xb - jamb, xb, n - 2, n + T - 8, 0, rm.door_h))
    fr.add(box(xa, xb, n - 2, n + T - 8, rm.door_h - head, rm.door_h))
    fr.add(box(xa, xb, n - 2, n + T + 30, 0, sill))
    # track ribs in the sill
    for yc in (n + 40.0, n + 92.0):
        fr.add(box(xa + jamb, xb - jamb, yc - 2.5, yc + 2.5, sill, sill + 8))
    make("door_frame", fr, "trim_paint", bevel=1.5)

    panel_w = (rm.door_w - 2 * jamb) / 2 + 28
    z0, z1 = sill + 6, rm.door_h - head + 12
    panels = {
        "west": (xa + jamb - 6, xa + jamb - 6 + panel_w, n + 22.0),   # slides, inner track
        "east": (xb - jamb + 6 - panel_w, xb - jamb + 6, n + 74.0),   # fixed, outer track
    }
    for side, (pa, pb, yf) in panels.items():
        depth = 42.0
        stile, top_r, bot_r = 58.0, 62.0, 88.0
        p = Shape()
        p.add(box(pa, pa + stile, yf, yf + depth, z0, z1))
        p.add(box(pb - stile, pb, yf, yf + depth, z0, z1))
        p.add(box(pa + stile - 1, pb - stile + 1, yf, yf + depth, z1 - top_r, z1))
        p.add(box(pa + stile - 1, pb - stile + 1, yf, yf + depth, z0, z0 + bot_r))
        make(f"door_panel_{side}", p, "trim_paint", bevel=2.0)
        glass = Shape()
        for gy in (yf + depth / 2 - 9, yf + depth / 2 + 5):
            glass.add(box(pa + stile - 12, pb - stile + 12, gy, gy + 4, z0 + bot_r - 12, z1 - top_r + 12))
        make(f"door_glass_{side}", glass, "window_glass", bevel=0.5, segments=1)
        # a dark glazing gasket where the glass meets the frame
        g = Shape()
        for gy in (yf - 0.6, yf + depth - 0.4):
            ga, gb, gz0, gz1 = pa + stile, pb - stile, z0 + bot_r, z1 - top_r
            for b in ((ga - 2, gb + 2, gz0 - 2, gz0 + 2), (ga - 2, gb + 2, gz1 - 2, gz1 + 2),
                      (ga - 2, ga + 2, gz0, gz1), (gb - 2, gb + 2, gz0, gz1)):
                g.add(box(b[0], b[1], gy, gy + 1.0, b[2], b[3]))
        make(f"door_gasket_{side}", g, "housing_black", bevel=0)

    # a pull on the sliding panel's free stile, inside face
    pa = panels["west"][0]
    yf = panels["west"][2]
    hx = pa + 29.0
    pull = Shape()
    pull.add(box(hx - 11, hx + 11, yf - 24, yf - 12, 930, 1170))
    pull.add(box(hx - 8, hx + 8, yf - 14, yf, 950, 975))
    pull.add(box(hx - 8, hx + 8, yf - 14, yf, 1125, 1150))
    make("door_pull", pull, "metal_dark", bevel=2.5, segments=3)
    lever = Shape().add(box(hx - 5, hx + 5, yf - 30, yf - 24, 1030, 1075))
    make("door_latch", lever, "metal_dark", bevel=1.5)


def exterior(rm: Room, detail: float = 1.0):
    n = rm.north + T
    rng = mesh.jitter_rng("exterior")
    # patio: poured slabs with tooled joints, one step down from the sill
    patio = Shape()
    xs = [-3600, -1800, 0, 1800, 3600]
    ys = [n, n + 1500, n + 3000, n + 4400]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            patio.add(box(xs[i] + 4, xs[i + 1] - 4, ys[j] + 4, ys[j + 1] - 4, -200, -32))
    make("patio", patio, "exterior_concrete", bevel=6.0, segments=2)

    lawn = Shape([(-90000, -90000, -60), (90000, -90000, -60), (90000, 90000, -60), (-90000, 90000, -60)],
                 [(0, 1, 2, 3)])
    make("lawn", lawn, "exterior_grass", bevel=0, smooth=False, recalc=False)

    # a cedar privacy fence across the back and down both sides
    fy = n + 9000.0
    fence = Shape()
    x = -16000.0
    while x < 16000.0:
        w = 140.0
        fence.add(box(x, x + w - 6, fy, fy + 19, -60, 1830 + rng.uniform(-6, 6)))
        x += w
    for sx in (-1, 1):
        y = n + 4600.0 if sx < 0 else -16000.0
        while y < fy:
            xx = sx * 7600.0
            fence.add(box(xx, xx + 19, y, y + 134, -60, 1830 + rng.uniform(-6, 6)))
            y += 140.0
    make("fence", fence, "exterior_fence", bevel=1.5, segments=1)
    rails = Shape()
    for z in (250.0, 1550.0):
        rails.add(box(-16000, 16000, fy + 19, fy + 57, z, z + 89))
    make("fence_rails", rails, "exterior_fence", bevel=1.5, segments=1)

    # planting: shrubs along the fence and the patio, trees beyond, grass between
    import numpy as np

    from gametable.stage import planting

    nrng = np.random.default_rng(int(mesh.jitter_rng("planting").random() * 2**31))
    leaves, wood = planting.Leaves(), Shape()
    for k in range(int(26 * detail)):
        sx = -7100 + 14200 * (k + nrng.uniform(0.1, 0.9)) / int(26 * detail)
        planting.shrub(nrng, sx, fy - nrng.uniform(450, 950), -60, nrng.uniform(700, 1150), leaves, wood)
    for sx in (-1, 1):
        for k in range(int(4 * detail)):
            planting.shrub(nrng, sx * nrng.uniform(4300, 5200), n + 900 + 900 * k + nrng.uniform(-150, 150), -60,
                           nrng.uniform(550, 850), leaves, wood)
    trees = [(-4300, n + 6000, 6200), (1500, fy + 1800, 7200), (-2600, fy + 2200, 7800), (5200, fy + 1600, 6800),
             (-5200, fy + 4200, 9500), (2600, fy + 6500, 12000), (8200, fy + 3000, 8000),
             (-11000, fy + 7000, 11000), (13000, fy + 9000, 10000), (-1500, fy + 14000, 13000),
             (11000, -3000, 10500), (14000, -9000, 12500), (10500, -14000, 9000)]
    for tx, ty, h in trees[: max(3, int(len(trees) * detail))]:
        planting.tree(nrng, (tx, ty, -60), h, leaves, wood, depth=4 if detail >= 0.75 else 3)
    leaves.make("planting_leaves")
    make("planting_wood", wood, "exterior_bark", bevel=0)

    def lawn_only(px, py):
        on_patio = (np.abs(px) < 3600) & (py < n + 4400)
        return ~on_patio
    regions = [(-7550, 7550, n, fy - 30), (rm.east + T + 200, 7550, -9000, n)]
    if detail > 0:
        planting.grass(nrng, regions, 170 * detail, -60, keep=lawn_only)

    # a far sky backdrop all round the house, facing in
    radius, height, segs = 180000.0, 400000.0, 64
    sky = Shape()
    verts, faces = [], []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        verts += [(radius * math.cos(a), radius * math.sin(a), -2000), (radius * math.cos(a), radius * math.sin(a), height)]
    for k in range(segs):
        i, j = 2 * k, 2 * ((k + 1) % segs)
        faces.append((i, i + 1, j + 1, j))
    sky.add(verts, faces)
    ob = make("sky", sky, "sky", bevel=0, smooth=True, recalc=False)
    ob.visible_shadow = False


def _tr(x, y, z=0.0):
    from mathutils import Matrix

    return Matrix.Translation((x, y, z))


# ---- the east wall's art ----------------------------------------------------------------------

def art(rm: Room):
    """Two framed abstract prints, drawn here: quiet color fields on warm paper."""
    pieces = {
        "a": (-430.0, 1520.0),
        "b": (430.0, 1520.0),
    }
    w, h = 600.0, 800.0
    for key, (yc, zc) in pieces.items():
        fr = frame((rm.east - 2, yc, zc), (0, -1, 0), (0, 0, 1))
        frame_shape = _frame_moulding(w, h, 22.0, 30.0)
        make(f"art_frame_{key}", frame_shape, "metal_dark", frame_mm=fr, local=True, bevel=1.2, part="art_frame")
        make(f"art_mat_{key}", box(-w / 2 + 20, w / 2 - 20, -h / 2 + 20, h / 2 - 20, 4, 22), "art_paper",
             frame_mm=fr, local=True, bevel=0.6, part="art_mat")
        prints = _composition(key, w - 44, h - 44, z=22.0)
        make(f"art_print_{key}", prints, ["art_paper", "art_ochre", "art_slate", "art_sage", "art_charcoal"],
             frame_mm=fr, local=True, bevel=0, smooth=False, part="art_print")


def _frame_moulding(w, h, face, depth):
    """A picture frame ring: outer w x h, `face` wide, `depth` deep, built along +Z."""
    hw, hh = w / 2, h / 2
    iw, ih = hw - face, hh - face
    o = [(hw, hh), (-hw, hh), (-hw, -hh), (hw, -hh)]
    i = [(iw, ih), (-iw, ih), (-iw, -ih), (iw, -ih)]
    verts = [(x, y, 0.0) for x, y in o] + [(x, y, depth) for x, y in o] + \
            [(x, y, depth) for x, y in i] + [(x, y, 0.0) for x, y in i]
    faces = []
    for k in range(4):
        k2 = (k + 1) % 4
        faces.append((k, k2, 4 + k2, 4 + k))          # outside
        faces.append((4 + k, 4 + k2, 8 + k2, 8 + k))  # front
        faces.append((8 + k, 8 + k2, 12 + k2, 12 + k))  # inside
        faces.append((12 + k, 12 + k2, k2, k))        # back
    return Shape(verts, faces)


def _composition(key, w, h, z):
    """Flat color shapes laid on the mat, 0.3 mm apart so they never fight."""
    rng = mesh.jitter_rng("art", key)
    s = Shape()
    pw, ph = w - 120, h - 160  # the image area inside a generous mat margin

    def lay(outline, slot, layer):
        s.add(mesh.extrude(outline, z + 0.3 * layer, z + 0.3 * layer + 0.2), slot=slot)

    def wobble(pts, amt):
        return [(x + rng.uniform(-amt, amt), y + rng.uniform(-amt, amt)) for x, y in pts]

    def band(x0, x1, y0, y1, amt, steps=24):
        top = [(x0 + (x1 - x0) * k / steps, y1 + rng.uniform(-amt, amt)) for k in range(steps + 1)]
        bot = [(x1 - (x1 - x0) * k / steps, y0 + rng.uniform(-amt, amt)) for k in range(steps + 1)]
        return _ccw(bot[::-1] + top)

    lay(mesh.rounded_rect(pw, ph, 0.5, n=1, cy=20), 0, 1)
    if key == "a":
        lay(band(-pw / 2 + 30, pw / 2 - 30, -ph / 2 + 30, -ph / 2 + 260, 3), 2, 2)
        lay(mesh.circle(118, 72, cx=-40, cy=110), 1, 3)
        lay(band(-pw / 2 + 30, pw / 2 - 150, -ph / 2 + 300, -ph / 2 + 308, 0.8), 4, 4)
        lay(mesh.circle(26, 40, cx=120, cy=-40), 4, 5)
    else:
        y = -ph / 2 + 30
        for slot, hgt in ((3, 170), (0, 30), (2, 120), (0, 26), (1, 70)):
            if slot:
                lay(band(-pw / 2 + 30, pw / 2 - 30, y, y + hgt, 4), slot, 2)
            y += hgt
        lay(band(-pw / 2 + 30, -pw / 2 + 38, y + 40, ph / 2 - 10, 1.0), 4, 3)
        lay(mesh.circle(60, 64, cx=70, cy=ph / 2 - 160), 2, 3)
    return s


def _ccw(poly):
    area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    return poly if area > 0 else poly[::-1]


# ---- the kitchen to the west ------------------------------------------------------------------

def _upright(shape: Shape, fr):
    """Turn a front built with local X along the wall so its grain (local +X) runs up instead."""
    from mathutils import Matrix

    turn = Matrix.Rotation(math.radians(90), 4, "Z")  # new local X = old local Y (up)
    return Shape().add(shape, matrix=turn.inverted()), fr @ turn


def _shaker(shape: Shape, u0, u1, v0, v1, w0, depth=20.0, rail=62.0, recess=7.0):
    """A shaker door or panel in a plane: u, v across it, w out of it (built in a local frame)."""
    shape.add(box(u0, u0 + rail, v0, v1, w0, w0 + depth))
    shape.add(box(u1 - rail, u1, v0, v1, w0, w0 + depth))
    shape.add(box(u0 + rail - 1, u1 - rail + 1, v0, v0 + rail, w0, w0 + depth))
    shape.add(box(u0 + rail - 1, u1 - rail + 1, v1 - rail, v1, w0, w0 + depth))
    shape.add(box(u0 + rail - 2, u1 - rail + 2, v0 + rail - 2, v1 - rail + 2, w0, w0 + depth - recess))


def island(rm: Room):
    x0, x1, y0, y1 = rm.island
    body_x1 = x1 - 330.0           # the overhang on the dining side
    top_z = 914.0
    stone = box(x0, x1, y0, y1, top_z - 30, top_z)
    make("island_counter", stone, "counter_stone", bevel=3.0, segments=3)
    cab = Shape()
    cab.add(box(x0 + 40, body_x1, y0 + 30, y1 - 30, 100, top_z - 30))
    cab.add(box(x0 + 110, body_x1 - 70, y0 + 100, y1 - 100, 0, 101))  # toe kick
    make("island_body", cab, "cabinet_espresso", bevel=1.5, wood=True)

    # dining side: three shaker panels on the back
    back = frame((body_x1, 0, 0), (0, 1, 0), (0, 0, 1))  # local X along +Y, Z toward the dining room
    panels = Shape()
    bays = 3
    span = (y1 - y0 - 60)
    for b in range(bays):
        ya = y0 + 30 + span * b / bays
        yb = y0 + 30 + span * (b + 1) / bays
        _shaker(panels, ya + 2, yb - 2, 100, top_z - 32, 0.0)
    up_shape, up_frame = _upright(panels, back)
    make("island_back_panels", up_shape, "cabinet_espresso", frame_mm=up_frame, local=True, bevel=1.2, wood=True)

    # kitchen side: drawers over doors, bar pulls
    front = frame((x0 + 40, 0, 0), (0, -1, 0), (0, 0, 1))  # local X along -Y, Z toward the kitchen
    doors = Shape()
    pulls = Shape()
    for b in range(bays):
        ya = y0 + 30 + span * b / bays
        yb = y0 + 30 + span * (b + 1) / bays
        _shaker(doors, -yb + 2, -ya - 2, top_z - 32 - 175, top_z - 34, 0.0, rail=48)
        _shaker(doors, -yb + 2, -ya - 2, 102, top_z - 32 - 179, 0.0)
        um = -(ya + yb) / 2
        pulls.add(box(um - 80, um + 80, top_z - 120 - 6, top_z - 120 + 6, 20, 32))
        pulls.add(box(-ya - 52, -ya - 40, top_z - 400, top_z - 260, 20, 32))
    up_shape, up_frame = _upright(doors, front)
    make("island_fronts", up_shape, "cabinet_espresso", frame_mm=up_frame, local=True, bevel=1.2, wood=True)
    make("island_pulls", pulls, "metal_dark", frame_mm=front, local=True, bevel=2.5, segments=3)
    for name, y in (("island_end_south", y0 + 30), ("island_end_north", y1 - 50)):
        make(name, box(x0 + 30, body_x1 + 2, y, y + 20, 0, top_z - 30), "cabinet_espresso",
             bevel=1.5, wood=True, frame_mm=None)


def kitchen(rm: Room):
    """The perimeter run on the west wall and the tall fridge enclosure at the north."""
    w = rm.west
    top_z = 914.0
    base = Shape()
    base.add(box(w, w + 610, -1500, 1240, 100, top_z - 30))
    base.add(box(w, w + 540, -1500, 1240, 0, 101))
    make("kitchen_base", base, "cabinet_espresso", bevel=1.5, wood=True)
    make("kitchen_counter", box(w, w + 640, -1500, 1240, top_z - 30, top_z), "counter_stone", bevel=3.0, segments=3)
    fronts = Shape()
    face = frame((w + 610, 0, 0), (0, 1, 0), (0, 0, 1))
    y = -1500.0
    while y < 1240 - 1:
        yb = min(y + 600.0, 1240.0)
        _shaker(fronts, y + 2, yb - 2, 102, top_z - 33, 0.0, rail=52)
        y = yb
    up_shape, up_frame = _upright(fronts, face)
    make("kitchen_fronts", up_shape, "cabinet_espresso", frame_mm=up_frame, local=True, bevel=1.2, wood=True)
    uppers = Shape()
    uppers.add(box(w, w + 330, -1500, 1240, 1450, 2250))
    make("kitchen_uppers", uppers, "cabinet_espresso", bevel=1.5, wood=True)
    up_fronts = Shape()
    face_u = frame((w + 330, 0, 0), (0, 1, 0), (0, 0, 1))
    y = -1500.0
    while y < 1240 - 1:
        yb = min(y + 457.0, 1240.0)
        _shaker(up_fronts, y + 2, yb - 2, 1452, 2248, 0.0, rail=52)
        y = yb
    up_shape, up_frame = _upright(up_fronts, face_u)
    make("kitchen_upper_fronts", up_shape, "cabinet_espresso", frame_mm=up_frame, local=True, bevel=1.2, wood=True)
    make("kitchen_backsplash", box(w, w + 12, -1500, 1240, top_z, 1450), "counter_stone", bevel=1.0)

    # fridge enclosure: two tall panels, a cabinet over the fridge
    fx1 = rm.fridge_east
    fx0 = fx1 - 1000.0
    fy0, fy1 = rm.north - 700.0, rm.north
    enc = Shape()
    enc.add(box(fx0, fx0 + 22, fy0 - 20, fy1, 0, 2420))
    enc.add(box(fx1 - 22, fx1, fy0 - 20, fy1, 0, 2420))
    enc.add(box(fx0 + 21, fx1 - 21, fy0, fy1, 1840, 2420))
    enc.add(box(fx0 - 2, fx1 + 2, fy0 - 24, fy1, 2380, 2420))
    make("fridge_enclosure", enc, "cabinet_espresso", bevel=1.5, wood=True)
    over = frame((0, fy0, 0), (1, 0, 0), (0, 0, 1))  # local Z toward -Y, into the room
    ov = Shape()
    mid = (fx0 + fx1) / 2
    _shaker(ov, fx0 + 24, mid - 2, 1844, 2376, 0.0, rail=52)
    _shaker(ov, mid + 2, fx1 - 24, 1844, 2376, 0.0, rail=52)
    up_shape, up_frame = _upright(ov, over)
    make("fridge_cabinet_fronts", up_shape, "cabinet_espresso", frame_mm=up_frame, local=True, bevel=1.2, wood=True)
    fridge = Shape()
    fx0i, fx1i = fx0 + 30, fx1 - 30
    fridge.add(box(fx0i, fx1i, fy0 + 40, fy1 - 30, 20, 1800))
    make("fridge_body", fridge, "housing_black", bevel=3)
    doors = Shape()
    doors.add(box(fx0i, mid - 2, fy0 + 10, fy0 + 40, 770, 1800))
    doors.add(box(mid + 2, fx1i, fy0 + 10, fy0 + 40, 770, 1800))
    doors.add(box(fx0i, fx1i, fy0 + 10, fy0 + 40, 30, 760))
    make("fridge_doors", doors, "appliance_steel", bevel=4, segments=3)
    handles = Shape()
    for hx in (mid - 40, mid + 28):
        handles.add(box(hx, hx + 12, fy0 - 30, fy0 - 18, 900, 1600))
        handles.add(box(hx, hx + 12, fy0 - 20, fy0 + 10, 930, 945))
        handles.add(box(hx, hx + 12, fy0 - 20, fy0 + 10, 1555, 1570))
    handles.add(box(mid - 300, mid + 300, fy0 - 30, fy0 - 18, 640, 652))
    make("fridge_handles", handles, "appliance_steel", bevel=3, segments=3)


# ---- the living room to the south -------------------------------------------------------------

FLOOR_LAMP_BULB_Z = 1530.0


def floor_lamp_at(rm: Room):
    """The floor lamp's base center (mm), at the sofa's east end."""
    return -500.0 + 260.0, rm.south + 40.0 + 330.0


def living(rm: Room):
    rug_y0, rug_y1 = rm.south + 1300.0, rm.south + 4100.0
    rug = mesh.extrude(mesh.rounded_rect(3400, rug_y1 - rug_y0, 20, cx=-1300, cy=(rug_y0 + rug_y1) / 2), 0, 9)
    make("rug", rug, "rug_wool", bevel=3.5, segments=3, harden=False)

    sx0, sx1 = -3000.0, -500.0
    by = rm.south + 40.0
    depth = 960.0
    sofa = Shape()
    sofa.add(box(sx0 + 200, sx1 - 200, by, by + depth - 40, 120, 420))           # base
    sofa.add(box(sx0 + 200, sx1 - 200, by, by + 230, 120, 830))                    # back frame
    for side in (sx0, sx1 - 220):
        sofa.add(box(side, side + 220, by, by + depth, 120, 640))                  # arms
    make("sofa_frame", sofa, "sofa_fabric", bevel=35, segments=5, harden=False)
    cushions = Shape()
    n = 3
    span = (sx1 - sx0 - 440)
    for k in range(n):
        a = sx0 + 220 + span * k / n + 4
        b = sx0 + 220 + span * (k + 1) / n - 4
        cushions.add(box(a, b, by + 240, by + depth - 20, 420, 560))
        cushions.add(box(a + 10, b - 10, by + 60, by + 250, 560, 900))
    make("sofa_cushions", cushions, "sofa_fabric", bevel=45, segments=6, harden=False)
    feet = Shape()
    for fx in (sx0 + 60, sx1 - 60):
        for fy in (by + 60, by + depth - 60):
            feet.add(mesh.lathe([(0, 0), (22, 0), (26, 120), (0, 120)], segs=16), matrix=_tr(fx, fy))
    make("sofa_feet", feet, "metal_dark", bevel=1.5)

    # a floor lamp at the sofa's east end (no bulb object: the look places any light it wants)
    lx, ly = floor_lamp_at(rm)
    lamp = Shape()
    lamp.add(lathe([(0, 0), (150, 0), (152, 6), (146, 16), (40, 24), (12, 30), (0, 30)], segs=48), matrix=_tr(lx, ly))
    lamp.add(lathe([(0, 28), (11, 28), (11, 1480), (0, 1480)], segs=20), matrix=_tr(lx, ly))
    make("floor_lamp", lamp, "metal_dark", bevel=0.8, angle=40)
    shade = lathe([(210, 1380), (175, 1700), (172.5, 1700), (207.5, 1380)], segs=64, closed=True)
    make("floor_lamp_shade", Shape().add(shade, matrix=_tr(lx, ly)), "lamp_shade", bevel=0.5, angle=40)
    socket = lathe([(0, 1440), (16, 1440), (16, 1478), (0, 1478)], segs=24)
    make("floor_lamp_socket", Shape().add(socket, matrix=_tr(lx, ly)), "metal_dark", bevel=0.6, angle=40)
    bz = FLOOR_LAMP_BULB_Z
    bulb = lathe([(0, 1478), (12, 1480), (14, 1492), (28, bz - 10), (31, bz + 6), (26, bz + 24), (14, bz + 34),
                  (0, bz + 37)], segs=32)
    ob = make("floor_lamp_bulb", Shape().add(bulb, matrix=_tr(lx, ly)), "bulb", bevel=0, part="floor_lamp_bulb")
    ob.visible_shadow = False

    # a low walnut-dark coffee table on the rug, to give the far room a center
    ct = Shape()
    cx, cy = -1750.0, rm.south + 2000.0
    ct.add(box(cx - 600, cx + 600, cy - 300, cy + 300, 380, 420))
    for lx in (cx - 560, cx + 520):
        for ly in (cy - 260, cy + 220):
            ct.add(box(lx, lx + 40, ly, ly + 40, 9, 381))
    make("coffee_table", ct, "chair_wood", bevel=2.5, wood=True)


# ---- chandelier -------------------------------------------------------------------------------

def chandelier(rm: Room, spec: dict, arms: int = 6) -> list[tuple[float, float, float]]:
    """A compact dark bronze ring with six shaded candle lamps, no wider than the spec allows.

    Returns the bulb centers in mm.
    """
    cx, cy = rm.chandelier_at
    bottom = rm.chandelier_bottom
    ceiling = rm.ceiling_z(cy)
    import importlib

    lay = importlib.import_module("gametable.stage.layout")  # the module, not the package's function

    ring_r = lay.ring_r(spec)
    ring_z = bottom + lay.RING_ABOVE_BOTTOM
    root = mesh.empty("chandelier", mesh.place(cx, cy, 0.0), gt_part="chandelier")
    metal = "chandelier_bronze"

    body = lathe([(0, bottom), (4, bottom + 4), (10, bottom + 16), (16, bottom + 30), (26, bottom + 52),
                  (33, bottom + 76), (33, bottom + 88), (24, bottom + 104), (14, bottom + 118),
                  (12, bottom + 132), (18, bottom + 140), (18, bottom + 150), (8, bottom + 156),
                  (0, bottom + 156)], segs=48)
    make("chandelier_body", body, metal, parent=root, bevel=0.8, angle=40)
    rod_top = ceiling + 20
    rod = lathe([(0, bottom + 150), (8, bottom + 150), (8, rod_top), (0, rod_top)], segs=24)
    make("chandelier_rod", rod, metal, parent=root, bevel=0.6, angle=40)
    canopy_shape = lathe([(0, 0), (34, 0), (62, 12), (68, 26), (68, 32), (0, 32)], segs=48)
    make("chandelier_canopy", canopy_shape, metal, parent=root, frame_mm=_canopy(ceiling), local=True, bevel=0.8, angle=40)

    ring = mesh.tube([(ring_r * math.cos(2 * math.pi * k / 96), ring_r * math.sin(2 * math.pi * k / 96), ring_z)
                      for k in range(96)], 9.0, sides=14)
    make("chandelier_ring", ring, metal, parent=root, bevel=0)
    inner = mesh.tube([(105 * math.cos(2 * math.pi * k / 64), 105 * math.sin(2 * math.pi * k / 64), ring_z + 10)
                       for k in range(64)], 5.0, sides=10)
    make("chandelier_ring_inner", inner, metal, parent=root, bevel=0)

    arm_shape = Shape()
    cups = Shape()
    sleeves = Shape()
    shades = Shape()
    bulbs_mm = []
    for k in range(arms):
        a = 2 * math.pi * (k + 0.5) / arms
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(17):
            t = i / 16
            r = 26 + (ring_r - 26) * t
            z = bottom + 100 - 50 * math.sin(math.pi * t * 0.9) * (1 - t) - 25 * t
            pts.append((r * ca, r * sa, z))
        arm_shape.add(mesh.tube(pts, lambda i: 7.0 - 1.5 * i / 16, sides=12, closed=False))
        px, py = ring_r * ca, ring_r * sa
        cups.add(lathe([(0, ring_z + 4), (16, ring_z + 4), (22, ring_z + 12), (31, ring_z + 18), (33, ring_z + 21),
                        (26, ring_z + 21), (16, ring_z + 16), (0, ring_z + 16)], segs=40), matrix=_tr(px, py))
        sleeve_top = ring_z + lay.SLEEVE
        sleeves.add(lathe([(0, ring_z + 16), (12.5, ring_z + 16), (12.5, sleeve_top), (11, sleeve_top + 2),
                           (0, sleeve_top + 2)], segs=28), matrix=_tr(px, py))
        bz = sleeve_top + 22
        bulb = lathe([(0, sleeve_top + 2), (6, sleeve_top + 3), (11, sleeve_top + 9), (13, sleeve_top + 18),
                      (12, sleeve_top + 27), (8, sleeve_top + 36), (3, sleeve_top + 42), (0, sleeve_top + 44)], segs=24)
        ob = make(f"chandelier_bulb_{k}", Shape().add(bulb, matrix=_tr(px, py)), "bulb", parent=root, bevel=0,
                  part="chandelier_bulb")
        ob.visible_shadow = False
        shade_bot, shade_top = sleeve_top - 28, sleeve_top + 74
        sr, st = lay.SHADE_R, lay.SHADE_TOP_R
        shades.add(lathe([(sr, shade_bot), (st, shade_top), (st - 1.2, shade_top), (sr - 1.2, shade_bot)],
                         segs=56, closed=True), matrix=_tr(px, py))
        # the shade's wire carrier: a small ring on three spokes, resting on the sleeve
        for s in range(3):
            b = 2 * math.pi * s / 3
            arm_shape.add(mesh.tube([(px + 13 * math.cos(b), py + 13 * math.sin(b), sleeve_top - 6),
                                     (px + (st - 2) * math.cos(b), py + (st - 2) * math.sin(b), shade_top - 3)],
                                    1.2, sides=6, closed=False))
        bulbs_mm.append((cx + px, cy + py, bz))
    make("chandelier_arms", arm_shape, metal, parent=root, bevel=0)
    make("chandelier_cups", cups, metal, parent=root, bevel=0.5, angle=40)
    make("chandelier_sleeves", sleeves, "candle_sleeve", parent=root, bevel=0.5, angle=40)
    make("chandelier_shades", shades, "lamp_shade", parent=root, bevel=0.4, angle=40)
    return bulbs_mm


def _canopy(ceiling):
    """The canopy's frame: flat against the ceiling's slope, its axis along the ceiling's normal."""
    a = math.radians(20)
    down = Vector((0, -math.sin(a), -math.cos(a)))
    up = -down
    x = Vector((1, 0, 0))
    y = up.cross(x)
    from mathutils import Matrix

    m = Matrix((
        (x.x, y.x, up.x, 0),
        (x.y, y.y, up.y, 0),
        (x.z, y.z, up.z, ceiling - 32),
        (0, 0, 0, 1),
    ))
    return m


def stools(rm: Room, count: int = 3):
    """Counter stools at the island's overhang, facing the island, backs to the dining table."""
    from gametable.stage import chairs

    x0, x1, y0, y1 = rm.island
    rng = mesh.jitter_rng("stools")
    ys = [-1300.0, -820.0, -340.0][:count]
    spots = [(x1 + chairs.STOOL.front_y + 13 - 105 + rng.uniform(-15, 25), y + rng.uniform(-20, 20), 90 + rng.uniform(-4, 4))
             for y in ys]
    chairs.build_stools(spots)
    return spots


def build(spec: dict, ceiling: bool = True, exterior_detail: float = 1.0, stool_count: int = 3,
          door_cover: str | None = None, door_cover_open: float = 0.0) -> dict:
    rm = Room(spec)
    shell(rm, ceiling=ceiling)
    trim(rm)
    door(rm)
    exterior(rm, detail=exterior_detail)
    art(rm)
    island(rm)
    kitchen(rm)
    living(rm)
    window(rm)
    if stool_count:
        stools(rm, stool_count)
    if door_cover:
        cover(rm, door_cover, door_cover_open)
    bulbs = chandelier(rm, spec)
    return {"room": rm, "bulbs": bulbs}


# ---- a sheer curtain or vertical blinds over the sliding door (off by default) ------------------

def cover(rm: Room, kind: str, open_frac: float = 0.0):
    """kind "sheer": two gathered panels on a rod, drawn aside by open_frac (0 closed, 1 stacked).
    kind "blinds": vertical vanes on a headrail, turned by open_frac (0 closed flat, 1 edge-on)."""
    half = rm.door_w / 2
    cx = rm.door_x
    reach = half + CASING_W + 180.0
    top = rm.door_h + CASING_W + 70.0
    wall = rm.north
    rng = mesh.jitter_rng("cover", kind)
    if kind == "sheer":
        rod_y = wall - 95.0
        hw = Shape()
        hw.add(mesh.tube([(cx - reach - 40, rod_y, top), (cx + reach + 40, rod_y, top)], 12.0, sides=20, closed=False))
        for sx in (-1, 1):
            hw.add(lathe([(0, 0), (20, 0), (24, 18), (18, 40), (0, 46)], segs=24),
                   matrix=_tr(cx + sx * (reach + 40), rod_y, top) @ _rot_y(sx * 90))
            bx = cx + sx * (reach - 40)
            hw.add(box(bx - 12, bx + 12, rod_y - 10, wall, top - 14, top + 14))
            hw.add(box(bx - 30, bx + 30, wall - 8, wall, top - 45, top + 45))
        make("curtain_rod", hw, "metal_dark", bevel=1.5)
        open_frac = max(0.0, min(1.0, open_frac))
        cloth = Shape()
        z_top, z_bot = top - 20.0, 18.0
        for side in (-1, 1):
            outer = cx + side * reach
            closed_w = reach + 40.0            # panels meet and overlap a little at the middle
            stack = 260.0
            width = closed_w - (closed_w - stack) * open_frac
            fabric = closed_w * 2.1            # fullness: cloth length across the panel
            nx, nz = max(24, int(width / 12)), 26
            folds = max(6, int(fabric / 150))
            amp = min(70.0, 0.5 * math.sqrt(max((fabric / folds) ** 2 - (width / folds) ** 2, 0)) * 0.55)
            phase = rng.uniform(0, math.pi)
            verts, faces = [], []
            for j in range(nz + 1):
                z = z_bot + (z_top - z_bot) * j / nz
                hang = 1.0 - j / nz            # 1 at the hem, 0 at the rod
                for i in range(nx + 1):
                    t = i / nx
                    x = outer - side * width * t
                    w = 2 * math.pi * folds * t + phase + 0.4 * math.sin(3.1 * t + side)
                    a = amp * (0.75 + 0.25 * math.sin(7.0 * t + side)) * (1.0 + 0.25 * hang)
                    y = rod_y + 2.0 - a * (0.5 + 0.5 * math.sin(w)) - (14.0 if side > 0 else 0.0)
                    verts.append((x, y, z))
            for j in range(nz):
                for i in range(nx):
                    a0 = j * (nx + 1) + i
                    faces.append((a0, a0 + 1, a0 + nx + 2, a0 + nx + 1))
            cloth.add(verts, faces)
        make("curtain_sheer", cloth, "curtain_sheer", bevel=0, smooth=True, recalc=False)
    elif kind == "blinds":
        rail_y = wall - 70.0
        make("blind_headrail", box(cx - reach, cx + reach, rail_y - 40, rail_y + 40, top - 60, top), "trim_paint",
             bevel=2.0)
        vane_w, pitch = 89.0, 80.0
        count = int(2 * reach / pitch)
        angle = math.radians(6.0 + 84.0 * max(0.0, min(1.0, open_frac)))
        vanes = Shape()
        for k in range(count):
            x = cx - reach + pitch * (k + 0.5)
            prof = []
            for i in range(7):
                u = -vane_w / 2 + vane_w * i / 6
                prof.append((u, 4.0 * (1 - (2 * u / vane_w) ** 2)))
            # a thin curved vane, 1.5 thick: outline (u, bulge) extruded down
            outline = [(u, b) for u, b in prof] + [(u, b - 1.5) for u, b in reversed(prof)]
            vane = mesh.extrude(outline, 20.0 + rng.uniform(0, 4), top - 66)
            turn = _rot_z(angle + rng.uniform(-0.03, 0.03))
            vanes.add(vane, matrix=_tr(x, rail_y, 0) @ turn)
        make("blind_vanes", vanes, "blind_vane", bevel=0.4, segments=1)
    else:
        raise ValueError(f"unknown door cover {kind!r}")


def _rot_y(deg):
    from mathutils import Matrix

    return Matrix.Rotation(math.radians(deg), 4, "Y")


def _rot_z(rad):
    from mathutils import Matrix

    return Matrix.Rotation(rad, 4, "Z")
