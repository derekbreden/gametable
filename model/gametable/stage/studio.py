"""A seamless studio cyclorama: the floor curves up into a wall all the way round."""
from __future__ import annotations

import math

from gametable.stage import mesh
from gametable.stage.mesh import Shape, make

FLOOR_R = 5500.0   # flat floor radius, mm
COVE_R = 2500.0    # the curve from floor to wall
HEIGHT = 7000.0


def build(spec: dict) -> dict:
    prof = [(0.0, 0.0)]
    for k in range(12):
        prof.append((FLOOR_R * (k + 1) / 12, 0.0))
    for k in range(1, 25):
        a = math.pi / 2 * k / 24
        prof.append((FLOOR_R + COVE_R * math.sin(a), COVE_R * (1 - math.cos(a))))
    for k in range(1, 7):
        prof.append((FLOOR_R + COVE_R, COVE_R + (HEIGHT - COVE_R) * k / 6))
    sweep = mesh.lathe(prof, segs=128)
    sweep.faces = [f[::-1] for f in sweep.faces]  # face inward
    make("studio_sweep", sweep, "studio_backdrop", bevel=0, smooth=True, recalc=False)
    return {"radius_m": (FLOOR_R + COVE_R) * mesh.MM, "height_m": HEIGHT * mesh.MM}
