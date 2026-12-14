"""Mesh helpers: rounded-rectangle lofts, edge profiles, booleans, frames, shading and UVs.

Every length handed to these helpers is in millimetres; vertices are stored in metres.
"""
from __future__ import annotations

import math
import re

import bmesh
import bpy
from mathutils import Matrix, Vector

from gametable import mat

MM = 0.001
TAU = math.tau


# ---------------------------------------------------------------- 2D outlines and profiles

def rrect(hx, hy, r, seg, cx=0.0, cy=0.0):
    """A counter-clockwise rounded rectangle; seg=0 gives sharp corners."""
    if seg <= 0:
        return [(cx + hx, cy + hy), (cx - hx, cy + hy), (cx - hx, cy - hy), (cx + hx, cy - hy)]
    r = max(0.02, min(r, hx - 0.005, hy - 0.005))
    pts = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        ccx, ccy = cx + sx * (hx - r), cy + sy * (hy - r)
        for i in range(seg + 1):
            a = k * math.pi / 2 + (math.pi / 2) * i / seg
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts


def circle(r, seg, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(TAU * i / seg), cy + r * math.sin(TAU * i / seg)) for i in range(seg)]


def fillet(points, radii, segs=3):
    """Round each interior corner of a 2D polyline with its radius; the end points stay."""
    if isinstance(segs, int):
        segs = [segs] * len(points)
    out = [tuple(points[0])]
    for i in range(1, len(points) - 1):
        r = radii[i]
        if r <= 0:
            out.append(tuple(points[i]))
            continue
        p = Vector(points[i])
        d1 = (Vector(points[i - 1]) - p).normalized()
        d2 = (Vector(points[i + 1]) - p).normalized()
        ang = math.acos(max(-1.0, min(1.0, d1.dot(d2))))
        t = r / math.tan(ang / 2)
        a = p + d1 * t
        b = p + d2 * t
        c = p + (d1 + d2).normalized() * (r / math.sin(ang / 2))
        a0 = math.atan2(a.y - c.y, a.x - c.x)
        a1 = math.atan2(b.y - c.y, b.x - c.x)
        da = (a1 - a0 + math.pi) % TAU - math.pi
        n = segs[i]
        for k in range(n + 1):
            ak = a0 + da * k / n
            out.append((c.x + r * math.cos(ak), c.y + r * math.sin(ak)))
    out.append(tuple(points[-1]))
    return out


def prof_round(z0, z1, rb=0.0, rt=0.0, seg=3):
    """(inset, z) pairs, bottom to top, for a box whose bottom and top edges are rounded."""
    pts = []
    if rb > 0:
        for i in range(seg + 1):
            f = (math.pi / 2) * i / seg
            pts.append((rb * (1 - math.sin(f)), z0 + rb * (1 - math.cos(f))))
    else:
        pts.append((0.0, z0))
    if rt > 0:
        for i in range(seg + 1):
            f = (math.pi / 2) * i / seg
            pts.append((rt * (1 - math.cos(f)), z1 - rt + rt * math.sin(f)))
    else:
        pts.append((0.0, z1))
    return pts


def prof_corners(corners, radii, segs=3):
    """(inset, z) pairs from a corner list whose first and last points only give direction."""
    return fillet(corners, radii, segs)[1:-1]


def prof_cut(z0, ztop, rim, floor_r=0.0, seg=3, above=3.0):
    """A cutter's profile: walls from z0 up, flaring out at the top so the cut's rim is rounded by `rim`."""
    pts = []
    if floor_r > 0:
        for i in range(seg + 1):
            f = (math.pi / 2) * i / seg
            pts.append((floor_r * (1 - math.sin(f)), z0 + floor_r * (1 - math.cos(f))))
    else:
        pts.append((0.0, z0))
    if rim > 0:
        for i in range(seg + 1):
            f = (math.pi / 2) * i / seg
            pts.append((-rim + rim * math.cos(f), ztop - rim + rim * math.sin(f)))
        pts.append((-rim - 0.3, ztop + above))
    else:
        pts.append((0.0, ztop + above))
    return pts


# ---------------------------------------------------------------- 3D meshes (lists of verts and faces, mm)

