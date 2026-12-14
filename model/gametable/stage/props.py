"""Tableware and game-night things, placed by `places` and set down on the table's real surface."""
from __future__ import annotations

import math

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from gametable.stage import mesh, places
from gametable.stage.mesh import Shape, lathe, loft, make

MM = mesh.MM


# ---- the table's surface ----------------------------------------------------------------------

class Surface:
    """Heights of the table's top, found by casting down onto the `table` collection."""

    def __init__(self, fallback_z: float):
        self.fallback = fallback_z
        self.tree = None
        col = bpy.data.collections.get("table")
        if col is None:
            return
        deps = bpy.context.evaluated_depsgraph_get()
        verts, polys = [], []
        for ob in col.all_objects:
            if ob.type != "MESH" or ob.hide_render:
                continue
            ev = ob.evaluated_get(deps)
            me = ev.to_mesh()
            base = len(verts)
            mw = ob.matrix_world
            verts.extend(mw @ v.co for v in me.vertices)
            polys.extend([base + i for i in p.vertices] for p in me.polygons)
            ev.to_mesh_clear()
        if polys:
            self.tree = BVHTree.FromPolygons(verts, polys)

    def heights(self, x_mm: float, y_mm: float, radius_mm: float) -> list[float]:
        """Table heights (mm) at the center and on two rings under a footprint; None where open."""
        if self.tree is None:
            return [self.fallback]
        out = []
        pts = [(x_mm, y_mm)]
        for frac in (0.5, 0.92):
            for k in range(12):
                a = 2 * math.pi * k / 12
                pts.append((x_mm + frac * radius_mm * math.cos(a), y_mm + frac * radius_mm * math.sin(a)))
        for px, py in pts:
            hit, *_ = self.tree.ray_cast(Vector((px * MM, py * MM, 1.25)), Vector((0, 0, -1)), 2.0)
            out.append(None if hit is None else hit.z / MM)
        return out

    def z(self, x_mm: float, y_mm: float, radius_mm: float = 0.0) -> float:
        """The highest point of the table under a footprint of this radius, in mm."""
        if self.tree is None:
            return self.fallback
        pts = [(x_mm, y_mm)]
        if radius_mm > 0:
            for k in range(8):
                a = 2 * math.pi * k / 8
                pts.append((x_mm + 0.7 * radius_mm * math.cos(a), y_mm + 0.7 * radius_mm * math.sin(a)))
        best = None
        for px, py in pts:
            hit, *_ = self.tree.ray_cast(Vector((px * MM, py * MM, 1.25)), Vector((0, 0, -1)), 2.0)
            if hit is not None:
                best = hit.z if best is None else max(best, hit.z)
        # 0.1 mm of air, so a resting face never coincides with the table's
        return (self.fallback if best is None else best / MM) + 0.1


# ---- shapes (mm, origin at the base center, local +Y pointing in from the seat's edge) ---------

def plate_profile():
    return [(0, 3.5), (72, 3.5), (76, 0.6), (78, 0), (84, 0), (86, 0.8), (88, 3), (105, 8), (118, 13),
            (126, 17.5), (129.5, 20.5), (130, 21.8), (129, 23), (127, 23.2), (122, 22.4), (112, 19),
            (100, 13), (90, 9.2), (80, 7.6), (0, 7.2)]


def plate_top(r: float) -> float:
    """Height of the plate's upper face at radius r."""
    pts = [(0, 7.2), (80, 7.6), (90, 9.2), (100, 13), (112, 19), (122, 22.4), (127, 23.2)]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if r <= r1:
            return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return pts[-1][1]


def plate():
    return lathe(plate_profile(), segs=96)


