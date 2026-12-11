"""Product renders of the CNC router from several angles.

Run:  cad model export <cnc_router id> renders/cnc.glb --tolerance 0.1 --angle 8
      cad run renders/render.py [samples] [view ...]
Views: front, rear, side, top, zaxis. Writes renders/<view>.png.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

from cad.blender import load

HERE = Path(__file__).resolve().parent
SAMPLES = int(sys.argv[1]) if len(sys.argv) > 1 else 64
VIEWS = {
    # name: (direction from target to camera, lens mm, target offset from model centre in m, framing scale)
    "front": ((1.0, -1.35, 0.75), 70, (0, 0, -0.03), 0.72),
    "rear": ((-1.1, 1.3, 0.8), 70, (0, 0, -0.03), 0.72),
    "side": ((1.0, 0.0, 0.12), 85, (0, 0, -0.02), 0.68),
    "top": ((0.0001, -0.25, 1.0), 85, (0, 0, 0), 0.68),
    "zaxis": ((1.0, -0.35, 0.3), 85, None, 0.36),
}
chosen = sys.argv[2:] or list(VIEWS)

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
scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.58, 0.62, 1)
bg.inputs["Strength"].default_value = 0.35

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
camera.constraints.new("TRACK_TO").target = aim
scene.camera = camera

scene.render.resolution_x, scene.render.resolution_y = 1920, 1280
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
    view = math.tan(camera.data.angle / 2) * min(1, scene.render.resolution_y / scene.render.resolution_x)
    distance = size.length / 2 / view * scale
    camera.location = target + distance * Vector(direction).normalized()
    scene.render.filepath = str(HERE / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, "camera", tuple(round(v, 3) for v in camera.location))
