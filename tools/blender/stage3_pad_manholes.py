# Liquid Dumping - stage 3: cracked concrete pad (6 x 7 m), three open manholes with lids slid back, truck lane,
# weeds (no floor grate). Builds stages 1+2 first, moves the station to the back of the pad, renders.
# Placeable origin = the leveled ground under the pad center; the pad spans x -3..3, y -5..2 (front = -Y). It is
# modeled with its top at z 0, then the whole model is raised RAISE (0.10 m) to sit on the ground (see the raise block).
# Run: blender.exe -b -P stage3_pad_manholes.py -- <out_dir> <version_tag>
import os, random
os.environ["LD_NO_RENDER2"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(HERE, "stage2_motor_shed.py"), encoding="utf-8-sig").read(), "stage2_motor_shed.py", "exec"))

import bpy, bmesh, math
from math import radians, pi, sin, cos
from mathutils import Vector, Matrix, noise as mnoise

random.seed(7)

# ---------- move the station to the back of the pad (skid center -> x -0.5, y 1.2, bottom on z 0) ----------
station = bpy.data.objects.new("station", None); bpy.context.collection.objects.link(station)
for o in list(bpy.data.objects):
    if o is station or o.type in ("LIGHT", "CAMERA") or o.name == "preview_floor" or o.parent is not None:
        continue
    o.parent = station
station.location = (-1.0, 1.2, -0.04)
bpy.data.objects.remove(bpy.data.objects["preview_floor"])

PAD_X0, PAD_X1, PAD_Y0, PAD_Y1 = -3.0, 3.0, -5.0, 2.0
HOLES = [(-2.0, -0.8), (0.0, -0.8), (2.0, -0.8)]
HOLE_R, FRAME_R = 0.50, 0.60
TIP = (0.0, -3.0); GRATE = 0.5                 # grate half size

# ---------- pad material: realistic weathered concrete (tools/blender/pad_concrete.py) ----------
exec(compile(open(os.path.join(HERE, "pad_concrete.py"), encoding="utf-8-sig").read(), "pad_concrete.py", "exec"))
M_PAD = concrete_material(HOLES, TIP[1])
M_IRON = worn_mat("cast_iron_lid", (0.05, 0.043, 0.038), (0.15, 0.065, 0.028), 0.65, 0.9, 0.35, 0.0, 9.0, 0.50, 0.45, 0.45, 0.25)
M_SHAFT = worn_mat("shaft_wall", (0.05, 0.05, 0.048), (0.03, 0.035, 0.02), 0.9, 0.6, 0.0, 0.0, 4.0, 0.5, 0.4, 0.0, 0.8)
M_WEED = plain_mat("weeds_dry", (0.12, 0.14, 0.035), 0.7)
M_GROUND = worn_mat("forest_ground", (0.045, 0.04, 0.025), (0.03, 0.045, 0.015), 0.95, 0.95, 0, 0, 1.5, 0.5, 0.3, 0.0, 0.0)

# ---------- the pad: grid, holes cut out, broken jagged edges, solidified down ----------
NX, NY = 120, 140
bm = bmesh.new()
verts = {}
for j in range(NY + 1):
    for i in range(NX + 1):
        x = PAD_X0 + (PAD_X1 - PAD_X0) * i / NX
        y = PAD_Y0 + (PAD_Y1 - PAD_Y0) * j / NY
        z = 0.0
        edge_d = min(x - PAD_X0, PAD_X1 - x, y - PAD_Y0, PAD_Y1 - y)
        FALL = 0.15
        if edge_d < FALL:
            # broken border spread over the outer 15 cm (never more than the cells can take, so nothing folds)
            n = mnoise.noise(Vector((x * 1.3, y * 1.3, 3.1)))
            n2 = mnoise.noise(Vector((x * 3.0, y * 3.0, 9.3)))
            w = 1.0 - edge_d / FALL
            inset = (0.015 + 0.03 * (n + 1) / 2) * w
            cx = -1 if x - PAD_X0 < FALL else (1 if PAD_X1 - x < FALL else 0)
            cy = -1 if y - PAD_Y0 < FALL else (1 if PAD_Y1 - y < FALL else 0)
            x -= cx * inset; y -= cy * inset
            z -= (0.004 + 0.014 * (n2 + 1) / 2) * w * w
        verts[(i, j)] = bm.verts.new((x, y, z))
def inside_cut(cx, cy):
    for hx, hy in HOLES:
        if math.hypot(cx - hx, cy - hy) < HOLE_R + 0.06:
            return True
    return False
