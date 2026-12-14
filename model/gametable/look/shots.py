"""Every finished picture, by name: what the scene is, where the camera stands, how it is finished.

`tools/blender run render:main --arg shot=<name>` renders one of these. A shot with several
frames renders each and lays them side by side, left to right, as one picture.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# A seated adult's eye: 200 mm outside the edge in front of the seat, 1190 mm up.
EYE_Z = 1.19
TOP = 0.762


def seat_eye(seat: int) -> tuple[float, float, float]:
    at = {0: (-0.46, -0.686), 1: (0.46, -0.686), 2: (0.965, 0.0), 3: (0.46, 0.686), 4: (-0.46, 0.686),
          5: (-0.965, 0.0)}[seat]
    inward = {0: (0, 1), 1: (0, 1), 2: (-1, 0), 3: (0, -1), 4: (0, -1), 5: (1, 0)}[seat]
    return (at[0] - inward[0] * 0.2, at[1] - inward[1] * 0.2, EYE_Z)


def seat_screen(seat: int, v=0.10, w=0.06) -> tuple[float, float, float]:
    """Roughly where a seat's own screen is: v inboard of the edge, w above the top."""
    eye = seat_eye(seat)
    at = (eye[0], eye[1])
    inward = {0: (0, 1), 1: (0, 1), 2: (-1, 0), 3: (0, -1), 4: (0, -1), 5: (1, 0)}[seat]
    edge = (at[0] + inward[0] * 0.2, at[1] + inward[1] * 0.2)
    return (edge[0] + inward[0] * v, edge[1] + inward[1] * v, TOP + w)


@dataclass
class Frame:
    scene: dict
    location: tuple
    target: tuple
    lens: float = 35.0
    fstop: float | None = None
    focus: tuple | None = None
    ortho: float | None = None


@dataclass
class Shot:
    file: str
    frames: list[Frame]
    title: str = ""
    aspect: float = 16 / 9          # of the whole picture
    samples: int = 1024
    vignette: float = 0.16
    bloom: float = 0.035
    gap: int = 16                   # pixels between frames
    publish: bool = True
    lift_to: float | None = None    # publish: lift the shadows until the picture's mean is this (0-255)
    crop: tuple | None = None       # publish: keep this vertical band (top, bottom fractions)


FAR_CHAIRS = [2, 3, 4, 5]
NEAR_SEATS = [0, 1]
LEG_SE = (0.886, -0.607)
LIFE = dict(chair_jitter=2.5)

# The key pair share one camera: a standing eye three metres off, within ten degrees of the
# south axis so both south seat screens face the lens, looking down about 27 degrees.
HERO = dict(location=(0.25, -2.65, 1.85), target=(0.0, 0.1, 0.45), lens=35.0, fstop=5.6,
            focus=(0.0, -0.686, 0.76))

SHOTS: dict[str, Shot] = {}


def add(name: str, shot: Shot) -> None:
    SHOTS[name] = shot


add("hero-evening", Shot("01-game-night", [Frame(
    dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
         light="evening", chairs=FAR_CHAIRS, props_off_seats=NEAR_SEATS, props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", door_cover_open=0.0, **LIFE)),
    **HERO)], title="Game night", lift_to=56.0))
add("dinner-day", Shot("02-dinner", [Frame(
    dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room", light="day",
         chairs=FAR_CHAIRS, props_off_seats=NEAR_SEATS, stage_options=dict(chair_pose="tucked", **LIFE)),
    **HERO)], title="Dinner for four", bloom=0.0))
add("portrait", Shot("03-portrait", [Frame(
    dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room", light="day",
         chairs=False, props_keep=["centerpiece"], stage_options=dict(stools=0),
         extra_lights=[dict(name="bounce", location=(-3.4, -3.2, 0.7), target=(-0.6, -0.4, 0.45),
                            size=2.0, energy=45.0, k=5800.0)]),
    location=(-3.2, -5.0, 1.15), target=(-0.05, -0.05, 0.50), lens=75.0, fstop=5.6,
    focus=(-0.95, -0.67, 0.6))], title="The table", bloom=0.0))

# From the west looking east: the door off to the left, the east wall and the leaf caddy behind.
_CENTER_CAM = dict(location=(-1.95, -0.95, 1.90), target=(0.30, 0.15, 0.55), lens=35.0, fstop=8.0)
_CENTER_POSES = {"leaf": (0.0, 0.66, 1.0), "turn": (0.0, 0.5, 1.0)}
for i, center in enumerate(("leaf", "turn")):
    add(f"{center}-center", Shot(f"{4 + i:02d}-{center}-center", [
        Frame(dict(center=center, seat="fold", center_t=t, seat_t=0.0, game="conquest", stage="room",
                   light="day", chairs=False, props_keep=[]), **_CENTER_CAM)
        for t in _CENTER_POSES[center]], aspect=3 * 4 / 3, samples=768, bloom=0.0,
        title={"leaf": "Leaf center: the leaves lift out into their caddy",
               "turn": "Turn center: the slab turns over"}[center]))

_SEAT_CAM = {
    "fold": dict(location=(0.62, -1.78, 1.32), target=(0.46, -0.56, 0.80), lens=50.0, fstop=5.6),
    "rise": dict(location=(0.62, -1.78, 1.32), target=(0.46, -0.56, 0.82), lens=50.0, fstop=5.6),
    "slide": dict(location=(0.60, -1.62, 1.05), target=(0.46, -0.78, 0.66), lens=50.0, fstop=5.6),
}
_SEAT_TITLE = {"fold": "Fold: a hinged lid in the top",
               "rise": "Rise: a screen out of a slot",
               "slide": "Slide: a drawer in the apron"}
