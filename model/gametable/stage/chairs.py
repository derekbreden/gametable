"""Six espresso ladder-back chairs with light beige upholstered seats, and counter stools to match.

Each chair is an empty `chair_<seat>` on the floor under its seat's center, local +Y toward the
table, with its parts as children. Every wooden part has its grain along its own local +X.
Design coordinates are millimetres: X to the sitter's right, Y forward, Z up.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from mathutils import Matrix, Vector

from gametable.stage import mesh
from gametable.stage.mesh import box, frame, loft, make

WOOD = "chair_wood"
FABRIC = "chair_fabric"


@dataclass(frozen=True)
class Design:
    half_w: float = 230.0      # half the seat frame's width
    front_y: float = 211.0     # the front legs' front face
    rear_y: float = -188.0     # the rear posts' centerline at the seat
    rail_bottom: float = 330.0
    rail_top: float = 398.0    # top of the seat rails, under the cushion
    seat_top: float = 457.0    # spec: seat height
    back_top: float = 1016.0   # spec: back height
    knee: float = 430.0        # where the rear post turns back
    lean: float = 13.0         # the back's lean from vertical, degrees
    splay: float = 8.0         # how far the rear foot steps back
    post_x: float = 205.0      # rear posts' center, either side
    stretcher_z: float = 139.0
    front_stretcher_z: float = 199.0
    foot_ring_z: float = 0.0   # a second, lower ring of stretchers (stools)
    slats: int = 3
    top_h: float = 84.0
    slat_h: float = 56.0
    gap: float = 46.0

    def post_y(self, z: float) -> float:
        """The rear post's centerline (y) at height z."""
        if z <= self.knee:
            return self.rear_y - self.splay * (1.0 - z / self.knee)
        return self.rear_y - (z - self.knee) * math.tan(math.radians(self.lean))

    def post_depth(self, z: float) -> float:
        if z < self.rail_bottom:
            return 36.0 + 10.0 * z / self.rail_bottom
        if z < self.knee + 40:
            return 46.0
        return 46.0 - 8.0 * (z - self.knee - 40) / (self.back_top - self.knee - 40)


CHAIR = Design()
STOOL = Design(half_w=210.0, front_y=192.0, rear_y=-168.0, rail_bottom=520.0, rail_top=584.0,
               seat_top=640.0, back_top=905.0, knee=612.0, lean=9.0, splay=16.0, post_x=187.0,
               stretcher_z=250.0, front_stretcher_z=250.0, foot_ring_z=120.0, slats=1, top_h=76.0,
               slat_h=50.0, gap=42.0)


@dataclass(frozen=True)
class Detail:
    bevel_segs: int = 3
    slat_steps: int = 12
    welt_sides: int = 10
    fillet: int = 6
    crown_rings: int = 3


FULL = Detail()
LIGHT = Detail(bevel_segs=1, slat_steps=6, welt_sides=6, fillet=3, crown_rings=1)


def front_leg(d: Design, sx: int) -> tuple[mesh.Shape, Matrix]:
    xo, yo = (d.half_w - 4) * sx, d.front_y

    def ring(z, s):
        xi, yi = xo - s * sx, yo - s
        return [(xo, yo, z), (xi, yo, z), (xi, yi, z), (xo, yi, z)]

    shape = loft([ring(0.0, 33.0), ring(d.rail_bottom - 30, 41.0), ring(d.rail_top, 42.0)])
    return shape, frame((xo - 21 * sx, yo - 21, 0), (0, 0, 1), (0, 1, 0))


def rear_post(d: Design, sx: int) -> tuple[mesh.Shape, Matrix]:
    zs = sorted({0.0, d.rail_bottom * 0.35, d.rail_bottom * 0.8, d.rail_bottom + 30, d.knee - 20, d.knee + 20,
                 d.knee + 70, d.knee + (d.back_top - d.knee) * 0.4, d.knee + (d.back_top - d.knee) * 0.7,
                 d.back_top})
    width = 36.0
    rings = []
    for i, z in enumerate(zs):
        za, zb = zs[max(i - 1, 0)], zs[min(i + 1, len(zs) - 1)]
        t = Vector((0, d.post_y(zb) - d.post_y(za), zb - za)).normalized()
        n = Vector((0, t.z, -t.y))
        p = Vector((d.post_x * sx, d.post_y(z), z))
        dep = d.post_depth(z)
        x = Vector((width / 2, 0, 0))
        rings.append([p + n * dep / 2 + x, p - n * dep / 2 + x, p - n * dep / 2 - x, p + n * dep / 2 - x])
    origin = (d.post_x * sx, d.post_y(0), 0)
    axis = Vector((0, d.post_y(d.back_top) - d.post_y(0), d.back_top))
    return loft(rings), frame(origin, axis, (0, 1, 0))