for j in range(NY):
    for i in range(NX):
        a, b, c, d = verts[(i, j)], verts[(i + 1, j)], verts[(i + 1, j + 1)], verts[(i, j + 1)]
        cxy = (a.co + c.co) / 2
        if inside_cut(cxy.x, cxy.y):
            continue
        bm.faces.new((a, b, c, d))
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
me = bpy.data.meshes.new("pad"); bm.to_mesh(me); bm.free()
pad = bpy.data.objects.new("pad_concrete", me); bpy.context.collection.objects.link(pad)
sol = pad.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.25; sol.offset = -1.0
pad.data.materials.append(M_PAD)
for p in pad.data.polygons: p.use_smooth = False

# chunks broken off the edge: a few loose concrete pieces lying around the edges
for k in range(9):
    side = random.choice(("x0", "x1", "y0"))
    if side == "x0": p = (PAD_X0 - 0.15 - random.random() * 0.3, random.uniform(PAD_Y0, PAD_Y1), 0)
    elif side == "x1": p = (PAD_X1 + 0.15 + random.random() * 0.3, random.uniform(PAD_Y0, PAD_Y1), 0)
    else: p = (random.uniform(PAD_X0, PAD_X1), PAD_Y0 - 0.15 - random.random() * 0.3, 0)
    s = random.uniform(0.07, 0.16)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=(p[0], p[1], s * 0.25))
    o = bpy.context.active_object; o.name = f"pad_rubble{k}"
    o.scale = (random.uniform(0.8, 1.4), random.uniform(0.8, 1.4), random.uniform(0.35, 0.6))
    o.rotation_euler = (random.random(), random.random(), random.random() * 6)
    o.data.materials.append(M_PAD)

# ---------- manholes: shaft, frame ring, sludge, lid slid back ----------
def ring(name, r_in, r_out, z_top, thick, mat, seg=96):
    bm = bmesh.new()
    vi = [bm.verts.new((r_in * cos(2 * pi * k / seg), r_in * sin(2 * pi * k / seg), z_top)) for k in range(seg)]
    vo = [bm.verts.new((r_out * cos(2 * pi * k / seg), r_out * sin(2 * pi * k / seg), z_top)) for k in range(seg)]
    for k in range(seg):
        bm.faces.new((vi[k], vi[(k + 1) % seg], vo[(k + 1) % seg], vo[k]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    s = o.modifiers.new("thick", "SOLIDIFY"); s.thickness = thick; s.offset = -1
    finish(o, mat, 0, smooth=False)
    return o

def checker_lid(name, r, thick, mat):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=r, radius2=r, depth=thick)
    step = 0.055
    n = int(r / step) + 1
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = i * step + (step / 2 if j % 2 else 0), j * step
            if math.hypot(x, y) < r - 0.06:
                bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.013, radius2=0.009, depth=0.008,
                                      matrix=Matrix.Translation((x, y, thick / 2 + 0.004)))
    # raised rim ring
    ret = bmesh.ops.create_cone(bm, cap_ends=False, segments=96, radius1=r - 0.015, radius2=r - 0.015, depth=0.01,
                                matrix=Matrix.Translation((0, 0, thick / 2 + 0.005)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    finish(o, mat, 0)
    return o

for k, (hx, hy) in enumerate(HOLES):
    # shaft wall (open tube, seen from inside); the sewage surface is added after the raise below
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=HOLE_R + 0.01, radius2=HOLE_R + 0.01, depth=1.1,
                          matrix=Matrix.Translation((0, 0, -0.55)))
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f"manhole_shaft{k}"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(f"manhole_shaft{k}", me); bpy.context.collection.objects.link(o)
    o.location = (hx, hy, 0); finish(o, M_SHAFT, 0)
    # cast iron frame flush with the pad
    fr = ring(f"manhole_frame{k}", HOLE_R, FRAME_R, 0.006, 0.05, M_IRON); fr.location = (hx, hy, 0)
    lip = ring(f"manhole_frame_lip{k}", HOLE_R - 0.02, HOLE_R + 0.005, 0.0, 0.05, M_IRON); lip.location = (hx, hy, -0.03)
    # lid: off and slid back toward the pump, resting on the frame at the front and the pad at the back
    # (no clipping: the lid underside is a plane from its back edge on the pad (z 0) up over the frame's back rim
    # at y = hy + FRAME_R, z = FRAME_TOP; the skid/hose 1 m behind leave no room to slide it fully clear)
    LID_R, LID_T, LID_OFF, FRAME_TOP = HOLE_R - 0.01, 0.04, 0.68, 0.056
    y_back = hy + LID_OFF + LID_R
    tilt = math.atan2(FRAME_TOP + 0.003, y_back - (hy + FRAME_R))
    lid = checker_lid(f"manhole_lid{k}", LID_R, LID_T, M_IRON)
    lid.location = (hx + random.uniform(-0.06, 0.06), hy + LID_OFF,
                    LID_R * math.sin(tilt) + (LID_T / 2) * math.cos(tilt) + 0.002)
    lid.rotation_mode = "ZXY"              # spin about its own axis first, then tilt back edge down
    lid.rotation_euler = (-tilt, radians(random.uniform(-1, 1)) * 0.2, radians(random.uniform(0, 360)))
    # pry slot on the lid
    box(f"manhole_lid_slot{k}", (0.06, 0.018, 0.01), (0, 0, 0), M_BLACK, 0.002)
    slot = bpy.data.objects[f"manhole_lid_slot{k}"]; slot.parent = lid; slot.location = (0, HOLE_R - 0.07, 0.022)

# (no grate: the user wants only the manholes; trucks pull up beside them and unload into them)

# ---------- weeds in cracks and along the broken edges ----------
def tuft(name, loc, h, n=9):
    bm = bmesh.new()
    for b in range(n):
        a = random.random() * 2 * pi
        lean = random.uniform(0.1, 0.5)
        hh = h * random.uniform(0.5, 1.0)
        w = 0.008
        base = Vector((random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03), 0))
        tip = base + Vector((cos(a) * lean * hh, sin(a) * lean * hh, hh))
        side = Vector((-sin(a), cos(a), 0)) * w
        v1 = bm.verts.new(base - side); v2 = bm.verts.new(base + side); v3 = bm.verts.new(tip)
        bm.faces.new((v1, v2, v3))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    o.location = loc; o.data.materials.append(M_WEED)
    return o

k = 0
for _ in range(34):                         # along the edges
    side = random.random()
    if side < 0.3: p = (PAD_X0 + random.uniform(0.0, 0.12), random.uniform(PAD_Y0, PAD_Y1))
    elif side < 0.6: p = (PAD_X1 - random.uniform(0.0, 0.12), random.uniform(PAD_Y0, PAD_Y1))
    elif side < 0.85: p = (random.uniform(PAD_X0, PAD_X1), PAD_Y0 + random.uniform(0.0, 0.12))
    else: p = (random.uniform(PAD_X0, PAD_X1), PAD_Y1 - random.uniform(0.0, 0.1))
    tuft(f"weed{k}", (p[0], p[1], -0.01), random.uniform(0.12, 0.3)); k += 1
for _ in range(26):                         # scattered in cracks (not in the wheel tracks)
    p = (random.uniform(PAD_X0 + 0.3, PAD_X1 - 0.3), random.uniform(PAD_Y0 + 0.3, PAD_Y1 - 0.3))
    if abs(p[1] - TIP[1]) < 1.4 or math.hypot(p[0] - 0, p[1] - 1.2) < 1.3:
        continue
    tuft(f"weed{k}", (p[0], p[1], 0), random.uniform(0.06, 0.16), 6); k += 1
for hx, hy in HOLES:                        # around the manhole frames
    for _ in range(3):
        a = random.uniform(pi * 1.1, pi * 1.9)
        tuft(f"weed{k}", (hx + (FRAME_R + 0.02) * cos(a), hy + (FRAME_R + 0.02) * sin(a), 0), random.uniform(0.08, 0.2), 7); k += 1

# ---------- sit the slab ON the leveled ground, drive-on ramps in the lane, sewage in the manholes ----------
# The game levels the terrain to the placeable origin (PlaceableLeveling: world Y of the levelArea nodes). A pad top at
# 0 is coplanar with that ground (z-fighting) and anything below 0 is hidden by terrain. So the whole model (not the
# loose rubble on the ground) goes up RAISE, the sewage surface sits SEWAGE_Z above the ground, and the two ends the
# truck crosses (x = +-3, lane strip only) slope down to the ground; every other edge stays square.
RAISE, SEWAGE_Z = 0.10, 0.035
RAMP, LANE_Y0, LANE_Y1, RAMP_SIDE = 0.40, -4.5, -1.5, 0.10
scene["ld_raise"], scene["ld_ramp"], scene["ld_lane_y0"], scene["ld_lane_y1"], scene["ld_ramp_side"] = \
    RAISE, RAMP, LANE_Y0, LANE_Y1, RAMP_SIDE        # export_i3d.py builds the pad collision from these
