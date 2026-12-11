"""Product renders of the CNC router from several angles.

Run:  cad model export <cnc_router id> renders/cnc.glb --tolerance 0.1 --angle 8
      cad run renders/render.py [samples] [view ...]
No view arguments renders the complete set. Use --draft for half-resolution
previews and --output-dir to choose a destination. Writes <view>.png.
"""
import argparse
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

from cad.blender import load

HERE = Path(__file__).resolve().parent
VIEWS = {
    # name: (direction from target to camera, lens mm, target offset from model centre in m, framing scale)
    "front": ((1.0, -1.35, 0.75), 70, (0, 0, -0.03), 0.72),
    "rear": ((-1.1, 1.3, 0.8), 70, (0, 0, -0.03), 0.72),
    "side": ((1.0, 0.0, 0.12), 85, (0, 0, -0.02), 0.68),
    "top": ((0, 0, 1), 85, (0, 0, 0), 0.68),
    "zaxis": ((1.0, -0.35, 0.3), 85, None, 0.36),
    "front_left": ((-1.0, -1.35, 0.75), 70, (0, 0, 0), 1),
    "rear_right": ((1.1, 1.3, 0.8), 70, (0, 0, 0), 1),
    "front_elevation": ((0, -1, 0), 85, (0, 0, 0), 1),
    "rear_elevation": ((0, 1, 0), 85, (0, 0, 0), 1),
    "left": ((-1, 0, 0), 85, (0, 0, 0), 1),
    "right": ((1, 0, 0), 85, (0, 0, 0), 1),
    "bottom": ((0, 0, -1), 85, (0, 0, 0), 1),
}
ORTHOGRAPHIC = {"front_elevation", "rear_elevation", "left", "right", "top", "bottom"}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("samples", nargs="?", type=int, default=64, help="maximum Cycles samples (default: 64)")
parser.add_argument("views", nargs="*", help="view names; omitted renders every view")
parser.add_argument("--draft", action="store_true", help="960 x 640 preview, at most 8 samples")
parser.add_argument("--output-dir", type=Path, default=HERE)
args = parser.parse_args()
if args.samples < 1:
    parser.error("samples must be positive")
chosen = args.views or list(VIEWS)
unknown = set(chosen) - VIEWS.keys()
if unknown:
    parser.error(f"unknown views: {', '.join(sorted(unknown))}; choose from {', '.join(VIEWS)}")
SAMPLES = min(args.samples, 8) if args.draft else args.samples
args.output_dir.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
model = load(HERE / "cnc.glb")

# looks: the model carries colours only, so give metal parts metal and the MDF wood sheen
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        continue
    for key, value in (("Alpha", 1.0), ("Transmission Weight", 0.0)):   # every part is opaque
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = value
    mat.surface_render_method = "DITHERED" if hasattr(mat, "surface_render_method") else None
    r, g, b, _ = bsdf.inputs["Base Color"].default_value
    grey = abs(r - g) < 0.04 and abs(g - b) < 0.08
    if grey and r > 0.25:          # aluminium plates and profiles, spindle
        bsdf.inputs["Base Color"].default_value = (r * 0.72, g * 0.72, b * 0.74, 1)
        bsdf.inputs["Metallic"].default_value = 0.6
        bsdf.inputs["Roughness"].default_value = 0.42
    elif grey and r > 0.05:        # steel rails, screws, blocks
        bsdf.inputs["Metallic"].default_value = 0.7
        bsdf.inputs["Roughness"].default_value = 0.3
    elif grey:                     # black motors, support units, screws
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.55
    else:                          # MDF, brass-coloured couplers
        bsdf.inputs["Roughness"].default_value = 0.6

centre, size = model.center, model.size
bpy.context.view_layer.update()
# Fit the bounds of each component, so empty corners of the overall assembly
# box do not force distant cameras and excessive background around the machine.
corners = [obj.matrix_world @ Vector(p)
           for obj in model.root.children_recursive if obj.type == "MESH"
           for p in obj.bound_box]
