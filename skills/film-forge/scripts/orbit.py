"""A reproducible inclined ring of instanced fragments. Run in a fresh Blender background process."""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, Quaternion

if not bpy.app.background:
    raise RuntimeError("Use Blender --background --factory-startup in a fresh process.")

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", required=True, type=Path)
parser.add_argument("--start", type=int, default=0)
parser.add_argument("--frames", type=int, default=1)
parser.add_argument("--subframe", type=float, default=0.0)
parser.add_argument("--fps", type=int, default=30)
parser.add_argument("--width", type=int, default=360)
parser.add_argument("--height", type=int, default=640)
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--count", type=int, default=21000)
parser.add_argument("--seed", type=int, default=17)
parser.add_argument("--period", type=float, default=11, help="seconds at a radius of 2 scene units")
parser.add_argument("--tilt", type=float, default=31, help="camera roll in degrees")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
if not (math.isfinite(args.period) and math.isfinite(args.tilt)
        and 0 <= args.subframe < 1 and args.period > 0 and args.start >= 0
        and min(args.frames, args.fps, args.width, args.height, args.samples) > 0 and args.count >= 30):
    parser.error("Require count >= 30, positive fps, samples, frames, dimensions and period, start >= 0, subframe in [0,1).")
args.out.mkdir(parents=True, exist_ok=True)
rng = random.Random(args.seed)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.fps = args.fps
scene.frame_start = 0
scene.frame_end = args.start + args.frames - 1
scene.render.resolution_x = args.width
scene.render.resolution_y = args.height
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.cycles.samples = args.samples
scene.cycles.seed = args.seed
scene.cycles.max_bounces = 2
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Deep space")
scene.world.color = (0.002, 0.009, 0.019)


def material(name, rgb, metal, rough):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    return mat


def planet():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=144, ring_count=72)
    body = bpy.context.object
    bpy.ops.object.shade_smooth()
    mat = material("Gabbro", (0.12, 0.17, 0.2), 0.22, 0.52)
    body.data.materials.append(mat)
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    tex = tree.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 5
    tex.inputs["Detail"].default_value = 9
    tex.inputs["Roughness"].default_value = 0.65
    tex.inputs["Distortion"].default_value = 0.32
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    colors = ramp.color_ramp.elements
    colors[0].position, colors[0].color = 0.37, (0.009, 0.027, 0.04, 1)
    colors[1].position, colors[1].color = 0.62, (0.53, 0.65, 0.68, 1)
    colors.new(0.53).color = (0.042, 0.108, 0.15, 1)
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.68
    bump.inputs["Distance"].default_value = 0.11
    tree.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    tree.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return body


def fragments(name, n, mat, inner, outer, spread, size):
    """One mesh and one instancer per belt. No per-grain scene objects."""
    cloud = bpy.data.meshes.new(name)
    cloud.from_pydata([(0, 0, 0)] * n, [], [])
    obj = bpy.data.objects.new(name, cloud)
    scene.collection.objects.link(obj)
    radii = cloud.attributes.new("radius_u", "FLOAT", "POINT")
    radii.data.foreach_set("value", [size * (0.2 + 1.5 * rng.random()**4) for _ in range(n)])
    graph = bpy.data.node_groups.new(name, "GeometryNodeTree")
    graph.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    graph.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    obj.modifiers.new(name, "NODES").node_group = graph
    node, connect = graph.nodes.new, graph.links.new
    geo_in, geo_out = node("NodeGroupInput"), node("NodeGroupOutput")
    icosa, coat = node("GeometryNodeMeshIcoSphere"), node("GeometryNodeSetMaterial")
    icosa.inputs["Subdivisions"].default_value = 1
    coat.inputs["Material"].default_value = mat
    field = node("GeometryNodeInputNamedAttribute")
    field.data_type = "FLOAT"
    field.inputs["Name"].default_value = "radius_u"
    inst = node("GeometryNodeInstanceOnPoints")
    connect(geo_in.outputs["Geometry"], inst.inputs["Points"])
    connect(icosa.outputs["Mesh"], coat.inputs["Geometry"])
    connect(coat.outputs["Geometry"], inst.inputs["Instance"])
    connect(field.outputs["Attribute"], inst.inputs["Scale"])
    connect(inst.outputs["Instances"], geo_out.inputs["Geometry"])
    params = [(rng.uniform(inner, outer), rng.uniform(0, math.tau), rng.gauss(0, spread))
              for _ in range(n)]

    def move(t):
        xyz = []
        for r, phase, z in params:
            a = phase + math.tau * t / args.period * (2 / r)**1.5
            xyz.extend((r * math.cos(a), r * math.sin(a), z))
        cloud.vertices.foreach_set("co", xyz)
        cloud.update()
    return move


def key(name, xyz, power, color, size):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy, lamp.color, lamp.shape, lamp.size = power, color, "DISK", size
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = xyz
    obj.rotation_euler = (-Vector(xyz)).to_track_quat("-Z", "Y").to_euler()


body = planet()
ice = material("Ice", (0.52, 0.76, 0.91), 0.29, 0.34)
ore = material("Copper", (0.85, 0.41, 0.095), 0.41, 0.32)
belts = [
    fragments("Inner", args.count // 6, ore, 1.38, 1.51, 0.018, 0.009),
    fragments("Main", args.count * 3 // 5, ice, 1.60, 2.17, 0.026, 0.014),
    fragments("Gap", args.count // 9, ore, 2.23, 2.33, 0.012, 0.010),
    fragments("Shepherd", args.count // 18, ice, 2.62, 2.69, 0.007, 0.010),
    fragments("Haze", args.count // 15, ice, 1.22, 3.15, 0.061, 0.007),
]
# Pin stars to the sky while translating the camera around the model.
stars = material("Starlight", (0.1, 0.13, 0.16), 0.0, 0.8)
stars.node_tree.nodes.get("Principled BSDF").inputs["Emission Color"].default_value = (0.63, 0.8, 1.0, 1)
stars.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value = 1.3
star_field = fragments("Stars", 9000, stars, 450, 550, 330, 0.21)
star_field(0)
key("Dawn", (-3.8, 3.0, 2.55), 1550, (1.0, 0.596, 0.273), 0.57)
key("Horizon", (2.7, 1.7, -0.5), 350, (0.2, 0.61, 1.0), 1.8)
key("Bounce", (-1.2, -3.2, -1.5), 34, (0.39, 0.6, 0.86), 4.8)
bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.clip_end = 1100
camera.data.sensor_fit = "VERTICAL"
camera.data.sensor_height = 24
camera.data.lens = 40
camera.rotation_mode = "QUATERNION"

for frame in range(args.start, args.start + args.frames):
    scene.frame_set(frame, subframe=args.subframe)
    t = (frame + args.subframe) / args.fps
    for update in belts:
        update(t)
    body.rotation_euler.z = 0.15 * t
    az = 0.32 * math.sin(t * 0.29)
    alt = 0.32 + 0.17 * math.sin(t * 0.48)
    radius = 10.7 - 1.6 * math.sin(t * 0.33)
    camera.location = radius * Vector((math.sin(az) * math.cos(alt),
                                      -math.cos(az) * math.cos(alt), math.sin(alt)))
    bpy.data.objects["Stars"].location = camera.location
    camera.rotation_quaternion = (-camera.location).to_track_quat("-Z", "Y") @ Quaternion(
        (0, 0, 1), math.radians(args.tilt))
    scene.render.filepath = str((args.out / f"{frame:06d}.png").resolve())
    bpy.ops.render.render(write_still=True)