def loft(loops, cap0=True, cap1=True):
    n = len(loops[0])
    verts = [p for loop in loops for p in loop]
    faces = []
    for k in range(len(loops) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    if cap0:
        faces.append(tuple(reversed(range(n))))
    if cap1:
        last = (len(loops) - 1) * n
        faces.append(tuple(range(last, last + n)))
    return verts, faces


def ring_sweep(section, hx, hy, cx=0.0, cy=0.0):
    """A closed ring: a (d, z) section swept round a sharp rectangle offset outward by d."""
    loops = [[(x, y, z) for x, y in rrect(hx + d, hy + d, 0, 0, cx, cy)] for d, z in section]
    n = len(loops[0])
    verts = [p for loop in loops for p in loop]
    faces = []
    m = len(loops)
    for k in range(m):
        a, b = k * n, ((k + 1) % m) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    return verts, faces


def rbox(hx, hy, rc, profile, seg=6, cx=0.0, cy=0.0):
    """A rounded-rectangle solid: plan half extents hx, hy, plan corner radius rc, edge profile (inset, z)."""
    loops = []
    for d, z in profile:
        loops.append([(x, y, z) for x, y in rrect(hx - d, hy - d, rc - d, seg, cx, cy)])
    return loft(loops)


def box(x0, x1, y0, y1, z0, z1):
    return rbox((x1 - x0) / 2, (y1 - y0) / 2, 0, [(0, z0), (0, z1)], seg=0, cx=(x0 + x1) / 2, cy=(y0 + y1) / 2)


def prism(poly, z0, z1):
    """A straight extrusion of a counter-clockwise polygon."""
    return loft([[(x, y, z0) for x, y in poly], [(x, y, z1) for x, y in poly]])


def frame_prism(ohx, ohy, ihx, ihy, z0, z1, cx=0.0, cy=0.0, orc=0.0, irc=0.0, seg=0):
    """A rectangular ring: outer and inner outlines, extruded."""
    o = rrect(ohx, ohy, orc, seg, cx, cy)
    i = rrect(ihx, ihy, irc, seg, cx, cy)
    n = len(o)
    verts = [(x, y, z0) for x, y in o] + [(x, y, z1) for x, y in o] + \
            [(x, y, z0) for x, y in i] + [(x, y, z1) for x, y in i]
    O0, O1, I0, I1 = 0, n, 2 * n, 3 * n
    faces = []
    for a in range(n):
        b = (a + 1) % n
        faces.append((O0 + a, O0 + b, O1 + b, O1 + a))      # outer wall
        faces.append((I0 + b, I0 + a, I1 + a, I1 + b))      # inner wall, facing in
        faces.append((O1 + a, O1 + b, I1 + b, I1 + a))      # top
        faces.append((O0 + b, O0 + a, I0 + a, I0 + b))      # bottom
    return verts, faces


def cyl_x(r, x0, x1, rr=0.0, seg=24, rseg=2):
    """A cylinder along X with rounded end edges."""
    prof = prof_round(x0, x1, rr, rr, rseg) if rr > 0 else [(0, x0), (0, x1)]
    loops = []
    for d, x in prof:
        loops.append([(x, (r - d) * math.cos(TAU * i / seg), (r - d) * math.sin(TAU * i / seg)) for i in range(seg)])
    # loft expects loops whose outward normal works with counter-clockwise order looking down the axis
    verts, faces = loft(loops)
    return verts, [tuple(reversed(f)) for f in faces]


def cyl_z(r, z0, z1, rb=0.0, rt=0.0, seg=32, cx=0.0, cy=0.0, rseg=2):
    prof = prof_round(z0, z1, rb, rt, rseg)
    loops = [[(x, y, z) for x, y in circle(r - d, seg, cx, cy)] for d, z in prof]
    return loft(loops)


def torus(R, r, seg=32, rseg=10):
    verts, faces = [], []
    for i in range(seg):
        a = TAU * i / seg
        for j in range(rseg):
            b = TAU * j / rseg
            rad = R + r * math.cos(b)
            verts.append((rad * math.cos(a), rad * math.sin(a), r * math.sin(b)))
    for i in range(seg):
        for j in range(rseg):
            i2, j2 = (i + 1) % seg, (j + 1) % rseg
            faces.append((i * rseg + j, i2 * rseg + j, i2 * rseg + j2, i * rseg + j2))
    return verts, faces


def place(verts, origin=(0, 0, 0), ax=(1, 0, 0), ay=(0, 1, 0), az=(0, 0, 1)):
    """Map local (x, y, z) into a frame; keep ax × ay = az so faces keep their winding."""
    o, X, Y, Z = Vector(origin), Vector(ax), Vector(ay), Vector(az)
    return [tuple(o + x * X + y * Y + z * Z) for x, y, z in verts]


def joined(*parts):
    verts, faces = [], []
    for v, f in parts:
        base = len(verts)
        verts.extend(v)
        faces.extend(tuple(i + base for i in face) for face in f)
    return verts, faces


# ---------------------------------------------------------------- objects

def frame_matrix(origin_mm, ax=(1, 0, 0), ay=(0, 1, 0), az=(0, 0, 1)) -> Matrix:
    m = Matrix.Identity(4)
    for row in range(3):
        m[row][0], m[row][1], m[row][2] = ax[row], ay[row], az[row]
        m[row][3] = origin_mm[row] * MM
    return m


def solid(name, mesh, coll, merge=True):
    verts, faces = mesh
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    if merge:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-8, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def plane(name, corners, coll, material, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """One quad; corners in image order (bottom-left, bottom-right, top-right, top-left)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c * MM for c in p) for p in corners], [], [(0, 1, 2, 3)])
    me.update()
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [c for p in uv for c in p])
    me.materials.append(mat.get(material))
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def empty(name, coll, matrix=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.05
    coll.objects.link(ob)
    if matrix is not None:
        ob.matrix_world = matrix
    return ob


def duplicate(ob, name, coll):
    new = ob.copy()
    new.data = ob.data.copy()
    new.name = name
    new.data.name = name
    coll.objects.link(new)
    return new


def _apply(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    me.name = ob.name
    bpy.data.meshes.remove(old)


def remove(ob):
    data = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if data is not None and data.users == 0:
        if isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)


def boolean(ob, cutters, op="DIFFERENCE", keep=False):
    """Apply one boolean of `ob` with the cutter objects (they are removed unless keep)."""
    cutters = [c for c in cutters if c is not None]
    if not cutters:
        return ob
    if op == "INTERSECT" and len(cutters) > 1:
        for c in cutters:
            boolean(ob, [c], op, keep)
        return ob
    coll = bpy.data.collections.new("_cutters")
    bpy.context.scene.collection.children.link(coll)
    for c in cutters:
        for owner in list(c.users_collection):
            owner.objects.unlink(c)
        coll.objects.link(c)
    mod = ob.modifiers.new("bool", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    if len(cutters) == 1:
        mod.operand_type = "OBJECT"
        mod.object = cutters[0]
    else:
        mod.operand_type = "COLLECTION"
        mod.collection = coll
    _apply(ob)
    for c in cutters:
        coll.objects.unlink(c)
        if keep:
            bpy.context.scene.collection.objects.link(c)
        else:
            remove(c)
    bpy.data.collections.remove(coll)
    return ob


def bevel(ob, width, seg=2, angle=40.0):
    mod = ob.modifiers.new("bevel", "BEVEL")
    mod.width = width * MM
    mod.segments = seg
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    mod.use_clamp_overlap = True
    mod.profile = 0.5
    _apply(ob)
    return ob


def box_uv(me):
    """Box-projected UVs in the object's own metres: grain (local X) runs along U on every long face."""
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    co = [v.co for v in me.vertices]
    data = []
    for p in me.polygons:
        n = p.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = co[me.loops[li].vertex_index]
            if axis == 2:
                data += (c.x, c.y)
            elif axis == 1:
                data += (c.x, c.z)
            else:
                data += (c.y, c.z)
    layer.data.foreach_set("uv", data)


def shade(ob, angle=35.0, weighted=True):
    me = ob.data
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.edges.ensure_lookup_table()
    limit = math.radians(angle)
    sharp = []
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) != 2:
            sharp.append(True)
        else:
            sharp.append(lf[0].normal.angle(lf[1].normal, 0.0) > limit)
    bm.free()
    attr = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
    attr.data.foreach_set("value", sharp)
    me.update()
    if weighted and len(me.polygons) > 6:
        mod = ob.modifiers.new("wn", "WEIGHTED_NORMAL")
        mod.mode = "FACE_AREA"
        mod.keep_sharp = True
        mod.weight = 50
        _apply(ob)


def finish(ob, material, frame=None, seat=None, seed=None, part=None, uv=True, angle=35.0, weighted=True):
    """Move the mesh into its own frame, give it its material, normals, UVs and gt_ properties."""
    me = ob.data
    if frame is not None:
        me.transform(frame.inverted())
        ob.matrix_world = frame
    me.materials.clear()
    me.materials.append(mat.get(material))
    if uv:
        box_uv(me)
    shade(ob, angle, weighted)
    ob["gt_part"] = part or re.sub(r"_\d+$", "", ob.name)
    if seat is not None:
        ob["gt_seat"] = seat
    if seed is not None:
        ob["gt_seed"] = seed
    elif material in ("walnut", "walnut_figured", "ebony"):
        ob["gt_seed"] = mat.seed(ob.name)
    return ob


def tag(ob, seat=None, part=None):
    ob["gt_part"] = part or re.sub(r"_\d+$", "", ob.name)
    if seat is not None:
        ob["gt_seat"] = seat
    return ob


def parent(child, par):
    """Parent keeping the child's world matrix, so its own local space (and grain) stays fixed."""
    bpy.context.view_layer.update()
    world = child.matrix_world.copy()
    child.parent = par
    child.matrix_parent_inverse = par.matrix_world.inverted()
    child.matrix_basis = world


def tube_path(name, points, radius, coll):
    """A round wire along a polyline (mm), as a mesh object."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius * MM
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for pt, c in zip(sp.points, points):
        pt.co = (c[0] * MM, c[1] * MM, c[2] * MM, 1)
    tmp = bpy.data.objects.new(name, cu)
    coll.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob
