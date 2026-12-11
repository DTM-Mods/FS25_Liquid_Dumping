# Liquid Dumping - stage 1 model: pump casing, gate valve + handwheel, pressure gauge, bearing housing, pipework.
# Run: blender.exe -b -P stage1_pump.py -- <out_dir> <version_tag>
# Units: meters, Blender Z up. Pump shaft along X (motor goes to +X), front of the station faces -Y.
import bpy, bmesh, math, sys, os
from math import radians, pi, sin, cos
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.dirname(__file__)
TAG = argv[1] if len(argv) > 1 else "v1"
os.makedirs(OUT, exist_ok=True)

# ---------- clean scene ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- materials ----------
def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

def worn_mat(name, base, wear, base_rough, wear_rough, metal_base, metal_wear, scale, thresh, grime=0.25,
             edge=0.75, streak=0.6):
    """Base color worn through to rust: noise patches + edge wear (pointiness) + vertical drip streaks,
    two-tone rust, grime and bump. Looks up nodes by type, never by name."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    bsdf = principled(m)
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    def noise(sc, det=12.0, rough=0.62, vec=None):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = sc
        n.inputs["Detail"].default_value = det
        n.inputs["Roughness"].default_value = rough
        L(vec if vec is not None else geo.outputs["Position"], n.inputs["Vector"])
        return n

    def ramp(src, a, b):
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = a
        r.color_ramp.elements[1].position = b
        L(src, r.inputs["Fac"])
        return r

    def maxi(a, b):
        mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MAXIMUM"
        L(a, mm.inputs[0]); L(b, mm.inputs[1])
        return mm

    def mul(a, v):
        mm = nt.nodes.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
        L(a, mm.inputs[0]); mm.inputs[1].default_value = v
        return mm

    patches = ramp(noise(scale).outputs["Fac"], thresh, thresh + 0.05)
    edges = ramp(geo.outputs["Pointiness"], 0.53, 0.60)
    stretch = nt.nodes.new("ShaderNodeVectorMath"); stretch.operation = "MULTIPLY"
    L(geo.outputs["Position"], stretch.inputs[0]); stretch.inputs[1].default_value = (1.0, 1.0, 0.12)
    streaks = ramp(noise(scale * 3, 6.0, 0.5, stretch.outputs["Vector"]).outputs["Fac"], 0.58, 0.70)
    wearf = maxi(maxi(patches.outputs["Color"], mul(edges.outputs["Color"], edge).outputs["Value"]).outputs["Value"],
                 mul(streaks.outputs["Color"], streak).outputs["Value"])
    # two-tone rust: dark brown to orange
    rt = noise(scale * 2.5, 10.0, 0.6)
    rust_mix = nt.nodes.new("ShaderNodeMix"); rust_mix.data_type = "RGBA"
    rust_mix.inputs["A"].default_value = (wear[0] * 0.35, wear[1] * 0.35, wear[2] * 0.35, 1)
    rust_mix.inputs["B"].default_value = (*wear, 1)
    L(ramp(rt.outputs["Fac"], 0.35, 0.65).outputs["Color"], rust_mix.inputs["Factor"])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*base, 1)
    L(rust_mix.outputs["Result"], mix.inputs["B"])
    L(wearf.outputs["Value"], mix.inputs["Factor"])
    # grime: darken in blotches
    gr = ramp(noise(scale * 5, 8.0).outputs["Fac"], 0.3, 0.8)
    gr.color_ramp.elements[0].color = (1 - grime, 1 - grime, 1 - grime, 1)
    grime_mix = nt.nodes.new("ShaderNodeMix"); grime_mix.data_type = "RGBA"; grime_mix.blend_type = "MULTIPLY"
    grime_mix.inputs["Factor"].default_value = 1.0
    L(mix.outputs["Result"], grime_mix.inputs["A"]); L(gr.outputs["Color"], grime_mix.inputs["B"])
    L(grime_mix.outputs["Result"], bsdf.inputs["Base Color"])
    for sock, lo, hi in (("Roughness", base_rough, wear_rough), ("Metallic", metal_base, metal_wear)):
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = lo; mr.inputs["To Max"].default_value = hi
        L(wearf.outputs["Value"], mr.inputs["Value"]); L(mr.outputs["Result"], bsdf.inputs[sock])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.003
    L(wearf.outputs["Value"], bump.inputs["Height"])
    L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m
def plain_mat(name, color, rough, metal=0.0, transmission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = principled(m)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
        b.inputs["IOR"].default_value = 1.5
    return m

RUST = (0.28, 0.10, 0.03)
M_GREEN = worn_mat("pump_green_paint", (0.075, 0.11, 0.065), RUST, 0.55, 0.9, 0.0, 0.0, 7.0, 0.58, 0.35)
M_STEEL = worn_mat("rusty_steel", (0.10, 0.10, 0.10), RUST, 0.5, 0.9, 0.8, 0.0, 9.0, 0.48, 0.35)
M_BRASS = worn_mat("tarnished_brass", (0.55, 0.38, 0.16), (0.16, 0.14, 0.08), 0.35, 0.7, 1.0, 0.5, 12.0, 0.62, 0.25, 0.5, 0.3)
M_DIAL = plain_mat("gauge_dial", (0.62, 0.57, 0.44), 0.6)
M_BLACK = plain_mat("gauge_black", (0.02, 0.02, 0.02), 0.4)
M_RED = plain_mat("gauge_needle", (0.45, 0.03, 0.02), 0.4)
M_GLASS = plain_mat("gauge_glass", (1, 1, 1), 0.03, 0, 1.0)
M_FLOOR = worn_mat("floor_concrete", (0.04, 0.04, 0.04), (0.025, 0.025, 0.027), 0.85, 0.75, 0, 0, 3.0, 0.5, 0.3, 0.0, 0.0)

# ---------- helpers ----------
AX = {"X": (0, pi / 2, 0), "Y": (pi / 2, 0, 0), "Z": (0, 0, 0)}
parts = []

def finish(obj, mat, bevel=0.004, smooth=True, segs=2):
    obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
        try:
            obj.data.set_sharp_from_angle(angle=radians(35))
        except Exception:
            pass
    if bevel:
        b = obj.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = segs
        b.limit_method = "ANGLE"
        b.angle_limit = radians(40)
        b.harden_normals = False
    parts.append(obj)
    return obj

def cyl(name, r, depth, loc, axis="Z", mat=None, verts=64, bevel=0.004, rot_extra=None):
    rot = AX[axis] if rot_extra is None else rot_extra
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    return finish(o, mat, bevel)

def torus(name, R, r, loc, axis="Z", mat=None, seg=96, mseg=20, scale=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=seg, minor_segments=mseg,
                                     location=loc, rotation=AX[axis])
    o = bpy.context.active_object; o.name = name
    if scale:
        o.scale = scale
        bpy.ops.object.transform_apply(scale=True)
    return finish(o, mat, 0)

def box(name, size, loc, mat, bevel=0.012, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, mat, bevel, segs=3)

def bolt_ring(prefix, center, axis, ring_r, n, bolt_r, height, mat, start=0.0):
    """Hex bolt heads with a washer, evenly on a circle, sticking out along +axis direction sign of height."""
    cx, cy, cz = center
    for i in range(n):
        a = start + 2 * pi * i / n
        if axis == "X":
            p = (cx + height / 2, cy + ring_r * cos(a), cz + ring_r * sin(a))
        elif axis == "Y":
            p = (cx + ring_r * cos(a), cy + height / 2, cz + ring_r * sin(a))
        else:
            p = (cx + ring_r * cos(a), cy + ring_r * sin(a), cz + height / 2)
        cyl(f"{prefix}_bolt{i}", bolt_r, abs(height), p, axis, mat, verts=6, bevel=0.0015)

def flange(prefix, center, axis, r_out, thick, n_bolts, mat, bolt_mat=None, bolt_side=1):
    cyl(prefix, r_out, thick, center, axis, mat, verts=72, bevel=0.004)
    off = [0, 0, 0]; idx = "XYZ".index(axis); off[idx] = bolt_side * thick / 2
    c = (center[0] + off[0], center[1] + off[1], center[2] + off[2])
    bolt_ring(prefix, c, axis, r_out * 0.8, n_bolts, r_out * 0.09, 0.02 * bolt_side, bolt_mat or M_STEEL, pi / n_bolts)

def pipe(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 10; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    parts.append(o)
    return o

def arc(center, R, a0, a1, plane, n=24):
    """points on an arc; plane 'XZ' angles measured from +X toward +Z"""
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        if plane == "XZ":
            pts.append((center[0] + R * cos(a), center[1], center[2] + R * sin(a)))
    return pts

# ---------- the pump ----------
SH = 0.62                                   # shaft height
# volute casing: core disc + fat rim torus (spiral bulge) + rib rings
cyl("volute_core", 0.30, 0.24, (0, 0, SH), "X", M_GREEN, 96, 0.01)
torus("volute_rim", 0.29, 0.105, (0, 0, SH), "X", M_GREEN, scale=(0.95, 1, 1))
torus("volute_rib_front", 0.335, 0.016, (-0.07, 0, SH), "X", M_GREEN)
torus("volute_rib_back", 0.335, 0.016, (0.07, 0, SH), "X", M_GREEN)
# front cover with bolt circle and radial ribs
cyl("front_cover", 0.25, 0.05, (-0.145, 0, SH), "X", M_GREEN, 96, 0.008)
bolt_ring("front_cover", (-0.17, 0, SH), "X", 0.225, 14, 0.016, -0.022, M_STEEL, 0.1)
for i in range(6):
    a = 2 * pi * i / 6 + pi / 6
    box(f"cover_rib{i}", (0.03, 0.022, 0.13), (-0.18, 0.12 * cos(a), SH + 0.12 * sin(a)), M_GREEN, 0.006,
        rot=(-(a - pi / 2), 0, 0))
cyl("cover_hub", 0.11, 0.05, (-0.19, 0, SH), "X", M_GREEN, 72, 0.008)
# suction nozzle + inlet flange (faces -X; the hose would couple here)
cyl("suction_pipe", 0.095, 0.22, (-0.32, 0, SH), "X", M_GREEN, 72, 0.004)
flange("suction_flange", (-0.44, 0, SH), "X", 0.175, 0.035, 8, M_GREEN, M_STEEL, -1)
# casting foot under the volute
box("volute_foot", (0.20, 0.42, 0.16), (0, 0, 0.27), M_GREEN, 0.02)
box("volute_foot_pad", (0.26, 0.50, 0.04), (0, 0, 0.21), M_GREEN, 0.01)
# discharge nozzle (up) + flanges
cyl("discharge_nozzle", 0.085, 0.24, (0, 0, SH + 0.36), "Z", M_GREEN, 72, 0.004)
flange("discharge_flange", (0, 0, 1.085), "Z", 0.15, 0.03, 8, M_GREEN, M_STEEL, 1)

# ---------- gate valve + handwheel ----------
flange("valve_low_flange", (0, 0, 1.12), "Z", 0.15, 0.03, 8, M_STEEL, M_STEEL, -1)
cyl("valve_body", 0.115, 0.17, (0, 0, 1.22), "Z", M_STEEL, 72, 0.01)
torus("valve_body_bulge", 0.105, 0.04, (0, 0, 1.22), "Z", M_STEEL)
flange("valve_top_flange", (0, 0, 1.32), "Z", 0.14, 0.03, 8, M_STEEL, M_STEEL, 1)
cyl("valve_bonnet", 0.07, 0.14, (0, 0, 1.40), "Z", M_STEEL, 64, 0.006)
cyl("valve_bonnet_cap", 0.085, 0.025, (0, 0, 1.48), "Z", M_STEEL, 64, 0.004)
for s in (-1, 1):
    box(f"valve_yoke{s}", (0.022, 0.03, 0.12), (0.06 * s, 0, 1.55), M_STEEL, 0.006)
box("valve_yoke_top", (0.15, 0.035, 0.025), (0, 0, 1.615), M_STEEL, 0.006)
cyl("valve_stem", 0.014, 0.24, (0, 0, 1.60), "Z", M_STEEL, 24, 0.002)
# handwheel: rim, hub, 5 curved-ish spokes, small knob
WH = 1.655
torus("handwheel_rim", 0.145, 0.015, (0, 0, WH), "Z", M_BRASS, 128, 24)
cyl("handwheel_hub", 0.032, 0.05, (0, 0, WH), "Z", M_BRASS, 48, 0.004)
cyl("handwheel_nut", 0.018, 0.03, (0, 0, WH + 0.035), "Z", M_STEEL, 6, 0.002)
for i in range(5):
    a = 2 * pi * i / 5
    mid = 0.088
    cyl(f"handwheel_spoke{i}", 0.009, 0.115, (mid * cos(a), mid * sin(a), WH), "Z", M_BRASS, 16, 0,
        rot_extra=(0, pi / 2, a))

# ---------- outlet: tee off the valve, elbow down to the ground (to the drains) ----------
cyl("valve_side_branch", 0.07, 0.12, (-0.15, 0, 1.22), "X", M_STEEL, 64, 0.004)
flange("outlet_flange_top", (-0.225, 0, 1.22), "X", 0.12, 0.028, 6, M_STEEL, M_STEEL, -1)
ER = 0.14
pts = [(-0.24, 0, 1.22), (-0.36, 0, 1.22)] + arc((-0.36, 0, 1.22 - ER), ER, pi / 2, pi, "XZ", 20)[1:] + \
      [(-0.36 - ER, 0, 0.52), (-0.36 - ER, 0, 0.215)]
pipe("outlet_elbow_pipe", pts, 0.068, M_STEEL)
flange("outlet_flange_mid", (-0.36 - ER, 0, 0.62), "Z", 0.115, 0.026, 6, M_STEEL, M_STEEL, 1)
flange("outlet_flange_floor", (-0.36 - ER, 0, 0.215), "Z", 0.15, 0.03, 8, M_STEEL, M_STEEL, 1)

# ---------- bearing housing (pump -> motor) ----------
cyl("bearing_housing", 0.095, 0.40, (0.34, 0, SH), "X", M_GREEN, 72, 0.006)
for i, x in enumerate((0.20, 0.30, 0.40, 0.50)):
    torus(f"bearing_fin{i}", 0.098, 0.012, (x, 0, SH), "X", M_GREEN)
flange("bearing_flange", (0.15, 0, SH), "X", 0.16, 0.03, 8, M_GREEN, M_STEEL, 1)
box("bearing_pedestal", (0.12, 0.30, 0.32), (0.42, 0, 0.36), M_GREEN, 0.015)
box("bearing_pedestal_pad", (0.18, 0.40, 0.04), (0.42, 0, 0.21), M_GREEN, 0.01)
cyl("shaft_stub", 0.035, 0.10, (0.58, 0, SH), "X", M_STEEL, 32, 0.003)
cyl("coupling", 0.075, 0.06, (0.65, 0, SH), "X", M_STEEL, 48, 0.005)
bolt_ring("coupling", (0.65, 0, SH), "X", 0.055, 6, 0.008, 0.07, M_STEEL)

# ---------- pressure gauge on a riser ----------
GX, GY, GZ = 0.30, -0.02, 1.10
pipe("gauge_riser", [(0.30, 0, SH + 0.09), (0.30, 0, 0.88), (0.30, -0.02, 0.92), (0.30, -0.02, 1.0)], 0.012, M_STEEL)
box("gauge_cock", (0.04, 0.04, 0.045), (0.30, -0.005, 0.86), M_BRASS, 0.006)
cyl("gauge_cock_handle", 0.006, 0.07, (0.33, -0.005, 0.87), "X", M_BRASS, 12, 0)
cyl("gauge_socket", 0.016, 0.05, (GX, GY, 1.01), "Z", M_BRASS, 24, 0.002)
cyl("gauge_case", 0.09, 0.055, (GX, GY + 0.01, GZ), "Y", M_BRASS, 96, 0.006)
torus("gauge_bezel", 0.088, 0.009, (GX, GY - 0.02, GZ), "Y", M_BRASS, 96, 16)
cyl("gauge_dial", 0.081, 0.004, (GX, GY - 0.018, GZ), "Y", M_DIAL, 96, 0)
# ticks over 270 degrees (from 225 deg to -45 deg), every 5th long
for i in range(31):
    a = radians(225 - 270 * i / 30)
    long = i % 5 == 0
    L = 0.016 if long else 0.008
    rr = 0.068 - L / 2
    box(f"gauge_tick{i}", (0.0022 if long else 0.0013, 0.001, L), (GX + rr * cos(a), GY - 0.0205, GZ + rr * sin(a)),
        M_BLACK, 0, rot=(0, -(a - pi / 2), 0))
# red band near the top end
for i in range(8):
    a = radians(-45 + 4 * i)
    box(f"gauge_redzone{i}", (0.006, 0.001, 0.004), (GX + 0.072 * cos(a), GY - 0.0206, GZ + 0.072 * sin(a)),
        M_RED, 0, rot=(0, -(a - pi / 2), 0))
NEEDLE_A = radians(225 - 270 * 0.62)          # ~62% of scale: working pressure
box("gauge_needle", (0.004, 0.0015, 0.062), (GX + 0.024 * cos(NEEDLE_A), GY - 0.023, GZ + 0.024 * sin(NEEDLE_A)),
    M_BLACK, 0, rot=(0, -(NEEDLE_A - pi / 2), 0))
cyl("gauge_needle_cap", 0.006, 0.004, (GX, GY - 0.024, GZ), "Y", M_BLACK, 24, 0)
cyl("gauge_glass", 0.082, 0.003, (GX, GY - 0.027, GZ), "Y", M_GLASS, 96, 0)

# ---------- preview stage: base plate stub + floor ----------
box("skid_plate_stub", (1.35, 0.62, 0.03), (0.08, 0, 0.175), M_STEEL, 0.006)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0.16))
floor = bpy.context.active_object; floor.name = "preview_floor"; floor.data.materials.append(M_FLOOR)

# ---------- lights, world, camera ----------
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.012, 0.013, 0.014, 1); bg.inputs["Strength"].default_value = 1.0

def light(name, kind, loc, energy, size, color=(1, 1, 1), target=(0.05, 0, 0.9)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == "AREA": ld.size = size
    o = bpy.data.objects.new(name, ld); scene.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
light("key", "AREA", (-1.6, -2.2, 2.6), 260, 1.6, (1.0, 0.93, 0.82))
light("fill", "AREA", (2.4, -1.8, 1.4), 60, 2.0, (0.75, 0.85, 1.0))
light("rim", "AREA", (0.6, 2.2, 2.2), 260, 1.2, (1.0, 0.85, 0.65))

cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 50
cam = bpy.data.objects.new("cam", cam_d); scene.collection.objects.link(cam); scene.camera = cam

def shoot(fname, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    print("WROTE", scene.render.filepath)

scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = dev; prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices: d.use = True
                scene.cycles.device = "GPU"; print("GPU", dev); break
        except Exception:
            pass
except Exception as e:
    print("no gpu", e)
scene.cycles.samples = 96
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1400, 1050
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    pass

if not os.environ.get('LD_NO_RENDER'):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"stage1_pump_{TAG}.blend"))
    shoot(f"stage1_pump_{TAG}_front.png", (0.12, -3.3, 1.05), (0.08, 0, 0.92))
    shoot(f"stage1_pump_{TAG}_threequarter.png", (-2.1, -2.5, 1.75), (0.05, 0, 0.88))
    shoot(f"stage1_pump_{TAG}_closeup.png", (-0.55, -1.45, 2.05), (0.12, 0, 1.30))
    print("PARTS", len(parts))
