"""Every material in `mat.NAMES`, built as a procedural Cycles shader in place, by name.

`build(game)` fills in the node tree of every material that exists. Screens show
`screens/png/<game>/...` (a generated stand-in image when the file is not there yet) or, with
`game=None`, dark OLED glass. Each screen's brightness is the Value node named `gt_gain`, which
`lighting.build` sets for the room's light.
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy

from gametable import mat, runtime
from gametable.look.nodes import Tree, fresh

# Linear-light colours (sRGB values in the comments).
WALNUT_LIGHT = (0.205, 0.098, 0.048)   # sRGB 125, 88, 62   the palest streaks
WALNUT_WARM = (0.122, 0.058, 0.030)    # sRGB 98, 68, 48
WALNUT_MID = (0.072, 0.034, 0.019)     # sRGB 76, 52, 37    the body of the board
WALNUT_DARK = (0.021, 0.0103, 0.0070)  # sRGB 40, 27, 20    deep chocolate
WALNUT_PURPLE = (0.052, 0.033, 0.034)  # sRGB 64, 51, 52    the grey-purple cast


def _fract(t: Tree, x):
    return t.math("FRACT", x)


def walnut_tree(t: Tree, figured: bool = False, palette=None, stain: float = 1.0):
    """Oiled black walnut as a solid texture in object space, grain along local +X.

    Returns (base colour, roughness, normal, coat normal, end-grain mask, tangent).
    """
    light, mid, dark, purple = palette or (WALNUT_LIGHT, WALNUT_MID, WALNUT_DARK, WALNUT_PURPLE)
    warm = tuple((a + b) / 2 for a, b in zip(mid, light))
    p = t.coords("Object")
    seed = t.obj_attr("gt_seed")
    s2 = _fract(t, t.mul(seed, 7.137))
    s3 = _fract(t, t.mul(seed, 13.71))
    s4 = _fract(t, t.mul(seed, 23.17))
    s5 = _fract(t, t.mul(seed, 41.93))
    px, py, pz = t.xyz(p)
    if figured:
        py = t.math("ABSOLUTE", py)          # book-matched about the panel's long centre line
    lx = t.add(px, t.mul(seed, 37.0))

    # Where this board sat in the log. Most are flat-sawn, the pith a few cm under the board's
    # middle (cathedrals); some are rift-sawn, the pith far to one side (straight tight lines).
    rift = t.smooth(0.62, 0.66, s2)
    flat_y = t.mul(t.sub(s3, 0.5), 0.06)
    flat_z = t.sub(-0.05, t.mul(s4, 0.14))
    side = t.sub(t.mul(t.math("GREATER_THAN", s3, 0.5), 2.0), 1.0)
    rift_y = t.mul(side, t.mad(s4, 0.10, 0.16))
    rift_z = t.sub(0.0, t.mul(s3, 0.04))
    yc = t.lerp(flat_y, rift_y, rift)
    zc = t.lerp(flat_z, rift_z, rift)
    # The log's axis is never parallel to the saw: rings cross the face and close in arches.
    s6 = _fract(t, t.mul(seed, 3.31))
    sign = t.sub(t.mul(t.math("GREATER_THAN", s6, 0.5), 2.0), 1.0)
    slope = t.mul(t.mad(s5, 0.06, 0.03), sign)
    if figured:
        slope = t.mad(s5, 0.05, 0.03)
    zc = t.add(zc, t.mul(px, slope))
    yc = t.add(yc, t.mul(px, t.mul(t.sub(s4, 0.5), 0.02)))
    log = t.vec(lx, t.sub(py, yc), t.sub(pz, zc))

    # Rings wander: slowly along the grain, faster across it.
    wob = t.noise(t.vmath("MULTIPLY", log, (0.35, 6.0, 6.0)), scale=1.0, detail=3.0, roughness=0.55, color=True)
    wob = t.vmath("SUBTRACT", wob, (0.5, 0.5, 0.5))
    amp = 0.016 if figured else 0.006
    fine = t.noise(t.vmath("MULTIPLY", log, (5.0, 45.0, 45.0)), scale=1.0, detail=2.0, color=True)
    fine = t.vmath("SUBTRACT", fine, (0.5, 0.5, 0.5))
    warped = t.vmath("ADD", log, t.vmath("MULTIPLY", wob, (0.0, amp, amp)))
    warped = t.vmath("ADD", warped, t.vmath("MULTIPLY", fine, (0.0, 0.0016, 0.0016)))
    _, wy, wz = t.xyz(warped)
    radius = t.vmath("LENGTH", t.vec(0.0, wy, wz))

    # Rings 3 to 8 mm apart, irregularly: fast years and slow years.
    rings_per_m = t.mad(s4, 80.0, 150.0)
    phase = t.mul(radius, rings_per_m)
    years = t.noise(t.vec(t.mul(radius, 7.0), t.mul(seed, 11.0), t.mul(lx, 0.15)), scale=1.0, detail=3.0)
    phase = t.mad(years, 14.0, phase)
    f = _fract(t, phase)
    late = t.smooth(0.80, 0.95, f)                          # a fine dark line where the year closed
    ringline = t.mul(late, t.sub(1.0, t.smooth(0.95, 1.0, f)))
    early = t.sub(1.0, t.smooth(0.0, 0.45, f))              # the porous earlywood just after it
    year_strength = t.noise(t.vec(t.math("FLOOR", phase), seed, 0.0), scale=0.37, detail=0.0)
    ringline = t.mul(ringline, t.remap(year_strength, 0.25, 0.75, 0.45, 1.0))

    # Fibres: long streaks with the grain.
    streak = t.noise(t.vmath("MULTIPLY", log, (3.0, 200.0, 200.0)), scale=1.0, detail=4.0, roughness=0.6)
    streak2 = t.noise(t.vmath("MULTIPLY", log, (18.0, 1400.0, 1400.0)), scale=1.0, detail=2.0)
    fibres = t.mad(t.sub(streak, 0.5), 0.9, t.mul(t.sub(streak2, 0.5), 0.6))

    # Pores: short dark dashes on the face (0.1-0.3 mm by 2-6 mm), dots on the end grain,
    # crowded in the earlywood.
    pore_n = t.noise(t.vmath("MULTIPLY", log, (230.0, 4800.0, 4800.0)), scale=1.0, detail=0.0)
    pore_thresh = t.sub(0.71, t.mul(early, 0.06))
    pores = t.smooth(pore_thresh, t.add(pore_thresh, 0.05), pore_n)

    # Tone: each board its own (about +-15 percent), drifting slowly along it.
    drift = t.noise(t.vmath("MULTIPLY", log, (0.3, 3.0, 3.0)), scale=1.0, detail=2.0, roughness=0.5)
    band = t.noise(t.vmath("MULTIPLY", log, (0.6, 16.0, 16.0)), scale=1.0, detail=3.0, roughness=0.55)
    tone = t.mad(t.sub(drift, 0.5), 1.0, 0.45)
    tone = t.mad(t.sub(band, 0.5), 1.4, tone)
    tone = t.mad(fibres, 0.25, tone)
    tone = t.math("MINIMUM", t.math("MAXIMUM", tone, 0.0), 1.0)
    base = t.ramp(tone, [(0.0, dark), (0.42, mid), (0.75, warm), (1.0, light)])
    cast = t.noise(t.vmath("MULTIPLY", log, (0.25, 1.5, 1.5)), scale=1.0, detail=1.0)
    cast = t.mul(t.smooth(0.5, 0.72, cast), t.mad(s3, 0.35, 0.2))
    base = t.mix_rgb(cast, base, purple)

    streaky = t.noise(t.vmath("MULTIPLY", log, (0.5, 40.0, 40.0)), scale=1.0, detail=3.0, roughness=0.6)
    streaky = t.smooth(0.6, 0.78, streaky)
    board = t.mad(t.sub(s5, 0.5), 0.32, 1.45)   # 1.45 restores what lines, pores and streaks take
    k = t.mul(board, t.sub(1.0, t.mul(ringline, 0.38)))
    k = t.mul(k, t.sub(1.0, t.mul(streaky, 0.4)))
    k = t.mul(k, t.sub(1.0, t.mul(pores, 0.65)))

    curl = None
    if figured:
        curl_phase = t.mad(t.noise(t.vmath("MULTIPLY", log, (2.0, 30.0, 30.0)), scale=1.0, detail=2.0),
                           6.0, t.mul(lx, 2 * math.pi / 0.011))
        curl = t.mul(t.add(t.math("SINE", curl_phase), 1.0), 0.5)
        curl = t.mul(curl, t.smooth(0.4, 0.7, t.noise(t.vmath("MULTIPLY", log, (1.5, 6.0, 6.0)), scale=1.0)))
        k = t.mul(k, t.mad(curl, 0.05, 0.975))

    # End grain drinks more oil: about a quarter darker, and duller.
    nx, _, _ = t.xyz(t.coords("Normal"))
    endgrain = t.smooth(0.6, 0.9, t.math("ABSOLUTE", nx))
    k = t.mul(k, t.sub(1.0, t.mul(endgrain, 0.28)))
    if stain != 1.0:
        k = t.mul(k, stain)
    base = t.mix_rgb(1.0, base, t.vec(k, k, k), blend="MULTIPLY")

    # The sheen carries the figure: dense latewood burnishes, porous earlywood stays duller.
    rough = t.mad(t.sub(streak2, 0.5), 0.1, 0.44)
    rough = t.mad(early, 0.05, rough)
    rough = t.mad(pores, 0.3, rough)
    rough = t.mad(endgrain, 0.2, rough)
    # An oiled surface is open-pored and slightly uneven: at grazing angles its reflection
    # spreads out rather than turning to a mirror of the window.
    facing = t.node("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    rough = t.mad(t.math("POWER", facing, 2.0), 0.3, rough)

    height = t.add(t.mul(pores, -1.0), t.mul(ringline, 0.12))
    height = t.mad(fibres, 0.25, height)
    if curl is not None:
        height = t.mad(curl, 0.35, height)
    normal = t.bump(height, strength=0.2, distance=0.0002)
    coat_normal = t.bump(height, strength=0.05, distance=0.0002)
    # world direction of the board's grain, for a touch of anisotropy along it
    tangent = t.node("ShaderNodeVectorTransform", {"Vector": (1.0, 0.0, 0.0)}, vector_type="VECTOR",
                     convert_from="OBJECT", convert_to="WORLD").outputs[0]
    return base, rough, normal, coat_normal, endgrain, tangent


def build_walnut(m: bpy.types.Material, figured: bool = False) -> None:
    t = fresh(m)
    base, rough, normal, coat_normal, endgrain, tangent = walnut_tree(t, figured=figured)
    bsdf = t.principled(Base_Color=base, Roughness=rough, Normal=normal, Specular_IOR_Level=0.2,
                        Anisotropic=0.25, Tangent=tangent,
                        Coat_Weight=t.mad(endgrain, -0.07, 0.08), Coat_Roughness=0.3,
                        Coat_IOR=1.48, Coat_Normal=coat_normal, Coat_Tint=(0.97, 0.94, 0.88))
    t.output(bsdf.outputs[0])


def build_ebony(m):
    t = fresh(m)
    p = t.coords("Object")
    streak = t.noise(t.vmath("MULTIPLY", p, (8.0, 900.0, 900.0)), scale=1.0, detail=3.0)
    pores = t.smooth(0.7, 0.76, t.noise(t.vmath("MULTIPLY", p, (120.0, 4000.0, 4000.0)), scale=1.0, detail=0.0))
    base = t.ramp(streak, [(0.3, (0.006, 0.005, 0.0045)), (0.7, (0.020, 0.015, 0.012))])
    bsdf = t.principled(Base_Color=base, Roughness=t.add(0.28, t.mul(pores, 0.2)),
                        Normal=t.bump(t.sub(streak, pores), strength=0.15, distance=0.0002),
                        Coat_Weight=0.4, Coat_Roughness=0.2)
    t.output(bsdf.outputs[0])


def _wear(t: Tree, radius=0.0025, gain=14.0):
    """A continuous soft band of worn metal along convex edges, gently varying in width."""
    bevel = t.node("ShaderNodeBevel", {"Radius": radius}, samples=16)
    geo = t.nodes.new("ShaderNodeNewGeometry")
    d = t.vmath("DOT_PRODUCT", bevel.outputs[0], geo.outputs["Normal"])
    width = t.remap(t.noise(t.coords("Object"), scale=18.0, detail=2.0), 0.3, 0.7, 0.6, 1.4)
    edge = t.smooth(0.0, 1.0, t.mul(t.mul(t.sub(1.0, d), gain), width))
    return t.mul(edge, 0.6)


def build_bronze(m, worn: bool = True, darker: float = 1.0):
    t = fresh(m)
    p = t.coords("Object")
    mottle = t.noise(p, scale=90.0, detail=4.0, roughness=0.6)
    patina = t.ramp(mottle, [(0.3, (0.030 * darker, 0.019 * darker, 0.012 * darker)),
                             (0.7, (0.062 * darker, 0.038 * darker, 0.022 * darker))])
    metal = (0.55, 0.33, 0.15)
    rub = _wear(t) if worn else t.value(0.0)
    color = t.mix_rgb(rub, patina, metal)
    hair = t.noise(t.vmath("MULTIPLY", p, (30.0, 30.0, 3000.0)), scale=1.0, detail=2.0)
    rough = t.lerp(t.mad(mottle, 0.12, 0.40), 0.26, rub)
    rough = t.mad(hair, 0.06, rough)
    bsdf = t.principled(Base_Color=color, Metallic=t.lerp(0.85, 1.0, rub), Roughness=rough,
                        Normal=t.bump(t.mad(hair, 0.3, mottle), strength=0.05, distance=0.0003),
                        Coat_Weight=0.0)
    t.output(bsdf.outputs[0])


def build_steel(m):
    t = fresh(m)
    n = t.noise(t.coords("Object"), scale=200.0, detail=3.0)
    bsdf = t.principled(Base_Color=(0.52, 0.53, 0.54), Metallic=1.0, Roughness=t.mad(n, 0.1, 0.3))
    t.output(bsdf.outputs[0])


def build_leather(m):
    t = fresh(m)
    p = t.coords("Object")
    cells = t.voronoi(p, scale=900.0, feature="DISTANCE_TO_EDGE")
    crease = t.sub(1.0, t.smooth(0.0, 0.08, cells))
    tone = t.noise(p, scale=12.0, detail=3.0)
    # deep espresso desk leather, darker than the walnut round it
    base = t.ramp(tone, [(0.3, (0.020, 0.010, 0.0065)), (0.75, (0.034, 0.018, 0.011))])
    base = t.mix_rgb(t.mul(crease, 0.45), base, (0.010, 0.005, 0.0035))
    bsdf = t.principled(Base_Color=base, Roughness=t.mad(crease, 0.15, 0.42), Coat_Weight=0.15,
                        Coat_Roughness=0.35,
                        Normal=t.bump(t.sub(0.0, crease), strength=0.45, distance=0.0003),
                        Specular_IOR_Level=0.15)
    t.output(bsdf.outputs[0])


def build_felt(m):
    t = fresh(m)
    p = t.coords("Object")
    fuzz = t.noise(p, scale=3000.0, detail=4.0)
    tone = t.noise(p, scale=40.0, detail=2.0)
    base = t.ramp(t.mad(fuzz, 0.4, t.mul(tone, 0.6)), [(0.2, (0.028, 0.036, 0.030)), (0.8, (0.050, 0.062, 0.052))])
    bsdf = t.principled(Base_Color=base, Roughness=1.0, Sheen_Weight=1.0, Sheen_Roughness=0.5,
                        Sheen_Tint=(0.5, 0.55, 0.5), Specular_IOR_Level=0.2,
                        Normal=t.bump(fuzz, strength=0.4, distance=0.0004))
    t.output(bsdf.outputs[0])


def build_glass(m, roughness=0.17, tint=(0.985, 0.99, 0.987), reflect=1.15):
    """A flat plate: rays pass straight through; `reflect` scales its Fresnel reflection.

    Display cover glass is anti-reflection treated and etched: a faint, soft reflection.
    """
    t = fresh(m)
    clear = t.node("ShaderNodeBsdfTransparent", {"Color": tint})
    gloss = t.node("ShaderNodeBsdfGlossy", {"Roughness": roughness, "Color": (1.0, 1.0, 1.0)},
                   distribution="GGX")
    fres = t.node("ShaderNodeFresnel", {"IOR": 1.52})
    f = t.math("MINIMUM", t.mul(fres.outputs[0], reflect), 1.0)
    # Rays leaving through the far face are not bent here, so only the near face reflects.
    geo = t.nodes.new("ShaderNodeNewGeometry")
    f = t.mul(f, t.sub(1.0, geo.outputs["Backfacing"]))
    t.output(t.mix_shader(f, clear.outputs[0], gloss.outputs[0]))


def build_espresso(m, coat=0.2):
    """Espresso-stained hardwood: nearly uniform, a whisper of grain."""
    t = fresh(m)
    p = t.coords("Object")
    streak = t.noise(t.vmath("MULTIPLY", p, (3.0, 250.0, 250.0)), scale=1.0, detail=3.0)
    drift = t.noise(t.vmath("MULTIPLY", p, (0.5, 4.0, 4.0)), scale=1.0, detail=2.0)
    base = t.ramp(t.mad(streak, 0.5, t.mul(drift, 0.5)),
                  [(0.25, (0.0125, 0.0080, 0.0060)), (0.75, (0.0175, 0.0110, 0.0080))])
    facing = t.node("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    rough = t.mad(t.math("POWER", facing, 2.0), 0.35, t.mad(streak, 0.08, 0.5))
    bsdf = t.principled(Base_Color=base, Roughness=rough, Coat_Weight=coat, Specular_IOR_Level=0.15,
                        Coat_Roughness=0.3, Normal=t.bump(streak, strength=0.05, distance=0.0003))
    t.output(bsdf.outputs[0])


def build_plain(m, color, roughness=0.5, metallic=0.0, coat=0.0, bump=0.0, bump_scale=800.0):
    t = fresh(m)
    normal = None
    if bump:
        normal = t.bump(t.noise(t.coords("Object"), scale=bump_scale, detail=3.0),
                        strength=bump, distance=0.0002)
    bsdf = t.principled(Base_Color=color, Roughness=roughness, Metallic=metallic,
                        Coat_Weight=coat, Coat_Roughness=0.15, Normal=normal)
    t.output(bsdf.outputs[0])


def build_chair_wood(m):
    build_espresso(m, coat=0.0)


def build_chair_fabric(m):
    """Light beige upholstery: a fine slubbed weave, read through its texture rather than a pattern."""
    t = fresh(m)
    p = t.coords("Object")
    warp = t.noise(t.vmath("MULTIPLY", p, (2200.0, 260.0, 2200.0)), scale=1.0, detail=2.0)
    weft = t.noise(t.vmath("MULTIPLY", p, (260.0, 2200.0, 2200.0)), scale=1.0, detail=2.0)
    weave = t.mul(t.add(warp, weft), 0.5)
    slub = t.noise(t.vmath("MULTIPLY", p, (300.0, 25.0, 300.0)), scale=1.0, detail=2.0)
    base = t.ramp(t.mad(weave, 0.6, t.mul(slub, 0.4)),
                  [(0.25, (0.30, 0.25, 0.185)), (0.75, (0.38, 0.32, 0.245))])
    bsdf = t.principled(Base_Color=base, Roughness=0.92, Sheen_Weight=0.5, Sheen_Roughness=0.5,
                        Specular_IOR_Level=0.3, Normal=t.bump(weave, strength=0.25, distance=0.0004))
    t.output(bsdf.outputs[0])


def build_floor(m, width=0.18, length=1.5):
    """Light gray-taupe planks along X, about 180 mm wide, ends staggered, eased edges."""
    t = fresh(m)
    p = t.coords("Object")
    px, py, pz = t.xyz(p)
    row = t.math("FLOOR", t.mul(py, 1.0 / width))
    fy = _fract(t, t.mul(py, 1.0 / width))
    wn = t.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    t.set(wn.inputs["W"], row)
    shift = t.mul(wn.outputs["Value"], length)
    xs = t.add(px, shift)
    col = t.math("FLOOR", t.mul(xs, 1.0 / length))
    fx = _fract(t, t.mul(xs, 1.0 / length))
    wn2 = t.node("ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    t.set(wn2.inputs["Vector"], t.vec(row, col, 0.0))
    pid = wn2.outputs["Value"]
    ey = t.mul(t.math("MINIMUM", fy, t.sub(1.0, fy)), width)
    ex = t.mul(t.math("MINIMUM", fx, t.sub(1.0, fx)), length)
    e = t.math("MINIMUM", ex, ey)
    bevel = t.smooth(0.0, 0.0018, e)
    # grain inside each plank
    gp = t.vmath("ADD", p, t.vec(t.mul(pid, 17.0), t.mul(pid, 3.1), 0.0))
    streak = t.noise(t.vmath("MULTIPLY", gp, (3.0, 180.0, 180.0)), scale=1.0, detail=4.0, roughness=0.6)
    rings = t.noise(t.vmath("MULTIPLY", gp, (1.0, 25.0, 25.0)), scale=1.0, detail=3.0, distortion=1.5)
    ringl = t.smooth(0.55, 0.6, _fract(t, t.mul(rings, 9.0)))
    tone = t.add(t.mad(pid, 0.5, 0.25), t.mul(t.sub(streak, 0.5), 0.6))
    base = t.ramp(tone, [(0.0, (0.21, 0.185, 0.16)), (0.5, (0.30, 0.27, 0.235)), (1.0, (0.38, 0.35, 0.31))])
    dk = t.sub(1.0, t.mul(ringl, 0.12))
    dk = t.mul(dk, t.mad(bevel, 0.55, 0.45))
    base = t.mix_rgb(1.0, base, t.vec(dk, dk, dk), blend="MULTIPLY")
    height = t.add(t.mul(bevel, 1.0), t.mul(streak, 0.03))
    bsdf = t.principled(Base_Color=base, Roughness=t.mad(streak, 0.1, 0.42),
                        Normal=t.bump(height, strength=0.6, distance=0.0008),
                        Coat_Weight=0.15, Coat_Roughness=0.35)
    t.output(bsdf.outputs[0])


def build_bulb(m):
    t = fresh(m)
    gain = t.value(4.0, "gt_gain")
    em = t.node("ShaderNodeEmission", {"Color": (1.0, 0.56, 0.22)})
    t.set(em.inputs["Strength"], gain)
    t.output(em.outputs[0])


# ---- screens -----------------------------------------------------------------------------------

def _screen_object(name):
    for ob in bpy.data.objects:
        if ob.type == "MESH" and any(s.material and s.material.name == name for s in ob.material_slots):
            return ob
    return None


def _placeholder(name, w, h, hue=0):
    """A generated stand-in for a game screen that is not there yet: a calm board and a grid."""
    import numpy as np

    img = bpy.data.images.get(name + "_placeholder")
    if img is not None:
        return img
    img = bpy.data.images.new(name + "_placeholder", w, h, alpha=False)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    bg = np.stack([0.015 + 0.02 * v, 0.05 + 0.05 * v, 0.045 + 0.03 * u], -1)
    cell = (np.abs(((u * 12) % 1) - 0.5) > 0.48) | (np.abs(((v * 12 * h / w * (w / h)) % 1) - 0.5) > 0.48)
    bg[cell] = [0.25, 0.32, 0.28]
    cx, cy = 0.5, 0.5
    r = np.hypot((u - cx) * w / h, v - cy)
    card = (np.abs(u - 0.5) < 0.12) & (np.abs(v - 0.5) < 0.3)
    bg[card] = [0.85, 0.82, 0.74]
    bg[(r > 0.33) & (r < 0.34)] = [0.8, 0.55, 0.2]
    rgba = np.concatenate([bg, np.ones((h, w, 1), np.float32)], -1)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def _screen_image(name: str, game: str | None):
    if game is None:
        return None
    root = runtime.ROOT / "screens" / "png" / game
    if name == "screen_center":
        candidates = [root / "center.png"]
        size = (1920, 1080)
    else:
        seat = name.rsplit("_", 1)[1]
        ob = _screen_object(name)
        slate = False
        if ob is not None:
            d = sorted(ob.dimensions)[-2:]
            slate = d[1] / max(d[0], 1e-6) < 2.5
        names = [f"slate-{seat}.png", f"bar-{seat}.png"] if slate else [f"bar-{seat}.png", f"slate-{seat}.png"]
        candidates = [root / n for n in names]
        size = (1920, 1080) if slate else (1920, 550)
    for path in candidates:
        if path.exists():
            img = bpy.data.images.load(str(path), check_existing=True)
            img.colorspace_settings.name = "sRGB"
            return img
    return _placeholder(name, *size)


def build_screen(m, game, privacy: bool):
    """An OLED panel under cover glass. Seat screens add a louvre film: dark beyond ~30 degrees."""
    t = fresh(m)
    # the panel under the cover glass: its own surface reflects almost nothing (the glass does that)
    black = t.principled(Base_Color=(0.002, 0.002, 0.0022), Roughness=0.4, Specular_IOR_Level=0.03)
    img = _screen_image(m.name, game)
    if img is None:
        t.output(black.outputs[0])
        return
    tex = t.node("ShaderNodeTexImage", interpolation="Cubic")
    tex.image = img
    uv = t.coords("UV")
    t.set(tex.inputs["Vector"], uv)
    gain = t.value(1.0, "gt_gain")
    strength = gain
    if privacy:
        ob = _screen_object(m.name)
        tan = t.node("ShaderNodeTangent", direction_type="UV_MAP")
        if ob is not None and ob.data.uv_layers:
            tan.uv_map = ob.data.uv_layers[0].name
        geo = t.nodes.new("ShaderNodeNewGeometry")
        incoming = geo.outputs["Incoming"]
        side = t.vmath("DOT_PRODUCT", incoming, tan.outputs[0])
        front = t.vmath("DOT_PRODUCT", incoming, geo.outputs["Normal"])
        angle = t.math("ABSOLUTE", t.math("ARCTAN2", side, t.math("MAXIMUM", front, 1e-4)))
        louvre = t.sub(1.0, t.smooth(math.radians(22), math.radians(33), angle))
        strength = t.mul(gain, louvre)
    em = t.node("ShaderNodeEmission")
    t.set(em.inputs["Color"], tex.outputs["Color"])
    t.set(em.inputs["Strength"], strength)
    t.output(t.add_shader(em.outputs[0], black.outputs[0]))


def srgb(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def build_clear(m, color=(1.0, 1.0, 1.0), ior=1.5, roughness=0.0):
    """Glassware and liquids: real thickness, real refraction."""
    t = fresh(m)
    bsdf = t.principled(Base_Color=color, Transmission_Weight=1.0, IOR=ior, Roughness=roughness,
                        Specular_IOR_Level=0.5)
    t.output(bsdf.outputs[0])


def build_fabric(m, color, pitch=0.0018, sheen=0.6, rough=0.9, fuzz=0.3):
    t = fresh(m)
    p = t.coords("Object")
    px, py, pz = t.xyz(p)
    k = 2 * math.pi / pitch
    wa = t.math("SINE", t.mul(t.add(px, pz), k))
    wb = t.math("SINE", t.mul(t.add(py, pz), k))
    weave = t.mul(t.add(t.mul(wa, wb), 1.0), 0.5)
    slub = t.noise(p, scale=60.0, detail=3.0)
    lin = srgb(color)
    dark = tuple(c * 0.7 for c in lin)
    base = t.ramp(t.mad(weave, 0.5, t.mul(slub, 0.5)), [(0.2, dark), (0.8, lin)])
    bsdf = t.principled(Base_Color=base, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.5,
                        Specular_IOR_Level=0.3, Normal=t.bump(weave, strength=fuzz, distance=0.0004))
    t.output(bsdf.outputs[0])


def build_shade(m, color):
    """Linen lit from inside: a diffuse face and light passing through."""
    t = fresh(m)
    lin = srgb(color)
    weave = t.noise(t.coords("Object"), scale=1500.0, detail=2.0)
    diff = t.node("ShaderNodeBsdfDiffuse", {"Color": lin})
    trans = t.node("ShaderNodeBsdfTranslucent", {"Color": tuple(c * 0.9 for c in (1.0, 0.82, 0.6))})
    t.set(trans.inputs["Normal"], t.bump(weave, strength=0.2, distance=0.0003))
    t.output(t.mix_shader(0.55, diff.outputs[0], trans.outputs[0]))


def build_sheer(m, color):
    """A sheer curtain: mostly light passing through, a soft woven face."""
    t = fresh(m)
    lin = srgb(color)
    weave = t.noise(t.coords("Object"), scale=2500.0, detail=2.0)
    diff = t.node("ShaderNodeBsdfDiffuse", {"Color": lin})
    trans = t.node("ShaderNodeBsdfTranslucent", {"Color": lin})
    clear = t.node("ShaderNodeBsdfTransparent", {"Color": (1.0, 1.0, 1.0)})
    cloth = t.mix_shader(0.5, diff.outputs[0], trans.outputs[0])
    t.output(t.mix_shader(t.mad(weave, 0.2, 0.35), cloth, clear.outputs[0]))


def build_sky(m):
    t = fresh(m)
    gain = t.value(1.0, "gt_gain")
    p = t.coords("Generated")
    _, _, gz = t.xyz(p)
    col = t.ramp(gz, [(0.0, (0.80, 0.84, 0.88)), (1.0, (0.55, 0.66, 0.85))])
    em = t.node("ShaderNodeEmission")
    t.set(em.inputs["Color"], col)
    t.set(em.inputs["Strength"], gain)
    t.output(em.outputs[0])


def build_speckle(m, color, roughness=0.3, coat=0.3, scale=400.0, amount=0.15):
    """Stone, concrete, cork: a fine speckle over a soft mottle."""
    t = fresh(m)
    p = t.coords("Object")
    fine = t.noise(p, scale=scale, detail=4.0)
    mottle = t.noise(p, scale=scale / 40, detail=3.0)
    lin = srgb(color)
    lo = tuple(c * (1 - amount) for c in lin)
    hi = tuple(min(c * (1 + amount), 1.0) for c in lin)
    base = t.ramp(t.mad(fine, 0.6, t.mul(mottle, 0.4)), [(0.3, lo), (0.7, hi)])
    bsdf = t.principled(Base_Color=base, Roughness=t.mad(fine, 0.1, roughness), Coat_Weight=coat,
                        Coat_Roughness=0.2, Normal=t.bump(fine, strength=0.1, distance=0.0003))
    t.output(bsdf.outputs[0])


def build_snack(m, color, roughness=0.6, coat=0.0):
    """Nuts and pretzels: each piece its own tone (face attribute gt_tone), a fine speckle."""
    t = fresh(m)
    tone = t.node("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="gt_tone").outputs["Fac"]
    fine = t.noise(t.coords("Object"), scale=2000.0, detail=3.0)
    lin = srgb(color)
    base = t.ramp(t.mad(tone, 0.8, t.mul(fine, 0.2)),
                  [(0.0, tuple(c * 0.62 for c in lin)), (0.5, lin), (1.0, tuple(min(c * 1.3, 1.0) for c in lin))])
    bsdf = t.principled(Base_Color=base, Roughness=t.mad(fine, 0.1, roughness), Coat_Weight=coat,
                        Coat_Roughness=0.3, Subsurface_Weight=0.15, Subsurface_Radius=(0.002, 0.001, 0.0006),
                        Normal=t.bump(fine, strength=0.2, distance=0.0002))
    t.output(bsdf.outputs[0])


def build_leafy(m, color, translucency=0.35):
    t = fresh(m)
    p = t.coords("Object")
    n = t.noise(p, scale=12.0, detail=4.0)
    lin = srgb(color)
    base = t.ramp(n, [(0.3, tuple(c * 0.6 for c in lin)), (0.7, tuple(c * 1.3 for c in lin))])
    bsdf = t.principled(Base_Color=base, Roughness=0.6, Specular_IOR_Level=0.4)
    tr = t.node("ShaderNodeBsdfTranslucent")
    t.set(tr.inputs["Color"], base)
    t.output(t.mix_shader(translucency, bsdf.outputs[0], tr.outputs[0]))


def build_stained_wood(m, palette, coat=0.4, stain=1.0):
    t = fresh(m)
    base, rough, normal, coat_normal, endgrain, _ = walnut_tree(t, palette=palette, stain=stain)
    bsdf = t.principled(Base_Color=base, Roughness=t.add(rough, 0.03), Normal=normal,
                        Coat_Weight=coat, Coat_Roughness=0.25, Coat_Normal=coat_normal)
    t.output(bsdf.outputs[0])


ESPRESSO = ((0.030, 0.017, 0.011), (0.014, 0.008, 0.0055), (0.006, 0.0038, 0.003), (0.012, 0.008, 0.008))

# ---- the list ----------------------------------------------------------------------------------

BUILDERS = {
    "walnut": lambda m: build_walnut(m),
    "walnut_figured": lambda m: build_walnut(m, figured=True),
    "ebony": build_ebony,
    "bronze": build_bronze,
    "steel": build_steel,
    "leather": build_leather,
    "felt": build_felt,
    "glass_cover": lambda m: build_glass(m, roughness=0.13, reflect=0.9),   # etched AR glass: ~3.5 %
    "leather_tooling": lambda m: build_plain(m, (0.42, 0.30, 0.12), roughness=0.5, metallic=1.0, bump=0.1,
                                             bump_scale=1500.0),
    "frit_black": lambda m: build_plain(m, (0.006, 0.006, 0.006), roughness=0.35, coat=0.0),
    "housing_black": lambda m: build_plain(m, (0.012, 0.012, 0.013), roughness=0.5, bump=0.05),
    "chair_wood": build_chair_wood,
    "chair_fabric": build_chair_fabric,
    "floor_plank": build_floor,
    "wall_paint": lambda m: build_plain(m, (0.34, 0.32, 0.29), roughness=0.72, bump=0.08, bump_scale=300.0),
    "trim_paint": lambda m: build_plain(m, (0.72, 0.72, 0.70), roughness=0.42, bump=0.03, bump_scale=300.0),
    "ceiling_paint": lambda m: build_plain(m, (0.75, 0.75, 0.73), roughness=0.92),
    "window_glass": lambda m: build_glass(m, roughness=0.0, tint=(0.96, 0.975, 0.97)),
    "metal_dark": lambda m: build_speckle(m, (0.055, 0.053, 0.05), roughness=0.62, coat=0.0, scale=400.0,
                                          amount=0.3),
    "fruit_pear": lambda m: build_speckle(m, mat.NAMES["fruit_pear"], roughness=0.35, coat=0.3, scale=900.0, amount=0.25),
    "snack_nuts": lambda m: build_snack(m, mat.NAMES["snack_nuts"], roughness=0.55),
    "snack_cashew": lambda m: build_snack(m, mat.NAMES["snack_cashew"], roughness=0.6),
    "snack_almond": lambda m: build_snack(m, mat.NAMES["snack_almond"], roughness=0.65),
    "snack_pretzel": lambda m: build_snack(m, mat.NAMES["snack_pretzel"], roughness=0.35, coat=0.4),
    "paper": lambda m: build_plain(m, srgb(mat.NAMES["paper"]), roughness=0.85, bump=0.03, bump_scale=2000.0),
    "bulb": build_bulb,
    "chandelier_bronze": lambda m: build_bronze(m, worn=False, darker=0.75),
    "lamp_shade": lambda m: build_shade(m, mat.NAMES["lamp_shade"]),
    "candle_sleeve": lambda m: build_shade(m, mat.NAMES["candle_sleeve"]),
    "cabinet_espresso": lambda m: build_espresso(m, coat=0.3),
    "counter_stone": lambda m: build_speckle(m, mat.NAMES["counter_stone"], roughness=0.18, coat=0.5, scale=900.0),
    "appliance_steel": lambda m: build_plain(m, (0.55, 0.55, 0.54), roughness=0.28, metallic=1.0, bump=0.02),
    "sofa_fabric": lambda m: build_fabric(m, mat.NAMES["sofa_fabric"], pitch=0.0025),
    "rug_wool": lambda m: build_fabric(m, mat.NAMES["rug_wool"], pitch=0.004, sheen=1.0, rough=1.0, fuzz=0.6),
    "napkin_linen": lambda m: build_fabric(m, mat.NAMES["napkin_linen"], pitch=0.0012),
    "exterior_concrete": lambda m: build_speckle(m, mat.NAMES["exterior_concrete"], roughness=0.8, coat=0.0, scale=300.0, amount=0.25),
    "coaster_cork": lambda m: build_speckle(m, mat.NAMES["coaster_cork"], roughness=0.85, coat=0.0, scale=1500.0, amount=0.35),
    "exterior_grass": lambda m: build_leafy(m, mat.NAMES["exterior_grass"], 0.2),
    "exterior_foliage": lambda m: build_leafy(m, mat.NAMES["exterior_foliage"], 0.35),
    "exterior_fence": lambda m: build_stained_wood(m, tuple(tuple(c * k for c in srgb(mat.NAMES["exterior_fence"])) for k in (1.3, 1.0, 0.6, 0.9)), coat=0.0),
    "exterior_foliage_light": lambda m: build_leafy(m, mat.NAMES["exterior_foliage_light"], 0.45),
    "exterior_foliage_dark": lambda m: build_leafy(m, mat.NAMES["exterior_foliage_dark"], 0.35),
    "exterior_grass_dry": lambda m: build_leafy(m, mat.NAMES["exterior_grass_dry"], 0.25),
    "curtain_sheer": lambda m: build_sheer(m, mat.NAMES["curtain_sheer"]),
    "blind_vane": lambda m: build_fabric(m, mat.NAMES["blind_vane"], pitch=0.0015, sheen=0.2, rough=0.8, fuzz=0.1),
    "sky": build_sky,
    "studio_backdrop": lambda m: build_plain(m, (0.055, 0.053, 0.051), roughness=0.9),
    "ceramic_white": lambda m: build_plain(m, srgb(mat.NAMES["ceramic_white"]), roughness=0.15, coat=0.6),
    "ceramic_glaze": lambda m: build_speckle(m, mat.NAMES["ceramic_glaze"], roughness=0.2, coat=0.8, scale=600.0, amount=0.25),
    "cutlery_steel": lambda m: build_plain(m, (0.80, 0.80, 0.79), roughness=0.05, metallic=1.0),
    "glass_clear": lambda m: build_clear(m),
    "wine_red": lambda m: build_clear(m, color=(0.30, 0.012, 0.03), ior=1.34),
    "water": lambda m: build_clear(m, ior=1.33),
    "drink_amber": lambda m: build_clear(m, color=(0.75, 0.30, 0.05), ior=1.34),
}


# A photographer's polarizer: 0 leaves reflections alone, 0.5 halves the sheen of every
# non-metal surface. Set before `build` (render.py does it per shot).
POLARIZER = 0.0
UNPOLARIZED = {"glass_cover", "window_glass", "glass_clear", "wine_red", "water", "drink_amber",
               "bulb", "sky", "lamp_shade", "candle_sleeve", "curtain_sheer"}


def apply_polarizer(m: bpy.types.Material, amount: float) -> None:
    """Scale the specular and coat of each non-metal Principled BSDF in `m` by 1 - amount."""
    nt = m.node_tree
    k = 1.0 - amount
    for n in list(nt.nodes):
        if n.type != "BSDF_PRINCIPLED":
            continue
        metal = n.inputs["Metallic"]
        if metal.links or metal.default_value > 0.0:
            if amount > 0.9:
                # a full polarizer by a bright window: keep flush bronze lines quiet
                base = n.inputs["Base Color"]
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 1.0
                if base.links:
                    nt.links.new(base.links[0].from_socket, mix.inputs[6])
                else:
                    mix.inputs[6].default_value = base.default_value
                mix.inputs[7].default_value = (0.45, 0.45, 0.45, 1.0)
                nt.links.new(mix.outputs[2], base)
            continue
        if n.inputs["Transmission Weight"].default_value > 0.0:
            continue
        for name in ("Specular IOR Level", "Coat Weight"):
            sock = n.inputs[name]
            if sock.links:
                mul = nt.nodes.new("ShaderNodeMath")
                mul.operation = "MULTIPLY"
                nt.links.new(sock.links[0].from_socket, mul.inputs[0])
                mul.inputs[1].default_value = k
                nt.links.new(mul.outputs[0], sock)
            else:
                sock.default_value *= k


def build(game: str | None = "pitch") -> list[str]:
    """Fill in every material in mat.NAMES that exists in the scene. Returns their names."""
    built = []
    for name in mat.NAMES:
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        if name == "screen_center":
            build_screen(m, game, privacy=False)
        elif name.startswith("screen_seat_"):
            build_screen(m, game, privacy=True)
        elif name in BUILDERS:
            BUILDERS[name](m)
        else:
            build_plain(m, srgb(mat.NAMES[name]), roughness=0.55)
        if POLARIZER and name not in UNPOLARIZED and not name.startswith("screen_"):
            apply_polarizer(m, POLARIZER)
        built.append(name)
    return built
