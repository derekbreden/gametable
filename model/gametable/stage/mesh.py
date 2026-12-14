"""Mesh building for the stage. All sizes here are millimetres; objects come out in metres.

Shapes are lists of vertices and faces (`Shape`). `make()` turns one into an object in the
`stage` collection with its material, a bevel on every hard edge, and the custom properties the
build contract asks for. A `frame` gives the object's local axes: for wood, local +X is the grain.
"""
from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from gametable import mat

MM = 0.001


class Shape:
    """Vertices, faces and a material slot per face, gathered from any number of pieces."""

    def __init__(self, verts=None, faces=None, slot=0):
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.slots: list[int] = []
        if verts is not None:
            self.add(verts, faces, slot=slot)

    def add(self, verts, faces=None, slot=0, matrix: Matrix | None = None):
        if isinstance(verts, Shape):
            return merge(self, verts, matrix=matrix, slot=slot or None)
        base = len(self.verts)
        for v in verts:
            v = Vector(v)
            if matrix is not None:
                v = matrix @ v
            self.verts.append((v.x, v.y, v.z))
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.slots.append(slot)
        return self


def merge(dst: Shape, src: Shape, matrix: Matrix | None = None, slot: int | None = None) -> Shape:
    base = len(dst.verts)
    for v in src.verts:
        v = Vector(v)
        if matrix is not None:
            v = matrix @ v
        dst.verts.append((v.x, v.y, v.z))
    for f, s in zip(src.faces, src.slots):
        dst.faces.append(tuple(base + i for i in f))
        dst.slots.append(s if slot is None else slot)
    return dst


# ---- primitives (mm) --------------------------------------------------------------------------

def loft(rings, cap=True, closed=False) -> Shape:
    """Rings of equal vertex count joined in order; capped at both ends unless closed."""
    n = len(rings[0])
    verts = [tuple(p) for ring in rings for p in ring]
    faces = []
    count = len(rings)
    for i in range(count - 1 + (1 if closed else 0)):
        a, b = i * n, ((i + 1) % count) * n
        for k in range(n):
            k2 = (k + 1) % n
            faces.append((a + k, a + k2, b + k2, b + k))
    if cap and not closed:
        faces.append(tuple(range(n))[::-1])
        last = (count - 1) * n
        faces.append(tuple(range(last, last + n)))
    return Shape(verts, faces)


def box(x0, x1, y0, y1, z0, z1, nx=1) -> Shape:
    rings = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        rings.append([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)])
    return loft(rings)


def cbox(cx, cy, cz, sx, sy, sz) -> Shape:
    return box(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2)


def lathe(profile, segs=64, closed=False) -> Shape:
    """Revolve (r, z) points about Z. Points with r = 0 become poles, which close the solid.

    With `closed`, the last profile point joins the first (a shell that never meets the axis).
    """
    verts, faces, rings = [], [], []
    for r, z in profile:
        if r < 1e-6:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
        else:
            ring = []
            for s in range(segs):
                a = 2 * math.pi * s / segs
                ring.append(len(verts))
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append(ring)
    count = len(rings)
    for i in range(count - 1 + (1 if closed else 0)):
        a, b = rings[i], rings[(i + 1) % count]
        if len(a) == 1 and len(b) == 1:
            continue
        for s in range(segs):
            s2 = (s + 1) % segs
            if len(a) == 1:
                faces.append((a[0], b[s2], b[s]))
            elif len(b) == 1:
                faces.append((a[s], a[s2], b[0]))
            else:
                faces.append((a[s], a[s2], b[s2], b[s]))
    return Shape(verts, faces)


def extrude(outline, z0, z1) -> Shape:
    """A 2D outline (x, y) in the XY plane, extruded from z0 to z1."""
    n = len(outline)
    verts = [(x, y, z0) for x, y in outline] + [(x, y, z1) for x, y in outline]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((k, k2, n + k2, n + k))
    return Shape(verts, faces)


def tube(path, radius, sides=8, closed=True, cap=True) -> Shape:
    """A round tube along a 3D path."""
    pts = [Vector(p) for p in path]
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        if closed:
            t = (pts[(i + 1) % n] - pts[i - 1])
        else:
            t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        t.normalize()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        a = t.cross(ref).normalized()
        b = t.cross(a).normalized()
        r = radius(i) if callable(radius) else radius
        rings.append([p + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r
                      for k in range(sides)])
    return loft(rings, cap=cap and not closed, closed=closed)


def sphere(cx, cy, cz, rx, ry=None, rz=None, subdiv=2, jitter=0.0, rng=None) -> Shape:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    verts = []
    for v in bm.verts:
        j = 1.0 + (rng.uniform(-jitter, jitter) if (rng and jitter) else 0.0)
        verts.append((cx + v.co.x * rx * j, cy + v.co.y * ry * j, cz + v.co.z * rz * j))
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return Shape(verts, faces)


def fillet(poly, radius, n=6):
    """Round each corner of a closed 2D polygon. `radius` is one number or one per corner."""
    out = []
    count = len(poly)
    for i in range(count):
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % count])
        if r <= 0:
            out.append((p1.x, p1.y))
            continue
        d1 = (p0 - p1).normalized()
        d2 = (p2 - p1).normalized()
        ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        if ang < 1e-3 or abs(ang - math.pi) < 1e-3:
            out.append((p1.x, p1.y))
            continue
        tlen = r / math.tan(ang / 2)
        a = p1 + d1 * tlen
        b = p1 + d2 * tlen
        bis = (d1 + d2).normalized()
        c = p1 + bis * (r / math.sin(ang / 2))
        va, vb = a - c, b - c
        a0 = math.atan2(va.y, va.x)
        a1 = math.atan2(vb.y, vb.x)
        da = a1 - a0
        while da > math.pi:
            da -= 2 * math.pi
        while da < -math.pi:
            da += 2 * math.pi
        for k in range(n + 1):
            t = a0 + da * k / n
            out.append((c.x + r * math.cos(t), c.y + r * math.sin(t)))
    return out