assert corners, "the imported assembly has no mesh components"

# floor
bpy.ops.mesh.primitive_plane_add(size=20, location=(centre.x, centre.y, model.box[0].z if hasattr(model.box, "__getitem__") else 0))
floor = bpy.context.active_object
floor_mat = bpy.data.materials.new("floor")
floor_mat.use_nodes = True
fb = floor_mat.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.35, 0.36, 0.38, 1)
fb.inputs["Roughness"].default_value = 0.8
floor.data.materials.append(floor_mat)

# studio light: key, fill, rim
def area(name, loc, energy, size_m):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    light.data.energy, light.data.size = energy, size_m
    light.location = centre + Vector(loc)
    light.constraints.new("TRACK_TO").target = aim
    scene.collection.objects.link(light)

aim = bpy.data.objects.new("aim", None)
scene.collection.objects.link(aim)
area("key", (1.6, -1.8, 2.0), 350, 1.5)
area("fill", (-2.0, -1.0, 1.0), 90, 2.0)
area("rim", (-0.5, 2.2, 1.8), 250, 1.2)
area("underside", (1.0, -1.2, -2.0), 250, 1.5)
underside = bpy.data.objects["underside"]
underside.hide_render = True
scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.58, 0.62, 1)
bg.inputs["Strength"].default_value = 0.35

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.data.sensor_fit = "HORIZONTAL"
scene.camera = camera

scene.render.resolution_x, scene.render.resolution_y = 1920, 1280
scene.render.resolution_percentage = 50 if args.draft else 100
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.05
scene.cycles.adaptive_min_samples = min(8, SAMPLES)
scene.cycles.use_denoising = True
scene.render.compositor_device = "CPU"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

# Z axis close-up target: spindle and Z slide (the spindle sits at x = carriage, y = 0)
spindle = next((o for o in bpy.data.objects if o.name.startswith("Z_Spindle")), None)
for name in chosen:
    direction, lens, offset, scale = VIEWS[name]
    if offset is None:
        target = spindle.matrix_world.translation + Vector((0, 0, 0.18)) if spindle else centre
    else:
        target = centre + Vector(offset)
    aim.location = target
    camera.data.lens = lens
    outward = Vector(direction).normalized()
    up_hint = Vector((0, 1, 0)) if abs(outward.z) > 0.99 else Vector((0, 0, 1))
    right = up_hint.cross(outward).normalized()
    up = outward.cross(right).normalized()
    # Set an explicit roll, including at the top/bottom poles.
    camera.rotation_euler = Matrix((right, up, outward)).transposed().to_euler()
    aspect = scene.render.resolution_x / scene.render.resolution_y
    local = [p - target for p in corners]
    camera.data.type = "ORTHO" if name in ORTHOGRAPHIC else "PERSP"
    if name in ORTHOGRAPHIC:
        camera.data.ortho_scale = 2 * 1.12 * max(
            max(abs(p.dot(right)) for p in local),
            aspect * max(abs(p.dot(up)) for p in local))
        distance = size.length * 2
    elif offset is None:  # intentional spindle / Z-slide close-up
        view = (36 / (2 * lens)) / aspect
        distance = size.length / 2 / view * scale
    else:
        # Fit every box corner to the perspective frustum, with 12% breathing room.
        tan_h = 36 / (2 * lens)
        tan_v = tan_h / aspect
        distance = max(p.dot(outward) + 1.12 * max(
            abs(p.dot(right)) / tan_h, abs(p.dot(up)) / tan_v) for p in local)
    camera.location = target + distance * outward
    floor.hide_render = name == "bottom"
    underside.hide_render = name != "bottom"
    bpy.context.view_layer.update()
    if offset is not None:
        projected = [world_to_camera_view(scene, camera, p) for p in corners]
        assert all(0 < p.x < 1 and 0 < p.y < 1 and p.z > 0 for p in projected), (name, projected)
    scene.render.filepath = str(args.output_dir / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, "camera", tuple(round(v, 3) for v in camera.location))
