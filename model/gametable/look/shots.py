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
    stack: str = "row"              # several frames side by side ("row") or one above another ("column")
    motion: str | None = None       # "center" or "seat": the track a loop of this shot moves
    motion_name: str | None = None  # the loop's file name (web/renders/<name>.gif)
    motion_states: tuple | None = None  # loop as held poses with dissolves, not continuous motion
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
BARE = dict(chairs=False, props_keep=[])

SHOTS: dict[str, Shot] = {}


def add(name: str, shot: Shot) -> None:
    SHOTS[name] = shot


add("hero-evening", Shot("01-game-night", [Frame(
    dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
         light="evening", chairs=FAR_CHAIRS, props_off_seats=NEAR_SEATS, props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", door_cover_open=0.0, **LIFE)),
    **HERO)], title="Game night: Leaf center, Fold seats", lift_to=56.0))
add("dinner-day", Shot("02-dinner", [Frame(
    dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room", light="day",
         chairs=FAR_CHAIRS, props_off_seats=NEAR_SEATS, polarizer=1.0,
         stage_options=dict(chair_pose="tucked", **LIFE)),
    **HERO)], title="Dinner for four: Turn center, Fold seats, all closed", bloom=0.0))
add("portrait", Shot("03-portrait", [Frame(
    dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room", light="day",
         chairs=False, props_keep=["centerpiece"], stage_options=dict(stools=0), polarizer=0.8,
         extra_lights=[dict(name="bounce", location=(-3.4, -3.2, 0.7), target=(-0.6, -0.4, 0.45),
                            size=2.0, energy=45.0, k=5800.0)]),
    location=(-3.2, -5.0, 1.15), target=(-0.05, -0.05, 0.50), lens=75.0, fstop=5.6,
    focus=(-0.95, -0.67, 0.6))], title="The table: Leaf center, Fold seats, closed", bloom=0.0))
add("room-night", Shot("04-room-night", [Frame(
    dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
         light="evening", chairs=True, props_off_center=True,
         stage_options=dict(chair_pose="seated", chair_jitter=3.5, door_cover="sheer"),
         extra_lights=[dict(name="chandelier_throw", location=(0.0, 0.0, 1.66), target=(0.0, 0.0, 0.0),
                            size=0.45, energy=70.0, k=2700.0, shape="DISK", spread=110.0),
                       dict(name="room_lift", location=(1.0, -3.0, 2.4), target=(0.0, 0.0, 0.5),
                            size=3.0, energy=40.0, k=3000.0)]),
    location=(1.25, -3.75, 1.50), target=(-0.15, 0.1, 1.0), lens=28.0, fstop=5.6,
    focus=(0.0, 0.0, 0.8))], title="The room on game night: Leaf center, Fold seats", lift_to=52.0))

# The five variations: one still that explains each, and a loop of its motion from the same camera.
# Evening light with the sheer drawn: no window mirrored in the wood or the glass in any frame.
_VAR = dict(stage="room", light="evening", **BARE, stage_options=dict(door_cover="sheer"))
add("leaf", Shot("05-leaf", [Frame(
    dict(center="leaf", seat="fold", center_t=0.66, seat_t=0.0, game="conquest", **_VAR),
    location=(-0.55, -2.15, 1.95), target=(1.25, 0.35, 0.45), lens=32.0, fstop=8.0)],
    title="Leaf center: the leaves lift out into their case", motion="center", motion_name="leaf",
    motion_states=(0.0, 0.32, 0.66, 1.0), lift_to=58.0))
add("turn", Shot("06-turn", [Frame(
    dict(center="turn", seat="fold", center_t=0.5, seat_t=0.0, game="conquest", **_VAR),
    location=(1.85, -1.95, 1.60), target=(0.35, 0.0, 0.80), lens=40.0, fstop=8.0)],
    title="Turn center: the slab turns over on its trunnions", motion="center", motion_name="turn",
    lift_to=58.0))
_SIDE = dict(location=(0.76, -1.26, 1.00), target=(0.40, -0.55, 0.80), lens=50.0, fstop=5.6,
             focus=(0.46, -0.60, 0.80))
add("fold", Shot("07-fold", [Frame(
    dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="tycoon", flag_glass=["fold_glass"],
         **_VAR), **_SIDE)],
    title="Fold seat: the lid hinges back over a leather pad", motion="seat", motion_name="fold",
    lift_to=58.0))
add("rise", Shot("08-rise", [Frame(
    dict(center="leaf", seat="rise", center_t=1.0, seat_t=1.0, game="tycoon", **_VAR), **_SIDE)],
    title="Rise seat: the screen rises out of a slot", motion="seat", motion_name="rise", lift_to=58.0))