def napkin(rng, ox=0.0, oy=0.0):
    """A folded linen napkin draped over the plate's well, its center (ox, oy) from the plate's;
    the top fold lies a little skew, as a hand left it."""
    w, length, t = 118.0, 192.0, 4.0
    skew = rng.uniform(-0.035, 0.035)
    shift = (rng.uniform(-3, 3), rng.uniform(-4, 4))
    nx, ny = 10, 16
    rings = []
    for j in range(ny + 1):
        y = -length / 2 + length * j / ny
        bottom, top = [], []
        for i in range(nx + 1):
            x = -w / 2 + w * i / nx
            zb = plate_top(math.hypot(x + ox, y + oy)) + 0.25
            bottom.append((x + ox, y + oy, zb))
            top.append((x + ox, y + oy, zb + t + 0.6 * math.sin(math.pi * i / nx)))
        rings.append(bottom + top[::-1])
    s = loft(rings)
    # a second fold lying on top, a little shorter
    rings = []
    for j in range(ny + 1):
        y = -length / 2 + 14 + (length - 28) * j / ny
        bottom, top = [], []
        for i in range(nx + 1):
            x = -w / 2 + 6 + (w - 12) * i / nx + y * skew + shift[0]
            yy = y + shift[1]
            zb = max(plate_top(math.hypot(x + ox, yy + oy)), plate_top(math.hypot(x + ox, y + oy))) + 0.25 + t + 0.1
            bottom.append((x + ox, yy + oy, zb))
            top.append((x + ox, yy + oy, zb + 2.6 + rng.uniform(0, 0.3)))
        rings.append(bottom + top[::-1])
    return s.add(loft(rings))


def _flat(samples):
    """Flatware as a loft of rectangles: (y, half_width, z_bottom, thickness) along local +Y."""
    rings = []
    for y, hw, zb, t in samples:
        rings.append([(hw, y, zb), (-hw, y, zb), (-hw * 0.92, y, zb + t), (hw * 0.92, y, zb + t)])
    return loft(rings)


def fork():
    handle = [(-95, 5.5, 0.0, 2.6), (-88, 10.5, 0.0, 2.6), (-70, 11.0, 0.05, 2.6), (-20, 9.0, 0.6, 2.4),
              (20, 5.5, 1.8, 2.2), (38, 4.0, 3.0, 2.0), (50, 5.5, 3.4, 1.9), (60, 11.0, 3.0, 1.8),
              (66, 12.0, 2.6, 1.8)]
    s = _flat(handle)
    tine_w = 1.9
    for k in range(4):
        xc = -9.0 + 6.0 * k
        rings = []
        for y, zb in ((65.0, 2.6), (80.0, 1.6), (95.0, 0.2)):
            hw = tine_w if y < 94 else tine_w * 0.7
            rings.append([(xc + hw, y, zb), (xc - hw, y, zb), (xc - hw, y, zb + 1.7), (xc + hw, y, zb + 1.7)])
        s.add(loft(rings))
    return s


def knife():
    handle = [(-112, 7.5, 0.0, 6.0), (-108, 9.5, 0.0, 6.5), (-40, 9.5, 0.0, 6.5), (0, 8.5, 0.2, 6.0),
              (6, 6.0, 0.8, 4.5), (12, 6.0, 1.2, 3.0)]
    blade = [(10, 9.5, 1.6, 2.0), (40, 10.5, 1.4, 1.9), (80, 10.0, 0.9, 1.7), (100, 8.0, 0.6, 1.5),
             (108, 5.5, 0.5, 1.4), (113, 2.0, 0.5, 1.2)]
    s = _flat(handle)
    s.add(_flat(blade), matrix=Matrix.Translation((1.5, 0, 0)))
    return s


def spoon():
    handle = [(-92, 6.0, 0.0, 2.5), (-86, 11.0, 0.0, 2.5), (-60, 10.5, 0.4, 2.4), (-10, 6.5, 2.5, 2.3),
              (20, 4.0, 5.5, 2.2), (32, 6.0, 7.0, 2.0)]
    s = _flat(handle)
    depth, wall = 8.5, 1.3
    prof = [(0, 0)]
    for k in range(1, 9):
        r = k / 8
        prof.append((r, depth * r * r))
    prof.append((1.0, depth + wall))
    for k in range(8, 0, -1):
        r = k / 8 * 0.97
        prof.append((r, depth * (r / 0.97) ** 2 * 0.97 + wall))
    prof.append((0, wall))
    bowl = lathe(prof, segs=40)
    s.add(bowl, matrix=Matrix.Translation((0, 62, 0)) @ Matrix.Diagonal((21, 31, 1, 1)))
    return s


