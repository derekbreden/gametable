"""Run this repository's Blender jobs (bpy 5.1.2, Cycles OptiX) on Modal L40S GPUs.

A job is a Python function in `model/gametable/jobs/`. It builds a scene with `bpy`, and every
file it writes under `out/` comes back to this machine.

    tools/blender run hello:main --out out/hello
    tools/blender run render:main --arg shot=hero --arg samples=256 --include 'screens/out/**/*.png'
    tools/blender deploy
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import zlib
from pathlib import Path
from typing import Any

import modal

APP_NAME = "gametable-blender"
CLASS_NAME = "Blender"
BLENDER_VERSION = "5.1.2"
GPU = os.environ.get("GAMETABLE_MODAL_GPU", "L40S")
VOLUME_NAME = "gametable-blobs"
BLOB_DIR = "/blobs"
INLINE_LIMIT = 200_000
_HERE = Path(__file__).resolve()
REPO = _HERE.parents[2] if len(_HERE.parents) > 2 else _HERE.parent  # the container holds this file alone
ALWAYS_INCLUDE = ("model/**/*.py", "spec/*.json")

app = modal.App(APP_NAME)
blobs = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.13")
    .apt_install(
        "libxrender1", "libxi6", "libx11-6", "libxfixes3", "libsm6", "libgl1", "libxkbcommon0",
        "libxxf86vm1", "libxcursor1", "libxinerama1", "libxrandr2", "libglu1-mesa", "libgomp1",
        "fontconfig",
    )
    .uv_pip_install(f"bpy=={BLENDER_VERSION}")
)


def _gpu_backend(scene) -> str:
    import bpy

    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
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
    return "CPU"


@app.cls(
    image=image,
    gpu=GPU,
    volumes={BLOB_DIR: blobs},
    scaledown_window=40,
    enable_memory_snapshot=True,
    experimental_options={"enable_gpu_snapshot": True},
    timeout=3000,
    max_containers=6,
)
class Blender:
    @modal.enter(snap=True)
    def warm(self) -> None:
        """Compile the OptiX kernels once, so a restored container renders at once."""
        import bpy

        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        backend = _gpu_backend(scene)
        if backend == "CPU":
            raise RuntimeError("no NVIDIA Cycles backend on this container")
        mesh = bpy.data.meshes.new("warm")
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        scene.collection.objects.link(bpy.data.objects.new("warm", mesh))
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.location = (0.3, 0.3, 2.0)
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.cycles.samples = 1
        scene.cycles.use_denoising = True
        scene.render.resolution_x = scene.render.resolution_y = 16
        scene.render.filepath = "/tmp/warm.png"
        bpy.ops.render.render(write_still=True)

    @modal.method()
    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        import contextlib
        import importlib
        import io
        import tempfile
        import traceback

        import bpy

        started = time.monotonic()
        blobs.reload()
        log = io.StringIO()
        outputs: dict[str, bytes] = {}
        error = None
        with tempfile.TemporaryDirectory(prefix="gametable-") as work:
            root = Path(work)
            for rel, data in payload["inline"].items():
                dest = root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(zlib.decompress(data))
            for rel, digest in payload["blobs"].items():
                dest = root / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.symlink(f"{BLOB_DIR}/{digest}", dest)
            (root / "out").mkdir(exist_ok=True)

            for name in [m for m in sys.modules if m == "gametable" or m.startswith("gametable.")]:
                del sys.modules[name]
            model_dir = str(root / "model")
            sys.path[:] = [p for p in sys.path if not p.endswith("/model")]
            sys.path.insert(0, model_dir)
            importlib.invalidate_caches()

            previous = os.getcwd()
            os.chdir(root)
            try:
                bpy.ops.wm.read_factory_settings(use_empty=True)
                module_name, _, function_name = payload["entry"].partition(":")
                with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                    module = importlib.import_module(f"gametable.jobs.{module_name}")
                    result = getattr(module, function_name or "main")(**payload["args"])
            except BaseException:  # noqa: BLE001 - the caller needs the traceback, whatever it was
                result = None
                error = traceback.format_exc()
            finally:
                os.chdir(previous)
            for path in sorted((root / "out").rglob("*")):
                if path.is_file():
                    outputs[str(path.relative_to(root / "out"))] = path.read_bytes()
        return {
            "result": result,
            "error": error,
            "log": log.getvalue()[-60_000:],
            "outputs": outputs,
            "seconds": round(time.monotonic() - started, 2),
        }


def _collect(patterns: list[str]) -> dict[str, Path]:
    files: dict[str, Path] = {}
    for pattern in patterns:
        for path in sorted(REPO.glob(pattern)):
            if path.is_file() and "__pycache__" not in path.parts:
                files[str(path.relative_to(REPO))] = path
    return files


def _pack(files: dict[str, Path]) -> tuple[dict[str, bytes], dict[str, str]]:
    """Small files travel with the call; large ones go once to the volume, named by their hash."""
    inline: dict[str, bytes] = {}
    hashed: dict[str, str] = {}
    by_digest: dict[str, Path] = {}
    for rel, path in files.items():
        data = path.read_bytes()
        if len(data) <= INLINE_LIMIT:
            inline[rel] = zlib.compress(data, level=1)
        else:
            digest = hashlib.sha256(data).hexdigest()
            hashed[rel] = digest
            by_digest[digest] = path
    if by_digest:
        try:
            present = {Path(entry.path).name for entry in blobs.listdir("/")}
        except Exception:  # noqa: BLE001 - an empty new volume has nothing to list
            present = set()
        missing = {d: p for d, p in by_digest.items() if d not in present}
        if missing:
            # force: two jobs started together may both find a blob missing; the second upload wins harmlessly
            with blobs.batch_upload(force=True) as batch:
                for digest, path in missing.items():
                    batch.put_file(str(path), f"/{digest}")
            print(f"[blender] uploaded {len(missing)} large file(s)", file=sys.stderr)
    return inline, hashed


def _value(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def run(entry: str, args: dict[str, Any], include: list[str], out: Path) -> int:
    started = time.monotonic()
    inline, hashed = _pack(_collect([*ALWAYS_INCLUDE, *include]))
    payload = {"entry": entry, "args": args, "inline": inline, "blobs": hashed}
    reply = modal.Cls.from_name(APP_NAME, CLASS_NAME)().run.remote(payload)
    if reply["log"].strip():
        print(reply["log"].rstrip(), file=sys.stderr)
    out.mkdir(parents=True, exist_ok=True)
    for rel, data in reply["outputs"].items():
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        print(dest)
    wall = time.monotonic() - started
    print(f"[blender] {entry}: {reply['seconds']}s on the GPU, {wall:.1f}s in all, "
          f"{len(reply['outputs'])} file(s)", file=sys.stderr)
    if reply["error"]:
        print(reply["error"], file=sys.stderr)
        return 1
    if reply["result"] is not None:
        print(json.dumps(reply["result"], indent=2), file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="run one job on a Modal GPU")
    p_run.add_argument("entry", help="<module>:<function> under model/gametable/jobs/")
    p_run.add_argument("--arg", action="append", default=[], metavar="KEY=VALUE",
                       help="a keyword argument; the value is read as JSON when it parses")
    p_run.add_argument("--include", action="append", default=[], metavar="GLOB",
                       help="more repository files the job reads, e.g. 'screens/out/**/*.png'")
    p_run.add_argument("--out", type=Path, default=REPO / "out", help="where returned files go")
    sub.add_parser("deploy", help="deploy or update the Modal app")
    args = parser.parse_args(argv)
    if args.command == "deploy":
        import subprocess

        cli = Path(sys.executable).with_name("modal")
        return subprocess.run([str(cli), "deploy", str(Path(__file__).resolve())], check=False).returncode
    kwargs = {}
    for item in args.arg:
        key, sep, value = item.partition("=")
        if not sep:
            parser.error(f"--arg needs KEY=VALUE, got {item!r}")
        kwargs[key] = _value(value)
    return run(args.entry, kwargs, args.include, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