for o in list(bpy.data.objects):
    if o.parent is not None or o.type in ("LIGHT", "CAMERA") or o.name.startswith("pad_rubble"):
        continue
    o.location.z += RAISE

def ramp_drop(x, y):
    t = (abs(x) - (PAD_X1 - RAMP)) / RAMP
    if t <= 0: return 0.0
    t = min(t, 1.0); t = t * t * (3 - 2 * t)
    d = min(y - LANE_Y0, LANE_Y1 - y)                # inside the lane strip = full ramp, outside = square edge
    w = max(0.0, min(1.0, d / RAMP_SIDE + 1.0))
    return (RAISE - 0.01) * t * w

for v in pad.data.vertices:
    v.co.z -= ramp_drop(v.co.x, v.co.y)
for o in bpy.data.objects:
    if o.name.startswith("weed"):
        o.location.z -= ramp_drop(o.location.x, o.location.y)

def sewage_mat():
    m = bpy.data.materials.new("sewage"); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = principled(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    def noi(scale, det, dist=0.0):
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = det; n.inputs["Distortion"].default_value = dist
        L(tc.outputs["Object"], n.inputs["Vector"]); return n
    def ramp(src, a, b_, c0, c1):
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = a; r.color_ramp.elements[1].position = b_
        r.color_ramp.elements[0].color = c0; r.color_ramp.elements[1].color = c1
        L(src, r.inputs["Fac"]); return r
    body = ramp(noi(4.0, 6, 1.5).outputs["Fac"], 0.35, 0.7, (0.030, 0.022, 0.010, 1), (0.055, 0.050, 0.018, 1))
    scum_n = noi(7.0, 8, 3.0)
    scum = ramp(scum_n.outputs["Fac"], 0.58, 0.66, (0, 0, 0, 1), (1, 1, 1, 1))
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L(body.outputs["Color"], mix.inputs["A"]); mix.inputs["B"].default_value = (0.11, 0.10, 0.045, 1)
    L(scum.outputs["Color"], mix.inputs["Factor"])
    L(mix.outputs["Result"], b.inputs["Base Color"])
    rough = ramp(scum_n.outputs["Fac"], 0.58, 0.66, (0.12, 0.12, 0.12, 1), (0.65, 0.65, 0.65, 1))
    L(rough.outputs["Color"], b.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.004
    L(scum_n.outputs["Fac"], bump.inputs["Height"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    return m

M_SEWAGE = sewage_mat()
for k, (hx, hy) in enumerate(HOLES):
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=HOLE_R + 0.01, fill_type="NGON", location=(hx, hy, SEWAGE_Z))
    s = bpy.context.active_object; s.name = f"manhole_sewage{k}"; s.data.materials.append(M_SEWAGE)

# ---------- surrounding ground ----------
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, -1.5, 0.0))   # = the leveled terrain
g = bpy.context.active_object; g.name = "preview_ground"; g.data.materials.append(M_GROUND)

# ---------- light: overcast dusk + a work lamp feel ----------
for o in list(bpy.data.objects):
    if o.type == "LIGHT":
        bpy.data.objects.remove(o)
bg.inputs["Color"].default_value = (0.05, 0.06, 0.075, 1); bg.inputs["Strength"].default_value = 1.0
sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.energy = 1.5; sun_d.color = (1.0, 0.9, 0.78); sun_d.angle = radians(8)
sun = bpy.data.objects.new("sun", sun_d); scene.collection.objects.link(sun)
sun.rotation_euler = (radians(52), radians(18), radians(-35))
light("lamp", "AREA", (-1.0, -1.5, 3.0), 350, 1.5, (1.0, 0.82, 0.55), target=(-0.5, 0.5, 0.5))

cam_d.lens = 35
if not os.environ.get("LD_NO_RENDER3"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"stage3_{TAG}.blend"))
    shoot(f"stage3_{TAG}_overview.png", (-6.2, -9.0, 5.2), (0.0, -1.2, 0.3))
    shoot(f"stage3_{TAG}_front_right.png", (6.0, -7.5, 3.0), (0.0, -0.8, 0.5))
    shoot(f"stage3_{TAG}_manholes.png", (-0.6, -3.4, 1.7), (0.0, -0.5, 0.0))
    # top view (orthographic) to compare with the layout mockup
    cam_d.type = "ORTHO"; cam_d.ortho_scale = 8.6
    scene.render.resolution_x, scene.render.resolution_y = 1050, 1225
    shoot(f"stage3_{TAG}_top.png", (0.0, -1.5, 12.0), (0.0, -1.5, 0.0))
    print("PARTS", len(parts))