def wine_glass():
    outer = [(0, 0), (36.5, 0), (37, 0.6), (37, 1.6), (36, 2.6), (20, 3.4), (8, 5), (4.5, 10), (3.8, 40),
             (3.8, 80), (5, 88), (10, 93), (22, 99), (34, 110), (42, 125), (44, 142), (42, 165), (38, 188),
             (36.2, 203), (36, 205)]
    rim = [(35.6, 205.7), (35.0, 205.7), (34.7, 205)]
    inner = [(34.9, 203), (36.7, 188), (40.7, 165), (42.7, 142), (40.7, 125), (32.6, 111), (21, 101),
             (10, 98), (0, 97.3)]
    return lathe(outer + rim + inner, segs=72)


def wine_liquid(level_frac: float):
    top = 97.5 + (205 - 97.5) * level_frac
    inner = [(10, 98), (21, 101), (32.6, 111), (40.7, 125), (42.7, 142), (40.7, 165), (36.7, 188)]
    prof = [(0, 97.2)]
    for (r0, z0), (r1, z1) in zip([(0, 97.3)] + inner, inner):
        if z1 >= top:
            r = r0 + (r1 - r0) * (top - z0) / (z1 - z0)
            prof.append((r + 0.1, top))
            break
        prof.append((r1 + 0.1, z1 + 0.05))
    prof.append((0, top))
    return lathe(prof, segs=72)


def tumbler():
    outer = [(0, 0), (35, 0), (36.8, 0.6), (37.6, 2.5), (41, 106), (41, 107.4)]
    rim = [(40.6, 108), (39.6, 108), (39.1, 107.3)]
    inner = [(36.0, 10.5), (34.5, 9.0), (30, 8.2), (0, 8.0)]
    return lathe(outer + rim + inner, segs=72)


def tumbler_liquid(level_frac: float):
    top = 8.0 + (107 - 8.0) * level_frac

    def r_in(z):
        return 36.0 + (39.1 - 36.0) * (z - 10.5) / (107.3 - 10.5)

    return lathe([(0, 7.95), (30, 8.15), (34.6, 8.95), (r_in(10.5) + 0.1, 10.5), (r_in(top) + 0.1, top),
                  (0, top)], segs=72)


def coaster():
    return lathe([(0, 0), (49.5, 0), (50, 0.6), (50, 4.4), (49.5, 5), (0, 5)], segs=64)


def bowl_profile(r, h, wall, foot):
    """A stoneware bowl: outer up to the rim, inner back down to the floor."""
    outer = [(0, 1.5), (foot - 4, 1.5), (foot - 2, 0), (foot + 2, 0), (foot + 4, 2.5)]
    n = 10
    for k in range(1, n + 1):
        t = k / n
        outer.append((foot + 4 + (r - foot - 4) * math.sin(t * math.pi / 2), 2.5 + (h - 2.5) * (1 - math.cos(t * math.pi / 2)) ** 0.8))
    rim = [(r - wall * 0.3, h + wall * 0.45), (r - wall * 0.75, h + wall * 0.3)]
    inner = []
    floor = wall + 3.0
    ri = r - wall
    for k in range(n, 0, -1):
        t = k / n
        inner.append((foot * 0.6 + (ri - foot * 0.6) * math.sin(t * math.pi / 2),
                      floor + (h - floor) * (1 - math.cos(t * math.pi / 2)) ** 0.8))
    inner.append((0, floor))
    return outer + rim + inner


def inner_z(profile_inner_pts, r):
    pts = sorted(profile_inner_pts)
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if r0 <= r <= r1:
            return z0 + (z1 - z0) * (r - r0) / max(r1 - r0, 1e-6)
    return pts[-1][1]


SNACK_MATS = ["snack_cashew", "snack_almond", "snack_pretzel"]
# per bowl: weights of cashew, almond, pretzel twist, pretzel stick
SNACK_MIXES = [(0.55, 0.45, 0.0, 0.0), (0.0, 0.0, 0.55, 0.45), (0.3, 0.25, 0.25, 0.2)]


