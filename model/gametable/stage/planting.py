"""Planting beyond the door: branching trees with leaf clusters, layered shrubs, tufted grass.

Every leaf is a small folded card in 3D, every blade of grass a bent strip, so nothing outside
reads as a flat cut-out from any angle. Built with numpy; sizes in mm.
"""
from __future__ import annotations

import math

import numpy as np

from gametable.stage import mesh
from gametable.stage.mesh import Shape

LEAF_MATS = ["exterior_foliage", "exterior_foliage_light", "exterior_foliage_dark"]
GRASS_MATS = ["exterior_grass", "exterior_grass_dry", "exterior_foliage_light"]
UP = np.array([0.0, 0.0, 1.0])


def _unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True).clip(1e-9)


class Leaves:
    """Collects leaf cards: four vertices, two triangles, folded along the midrib."""

    def __init__(self):
        self.verts, self.tris, self.slots = [], [], []
        self.count = 0

    def cluster(self, rng, center, radius, n, size, tone=None, squash=(1.0, 1.0, 0.8), outward=0.7):
        n = int(n)
        if n <= 0:
            return
        c = np.asarray(center, dtype=float)
        d = _unit(rng.normal(size=(n, 3)))
        r = radius * (0.45 + 0.55 * rng.random(n) ** 0.45)
        p = c + d * r[:, None] * np.asarray(squash)
        nrm = _unit(d * outward + rng.normal(size=(n, 3)) * 0.6 + UP * 0.35)
        ref = np.where(np.abs(nrm[:, 2:3]) > 0.9, np.array([1.0, 0, 0]), UP)
        t = _unit(np.cross(nrm, ref))
        b = np.cross(nrm, t)
        th = rng.uniform(0, 2 * math.pi, n)[:, None]
        axis = t * np.cos(th) + b * np.sin(th)
        side = np.cross(nrm, axis)
        L = size * rng.uniform(0.7, 1.3, n)[:, None]
        W = L * rng.uniform(0.38, 0.55, n)[:, None]
        fold = (W * 0.18) * nrm
        droop = -UP * (L * 0.12)
        base = p - axis * L * 0.5
        tip = p + axis * L * 0.5 + droop
        left = p + side * W * 0.5 - fold
        right = p - side * W * 0.5 - fold
        v = np.stack([base, left, tip, right], axis=1).reshape(-1, 3)
        i0 = self.count * 4 + np.arange(n) * 4
        tris = np.stack([np.stack([i0, i0 + 1, i0 + 2], 1), np.stack([i0, i0 + 2, i0 + 3], 1)], 1).reshape(-1, 3)
        if tone is None:
            s = rng.choice(3, size=n, p=[0.5, 0.3, 0.2])
        else:
            s = np.where(rng.random(n) < 0.6, tone, rng.choice(3, size=n))
        self.verts.append(v)
        self.tris.append(tris)
        self.slots.append(np.repeat(s, 2))
        self.count += n

    def make(self, name):
        if not self.count:
            return None
        return mesh.make_np(name, np.concatenate(self.verts), np.concatenate(self.tris),
                            np.concatenate(self.slots), LEAF_MATS)


def tree(rng, base, height, leaves: Leaves, wood: Shape, depth=4):
    """A deciduous tree: a trunk that forks into tapering branches, leaf clusters at the tips."""
    tips = []

    def grow(p, d, length, radius, level):
        bend = _unit(rng.normal(size=3)) * 0.12
        pts = []
        for k in range(5):
            s = k / 4
            dd = _unit(d + bend * s)
            pts.append(p + dd * length * s)
        end = pts[-1]
        r0, r1 = radius, radius * 0.72
        sides = 9 if radius > 40 else 6 if radius > 12 else 4
        wood.add(mesh.tube([tuple(q) for q in pts], lambda i: r0 + (r1 - r0) * i / 4, sides=sides,
                           closed=False))
        if level <= 1:
            tips.append((end, d, length, level))
        if level == 0:
            return
        kids = 2 if rng.random() < 0.55 else 3
        for _ in range(kids):
            ax = _unit(np.cross(d, rng.normal(size=3)))
            ang = math.radians(rng.uniform(22, 42))
            nd = d * math.cos(ang) + np.cross(ax, d) * math.sin(ang)
            nd = _unit(nd + UP * 0.25)
            start = pts[-1] if rng.random() < 0.6 else pts[3]
            grow(start, nd, length * rng.uniform(0.62, 0.78), r1 * 0.66, level - 1)

    trunk = height * 0.27
    grow(np.asarray(base, dtype=float), _unit(UP + rng.normal(size=3) * 0.05), trunk, height * 0.021, depth)
    for end, d, length, level in tips:
        rad = max(length * (0.75 if level == 0 else 0.55), 550.0)
        size = rng.uniform(120, 165)
        # enough leaves to cover the cluster's surface about once and a half
        n = 1.5 * 4 * math.pi * rad * rad / (size * size * 0.22)
        leaves.cluster(rng, end + d * rad * 0.25, rad, n=n * (1.0 if level == 0 else 0.6), size=size,
                       tone=int(rng.integers(0, 3)), squash=(1.0, 1.0, 0.75))
    return len(tips)