def back_bar(d: Design, zc: float, height: float, thick: float = 19.0, sag: float = 22.0,
             steps: int = 12) -> tuple[mesh.Shape, Matrix]:
    """A curved slat between the posts, following the back's lean, its middle set back by `sag`."""
    span = 2 * (d.post_x - 8)
    a = math.radians(d.lean)
    up = Vector((0, -math.sin(a), math.cos(a)))
    back = Vector((0, -math.cos(a), -math.sin(a)))
    center = Vector((0, d.post_y(zc), zc))
    half = span / 2
    rings = []
    for i in range(steps + 1):
        x = -half + span * i / steps
        c = center + Vector((x, 0, 0)) + back * sag * (1 - (x / half) ** 2)
        rings.append([c + up * height / 2 + back * thick / 2, c + up * height / 2 - back * thick / 2,
                      c - up * height / 2 - back * thick / 2, c - up * height / 2 + back * thick / 2])
    return loft(rings), frame(tuple(center), (1, 0, 0), tuple(up))


def cushion_outline(d: Design, n: int = 6):
    hx = d.half_w - 2
    front, rear, notch_y = d.front_y + 13, d.rear_y - 18, d.rear_y + 25
    notch_x = d.post_x - 20.0
    pts = [(hx, front), (-hx, front), (-hx, notch_y), (-notch_x, notch_y), (-notch_x, rear),
           (notch_x, rear), (notch_x, notch_y), (hx, notch_y)]
    radii = [34, 34, 16, 5, 16, 16, 5, 16]
    return mesh.fillet(pts, radii, n=n)


def _offset(poly, dist):
    """Move each vertex of a CCW polygon outward by dist along its averaged normal."""
    out = []
    n = len(poly)
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        e1 = (p1 - p0).normalized()
        e2 = (p2 - p1).normalized()
        nrm = Vector((e1.y + e2.y, -(e1.x + e2.x)))
        if nrm.length < 1e-6:
            nrm = Vector((e1.y, -e1.x))
        nrm.normalize()
        out.append((p1.x + nrm.x * dist, p1.y + nrm.y * dist))
    return out


def _ccw(poly):
    area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    return poly if area > 0 else poly[::-1]


def cushion_shape(d: Design, outline, det: Detail = FULL):
    """The upholstered pad: straight sides, a soft roll over the top edge, a slight crown."""
    profile = [(5.0, d.rail_top), (1.5, d.rail_top + 4), (0.0, d.rail_top + 12), (0.0, d.seat_top - 16)]
    steps = 7 if det is FULL else 3
    for k in range(1, steps + 1):
        a = math.pi / 2 * k / steps
        profile.append((14.0 * (1 - math.cos(a)), d.seat_top - 16 + 15.0 * math.sin(a)))
    rings = [[(x, y, z) for x, y in _offset(outline, -inset)] for inset, z in profile]
    shape = loft(rings)
    top = rings[-1]
    n = len(top)
    cx = sum(p[0] for p in top) / n
    cy = sum(p[1] for p in top) / n
    for k in range(1, det.crown_rings + 1):
        f = k / (det.crown_rings + 1)
        crown = 6.0 * math.sin(math.pi / 2 * f)
        ring = [(cx + (x - cx) * (1 - f), cy + (y - cy) * (1 - f), d.seat_top - 1 + crown) for x, y, _ in top]
        shape = _append_ring(shape, ring, n)
    return shape


def _append_ring(shape, ring, n):
    """Replace the shape's top cap with a band to `ring`, capped again."""
    top_cap = shape.faces.pop()
    shape.slots.pop()
    base = len(shape.verts)
    shape.verts.extend(ring)
    for k in range(n):
        k2 = (k + 1) % n
        shape.faces.append((top_cap[k], top_cap[k2], base + k2, base + k))
        shape.slots.append(0)
    shape.faces.append(tuple(range(base, base + n)))
    shape.slots.append(0)
    return shape


def _along_y(shape, x, z):
    ys = [v[1] for v in shape.verts]
    return shape, frame((x, (min(ys) + max(ys)) / 2, z), (0, 1, 0), (0, 0, 1))