def _cashew(rng):
    R = rng.uniform(8.5, 11.0)
    span = math.radians(rng.uniform(150, 195))
    fat = rng.uniform(4.6, 5.8)
    pts, n = [], 11
    for k in range(n):
        a = -span / 2 + span * k / (n - 1)
        pts.append((R * math.sin(a), R * math.cos(a) - R * 0.6, 0.0))
    radii = [max(1.0, fat * math.sin(math.pi * (0.08 + 0.84 * k / (n - 1))) ** 0.6 * rng.uniform(0.93, 1.05))
             for k in range(n)]
    radii[0] = radii[-1] = 1.2
    return mesh.tube(pts, lambda i: radii[i], sides=9, closed=False), 0


def _almond(rng):
    rx, ry, rz = rng.uniform(10.5, 12.5), rng.uniform(6.8, 8.0), rng.uniform(4.3, 5.2)
    sh = mesh.sphere(0, 0, 0, rx, ry, rz, subdiv=2, jitter=0.035, rng=rng)
    out = []
    for x, y, z in sh.verts:
        f = 1.0 - 0.45 * max(0.0, x / rx) ** 2
        out.append((x, y * f, z * (0.85 + 0.15 * f)))
    sh.verts = out
    return sh, 1


def _pretzel_twist(rng):
    """A mini pretzel: the belly loop, and the two arms crossing over it to the top."""
    k = rng.uniform(0.85, 1.08)
    r = rng.uniform(2.2, 2.6)
    loop = []
    for i in range(28):
        t = 2 * math.pi * i / 28
        loop.append((13.0 * k * math.sin(t), k * (10.0 * math.cos(t) - 1.5), 0.6 * math.sin(2 * t)))
    shape = mesh.tube(loop, r, sides=8, closed=True)
    for sx in (-1, 1):
        arm = []
        for i in range(9):
            t = i / 8
            x = k * (sx * 7.0 * (1 - 2 * t) + sx * 3.0 * math.sin(math.pi * t))
            y = k * (-10.5 + 19.0 * t)
            z = 1.8 * math.sin(math.pi * t) * (1 if sx > 0 else 0.6)
            arm.append((x, y, z))
        shape.add(mesh.tube(arm, r * 0.95, sides=8, closed=False))
    return shape, 2


def _pretzel_stick(rng):
    length = rng.uniform(16, 34)
    r = rng.uniform(2.3, 2.8)
    bend = rng.uniform(-1.0, 1.0)
    pts = [(-length / 2 + length * k / 6, bend * math.sin(math.pi * k / 6), 0.0) for k in range(7)]
    radii = [r * 0.82] + [r] * 5 + [r * 0.78]
    return mesh.tube(pts, lambda i: radii[i], sides=8, closed=False), 2


SNACK_MAKERS = [_cashew, _almond, _pretzel_twist, _pretzel_stick]


