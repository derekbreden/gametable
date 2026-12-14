"""The table's dimensions derived from the spec, the boards' frames, and each seat's (u, v, w) frame."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix, Vector

from gametable import mat
from gametable.geometry.kit import MM, frame_matrix

ROT_Z90 = ((0, 1, 0), (-1, 0, 0), (0, 0, 1))   # local X along world +Y


class Dims:
    def __init__(self, spec):
        t = spec["table"]
        top = t["top"]
        self.spec = spec
        self.L, self.W, self.H = t["length"], t["width"], t["height"]
        self.hx, self.hy = self.L / 2, self.W / 2
        self.T = top["thickness"]
        self.z_top = self.H
        self.z_under = self.H - self.T
        self.corner_r = top["plan_corner_radius"]
        self.roundover = top["top_edge_roundover"]
        self.chamfer = top["bottom_edge_chamfer"]
        self.trim = top["trim"]["width"]
        self.open_hx = top["opening"]["length"] / 2
        self.open_hy = top["opening"]["width"] / 2
        self.wood_hx = self.open_hx + self.trim          # the wood's own opening, outside the bronze trim
        self.wood_hy = self.open_hy + self.trim
        self.stile_boards = top["stile_board_widths"]          # outer board first
        self.rail_boards = top["end_rail_board_widths"]
        self.stile_board = self.stile_boards[0]
        self.rail_board = self.rail_boards[0]
        self.rail_setback = top.get("end_rail_setback", 0)
        self.stile_inner = self.hy - sum(self.stile_boards)     # where the stiles meet the end rails
        legs = t["legs"]
        self.leg_top = legs["section_top"]
        self.leg_floor = legs["section_floor"]
        self.leg_inset = legs["inset_from_top_edge"]
        self.leg_r = legs["edge_roundover"]
        self.taper_drop = 110
        self.sabot_h = legs["sabot_height"]
        self.floor_gap = legs["floor_gap"]
        ap = t["apron"]
        self.apron_h, self.apron_t, self.apron_back = ap["height"], ap["thickness"], ap["setback_from_leg_face"]
        self.apron_out = self.leg_inset + self.apron_back           # apron's outer face, in from the edge
        # leg centers at the top, by corner signs
        self.leg_c = {}
        for sx, sy, name in ((1, 1, "ne"), (-1, 1, "nw"), (1, -1, "se"), (-1, -1, "sw")):
            self.leg_c[name] = (sx, sy, sx * (self.hx - self.leg_inset - self.leg_top / 2),
                                sy * (self.hy - self.leg_inset - self.leg_top / 2))
        self.steel = t["steel_frame"]

    def leg_section(self, z):
        z_taper = self.z_under - self.taper_drop
        if z >= z_taper:
            return self.leg_top
        return self.leg_floor + (self.leg_top - self.leg_floor) * z / z_taper


@dataclass
class Board:
    name: str
    region: tuple          # x0, x1, y0, y1 (mm)
    frame: Matrix
    outer: bool
    side: str

    @property
    def seed(self):
        return mat.seed(self.name)


def boards(d: Dims) -> dict[str, Board]:
    """The eight boards of the top: two per stile, two per end rail. `_a` is the outer board."""
    out = {}
    zc = (d.z_top + d.z_under) / 2
    big = d.hx + 50
    for side, s in (("south", -1), ("north", 1)):
        edges = [d.hy, d.hy - d.stile_boards[0], d.hy - sum(d.stile_boards)]
        for k, suffix in enumerate("ab"):
            y0, y1 = sorted((s * edges[k], s * edges[k + 1]))
            if k == 0:
                y0, y1 = (y0 - 50, y1) if s < 0 else (y0, y1 + 50)
            yc = s * (edges[k] + edges[k + 1]) / 2
            out[f"stile_{side}_{suffix}"] = Board(f"stile_{side}_{suffix}", (-big, big, y0, y1),
                                                  frame_matrix((0, yc, zc)), k == 0, side)
    for side, s in (("east", 1), ("west", -1)):
        x_out = d.hx - d.rail_setback
        edges = [x_out, x_out - d.rail_boards[0], x_out - sum(d.rail_boards)]
        for k, suffix in enumerate("ab"):
            x0, x1 = sorted((s * edges[k], s * edges[k + 1]))
            if k == 0:
                x0, x1 = (x0 - 50, x1) if s < 0 else (x0, x1 + 50)
            xc = s * (edges[k] + edges[k + 1]) / 2
            out[f"end_rail_{side}_{suffix}"] = Board(
                f"end_rail_{side}_{suffix}", (x0, x1, -d.stile_inner, d.stile_inner),
                frame_matrix((xc, 0, zc), *ROT_Z90), k == 0, side)
    return out


class Seat:
    """One seat's module frame: u along the edge to the sitter's right, v inboard, w up from the top."""

    def __init__(self, pos: dict, z_top: float):
        self.id = pos["id"]
        self.name = pos["name"]
        ix, iy = pos["in"]
        self.IN = Vector((ix, iy, 0))
        self.U = Vector((iy, -ix, 0))
        self.Z = Vector((0, 0, 1))
        self.at = Vector((pos["at"][0], pos["at"][1], z_top))
        self.yaw = math.atan2(self.U.y, self.U.x)
        if iy > 0.5:
            self.side = "south"
        elif iy < -0.5:
            self.side = "north"
        elif ix < -0.5:
            self.side = "east"
        else:
            self.side = "west"

    def pt(self, u, v, w):
        return tuple(self.at + u * self.U + v * self.IN + w * self.Z)

    def map(self, mesh):
        verts, faces = mesh
        return [self.pt(*p) for p in verts], faces

    def matrix(self, u=0.0, v=0.0, w=0.0) -> Matrix:
        return frame_matrix(self.pt(u, v, w), tuple(self.U), tuple(self.IN), tuple(self.Z))

    def board(self) -> str:
        return f"stile_{self.side}_a" if self.side in ("south", "north") else f"end_rail_{self.side}_a"


@dataclass
class Ctx:
    spec: dict
    center: str
    seat: str
    d: Dims
    table: bpy.types.Collection
    hidden: bpy.types.Collection
    boards: dict
    cuts: dict = field(default_factory=dict)         # board name -> cutter objects
    apron_gaps: dict = field(default_factory=dict)   # side -> list of (s0, s1) along the apron
    hidden_root: object = None

    def cut(self, board, ob):
        self.cuts.setdefault(board, []).append(ob)

    def seats(self):
        return [Seat(p, self.d.z_top) for p in self.spec["seats"]["positions"]]