def build_chair(seat, matrix_mm: Matrix, d: Design = CHAIR, det: Detail = FULL, prefix: str = "chair"):
    """One chair (or stool) at `matrix_mm` (floor, seat center; local +Y forward)."""
    tag = "" if seat is None else f"_{seat}"
    root = mesh.empty(f"{prefix}{tag}", matrix_mm, gt_part=prefix, **({} if seat is None else {"gt_seat": seat}))

    def wood(name, shape_frame, bevel=2.0):
        shape, fr = shape_frame
        return make(f"{prefix}_{name}{tag}", shape, WOOD, frame_mm=fr, parent=root, bevel=bevel,
                    segments=det.bevel_segs, wood=True, seat=seat)

    rail_mid = (d.rail_bottom + d.rail_top) / 2
    for sx, side in ((1, "right"), (-1, "left")):
        wood(f"leg_front_{side}", front_leg(d, sx), bevel=3.0)
        wood(f"post_{side}", rear_post(d, sx), bevel=3.0)
        x = (d.half_w - 18) * sx
        y0, y1 = d.post_y(d.rail_top) + 12, d.front_y - 32
        wood(f"rail_side_{side}", _along_y(box(x - 11, x + 11, y0, y1, d.rail_bottom, d.rail_top), x, rail_mid))
        for key, z in (("", d.stretcher_z), ("_low", d.foot_ring_z)):
            if z <= 0:
                continue
            ys0, ys1 = d.post_y(z) + 10, d.front_y - 30
            wood(f"stretcher_side{key}_{side}", _along_y(box(x - 10, x + 10, ys0, ys1, z - 14, z + 14), x, z),
                 bevel=2.5)

    inner = d.half_w - 34
    wood("rail_front", (box(-inner, inner, d.front_y - 25, d.front_y - 3, d.rail_bottom, d.rail_top),
                        frame((0, d.front_y - 14, rail_mid))))
    wood("rail_back", (box(-d.post_x + 8, d.post_x + -8, d.rear_y - 11, d.rear_y + 11, d.rail_bottom + 15,
                           d.rail_top - 2), frame((0, d.rear_y, rail_mid))))
    for key, z in (("", d.front_stretcher_z), ("_low", d.foot_ring_z)):
        if z <= 0:
            continue
        wood(f"stretcher_front{key}", (box(-inner - 2, inner + 2, d.front_y - 32, d.front_y - 12, z - 14, z + 14),
                                       frame((0, d.front_y - 22, z))))
        yb = d.post_y(z)
        wood(f"stretcher_back{key}", (box(-d.post_x + 8, d.post_x - 8, yb - 9, yb + 9, z - 12, z + 12),
                                      frame((0, yb, z))))

    a = math.cos(math.radians(d.lean))
    top_c = d.back_top - 2 - d.top_h / 2 * a
    wood("back_top", back_bar(d, top_c, d.top_h, thick=21.0, steps=det.slat_steps), bevel=3.0)
    zc = top_c - (d.top_h / 2 + d.gap + d.slat_h / 2) * a
    for k in range(d.slats):
        wood(f"back_slat_{'abc'[k]}", back_bar(d, zc, d.slat_h, steps=det.slat_steps), bevel=2.5)
        zc -= (d.slat_h + d.gap) * a

    outline = _ccw(cushion_outline(d, det.fillet))
    make(f"{prefix}_cushion{tag}", cushion_shape(d, outline, det), FABRIC, parent=root, bevel=0, seat=seat)
    welt_path = [(x, y, d.seat_top - 4.5) for x, y in _offset(outline, -3.5)]
    make(f"{prefix}_welt{tag}", mesh.tube(welt_path, 3.6, sides=det.welt_sides), FABRIC, parent=root, bevel=0,
         seat=seat)
    low_path = [(x, y, d.rail_top + 5.0) for x, y in _offset(outline, -2.5)]
    make(f"{prefix}_welt_low{tag}", mesh.tube(low_path, 3.2, sides=det.welt_sides), FABRIC, parent=root,
         bevel=0, seat=seat)
    return root


def placements(spec: dict, pose="tucked", jitter: float = 1.0, seats=None):
    """Where each chair stands: {seat: (x, y, turn_deg)} in mm, from the spec's seat positions.

    pose is "tucked", "seated" (pulled back as if someone just stood up), or a list/dict of
    those per seat. jitter scales the small fixed offsets and turns that keep them from looking
    cloned.
    """
    chairs = spec["chairs"]
    out = {}
    for p in spec["seats"]["positions"]:
        sid = p["id"]
        if seats is not None and sid not in seats:
            continue
        this = pose[sid] if isinstance(pose, (list, tuple, dict)) else pose
        ax, ay = p["at"]
        ix, iy = p["in"]
        rng = mesh.jitter_rng("chair", sid)
        if this == "seated":
            # pushed back by someone standing up: further out, swung a little toward the side they left by
            d = chairs["seated_center_outside_edge"] + rng.uniform(0, 75) * jitter
            turn = rng.choice((-1, 1)) * rng.uniform(4, 12) * jitter
            side = rng.uniform(-45, 45) * jitter
        else:
            d = chairs["tucked_center_outside_edge"] + rng.uniform(-6, 14) * jitter
            turn = rng.uniform(-1.8, 1.8) * jitter + (4.5 * jitter if sid == 3 else 0.0)
            side = rng.uniform(-12, 12) * jitter
        rx, ry = iy, -ix  # the sitter's right
        x = ax - ix * d + rx * side
        y = ay - iy * d + ry * side
        heading = math.degrees(math.atan2(iy, ix)) - 90.0 + turn
        out[sid] = (x, y, heading)
    return out


def build(spec: dict, pose="tucked", jitter: float = 1.0, seats=None):
    made = []
    for sid, (x, y, rz) in placements(spec, pose, jitter, seats).items():
        made.append(build_chair(sid, mesh.place(x, y, 0.0, rz)))
    return made


def build_stools(spots):
    """Counter stools: spots are (x, y, heading_deg) in mm."""
    return [build_chair(k, mesh.place(x, y, 0.0, rz), STOOL, prefix="stool") for k, (x, y, rz) in enumerate(spots)]