def shrub(rng, x, y, z, size, leaves: Leaves, wood: Shape):
    """A rounded shrub: overlapping leaf clusters on a few stems."""
    tone = int(rng.integers(0, 3))
    n_cl = int(rng.integers(4, 8))
    for k in range(n_cl):
        u = rng.uniform(-1, 1)
        r = size * rng.uniform(0.28, 0.42)
        cx = x + u * size * 0.55
        cy = y + rng.uniform(-0.25, 0.25) * size
        cz = z + r * 0.85 + size * 0.35 * (1 - u * u) * rng.uniform(0.6, 1.0)
        leaves.cluster(rng, (cx, cy, cz), r, n=r * r * 0.012, size=rng.uniform(45, 70), tone=tone,
                       squash=(1.0, 1.0, 0.85), outward=0.9)
        wood.add(mesh.tube([(cx + rng.uniform(-40, 40), cy, z), (cx, cy, cz)], 9.0, sides=4, closed=False))


def grass(rng, regions, density, z, keep=None):
    """Tufts of bent blades over rectangles (x0, x1, y0, y1), `density` tufts per m²."""
    verts, tris, slots = [], [], []
    count = 0
    for x0, x1, y0, y1 in regions:
        area = (x1 - x0) * (y1 - y0) * 1e-6
        n = int(area * density)
        px = rng.uniform(x0, x1, n)
        py = rng.uniform(y0, y1, n)
        if keep is not None:
            ok = keep(px, py)
            px, py = px[ok], py[ok]
        n = len(px)
        if not n:
            continue
        patch = np.sin(px / 1700.0 + 1.3) * np.sin(py / 1100.0) + 0.5 * np.sin((px + py) / 600.0)
        tone = np.where(patch > 0.55, 1, 0)
        tone = np.where(rng.random(n) < 0.08, 2, tone)
        blades = 7
        m = n * blades
        bx = np.repeat(px, blades) + rng.normal(0, 14, m)
        by = np.repeat(py, blades) + rng.normal(0, 14, m)
        az = rng.uniform(0, 2 * math.pi, m)
        lean = np.radians(rng.uniform(4, 34, m))
        h = rng.uniform(55, 130, m) * (1.0 + 0.25 * np.repeat(patch, blades))
        w = rng.uniform(2.8, 4.5, m)
        dx, dy = np.cos(az), np.sin(az)
        sx, sy = -dy, dx
        base = np.stack([bx, by, np.full(m, z)], 1)
        side = np.stack([sx, sy, np.zeros(m)], 1)
        out = np.stack([dx, dy, np.zeros(m)], 1)

        def at(frac, bendf):
            a = lean * (1 + bendf)
            return base + out * (np.sin(a) * h * frac)[:, None] + UP * (np.cos(a) * h * frac)[:, None]

        mid = at(0.5, 0.3)
        tip = at(1.0, 1.0)
        v = np.stack([base - side * (w / 2)[:, None], base + side * (w / 2)[:, None],
                      mid - side * (w * 0.35)[:, None], mid + side * (w * 0.35)[:, None], tip], 1).reshape(-1, 3)
        i0 = count * 5 + np.arange(m) * 5
        t = np.stack([np.stack([i0, i0 + 1, i0 + 3], 1), np.stack([i0, i0 + 3, i0 + 2], 1),
                      np.stack([i0 + 2, i0 + 3, i0 + 4], 1)], 1).reshape(-1, 3)
        verts.append(v)
        tris.append(t)
        slots.append(np.repeat(np.repeat(tone, blades), 3))
        count += m
    if not count:
        return None
    return mesh.make_np("grass", np.concatenate(verts), np.concatenate(tris), np.concatenate(slots), GRASS_MATS)
