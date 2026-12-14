# How the pictures are built

One Blender scene, built in Python from [`spec/table.json`](../spec/table.json), is the source of
every render and of the models the web explorer loads. Several people work on it at once; this
page is what they agree on.

## Running Blender

Blender runs on a Modal GPU, never on this Mac.

```sh
tools/blender run <job>:<function> [--arg key=value ...] [--include 'glob' ...] [--out DIR]
```

- A job is a function in `model/gametable/jobs/<job>.py`. Its keyword arguments come from `--arg`
  (values are read as JSON when they parse). Whatever it writes under `out/` comes back into
  `--out` (default `out/`, which Git ignores).
- `model/**/*.py` and `spec/*.json` always travel with the call. Name anything else the job
  reads with `--include`, such as `'screens/png/**/*.png'`.
- The job's printed output and any traceback come back on stderr. A first call after a quiet
  spell takes about a minute to start; later ones start in seconds.
- `tools/blender run hello:main` is the smoke test.
- Several calls can run at once (up to six containers). Keep test renders small
  (960 × 540, 64 samples) and save 4K for finals.

## Who owns which files

| Path | Holds |
| --- | --- |
| `spec/table.json` | Every dimension. Ask the lead before changing a number another part depends on. |
| `model/gametable/scene.py`, `mat.py`, `runtime.py` | The shared entry point, material names, and helpers |
| `model/gametable/geometry/` | The table: structure, both centers and the leaf caddy, all three seat screens, their motion |
| `model/gametable/look/` | Materials, lights, render settings, cameras and the shot list |
| `model/gametable/stage/` | The room, chairs and props |
| `model/gametable/jobs/` | `render.py` (look), `export.py` (geometry), and one file per person for experiments |
| `web/screens/`, `screens/` | The four games' screens as canvas code, and their exported PNGs in `screens/png/` |
| `web/renders/` | Finished pictures (look) |
| `web/` (everything else) | The explorer |
| `docs/`, `sims/` | Studies and the checks behind them |

Stay inside your own paths. Do not commit; the lead commits.

## The scene

```python
from gametable import scene
scene.build(center="leaf", seat="fold", center_t=1.0, seat_t=1.0,
            game="pitch", stage="room", light="evening", chairs=True)
```

| Argument | Values |
| --- | --- |
| `center` | `"leaf"`, `"turn"` |
| `seat` | `"fold"`, `"rise"`, `"slide"` |
| `center_t` | 0 covered for dinner … 1 uncovered for a game |
| `seat_t` | 0 stowed … 1 out |
| `game` | `"pitch"`, `"conquest"`, `"tycoon"`, `"words"`, or `None` for dark screens |
| `stage` | `"room"`, `"studio"`, or `None` for the table alone |
| `light` | `"day"`, `"evening"`, `"studio"` |
| `chairs` | whether the six chairs are there |

`scene.build` calls, in order: `geometry.build(spec, center, seat)`, `geometry.pose(center_t,
seat_t)`, `stage.build(spec, stage, chairs, center, center_t)`, `look.materials.build(game)`,
`look.lighting.build(light, stage)`. Each of those lives in its owner's package and can assume
the ones before it have run.

## Units and placement

- Blender units are metres; the spec is millimetres. Multiply by `runtime.MM`.
- Origin on the floor under the table's center, +X along the length, +Y across the width, +Z up.
- Collections: `table`, `stage`, `rig` (lights and cameras), `hidden` (steel frame, electronics;
  excluded from renders unless a shot asks for them).

## Materials

Geometry never builds a shader. It asks for a material by name with `mat.get(name)` and
assigns it; `look.materials.build()` later fills in the node tree of every material that
exists. `mat.NAMES` is the list. Add a name there when you need a new one.

**Wood.** The walnut shader is a solid 3D texture in object space, so end grain and face grain
agree. For that to work, every wooden object is modelled with **its grain along its own local
+X axis**, its width along local Y and its thickness along local Z, and is then rotated into
place. Scale is applied (1, 1, 1). Each wooden object carries a custom property `gt_seed`, a
random float in 0…1 fixed by the object's name, which the shader uses to give every board its
own place in the log and its own tone. Boards glued side by side in one member are separate
objects with separate seeds, so the glue lines read as they do in real furniture.

**Edges.** Nothing has a razor edge. Every visible edge carries at least a 0.6 mm bevel with
two segments, and far more where the spec says so. Highlights on edges are most of what makes
a render read as real.

**Screens.** The lit area of each display is its own object with its own material:

| Object and material | Lit area (mm) | Image |
| --- | --- | --- |
| `screen_center` | 1209.6 × 680.4 | `screens/png/<game>/center.png`, 3840 × 2160 |
| `screen_seat_0` … `screen_seat_5` (bar) | 341.9 × 97.9 | `screens/png/<game>/bar-<seat>.png`, 1920 × 550 |
| `screen_seat_0` … `screen_seat_5` (slate) | 294.4 × 165.6 | `screens/png/<game>/slate-<seat>.png`, 1920 × 1080 |

UVs run 0…1 across the lit area. On the center screen U runs along +X and V along +Y, so the
image's top is the north (+Y) side. On a seat screen the image is upright as its own player
reads it. The cover glass, the black border under it and the housing are separate objects.

## Names

Objects are named for what they are, in lower snake case, with the seat number last where
there is one: `stile_south_a`, `end_rail_east_b`, `leg_ne`, `sabot_ne`, `apron_south`,
`leaf_1`, `turn_slab`, `fold_lid_3`, `rise_cap_3`, `slide_front_3`. Each also carries the
custom properties `gt_part` (the name without the number) and, for seat parts, `gt_seat`.

## Motion

Every part that moves is keyframed on one of two NLA tracks, named exactly `center` and
`seat`, over frames 0 to 100 (0 = dinner or stowed, 100 = game or out). `geometry.pose(center_t,
seat_t)` samples both and leaves the scene in that pose for a still render. The web export
writes the two tracks as two glTF animations with those names, and the explorer scrubs them.
Parts that move together are parented, so a child inherits its parent's motion.

## Web export

`tools/blender run export:main` writes, for each of the six combinations,
`web/models/<center>-<seat>.glb`: the `table` collection only, in the stowed pose, Y-up, with
the two animations, and with image-textured materials baked from the Cycles ones
(`web/models/tex/`, shared by all six). The room, lights and cameras are not exported; the
explorer has its own.

## Renders

Finished pictures go in `web/renders/`, where the site and the README both show them, as JPEG at quality 92, 3840 px wide, named
`NN-what-it-shows.jpg`. Work in progress stays under `out/`.
