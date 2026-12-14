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
    aspect: float = 16 / 9          # of the whole picture
    samples: int = 1024
    vignette: float = 0.16
    bloom: float = 0.035
    gap: int = 12                   # pixels between frames
    note: str = ""


# The two key pictures share one camera: three-quarter from the south, within about 10 degrees
# of the table's cross axis so both south seat screens face the lens, at a seated-to-standing eye.
# The near side's two chairs are left out so the table is the subject.
HERO = dict(location=(0.72, -4.30, 1.48), target=(0.02, 0.0, 0.60), lens=50.0, fstop=4.0,
            focus=(0.25, -0.686, 0.76))

LEG_NE = (0.886, 0.607)
FAR_CHAIRS = [2, 3, 4, 5]

SHOTS: dict[str, Shot] = {
    "hero-evening": Shot("01-game-night", [Frame(
        dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
             light="evening", chairs=FAR_CHAIRS, stage_options=dict(chair_pose="seated", door_cover="sheer", door_cover_open=0.0)),
        **HERO)]),
    "dinner-day": Shot("02-dinner", [Frame(
        dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
             light="day", chairs=FAR_CHAIRS, stage_options=dict(chair_pose="tucked")), **HERO)], bloom=0.0),
    "leg-detail": Shot("16-leg-detail", [Frame(
        dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
             light="day", chairs=FAR_CHAIRS),
        location=(1.55, -1.32, 0.46), target=(0.92, -0.66, 0.37), lens=50.0, fstop=5.6,
        focus=(0.951, -0.672, 0.38))], aspect=4 / 5, vignette=0.12, bloom=0.0),
}

_STRIP_CAM = dict(location=(1.95, -2.15, 1.75), target=(0.0, 0.0, 0.70), lens=40.0, fstop=8.0)
for i, center in enumerate(("leaf", "turn")):
    SHOTS[f"{center}-center"] = Shot(f"{3 + i:02d}-{center}-center", [
        Frame(dict(center=center, seat="fold", center_t=t, seat_t=0.0, game="conquest", stage="room",
                   light="day", chairs=False), **_STRIP_CAM)
        for t in (0.0, 0.5, 1.0)], aspect=3 * 4 / 3, samples=768)

_SEAT_CAM = {
    "fold": dict(location=(1.12, -1.55, 1.28), target=(0.46, -0.58, 0.80), lens=50.0, fstop=5.6),
    "rise": dict(location=(1.12, -1.55, 1.28), target=(0.46, -0.58, 0.82), lens=50.0, fstop=5.6),
    "slide": dict(location=(1.10, -1.60, 1.10), target=(0.46, -0.74, 0.70), lens=50.0, fstop=5.6),
}
for i, seat in enumerate(("fold", "rise", "slide")):
    SHOTS[f"{seat}-seat"] = Shot(f"{5 + i:02d}-{seat}-seat", [
        Frame(dict(center="leaf", seat=seat, center_t=1.0, seat_t=t, game="tycoon", stage="room",
                   light="evening", chairs=False), **_SEAT_CAM[seat])
        for t in (0.0, 0.5, 1.0)], aspect=3 * 4 / 3, samples=768)

SHOTS["pitch"] = Shot("08-pitch", [Frame(
    dict(center="turn", seat="rise", center_t=1.0, seat_t=1.0, game="pitch", stage="room",
         light="evening", chairs=True),
    location=seat_eye(0), target=(0.05, 0.05, TOP), lens=35.0, fstop=4.0,
    focus=seat_screen(0))], note="seated player's eye; the hand on the seat screen is not modelled yet")
SHOTS["conquest"] = Shot("09-conquest", [Frame(
    dict(center="leaf", seat="slide", center_t=1.0, seat_t=1.0, game="conquest", stage="room",
         light="evening", chairs=True),
    location=(1.55, -1.25, 1.85), target=(-0.05, 0.05, TOP), lens=40.0, fstop=5.6)])