def snack_bowl(rng, mix=0):
    """A stoneware bowl heaped with a snack mix: each piece its own shape, size, turn and tone,
    settled onto the bowl and onto the pieces below it."""
    import numpy as np

    r, h, wall, foot = 104.0, 64.0, 5.0, 46.0
    prof = bowl_profile(r, h, wall, foot)
    bowl = lathe(prof, segs=80)
    inner = sorted(prof[len(prof) - 11:])
    ri = r - wall

    def wall_r(z):
        for (r0, z0), (r1, z1) in zip(inner, inner[1:]):
            if z0 <= z <= z1:
                return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-6)
        return inner[-1][0] if z > inner[-1][1] else inner[0][0]

    cell = 2.0
    n = int(2 * ri / cell) + 1
    gx = np.linspace(-ri, ri, n)
    X, Y = np.meshgrid(gx, gx, indexing="ij")
    rr = np.hypot(X, Y)
    height = np.array([[inner_z(inner, min(v, ri - 0.1)) for v in row] for row in rr])

    weights = np.array(SNACK_MIXES[mix % len(SNACK_MIXES)])
    weights = weights / weights.sum()
    snacks = Shape()
    tones = []
    placed, tries = 0, 0
    while placed < 380 and tries < 3200:
        tries += 1
        kind = int(rng.choices(range(4), weights=list(weights))[0])
        piece, slot = SNACK_MAKERS[kind](rng)
        rot = (Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, "Z") @
               Matrix.Rotation(rng.uniform(-0.45, 0.45), 4, "X") @ Matrix.Rotation(rng.uniform(-0.45, 0.45), 4, "Y"))
        pv = np.array([tuple(rot @ Vector(v)) for v in piece.verts])
        rp = ri * 0.92 * math.sqrt(rng.random())
        a = rng.uniform(0, 2 * math.pi)
        cx, cy = rp * math.cos(a), rp * math.sin(a)
        vx, vy = pv[:, 0] + cx, pv[:, 1] + cy
        ix = np.clip(((vx + ri) / cell).round().astype(int), 0, n - 1)
        iy = np.clip(((vy + ri) / cell).round().astype(int), 0, n - 1)
        rest = float(np.max(height[ix, iy] - pv[:, 2])) + 0.15
        vz = pv[:, 2] + rest
        top = float(vz.max())
        mound = h + 22.0 - 30.0 * (rp / ri) ** 2
        if top > mound:
            continue
        if np.any(np.hypot(vx, vy) > np.array([wall_r(z) for z in vz]) - 0.6):
            continue
        snacks.add([(x, y, z) for x, y, z in zip(vx, vy, vz)], piece.faces, slot=slot)
        tones.extend([rng.random()] * len(piece.faces))
        for x, y, z in zip(vx, vy, vz):
            i0, j0 = int(round((x + ri) / cell)), int(round((y + ri) / cell))
            sl = (slice(max(i0 - 1, 0), min(i0 + 2, n)), slice(max(j0 - 1, 0), min(j0 + 2, n)))
            height[sl] = np.maximum(height[sl], z)
        placed += 1
    return bowl, snacks, tones


def pear(rng, scale=1.0):
    prof = [(0, 0), (14, 1.5), (26, 7), (33, 17), (35, 28), (32, 40), (25, 52), (19, 62), (16, 72), (13, 82),
            (8, 90), (0, 93)]
    s = lathe([(r * scale, z * scale) for r, z in prof], segs=40)
    stem = mesh.tube([(0, 0, 90 * scale), (1.5, 0.5, 100 * scale), (4, 1, 110 * scale)], 1.6, sides=6, closed=False)
    return s, stem


def centerpiece(rng):
    r, h, wall, foot = 170.0, 78.0, 7.0, 70.0
    prof = bowl_profile(r, h, wall, foot)
    bowl = lathe(prof, segs=96)
    inner = prof[len(prof) - 11:]
    fruit, stems = Shape(), Shape()
    # four pears lying round the bowl, tips along it, and one standing in the middle
    spots = [(0, 0, 0.25, 1.05), (92, 15, 1.45, 1.0), (90, 105, 1.35, 0.92), (94, 200, 1.5, 0.98),
             (88, 290, 1.3, 0.9)]
    for rp, ang, tilt, sc in spots:
        a = math.radians(ang + rng.uniform(-8, 8))
        s, st = pear(rng, sc)
        spin = Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(-tilt, 4, "X") @ \
            Matrix.Rotation(rng.uniform(0, 6.3), 4, "Z") @ Matrix.Translation((0, 0, -30 * sc))
        cx, cy = rp * math.cos(a), rp * math.sin(a)
        low = min((spin @ Vector(v)).z for v in s.verts)
        reach = max(math.hypot(*(spin @ Vector(v)).xy) for v in s.verts)
        base = inner_z(inner, min(rp + reach * 0.5, r - wall - 2))
        m = Matrix.Translation((cx, cy, base + 0.8 - low)) @ spin
        fruit.add(s, matrix=m)
        stems.add(st, matrix=m)
    return bowl, fruit, stems


def phone():
    body = mesh.extrude(mesh.rounded_rect(71.5, 150.0, 10.5, n=8), 0, 7.6)
    glass = mesh.extrude(mesh.rounded_rect(70.0, 148.5, 9.8, n=8), 7.6, 8.1)
    return body, glass


def score_pad():
    pad = mesh.extrude(mesh.rounded_rect(100, 150, 2.0, n=3), 0, 6.5)
    back = mesh.extrude(mesh.rounded_rect(101, 151, 2.0, n=3), -0.0, 1.2)
    return pad, back


def pencil():
    """A yellow hex pencil lying on a flat, sharpened toward +Y."""
    r = 7.0 / math.sqrt(3)  # 7 mm across flats
    hexring = [(r * math.cos(math.radians(60 * k)), r * math.sin(math.radians(60 * k))) for k in range(6)]
    zc = r * math.sin(math.radians(60))  # a flat face down

    def ring(y, scale=1.0):
        return [(x * scale, y, zc + z * scale) for x, z in hexring]

    body = loft([ring(-70), ring(68)])
    wood = loft([ring(68), ring(74, 0.85), ring(84, 0.3)])
    lead = loft([ring(84, 0.3), ring(87, 0.05)])
    ferrule = mesh.tube([(0, -70.5, zc), (0, -82, zc)], 3.45, sides=20, closed=False)
    eraser = mesh.tube([(0, -81.5, zc), (0, -88, zc)], 3.25, sides=20, closed=False)
    return body, wood, lead, ferrule, eraser


# ---- building ---------------------------------------------------------------------------------

def _m(item, z_mm):
    return mesh.place(item["x"], item["y"], z_mm, item["turn"])


def build(spec: dict, kind: str, seat_variant: str | None, center_covered: bool, surface_z: float,
          center: str | None = None, life: float = 1.0) -> dict:
    """Make the props and return what was placed. kind is "dinner" or "game"."""
    if kind == "dinner":
        items = places.dinner(spec, seat_variant, center_covered=center_covered, center=center)
        state = "stowed"
    else:
        items = places.game(spec, seat_variant)
        state = "open"
    places.liven(spec, items, seat_variant, state, not center_covered, center, amount=life)
    problems = places.check(spec, items, seat_variant, state, center_uncovered=not center_covered,
                            center=center)
    surface = Surface(surface_z)
    root = mesh.empty(f"props_{kind}", gt_part="props")
    rng = mesh.jitter_rng("props", kind)
    count = {}
    coasters = {}
    for it in items:
        k = it["kind"]
        i = count.get(k, 0)
        count[k] = i + 1
        tag = f"{k}_{it['seat']}" if it["seat"] is not None else f"{k}_{i}"
        fp = places.FOOTPRINT.get(k, ("circle", 40.0))
        seat = it["seat"]
        reach = fp[1] if fp[0] == "circle" else min(fp[1], fp[2]) / 2
        z = surface.z(it["x"], it["y"], reach)
        if it.get("on") is None and k in places.FOOTPRINT and k not in ("fork", "knife", "spoon", "pencil"):
            hs = surface.heights(it["x"], it["y"], reach)
            top = max(h for h in hs if h is not None) if any(h is not None for h in hs) else None
            low = [h for h in hs if h is None or top - h > 1.0]
            # one or two samples down a seam is a narrow joint the foot bridges; more is a step or slope
            if len(low) > (6 if k in ("plate", "centerpiece", "snack_bowl", "score_pad", "phone") else 2):
                problems.append(f"{k}@{seat} rests on uneven support ({len(low)} of {len(hs)} samples low)")
            elif low and k in ("wine_glass", "water_glass", "coaster"):
                problems.append(f"{k}@{seat} stands across a seam")
        if k == "plate":
            make(f"plate_{seat}", Shape().add(plate(), matrix=_m(it, z)), "ceramic_white", parent=root,
                 bevel=0, seat=seat)
            it["z"] = z
        elif k == "napkin":
            pz = next(p.get("z", z) for p in items if p["kind"] == "plate" and p["seat"] == seat)
            plate_item = next(p for p in items if p["kind"] == "plate" and p["seat"] == seat)
            # the napkin's drape is built around the plate's center
            m = mesh.place(plate_item["x"], plate_item["y"], pz, it["turn"])
            a = math.radians(it["turn"])
            dx, dy = it["x"] - plate_item["x"], it["y"] - plate_item["y"]
            ox, oy = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
            make(f"napkin_{seat}", Shape().add(napkin(rng, ox, oy), matrix=m), "napkin_linen", parent=root,
                 bevel=1.2, harden=False, seat=seat)
        elif k in ("fork", "knife", "spoon"):
            shape = {"fork": fork, "knife": knife, "spoon": spoon}[k]()
            make(f"{k}_{seat}", Shape().add(shape, matrix=_m(it, z)), "cutlery_steel", parent=root,
                 bevel=0.5, segments=2, angle=35, seat=seat)
        elif k == "wine_glass":
            make(f"wine_glass_{seat}", Shape().add(wine_glass(), matrix=_m(it, z)), "glass_clear",
                 parent=root, bevel=0, seat=seat)
            make(f"wine_{seat}", Shape().add(wine_liquid(it["level"]), matrix=_m(it, z)), it["liquid"],
                 parent=root, bevel=0, seat=seat)
        elif k == "water_glass":
            zz = coasters.get(seat, z) if it.get("on") == "coaster" else z
            make(f"tumbler_{tag}", Shape().add(tumbler(), matrix=_m(it, zz)), "glass_clear", parent=root,
                 bevel=0, seat=seat, part="tumbler")
            make(f"drink_{tag}", Shape().add(tumbler_liquid(it["level"]), matrix=_m(it, zz)), it["liquid"],
                 parent=root, bevel=0, seat=seat, part="drink")
        elif k == "coaster":
            make(f"coaster_{tag}", Shape().add(coaster(), matrix=_m(it, z)), "coaster_cork", parent=root,
                 bevel=0, seat=seat, part="coaster")
            coasters[seat] = z + 5.0
        elif k == "centerpiece":
            bowl, fruit, stems = centerpiece(rng)
            make("centerpiece_bowl", Shape().add(bowl, matrix=_m(it, z)), "ceramic_glaze", parent=root, bevel=0)
            make("centerpiece_fruit", Shape().add(fruit, matrix=_m(it, z)), "fruit_pear", parent=root, bevel=0)
            make("centerpiece_stems", Shape().add(stems, matrix=_m(it, z)), "fruit_stem", parent=root, bevel=0)
        elif k == "snack_bowl":
            brng = mesh.jitter_rng("snacks", it.get("bowl", i))
            bowl, snacks, tones = snack_bowl(brng, mix=it.get("bowl", i))
            make(f"snack_bowl_{i}", Shape().add(bowl, matrix=_m(it, z)), "ceramic_glaze", parent=root,
                 bevel=0, part="snack_bowl")
            ob = make(f"snacks_{i}", Shape().add(snacks, matrix=_m(it, z)), SNACK_MATS, parent=root, bevel=0,
                      part="snacks")
            if len(ob.data.polygons) == len(tones):
                attr = ob.data.attributes.new("gt_tone", "FLOAT", "FACE")
                attr.data.foreach_set("value", tones)
        elif k == "phone":
            body, glass = phone()
            make(f"phone_{seat}", Shape().add(body, matrix=_m(it, z)), "housing_black", parent=root,
                 bevel=2.0, segments=3, seat=seat)
            make(f"phone_glass_{seat}", Shape().add(glass, matrix=_m(it, z)), "glass_cover", parent=root,
                 bevel=0.4, seat=seat)
        elif k == "score_pad":
            pad, back = score_pad()
            make(f"score_pad_{seat}", Shape().add(pad, matrix=_m(it, z)), "paper", parent=root, bevel=0.4,
                 seat=seat)
            make(f"score_pad_back_{seat}", Shape().add(back, matrix=_m(it, z)), "cardboard",
                 parent=root, bevel=0.3, seat=seat)
        elif k == "pencil":
            body, wood, lead, ferrule, eraser = pencil()
            for name, shp, material, bev in (("pencil", body, "pencil_paint", 0.3), ("pencil_tip", wood, "pencil_wood", 0),
                                             ("pencil_lead", lead, "metal_dark", 0), ("pencil_ferrule", ferrule, "cutlery_steel", 0),
                                             ("pencil_eraser", eraser, "pencil_eraser", 0)):
                make(f"{name}_{seat}", Shape().add(shp, matrix=_m(it, z)), material, parent=root, bevel=bev, seat=seat)
    return {"kind": kind, "items": len(items), "problems": problems}
