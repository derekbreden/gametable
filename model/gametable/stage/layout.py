"""The room's layout in metres, for placing lights and cameras without reading the geometry.

Plain Python (no Blender). `layout(spec)` is the source; `gametable.stage.LAYOUT` is it for the
spec in this repository. The chandelier's numbers here are the ones `room.chandelier` builds.
"""
from __future__ import annotations

import math

MM = 0.001

SHADE_R = 60.0          # chandelier drum shade, bottom radius, mm
SHADE_TOP_R = 44.0
RING_ABOVE_BOTTOM = 75.0
SLEEVE = 100.0          # candle sleeve height above the ring
BULB_ABOVE_SLEEVE = 23.0
ARMS = 6
WEST_WALL_X = -5200.0
LIVING_DEPTH = 5400.0


def ring_r(spec: dict) -> float:
    """The lamp ring's radius: shades and all, the fixture stays inside the spec's max diameter."""
    return spec["room"]["chandelier"].get("max_diameter", 640) / 2 - SHADE_R - 6.0


def lamps(spec: dict) -> list[tuple[float, float, float]]:
    """Each chandelier bulb's center, metres."""
    ch = spec["room"]["chandelier"]
    cx, cy = ch["at"]
    ring_z = ch["bottom_z"] + RING_ABOVE_BOTTOM
    z = ring_z + SLEEVE + BULB_ABOVE_SLEEVE
    rr = ring_r(spec)
    out = []
    for k in range(ARMS):
        a = 2 * math.pi * (k + 0.5) / ARMS
        out.append((round((cx + rr * math.cos(a)) * MM, 4), round((cy + rr * math.sin(a)) * MM, 4),
                    round(z * MM, 4)))
    return out


def layout(spec: dict) -> dict:
    r = spec["room"]
    north, east = r["north_wall_y"], r["east_wall_x"]
    south_zone = north - r["zone"][1]
    south = south_zone - LIVING_DEPTH
    c = r["ceiling"]
    tan = math.tan(math.radians(c["pitch_deg"]))
    h = c["height_at_north_wall"]
    ridge = (north + south) / 2
    ridge_z = h + (north - ridge) * tan
    d = r["door"]
    pitch = math.radians(c["pitch_deg"])
    m = lambda v: round(v * MM, 4)  # noqa: E731
    return {
        "units": "m",
        "frame": "origin on the floor under the table's center; +X east, +Y north, +Z up",
        "bounds": {"x": [m(WEST_WALL_X), m(east)], "y": [m(south), m(north)], "z": [0.0, m(ridge_z)]},
        "dining_zone": {"x": [m(-east), m(east)], "y": [m(south_zone), m(north)]},
        "walls": {"north_y": m(north), "east_x": m(east), "west_x": m(WEST_WALL_X), "south_y": m(south),
                  "thickness": 0.15},
        "door": {
            "wall": "north",
            "rect": {"x": [m(d["center_x"] - d["width"] / 2), m(d["center_x"] + d["width"] / 2)],
                     "z": [0.0, m(d["height"])], "y": m(north)},
            "glass_y": [m(north + 34), m(north + 104)],
            "outward_normal": [0.0, 1.0, 0.0],
            "note": "Two panels: the west one slides on the inner track, the east one is fixed on the outer.",
        },
        "daylight": {
            "from": [0.0, 1.0, 0.25],
            "travels": [0.0, -0.97, -0.24],
            "note": "North-facing door: soft sky light, no direct sun. Beyond it a concrete patio "
                    "(top z -0.032, to y 6.5), lawn (z -0.06), a cedar fence at y 11.1, shrubs, trees, "
                    "and a `sky` half-cylinder of radius 180 m that should emit.",
        },
        "chandelier": {
            "center": [m(r["chandelier"]["at"][0]), m(r["chandelier"]["at"][1])],
            "bottom_z": m(r["chandelier"]["bottom_z"]),
            "lamps": [list(p) for p in lamps(spec)],
            "diameter": m(2 * (ring_r(spec) + SHADE_R)),
            "lamp_note": "each lamp is a small `bulb` object (shadows off) inside a 120 mm linen drum "
                         "shade (`lamp_shade`, open top and bottom) on a candle sleeve",
            "ceiling_z": m(h + (north - r["chandelier"]["at"][1]) * tan),
        },
        "ceiling": {
            "kind": "two planes meeting at a ridge along X",
            "ridge_y": m(ridge),
            "ridge_z": m(ridge_z),
            "planes": [
                {"name": "north", "y": [m(ridge), m(north)], "z": [m(ridge_z), m(h)],
                 "point": [0.0, m(north), m(h)], "normal_down": [0.0, -round(math.sin(pitch), 4), -round(math.cos(pitch), 4)]},
                {"name": "south", "y": [m(south), m(ridge)], "z": [m(h), m(ridge_z)],
                 "point": [0.0, m(south), m(h)], "normal_down": [0.0, round(math.sin(pitch), 4), -round(math.cos(pitch), 4)]},
            ],
            "z_at": "z(y) = %.3f + (%.3f - y) * %.4f north of the ridge, %.3f + (y - %.3f) * %.4f south of it"
                    % (m(h), m(north), tan, m(h), m(south), tan),
        },
        "kitchen": {
            "island": {"x": [-3.058, m(-east)], "y": [-1.6, 0.457], "counter_z": 0.914},
            "perimeter": {"x": [m(WEST_WALL_X), m(WEST_WALL_X + 640)], "y": [-1.5, 1.24]},
            "fridge": {"x": [m(east - 3505 - 1000), m(east - 3505)], "y": [m(north - 700), m(north)], "z_top": 2.42},
        },
        "living": {
            "sofa": {"x": [-3.0, -0.5], "y": [m(south + 40), m(south + 1000)], "faces": "north"},
            "rug": {"x": [-3.0, 0.4], "y": [m(south + 1300), m(south + 4100)]},
            "coffee_table": {"center": [-1.75, m(south + 2000)], "z_top": 0.42},
        },
        "windows": [{"wall": "east", "x": m(east), "y": [-5.7, -4.1], "z": [0.85, 2.25],
                     "outward_normal": [1.0, 0.0, 0.0], "note": "living room, double-hung, sky and lawn beyond"}],
        "floor_lamp": {"at": [round(-0.5 + 0.26, 3), m(south + 40 + 330)], "shade_z": [1.38, 1.7],
                       "bulb": [round(-0.5 + 0.26, 3), m(south + 40 + 330), 1.522],
                       "note": "`floor_lamp_bulb` (material `bulb`, shadows off) inside a 420 mm linen drum"},
        "stools": {"x": [-2.17, -1.70], "y": [-1.53, -0.11], "seat_z": 0.64,
                   "note": "three counter stools at the island overhang, facing west"},
        "door_cover": {"options": ["sheer", "blinds"], "plane_y": m(north - 95),
                       "rect": {"x": [m(d["center_x"] - d["width"] / 2 - 250 - 40), m(d["center_x"] + d["width"] / 2 + 250 + 40)],
                                "z": [0.018, m(d["height"] + 70 + 70)]}},
        "east_wall": {
            "art": [{"y": -0.43, "z": 1.52, "size": [0.6, 0.8]}, {"y": 0.43, "z": 1.52, "size": [0.6, 0.8]}],
            "outlet": {"y": -0.76, "z": 0.33},
        },
        "studio": {"floor_radius": 5.5, "cove_radius": 2.5, "height": 7.0},
    }
