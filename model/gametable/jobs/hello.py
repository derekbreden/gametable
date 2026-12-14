"""Smoke test: one lit box, rendered on the GPU. `tools/blender run hello:main`."""
import bpy

from gametable import runtime


def main(samples: int = 32):
    scene = bpy.context.scene
    backend = runtime.use_gpu(scene)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
    bpy.ops.mesh.primitive_plane_add(size=20)
    bpy.ops.object.light_add(type="AREA", location=(2, -2, 3))
    light = bpy.context.object
    light.data.energy = 600
    light.data.size = 2
    light.rotation_euler = (0.9, 0, 0.8)
    bpy.ops.object.camera_add(location=(3, -3, 2), rotation=(1.15, 0, 0.785))
    scene.camera = bpy.context.object
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 640, 360
    scene.render.filepath = runtime.out("hello.png")
    bpy.ops.render.render(write_still=True)
    return {"backend": backend, "blender": bpy.app.version_string, "spec": runtime.spec()["name"]}