add("slide", Shot("09-slide", [Frame(
    dict(center="leaf", seat="slide", center_t=1.0, seat_t=1.0, game="tycoon", **_VAR),
    location=(0.55, -1.10, 1.45), target=(0.46, -0.78, 0.60), lens=40.0, fstop=5.6,
    focus=(0.46, -0.84, 0.64))],
    title="Slide seat: a drawer in the apron with a tilting slate", motion="seat", motion_name="slide",
    lift_to=56.0))

add("pitch", Shot("10-pitch", [Frame(
    dict(center="turn", seat="rise", center_t=1.0, seat_t=1.0, game="pitch", stage="room", light="evening",
         chairs=[1, 2, 3, 4, 5], props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", **LIFE)),
    location=seat_eye(0), target=(-0.36, -0.15, 0.72), lens=28.0, fstop=5.6,
    focus=(-0.46, -0.53, 0.86))], title="Pitch from a player's chair: Turn center, Rise seats",
    lift_to=56.0))
add("conquest", Shot("11-conquest", [Frame(
    dict(center="leaf", seat="slide", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
         light="evening", chairs=FAR_CHAIRS, props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", **LIFE)),
    location=(1.55, -1.30, 1.85), target=(-0.05, 0.05, TOP), lens=35.0, fstop=5.6)],
    title="Conquest: Leaf center, Slide seats", lift_to=58.0))
add("tycoon", Shot("12-tycoon", [Frame(
    dict(center="turn", seat="fold", center_t=1.0, seat_t=1.0, game="tycoon", stage="room",
         light="evening", chairs=[0, 1, 3, 4], props_off_center=True,
         stage_options=dict(chair_pose="seated", door_cover="sheer", **LIFE)),
    location=(-1.80, -0.25, 1.70), target=(0.0, 0.0, 0.70), lens=28.0, fstop=5.6)],
    title="Tycoon: Turn center, Fold seats", lift_to=56.0))
add("words", Shot("13-words", [Frame(
    dict(center="leaf", seat="rise", center_t=1.0, seat_t=1.0, game="words", stage="room",
         light="day", chairs=[0, 1, 4], props_off_center=True, props_off_seats=[3], polarizer=0.8,
         stage_options=dict(chair_pose="seated", **LIFE)),
    location=seat_eye(3), target=(-0.05, -0.05, TOP), lens=35.0, fstop=4.0, focus=(0.0, 0.0, TOP))],
    title="Crosswords by day: Leaf center, Rise seats", bloom=0.0))

# Seat 1's screen from its owner's eye, then from the neighbouring seat's eye (seat 0).
_privacy_scene = dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="pitch", stage="room",
                      light="evening", chairs=False, props_off_seats=NEAR_SEATS, props_off_center=True,
                      stage_options=dict(door_cover="sheer"))
add("privacy", Shot("14-privacy", [
    Frame(_privacy_scene, location=seat_eye(1), target=seat_screen(1), lens=40.0, fstop=4.0),
    Frame(_privacy_scene, location=seat_eye(0), target=seat_screen(1), lens=40.0, fstop=4.0),
], stack="column", samples=768, lift_to=56.0,
    title="Privacy: a Fold seat screen from its player's eye (top) and the next seat's (bottom)"))

add("leg-detail", Shot("15-leg", [Frame(
    dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
         light="day", chairs=FAR_CHAIRS, props_off_seats=NEAR_SEATS, polarizer=0.8),
    location=(1.55, -1.32, 0.46), target=(0.92, -0.66, 0.37), lens=50.0, fstop=5.6,
    focus=(0.951, -0.672, 0.38))], aspect=4 / 5, vignette=0.12, bloom=0.0,
    title="A leg: wedged tenons and the bronze foot"))
add("sabot", Shot("16-bronze-foot", [Frame(
    dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
         light="day", chairs=False, props_keep=[],
         extra_lights=[dict(name="foot_side", location=(1.75, -0.35, 0.22), target=(0.92, -0.64, 0.04),
                            size=0.6, energy=35.0, k=5600.0)]),
    location=(1.36, -1.12, 0.17), target=(0.90, -0.63, 0.06), lens=85.0, fstop=5.6,
    focus=(0.951, -0.672, 0.04))], vignette=0.12, bloom=0.0, title="The bronze foot"))
add("plan", Shot("17-plan", [
    Frame(dict(center="leaf", seat="fold", center_t=t, seat_t=t, game=g, stage="studio",
               light="studio", chairs=False, props_keep=[], lights_off=["top"]),
          location=(0.0, 0.0, 6.0), target=(0.0, 0.0, 0.0), ortho=1.2)
    for t, g in ((0.0, None), (1.0, "words"))], stack="column", aspect=1.45, samples=512, bloom=0.0,
    title="From above: Leaf center, Fold seats, closed and open"))

# Material studies (not published).
_STUDY = dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="studio",
              light="studio", chairs=False)
add("study-wide", Shot("study-wide", [Frame(_STUDY, location=(2.9, -2.7, 1.7), target=(0.0, 0.0, 0.5),
                                            lens=40.0, fstop=8.0)], samples=256, publish=False))
