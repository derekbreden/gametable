# gametable

An heirloom digital gaming table. **Start with [`BRIEF.md`](BRIEF.md)**, Derek's words, then
[`docs/design.md`](docs/design.md), the table those words became.

## What counts

What Derek sees is the measure of the work: the renders in [`web/renders/`](web/renders/) and the
explorer in [`web/`](web/). A picture that does not look like a real photograph of real
furniture is not finished, whatever else is true of it. Look at what you made, at full size and
as a thumbnail, before you call it done.

## Layout

| Path | Holds |
| --- | --- |
| [`spec/table.json`](spec/table.json) | Every dimension, in millimeters. The single source. |
| [`docs/design.md`](docs/design.md) | The table, its two centers and three seat screens, and the reasons |
| [`docs/build.md`](docs/build.md) | How the scene is built, who owns which files, names, materials, motion |
| `model/gametable/` | The Blender scene in Python |
| `tools/blender` | Runs a Blender job on a Modal GPU |
| `web/` | The explorer, served as the site, and the finished pictures in `web/renders/` |
| `screens/` | The four games' screens |
| `docs/`, `sims/` | Studies and the checks behind them |

## Working here

- Work on `main`. Several agents share this checkout: stay inside the paths
  [`docs/build.md`](docs/build.md) gives you, and leave committing to the session that started
  you.
- Blender runs on Modal through `tools/blender`, never on this Mac, which has 8 GB of memory.
  For the same reason run one headless browser at a time and close it when you are done.
- Before you report back, stop everything you started: servers, browsers, waiting loops.
- This repository is public. No home address, family names or other private details.
- The three "-like" games are original designs in a genre. Do not copy another game's board,
  names, art or wording.
- Describe the current state in documents; Git keeps the history.