SHOTS["tycoon"] = Shot("10-tycoon", [Frame(
    dict(center="turn", seat="fold", center_t=1.0, seat_t=1.0, game="tycoon", stage="room",
         light="evening", chairs=True),
    location=(-1.75, -1.05, 1.62), target=(0.1, 0.1, TOP), lens=40.0, fstop=5.6)])
SHOTS["words"] = Shot("11-words", [Frame(
    dict(center="leaf", seat="rise", center_t=1.0, seat_t=1.0, game="words", stage="room",
         light="day", chairs=True),
    location=seat_eye(3), target=(-0.05, -0.05, TOP), lens=35.0, fstop=4.0, focus=(0.0, 0.0, TOP))])

# Seat 1's screen from its owner's eye, then from the neighbour's (seat 0) on the same side.
_privacy_scene = dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="pitch", stage="room",
                      light="evening", chairs=False)
SHOTS["privacy"] = Shot("12-privacy", [
    Frame(_privacy_scene, location=seat_eye(1), target=seat_screen(1), lens=50.0, fstop=4.0),
    Frame(_privacy_scene, location=seat_eye(0), target=seat_screen(1), lens=50.0, fstop=4.0),
], aspect=2 * 4 / 3, samples=768)

SHOTS["tenon"] = Shot("13-tenon-detail", [Frame(
    dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="studio",
         light="studio", chairs=False),
    location=(LEG_NE[0] + 0.24, LEG_NE[1] - 0.20, TOP + 0.13), target=(LEG_NE[0], LEG_NE[1], TOP),
    lens=85.0, fstop=4.0)], vignette=0.12)
SHOTS["sabot"] = Shot("14-sabot-detail", [Frame(
    dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room",
         light="day", chairs=False),
    location=(LEG_NE[0] + 0.34, -LEG_NE[1] - 0.30, 0.17), target=(LEG_NE[0], -LEG_NE[1], 0.05),
    lens=85.0, fstop=4.0)], vignette=0.12)
SHOTS["plan"] = Shot("15-plan", [
    Frame(dict(center="leaf", seat="fold", center_t=t, seat_t=t, game=g, stage="studio",
               light="studio", chairs=False),
          location=(0.0, 0.0, 6.0), target=(0.0, 0.0, 0.0), ortho=2.35)
    for t, g in ((0.0, None), (1.0, "words"))], aspect=2 * 1.45, samples=512)

# Material studies on the real table in the studio (not part of the finished set).
_STUDY = dict(center="leaf", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="studio",
              light="studio", chairs=False)
SHOTS["study-wide"] = Shot("study-wide", [Frame(_STUDY, location=(2.9, -2.7, 1.7), target=(0.0, 0.0, 0.5),
                                                lens=40.0, fstop=8.0)], samples=256)
SHOTS["study-top"] = Shot("study-top", [Frame(_STUDY, location=(1.25, -1.30, 1.22), target=(0.50, -0.40, TOP),
                                              lens=85.0, fstop=8.0)], samples=256)
SHOTS["study-macro"] = Shot("study-macro", [Frame(_STUDY, location=(1.22, -0.98, 0.93), target=(0.93, -0.66, TOP),
                                                  lens=85.0, fstop=8.0)], samples=256)
SHOTS["study-sheen"] = Shot("study-sheen", [Frame(
    dict(center="turn", seat="fold", center_t=0.0, seat_t=0.0, game=None, stage="room", light="day", chairs=True),
    location=HERO["location"], target=(0.55, -0.45, TOP), lens=85.0, fstop=5.6)], samples=256)
SHOTS["study-sheen-night"] = Shot("study-sheen-night", [Frame(
    dict(center="leaf", seat="fold", center_t=1.0, seat_t=1.0, game="pitch", stage="room", light="evening",
         chairs=True),
    location=HERO["location"], target=(0.55, -0.45, TOP), lens=85.0, fstop=5.6)], samples=256)