def rounded_rect(sx, sy, r, n=6, cx=0.0, cy=0.0):
    hx, hy = sx / 2, sy / 2
    return fillet([(cx + hx, cy + hy), (cx - hx, cy + hy), (cx - hx, cy - hy), (cx + hx, cy - hy)], r, n)


def circle(r, segs=48, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * k / segs), cy + r * math.sin(2 * math.pi * k / segs))
            for k in range(segs)]


def frame(origin=(0, 0, 0), x=(1, 0, 0), y=(0, 1, 0)) -> Matrix:
    """A local frame in mm: origin and the directions of local +X and (approximately) +Y."""
    xa = Vector(x).normalized()
    za = xa.cross(Vector(y)).normalized()
    ya = za.cross(xa).normalized()
    m = Matrix((
        (xa.x, ya.x, za.x, origin[0]),
        (xa.y, ya.y, za.y, origin[1]),
        (xa.z, ya.z, za.z, origin[2]),
        (0, 0, 0, 1),
    ))
    return m


def rot_z(deg) -> Matrix:
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def place(x=0.0, y=0.0, z=0.0, rz=0.0) -> Matrix:
    """A placement in mm: a turn about Z (degrees), then a move."""
    return Matrix.Translation((x, y, z)) @ rot_z(rz)


# ---- objects ----------------------------------------------------------------------------------

def collection() -> bpy.types.Collection:
    from gametable import scene

    return scene.collection("stage")


def empty(name, matrix_mm: Matrix | None = None, parent=None, **props) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.1
    collection().objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if matrix_mm is not None:
        ob.matrix_basis = _to_m(matrix_mm)
    for k, v in props.items():
        ob[k] = v
    return ob


def _to_m(matrix_mm: Matrix) -> Matrix:
    m = matrix_mm.copy()
    m.translation = matrix_mm.translation * MM
    return m


def make(name: str, shape: Shape, material, *, frame_mm: Matrix | None = None, parent=None,
         bevel: float = 0.8, segments: int = 2, angle: float = 30.0, harden: bool = True,
         smooth: bool = True, wood: bool = False, part: str | None = None, seat: int | None = None,
         recalc: bool = True, uv_world: bool = False, local: bool = False, **props) -> bpy.types.Object:
    """An object from a shape built in its parent's mm space (or world mm space without a parent).

    `frame_mm` sets the object's own axes and origin; vertices are re-expressed in it, unless
    `local` says the shape is already built in that frame.
    `material` is one name or a list of names indexed by the shape's slots.
    """
    to_local = frame_mm.inverted() if (frame_mm is not None and not local) else None
    verts = []
    for v in shape.verts:
        v = Vector(v)
        if to_local is not None:
            v = to_local @ v
        verts.append((v.x * MM, v.y * MM, v.z * MM))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], shape.faces)
    me.validate(clean_customdata=False)
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    names = [material] if isinstance(material, str) else list(material)
    for n in names:
        me.materials.append(mat.get(n))
    if len(names) > 1 and len(me.polygons) == len(shape.slots):
        me.polygons.foreach_set("material_index", shape.slots)
    me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    if uv_world:
        _uv_from(me, frame_mm)
    ob = bpy.data.objects.new(name, me)
    collection().objects.link(ob)
    if parent is not None:
        ob.parent = parent
    if frame_mm is not None:
        ob.matrix_basis = _to_m(frame_mm)
    if bevel and bevel > 0:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width = bevel * MM
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(angle)
        mod.use_clamp_overlap = True
        mod.harden_normals = harden and smooth
    ob["gt_part"] = part or _part_name(name, seat)
    if seat is not None:
        ob["gt_seat"] = seat
    if wood:
        ob["gt_seed"] = mat.seed(name)
    for k, v in props.items():
        ob[k] = v
    return ob


def _part_name(name: str, seat):
    if seat is not None and name.endswith(f"_{seat}"):
        return name[: -len(f"_{seat}")]
    return name


def _uv_from(me, frame_mm):
    """UVs = the vertices' world X and Y in metres (the floor and other large planes)."""
    uv = me.uv_layers.new(name="UVMap")
    world = _to_m(frame_mm) if frame_mm is not None else Matrix.Identity(4)
    for loop in me.loops:
        co = world @ me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (co.x, co.y)


def jitter_rng(*keys) -> random.Random:
    return random.Random(mat.seed("/".join(str(k) for k in keys)))


def make_np(name: str, verts_mm, tris, slots, materials, part: str | None = None,
            smooth: bool = False) -> bpy.types.Object:
    """A large triangle mesh from numpy arrays (mm), for planting: no bevel, no normal fixing."""
    import numpy as np

    verts = np.asarray(verts_mm, dtype=np.float32).reshape(-1, 3) * MM
    tris = np.asarray(tris, dtype=np.int32).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(len(tris) * 3)
    me.loops.foreach_set("vertex_index", tris.ravel())
    me.polygons.add(len(tris))
    me.polygons.foreach_set("loop_start", np.arange(0, len(tris) * 3, 3, dtype=np.int32))
    try:
        me.polygons.foreach_set("loop_total", np.full(len(tris), 3, dtype=np.int32))
    except (AttributeError, TypeError, RuntimeError):
        pass
    me.update(calc_edges=True)
    for n in materials:
        me.materials.append(mat.get(n))
    me.polygons.foreach_set("material_index", np.asarray(slots, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(tris), smooth))
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me)
    collection().objects.link(ob)
    ob["gt_part"] = part or name
    return ob
