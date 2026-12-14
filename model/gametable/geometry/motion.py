"""Keyframes on the two NLA tracks, `center` and `seat`, frames 0-100, and posing a still from them."""
from __future__ import annotations

import math

import bpy

FRAMES = 100


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def span(t, a, b):
    """Where t is between a and b, as 0…1."""
    return clamp((t - a) / (b - a))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease(x):
    """Cubic ease in and out."""
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def animate(ob, track, fn):
    """Key ob on every frame from fn(t) -> {data_path: value}, then push the action onto an NLA track."""
    ob.animation_data_create()
    for f in range(FRAMES + 1):
        for path, value in fn(f / FRAMES).items():
            setattr(ob, path, value)
            ob.keyframe_insert(data_path=path, frame=f)
    ad = ob.animation_data
    action = ad.action
    action.name = f"{ob.name}.{track}"
    tr = ad.nla_tracks.new()
    tr.name = track
    strip = tr.strips.new(action.name, 0, action)
    slots = getattr(action, "slots", None)
    if slots and hasattr(strip, "action_slot") and strip.action_slot is None:
        strip.action_slot = slots[0]
    strip.extrapolation = "HOLD"
    ad.action = None
    for path, value in fn(0.0).items():
        setattr(ob, path, value)


def pose(center_t: float, seat_t: float) -> None:
    """Leave the scene at center_t on the `center` track and seat_t on the `seat` track.

    Both tracks play from the scene's one clock, so the seat strips are slid along it until the
    scene frame that shows the center at center_t shows the seats at seat_t.
    """
    fc = FRAMES * clamp(center_t)
    fs = FRAMES * clamp(seat_t)
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad is None:
            continue
        for tr in ad.nla_tracks:
            for strip in tr.strips:
                strip.frame_start_ui = 0.0 if tr.name == "center" else fc - fs
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, FRAMES
    whole = math.floor(fc)
    scene.frame_set(int(whole), subframe=fc - whole)
    bpy.context.view_layer.update()
