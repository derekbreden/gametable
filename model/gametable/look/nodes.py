"""A small vocabulary for writing Cycles node trees as arithmetic."""
from __future__ import annotations

import bpy

Sock = bpy.types.NodeSocket


class Tree:
    def __init__(self, tree: bpy.types.NodeTree):
        self.tree = tree
        self.nodes = tree.nodes
        self.links = tree.links

    # plumbing
    def node(self, kind: str, inputs: dict | None = None, **props):
        n = self.nodes.new(kind)
        for key, value in props.items():
            setattr(n, key, value)
        for key, value in (inputs or {}).items():
            self.set(n.inputs[key], value)
        return n

    def set(self, sock: Sock, value) -> None:
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.links.new(value, sock)
        elif isinstance(value, bpy.types.Node):
            self.links.new(value.outputs[0], sock)
        else:
            if isinstance(value, (tuple, list)) and len(value) == 3 and sock.type == "RGBA":
                value = (*value, 1.0)
            sock.default_value = value

    # scalars
    def math(self, op: str, a, b=None, c=None, clamp: bool = False) -> Sock:
        n = self.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    def add(self, a, b): return self.math("ADD", a, b)
    def sub(self, a, b): return self.math("SUBTRACT", a, b)
    def mul(self, a, b): return self.math("MULTIPLY", a, b)
    def mad(self, a, b, c): return self.math("MULTIPLY_ADD", a, b, c)
    def lerp(self, a, b, t): return self.mad(self.sub(b, a), t, a)

    def smooth(self, lo, hi, x) -> Sock:
        n = self.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHERSTEP"
        self.set(n.inputs["Value"], x)
        self.set(n.inputs["From Min"], lo)
        self.set(n.inputs["From Max"], hi)
        return n.outputs["Result"]

    def remap(self, x, a, b, c=0.0, d=1.0, clamp=True) -> Sock:
        n = self.nodes.new("ShaderNodeMapRange")
        n.clamp = clamp
        self.set(n.inputs["Value"], x)
        self.set(n.inputs["From Min"], a)
        self.set(n.inputs["From Max"], b)
        self.set(n.inputs["To Min"], c)
        self.set(n.inputs["To Max"], d)
        return n.outputs["Result"]

    # vectors
    def vmath(self, op: str, a, b=None, c=None, scale=None) -> Sock:
        n = self.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.set(n.inputs[i], v)
        if scale is not None:
            self.set(n.inputs["Scale"], scale)
        if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE"):
            return n.outputs["Value"]
        return n.outputs["Vector"]

    def xyz(self, v):
        n = self.nodes.new("ShaderNodeSeparateXYZ")
        self.set(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(self, x=0.0, y=0.0, z=0.0) -> Sock:
        n = self.nodes.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    def noise(self, vector, scale=1.0, detail=2.0, roughness=0.5, distortion=0.0, dims="3D",
              w=None, color=False) -> Sock:
        n = self.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = dims
        self.set(n.inputs["Vector"], vector)
        self.set(n.inputs["Scale"], scale)
        self.set(n.inputs["Detail"], detail)
        self.set(n.inputs["Roughness"], roughness)
        self.set(n.inputs["Distortion"], distortion)
        if w is not None:
            self.set(n.inputs["W"], w)
        return n.outputs[1 if color else 0]

    def voronoi(self, vector, scale=1.0, feature="F1", metric="EUCLIDEAN", randomness=1.0,
                output="Distance") -> Sock:
        n = self.nodes.new("ShaderNodeTexVoronoi")
        n.feature = feature
        n.distance = metric
        self.set(n.inputs["Vector"], vector)
        self.set(n.inputs["Scale"], scale)
        self.set(n.inputs["Randomness"], randomness)
        return n.outputs[output]

    def ramp(self, x, stops: list[tuple[float, tuple]], interpolation="LINEAR") -> Sock:
        n = self.nodes.new("ShaderNodeValToRGB")
        n.color_ramp.interpolation = interpolation
        els = n.color_ramp.elements
        while len(els) > 1:
            els.remove(els[-1])
        for i, (pos, col) in enumerate(stops):
            el = els[0] if i == 0 else els.new(pos)
            el.position = pos
            el.color = (*col, 1.0) if len(col) == 3 else col
        self.set(n.inputs[0], x)
        return n.outputs[0]

    def mix_rgb(self, t, a, b, blend="MIX") -> Sock:
        n = self.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        self.set(n.inputs[0], t)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def mix_shader(self, t, a, b) -> Sock:
        n = self.nodes.new("ShaderNodeMixShader")
        self.set(n.inputs[0], t)
        self.links.new(a, n.inputs[1])
        self.links.new(b, n.inputs[2])
        return n.outputs[0]

    def add_shader(self, a, b) -> Sock:
        n = self.nodes.new("ShaderNodeAddShader")
        self.links.new(a, n.inputs[0])
        self.links.new(b, n.inputs[1])
        return n.outputs[0]

    def bump(self, height, strength=1.0, distance=0.001, normal=None) -> Sock:
        n = self.nodes.new("ShaderNodeBump")
        self.set(n.inputs["Height"], height)
        self.set(n.inputs["Strength"], strength)
        self.set(n.inputs["Distance"], distance)
        if normal is not None:
            self.set(n.inputs["Normal"], normal)
        return n.outputs[0]

    def principled(self, **values) -> bpy.types.Node:
        n = self.nodes.new("ShaderNodeBsdfPrincipled")
        for key, value in values.items():
            name = key.replace("_", " ")
            if name in n.inputs:
                self.set(n.inputs[name], value)
        return n

    def coords(self, kind="Object") -> Sock:
        n = self.nodes.get("gt_coords_" + kind) or self.nodes.new("ShaderNodeTexCoord")
        n.name = "gt_coords_" + kind
        return n.outputs[kind]

    def obj_attr(self, name: str) -> Sock:
        n = self.nodes.new("ShaderNodeAttribute")
        n.attribute_type = "OBJECT"
        n.attribute_name = name
        return n.outputs["Fac"]

    def value(self, v: float, name: str | None = None) -> Sock:
        n = self.nodes.new("ShaderNodeValue")
        n.outputs[0].default_value = v
        if name:
            n.name = name
            n.label = name
        return n.outputs[0]

    def output(self, surface, volume=None, displacement=None) -> None:
        n = self.nodes.new("ShaderNodeOutputMaterial")
        n.target = "ALL"
        self.set(n.inputs["Surface"], surface)
        if displacement is not None:
            self.set(n.inputs["Displacement"], displacement)


def fresh(material: bpy.types.Material) -> Tree:
    material.use_nodes = True
    material.node_tree.nodes.clear()
    return Tree(material.node_tree)
