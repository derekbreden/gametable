"""Image-textured stand-ins of the Cycles materials, for the web explorer's glTF models.

`build(center, seat)` is what `jobs/export.py` calls before it exports. For each material on the
table it renders tileable swatches of the procedural shader (base colour, roughness, normal) to
`out/models/tex/` (shared by all six models, rendered once per job) and rewrites the material in
place as a Principled BSDF fed by those images, which the glTF exporter understands.
"""
from __future__ import annotations

from pathlib import Path

import bpy
import numpy as np

from gametable import runtime

SIZE = 1024
# metres of surface one swatch covers (UVs from geometry are box-projected in metres, grain along U)
SPAN = {"walnut": 0.6, "walnut_figured": 1.2, "ebony": 0.12, "bronze": 0.25, "steel": 0.25,
        "leather": 0.25, "felt": 0.12, "housing_black": 0.25}
FLAT = {"frit_black": ((0.006, 0.006, 0.006), 0.4, 0.0),
        "screen_center": ((0.003, 0.003, 0.003), 0.15, 0.0)}
GLASS = {"glass_cover"}


def _tex_dir():
    d = runtime.OUT / "models" / "tex"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _principled(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _source(sock):
    """What feeds a socket: (linked socket or None, default value)."""
    return (sock.links[0].from_socket if sock.links else None), sock.default_value


def _swatch_rig(name):
    """A unit plane far below the scene, seen square-on by an orthographic camera."""
    scene = bpy.context.scene
    mesh = bpy.data.meshes.new("gt_swatch")
    span = SPAN[name]
    mesh.from_pydata([(0, 0, 0), (span, 0, 0), (span, span, 0), (0, span, 0)], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UVMap")
    for loop, co in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = co
    ob = bpy.data.objects.new("gt_swatch", mesh)
    ob.location = (100.0, 100.0, -50.0)
    ob["gt_seed"] = 0.37
    scene.collection.objects.link(ob)
    cam = bpy.data.objects.new("gt_swatch_cam", bpy.data.cameras.new("gt_swatch_cam"))
    cam.location = (100.0 + span / 2, 100.0 + span / 2, -49.0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = span
    cam.data.clip_start = 0.1
    cam.data.clip_end = 5.0
    scene.collection.objects.link(cam)
    return ob, cam


def _render_pass(m, socket_kind, path, raw):
    """Render the swatch with `m`'s base colour, roughness or normal shown as emission."""
    nt = m.node_tree
    bsdf = _principled(m)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    keep = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].links else None
    em = nt.nodes.new("ShaderNodeEmission")
    if socket_kind == "normal":
        linked, _ = _source(bsdf.inputs["Normal"])
        if linked is None:
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            linked = geo.outputs["Normal"]
        enc = nt.nodes.new("ShaderNodeVectorMath")
        enc.operation = "MULTIPLY_ADD"
        nt.links.new(linked, enc.inputs[0])
        enc.inputs[1].default_value = (0.5, 0.5, 0.5)
        enc.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(enc.outputs[0], em.inputs["Color"])
    else:
        sock = bsdf.inputs["Base Color" if socket_kind == "color" else "Roughness"]
        linked, value = _source(sock)
        if linked is not None:
            nt.links.new(linked, em.inputs["Color"])
        else:
            em.inputs["Color"].default_value = tuple(value)[:3] + (1.0,) if socket_kind == "color" else (value, value, value, 1.0)
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    scene = bpy.context.scene
    vs = scene.view_settings
    saved = (vs.view_transform, vs.look, vs.exposure, getattr(vs, "use_white_balance", False))
    vs.view_transform = "Raw" if raw else "Standard"
    vs.look = "None"
    vs.exposure = 0.0
    if hasattr(vs, "use_white_balance"):
        vs.use_white_balance = False
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    vs.view_transform, vs.look, vs.exposure = saved[:3]
    if hasattr(vs, "use_white_balance"):
        vs.use_white_balance = saved[3]
    nt.nodes.remove(em)
    if keep is not None:
        nt.links.new(keep, out.inputs["Surface"])


def _make_tileable(path):
    """Cross-fade the image with itself shifted by half, so its edges meet seamlessly."""
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    shifted = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wy = 1.0 - np.abs((y + 0.5) / h * 2 - 1)
    wx = 1.0 - np.abs((x + 0.5) / w * 2 - 1)
    weight = np.clip(np.minimum(wx, wy) * 4.0, 0.0, 1.0)[..., None]
    a = a * weight + shifted * (1 - weight)
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = path
    img.save()
    bpy.data.images.remove(img)


def _bake_swatches(name, m):
    d = _tex_dir()
    ext = {"color": "jpg", "rough": "png", "normal": "png"}
    paths = {k: str(d / f"{name}_{k}.{e}") for k, e in ext.items()}
    if all(Path(p).exists() for p in paths.values()):
        return paths
    scene = bpy.context.scene
    saved_cam = scene.camera
    r = scene.render
    saved = (r.resolution_x, r.resolution_y, r.engine, r.filepath, r.image_settings.file_format)
    ob, cam = _swatch_rig(name)
    ob.data.materials.append(m)
    scene.camera = cam
    runtime.use_gpu(scene)
    r.resolution_x = r.resolution_y = SIZE
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 92
    _render_pass(m, "color", paths["color"], raw=False)
    r.image_settings.file_format = "PNG"
    _render_pass(m, "rough", paths["rough"], raw=True)
    _render_pass(m, "normal", paths["normal"], raw=True)
    for p in paths.values():
        _make_tileable(p)
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(cam)
    scene.camera = saved_cam
    r.resolution_x, r.resolution_y, r.engine, r.filepath, r.image_settings.file_format = saved
    return paths


def _rewrite_textured(m, name, paths, metallic):
    nt = m.node_tree
    nt.nodes.clear()
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    mapping = nt.nodes.new("ShaderNodeMapping")
    s = 1.0 / SPAN[name]
    mapping.inputs["Scale"].default_value = (s, s, 1.0)
    nt.links.new(uv.outputs[0], mapping.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])

    def tex(path, colorspace):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path, check_existing=True)
        t.image.colorspace_settings.name = colorspace
        nt.links.new(mapping.outputs[0], t.inputs["Vector"])
        return t

    nt.links.new(tex(paths["color"], "sRGB").outputs["Color"], bsdf.inputs["Base Color"])
    rough = tex(paths["rough"], "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(rough.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[0], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex(paths["normal"], "Non-Color").outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])


def _rewrite_flat(m, color, roughness, metallic, alpha=1.0):
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    if alpha < 1.0 and hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"


def build(center: str = "leaf", seat: str = "fold") -> dict:
    """Give every material on the table an image-textured web version, in place."""
    from gametable.look import materials

    used = set()
    for cname in ("table", "hidden"):
        col = bpy.data.collections.get(cname)
        if col is None:
            continue
        for ob in col.all_objects:
            for slot in getattr(ob, "material_slots", []):
                if slot.material is not None:
                    used.add(slot.material)
    materials.POLARIZER = 0.0
    materials.build(game=None)
    report = {}
    for m in sorted(used, key=lambda m: m.name):
        name = m.name
        bsdf = _principled(m) if m.node_tree else None
        if name in GLASS:
            _rewrite_flat(m, (0.02, 0.025, 0.025), 0.05, 0.0, alpha=0.15)
            report[name] = "glass"
        elif name.startswith("screen_") or name in FLAT:
            color, rough, metal = FLAT.get(name, FLAT["screen_center"])
            _rewrite_flat(m, color, rough, metal)
            report[name] = "flat"
        elif name in SPAN and bsdf is not None:
            metallic = 1.0 if (bsdf.inputs["Metallic"].links or bsdf.inputs["Metallic"].default_value > 0.5) else 0.0
            paths = _bake_swatches(name, m)
            _rewrite_textured(m, name, paths, metallic)
            report[name] = "textured"
        elif bsdf is not None and not bsdf.inputs["Base Color"].links:
            report[name] = "kept"
        else:
            color = tuple(m.diffuse_color)[:3]
            _rewrite_flat(m, color, 0.5, 0.0)
            report[name] = "flat"
    return report
