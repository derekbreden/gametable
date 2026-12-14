"""Six espresso ladder-back chairs with light beige upholstered seats.

Each chair is an empty `chair_<seat>` on the floor under its seat's center, local +Y toward the
table, with its parts as children. Every wooden part has its grain along its own local +X.
Chair coordinates below are millimetres: X to the sitter's right, Y forward, Z up.
"""
from __future__ import annotations

import math

from mathutils import Matrix, Vector

from gametable.stage import mesh
from gametable.stage.mesh import box, frame, loft, make

WOOD = "chair_wood"
FABRIC = "chair_fabric"

HALF_W = 230.0      # half the seat frame's width
FRONT_Y = 211.0     # the front legs' front face
REAR_Y = -188.0     # the rear posts' centerline at the seat
RAIL_TOP = 398.0    # top of the seat rails, under the cushion
SEAT_TOP = 457.0    # spec: seat height
BACK_TOP = 1016.0   # spec: back height
KNEE = 430.0        # where the rear post turns back
LEAN = 13.0         # the back's lean from vertical, degrees
POST_X = 205.0      # rear posts' center, either side


def post_y(z: float) -> float:
    """The rear post's centerline (y) at height z."""
    if z <= KNEE:
        return REAR_Y - 8.0 * (1.0 - z / KNEE)
    return REAR_Y - (z - KNEE) * math.tan(math.radians(LEAN))


def _post_depth(z: float) -> float:
    if z < 330:
        return 36.0 + 10.0 * z / 330
    if z < 470:
        return 46.0
    return 46.0 - 8.0 * (z - 470) / (BACK_TOP - 470)


def front_leg(sx: int) -> tuple[mesh.Shape, Matrix]:
    xo, yo = 226.0 * sx, FRONT_Y

    def ring(z, s):
        xi, yi = xo - s * sx, yo - s
        return [(xo, yo, z), (xi, yo, z), (xi, yi, z), (xo, yi, z)]

    shape = loft([ring(0.0, 33.0), ring(300.0, 41.0), ring(RAIL_TOP, 42.0)])
    return shape, frame((xo - 21 * sx, yo - 21, 0), (0, 0, 1), (0, 1, 0))


def rear_post(sx: int) -> tuple[mesh.Shape, Matrix]:
    zs = [0, 120, 260, 360, 410, 450, 500, 620, 760, 900, BACK_TOP]
    width = 36.0
    rings = []
    for i, z in enumerate(zs):
        za, zb = zs[max(i - 1, 0)], zs[min(i + 1, len(zs) - 1)]
        t = Vector((0, post_y(zb) - post_y(za), zb - za)).normalized()
        n = Vector((0, t.z, -t.y))
        p = Vector((POST_X * sx, post_y(z), z))
        d = _post_depth(z)
        x = Vector((width / 2, 0, 0))
        rings.append([p + n * d / 2 + x, p - n * d / 2 + x, p - n * d / 2 - x, p + n * d / 2 - x])
    origin = (POST_X * sx, post_y(0), 0)
    axis = Vector((0, post_y(BACK_TOP) - post_y(0), BACK_TOP))
    return loft(rings), frame(origin, axis, (0, 1, 0))


def back_bar(zc: float, height: float, thick: float = 19.0, sag: float = 22.0,
             span: float = 2 * (POST_X - 8)) -> tuple[mesh.Shape, Matrix]:
    """A curved slat between the posts, following the back's lean, its middle set back by `sag`."""
    a = math.radians(LEAN)
    up = Vector((0, -math.sin(a), math.cos(a)))
    back = Vector((0, -math.cos(a), -math.sin(a)))
    center = Vector((0, post_y(zc), zc))
    half = span / 2
    rings = []
    steps = 12
    for i in range(steps + 1):
        x = -half + span * i / steps
        c = center + Vector((x, 0, 0)) + back * sag * (1 - (x / half) ** 2)
        rings.append([c + up * height / 2 + back * thick / 2, c + up * height / 2 - back * thick / 2,
                      c - up * height / 2 - back * thick / 2, c - up * height / 2 + back * thick / 2])
    return loft(rings), frame(tuple(center), (1, 0, 0), tuple(up))


def cushion_outline():
    hx = 228.0
    front, rear, notch_y = 224.0, -206.0, -163.0
    notch_x = POST_X - 20.0
    pts = [(hx, front), (-hx, front), (-hx, notch_y), (-notch_x, notch_y), (-notch_x, rear),
           (notch_x, rear), (notch_x, notch_y), (hx, notch_y)]
    radii = [34, 34, 16, 5, 16, 16, 5, 16]
    return mesh.fillet(pts, radii, n=6)


def _offset(poly, d):
    """Move each vertex of a CCW polygon outward by d along its averaged normal."""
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
        out.append((p1.x + nrm.x * d, p1.y + nrm.y * d))
    return out


