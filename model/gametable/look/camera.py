"""Cameras, render settings and the light finishing pass every picture gets."""
from __future__ import annotations

import bpy
from mathutils import Vector

from gametable import runtime


def place(location, target, lens=50.0, fstop: float | None = None, focus=None, shift=(0.0, 0.0),
          name="gt_camera") -> bpy.types.Object:
    """A full-frame camera at `location` looking at `target`, focused on `focus` (default target)."""
    from gametable import scene as scene_module

    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        cam["gt_look"] = True
        scene_module.collection("rig").objects.link(cam)
    cam.location = location
    d = Vector(target) - Vector(location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    data = cam.data
    data.lens = lens
    data.sensor_width = 36.0
    data.sensor_fit = "HORIZONTAL"
    data.shift_x, data.shift_y = shift
    data.clip_start = 0.01
    data.clip_end = 100.0
    data.dof.use_dof = fstop is not None
    if fstop is not None:
        data.dof.aperture_fstop = fstop
        data.dof.focus_distance = (Vector(focus or target) - Vector(location)).length
    bpy.context.scene.camera = cam
    return cam


def settings(width=960, height=540, samples=128, noise_threshold=0.01) -> str:
    scene = bpy.context.scene
    backend = runtime.use_gpu(scene)
    r = scene.render
    r.resolution_x, r.resolution_y = width, height
    r.resolution_percentage = 100
    r.film_transparent = False
    r.filter_size = 1.2
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = noise_threshold
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "ACCURATE"
    try:
        c.denoising_quality = "HIGH"
        c.denoising_use_gpu = True
    except (AttributeError, TypeError):
        pass
    c.max_bounces = 12
    c.diffuse_bounces = 5
    c.glossy_bounces = 6
    c.transmission_bounces = 8
    c.transparent_max_bounces = 16
    c.sample_clamp_direct = 0.0
    c.sample_clamp_indirect = 6.0
    c.blur_glossy = 0.5
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.use_light_tree = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "16"
    r.image_settings.color_mode = "RGB"
    return backend


def finish(png_path: str, jpg_path: str | None, vignette=0.18, bloom=0.035) -> None:
    """A photographer's finishing: a slight lens falloff and a faint glow round bright screens."""
    import numpy as np

    img = bpy.data.images.load(png_path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    rgb = px[..., :3]

    if bloom > 0:
        k = 4
        hs, ws = h // k, w // k
        small = rgb[: hs * k, : ws * k].reshape(hs, k, ws, k, 3).mean((1, 3))
        bright = np.clip(small - 0.82, 0.0, None) / 0.18
        glow = bright
        for radius in (2, 6, 14):
            g = glow
            for _ in range(3):
                g = _box(g, radius)
            glow = glow * 0.0 + g if radius == 2 else glow + g
        glow /= 3.0
        big = np.repeat(np.repeat(glow, k, 0), k, 1)
        pad = np.zeros_like(rgb)
        pad[: hs * k, : ws * k] = big
        rgb = 1.0 - (1.0 - rgb) * (1.0 - np.clip(pad * bloom * 6.0, 0.0, 1.0))

    if vignette > 0:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((x - w / 2) / (w / 2)) ** 2 * 0.6 + ((y - h / 2) / (h / 2)) ** 2 * 0.4
        rgb = rgb * (1.0 - vignette * np.clip(r2, 0, 1.5) ** 1.5)[..., None]

    px[..., :3] = np.clip(rgb, 0.0, 1.0)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = png_path
    img.file_format = "PNG"
    img.save()
    if jpg_path:
        img.filepath_raw = jpg_path
        img.file_format = "JPEG"
        img.save(quality=92)
    bpy.data.images.remove(img)


def _box(a, r):
    """Box blur of radius r along both axes (edges clamped)."""
    import numpy as np

    for axis in (0, 1):
        pad = [(0, 0)] * a.ndim
        pad[axis] = (r + 1, r)
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
        n = a.shape[axis]
        hi = np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis=axis)
        lo = np.take(c, range(0, n), axis=axis)
        a = (hi - lo) / (2 * r + 1)
    return a
