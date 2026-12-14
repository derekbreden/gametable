"""What every job needs from the machine it runs on: the GPU, the repository's files, the output folder."""
from __future__ import annotations

import json
from pathlib import Path

import bpy

ROOT = Path.cwd()
OUT = ROOT / "out"
MM = 0.001


def spec() -> dict:
    return json.loads((ROOT / "spec" / "table.json").read_text())


def use_gpu(scene: bpy.types.Scene | None = None) -> str:
    """Turn on the best Cycles device here (OptiX on Modal) and say which it was."""
    scene = scene or bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            matched = False
            for device in prefs.devices:
                device.use = device.type == backend
                matched = matched or device.use
            if matched:
                scene.cycles.device = "GPU"
                return backend
        except (TypeError, RuntimeError):
            continue
    scene.cycles.device = "CPU"
    return "CPU"


def out(name: str) -> str:
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)