def _ccw(poly):
    area = sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))
    return poly if area > 0 else poly[::-1]


def build_chair(seat: int, matrix_mm: Matrix):
    """One chair at `matrix_mm` (floor, seat center; local +Y toward the table)."""
    root = mesh.empty(f"chair_{seat}", matrix_mm, gt_part="chair", gt_seat=seat)

    def wood(name, shape_frame, bevel=2.0, segs=3):
        shape, fr = shape_frame
        return make(f"chair_{name}_{seat}", shape, WOOD, frame_mm=fr, parent=root, bevel=bevel,
                    segments=segs, wood=True, seat=seat)

    for sx, side in ((1, "right"), (-1, "left")):
        wood(f"leg_front_{side}", front_leg(sx), bevel=3.0)
        wood(f"post_{side}", rear_post(sx), bevel=3.0)
        # side seat rail and low side stretcher, grain front to back
        x = 212.0 * sx
        y0, y1 = post_y(RAIL_TOP) + 12, FRONT_Y - 32
        wood(f"rail_side_{side}", _along_y(box(x - 11, x + 11, y0, y1, 330, RAIL_TOP), x, 367))
        ys0, ys1 = post_y(140) + 10, FRONT_Y - 30
        wood(f"stretcher_side_{side}", _along_y(box(x - 10, x + 10, ys0, ys1, 125, 153), x, 139),
             bevel=2.5)

    wood("rail_front", (box(-196, 196, FRONT_Y - 25, FRONT_Y - 3, 330, RAIL_TOP),
                        frame((0, FRONT_Y - 14, 367))))
    wood("rail_back", (box(-POST_X + 8, POST_X - 8, REAR_Y - 11, REAR_Y + 11, 345, RAIL_TOP - 2),
                       frame((0, REAR_Y, 375))))
    wood("stretcher_front", (box(-198, 198, FRONT_Y - 32, FRONT_Y - 12, 185, 213),
                             frame((0, FRONT_Y - 22, 199))))
    yb = post_y(140)
    wood("stretcher_back", (box(-POST_X + 8, POST_X - 8, yb - 9, yb + 9, 128, 152),
                            frame((0, yb, 140))))

    a = math.cos(math.radians(LEAN))
    top_h = 84.0
    top_c = BACK_TOP - 2 - top_h / 2 * a
    wood("back_top", back_bar(top_c, top_h, thick=21.0), bevel=3.0)
    slat_h, gap = 56.0, 46.0
    zc = top_c - (top_h / 2 + gap + slat_h / 2) * a
    for k in range(3):
        wood(f"back_slat_{'abc'[k]}", back_bar(zc, slat_h), bevel=2.5)
        zc -= (slat_h + gap) * a

    outline = _ccw(cushion_outline())
    make(f"chair_cushion_{seat}", cushion_shape(outline), FABRIC, parent=root, bevel=0,
         seat=seat)
    welt_path = [(x, y, SEAT_TOP - 4.5) for x, y in _offset(outline, -3.5)]
    make(f"chair_welt_{seat}", mesh.tube(welt_path, 3.6, sides=10), FABRIC, parent=root, bevel=0,
         seat=seat)
    low_path = [(x, y, RAIL_TOP + 5.0) for x, y in _offset(outline, -2.5)]
    make(f"chair_welt_low_{seat}", mesh.tube(low_path, 3.2, sides=10), FABRIC, parent=root,
         bevel=0, seat=seat)
    return root


def cushion_shape(outline):
    """The upholstered pad: straight sides, a soft roll over the top edge, a slight crown."""
    profile = [(5.0, RAIL_TOP), (1.5, RAIL_TOP + 4), (0.0, RAIL_TOP + 12), (0.0, SEAT_TOP - 16)]
    for k in range(1, 8):
        a = math.pi / 2 * k / 7
        profile.append((14.0 * (1 - math.cos(a)), SEAT_TOP - 16 + 15.0 * math.sin(a)))
    rings = [[(x, y, z) for x, y in _offset(outline, -inset)] for inset, z in profile]
    shape = loft(rings)
    # the top cap rises a little toward the middle
    top = rings[-1]
    n = len(top)
    cx = sum(p[0] for p in top) / n
    cy = sum(p[1] for p in top) / n
    for k in range(1, 4):
        f = k / 4
        crown = 6.0 * math.sin(math.pi / 2 * f)
        ring = [(cx + (x - cx) * (1 - f), cy + (y - cy) * (1 - f), SEAT_TOP - 1 + crown) for x, y, _ in top]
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
            d = chairs["seated_center_outside_edge"] + rng.uniform(-25, 35) * jitter
            turn = rng.uniform(-7, 7) * jitter
            side = rng.uniform(-30, 30) * jitter
        else:
            d = chairs["tucked_center_outside_edge"] + rng.uniform(-6, 14) * jitter
            turn = rng.uniform(-1.8, 1.8) * jitter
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
