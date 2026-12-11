# Liquid Dumping - shop picture and mod icon, rendered from the stage 3 scene (our own model, nothing AI-made).
# Writes <work>/store_raw.png (transparent background, 1024 px) for tools/make_icons.py.
# Run: blender.exe -b <docs/previews/stage3/stage3_v4.blend> -P render_store.py -- <work_dir>
import bpy, os, sys
from math import radians
from mathutils import Vector

WORK = os.path.abspath(sys.argv[sys.argv.index("--") + 1:][0]); os.makedirs(WORK, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects):
    if o.name.startswith("preview_"):
        bpy.data.objects.remove(o)
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "HIP"; prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception:
    pass
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.cycles.samples = 128
# brighter studio-ish light so the shop picture reads well
for o in bpy.data.objects:
    if o.type == "LIGHT" and o.data.type == "SUN":
        o.data.energy = 3.0
world = scene.world
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.58, 0.62, 1); bg.inputs["Strength"].default_value = 0.9

cam = scene.camera
cam.data.type = "PERSP"; cam.data.lens = 50
loc = Vector((-7.6, -10.4, 6.4)); target = Vector((0.0, -1.4, 0.35))
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGBA"


def shoot(name, loc, target):
    cam.location = loc
    cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(WORK, name)
    bpy.ops.render.render(write_still=True)
    print("[store] wrote", scene.render.filepath)


shoot("store_raw.png", loc, target)                                          # the whole drain, for the shop
shoot("icon_raw.png", Vector((-4.3, -5.0, 3.3)), Vector((-0.2, -0.2, 0.45)))  # pump and manholes, for the icon