for i, seat in enumerate(("fold", "rise", "slide")):
    add(f"{seat}-seat", Shot(f"{6 + i:02d}-{seat}-seat", [
        Frame(dict(center="leaf", seat=seat, center_t=1.0, seat_t=t, game="tycoon", stage="room",
                   light="evening", chairs=False, props_keep=[]), **_SEAT_CAM[seat])
        for t in (0.0, 0.5, 1.0)], aspect=3 * 4 / 3, samples=768, title=_SEAT_TITLE[seat],
        lift_to=56.0, crop=(0.0, 0.68) if seat == "slide" else None))

add("pitch", Shot("09-pitch", [Frame(
    dict(center="turn", seat="rise", center_t=1.0, seat_t=1.0, game="pitch", stage="room", light="evening",
         chairs=[1, 2, 3, 4, 5], props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", **LIFE)),
    location=seat_eye(0), target=(-0.33, -0.10, 0.73), lens=35.0, fstop=5.6,
    focus=(-0.46, -0.53, 0.86))],
    title="Pitch, from a player's chair"))
add("conquest", Shot("10-conquest", [Frame(
    dict(center="leaf", seat="slide", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
         light="evening", chairs=FAR_CHAIRS, props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", **LIFE)),
    location=(1.55, -1.30, 1.85), target=(-0.05, 0.05, TOP), lens=35.0, fstop=5.6)],
    title="Conquest", lift_to=58.0))
add("tycoon", Shot("11-tycoon", [Frame(
    dict(center="turn", seat="fold", center_t=1.0, seat_t=1.0, game="tycoon", stage="room",
         light="evening", chairs=[0, 1, 3, 4], props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", **LIFE)),
    location=(-1.80, -0.25, 1.70), target=(0.15, 0.05, TOP), lens=35.0, fstop=5.6)],
    title="Tycoon"))
add("words", Shot("12-words", [Frame(
    dict(center="leaf", seat="rise", center_t=1.0, seat_t=1.0, game="words", stage="room",
         light="day", chairs=[0, 1, 4], props_off_center=True,
         stage_options=dict(chair_pose="seated", **LIFE)),
    location=seat_eye(3), target=(-0.05, -0.05, TOP), lens=35.0, fstop=4.0, focus=(0.0, 0.0, TOP))],
    title="Crosswords by day", bloom=0.0))

# Seat 1's screen from its owner's eye, then from the neighbour's (seat 0) on the same side.
_privacy_scene = dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="pitch", stage="room",
                      light="evening", chairs=False, props_off_seats=NEAR_SEATS, props_off_center=True,
                      stage_options=dict(door_cover="sheer"))
add("privacy", Shot("13-privacy", [
    Frame(_privacy_scene, location=seat_eye(1), target=seat_screen(1), lens=50.0, fstop=4.0),
    Frame(_privacy_scene, location=seat_eye(0), target=seat_screen(1), lens=50.0, fstop=4.0),
], aspect=2 * 4 / 3, samples=768,
    title="Privacy: one seat screen from its player's eye and from the next seat's"))

add("leg-detail", Shot("14-leg-detail", [Frame(
    dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
         light="day", chairs=FAR_CHAIRS, props_off_seats=NEAR_SEATS),
    location=(1.55, -1.32, 0.46), target=(0.92, -0.66, 0.37), lens=50.0, fstop=5.6,
    focus=(0.951, -0.672, 0.38))], aspect=4 / 5, vignette=0.12, bloom=0.0,
    title="Leg, wedged tenons and bronze foot"))
add("sabot", Shot("15-bronze-foot", [Frame(
    dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
         light="day", chairs=False, props_keep=[],
         extra_lights=[dict(name="foot_side", location=(1.75, -0.35, 0.22), target=(0.92, -0.64, 0.04),
                            size=0.6, energy=35.0, k=5600.0)]),
    location=(1.36, -1.12, 0.17), target=(0.90, -0.63, 0.06), lens=85.0, fstop=5.6,
    focus=(0.951, -0.672, 0.04))], vignette=0.12, bloom=0.0,
    title="The bronze foot"))
add("plan", Shot("16-plan", [
    Frame(dict(center="leaf", seat="fold", center_t=t, seat_t=t, game=g, stage="studio",
               light="studio", chairs=False, props_keep=[], lights_off=["top"]),
          location=(0.0, 0.0, 6.0), target=(0.0, 0.0, 0.0), ortho=1.2)
    for t, g in ((0.0, None), (1.0, "words"))], aspect=2 * 1.45, samples=512, bloom=0.0,
    title="From above, covered and uncovered"))

# Material studies (not published).
_STUDY = dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="studio",
              light="studio", chairs=False)
add("study-wide", Shot("study-wide", [Frame(_STUDY, location=(2.9, -2.7, 1.7), target=(0.0, 0.0, 0.5),
                                            lens=40.0, fstop=8.0)], samples=256, publish=False))
add("study-macro", Shot("study-macro", [Frame(_STUDY, location=(1.22, -0.98, 0.93),
                                              target=(0.93, -0.66, TOP), lens=85.0, fstop=8.0)],
                        samples=256, publish=False))
