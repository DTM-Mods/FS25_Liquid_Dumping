# Liquid Dumping - stage 2: electric motor, shed (posts + corrugated gable roof), skid frame, coiled ribbed hose.
# Builds stage 1 first (stage1_pump.py, no render), then adds stage 2 and renders.
# Run: blender.exe -b -P stage2_motor_shed.py -- <out_dir> <version_tag>
import os, sys, math
os.environ["LD_NO_RENDER"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
exec(compile(open(os.path.join(HERE, "stage1_pump.py"), encoding="utf-8-sig").read(), "stage1_pump.py", "exec"))

import bpy, bmesh
from math import radians, pi, sin, cos
from mathutils import Vector

# ---------- more materials ----------
M_MOTOR = worn_mat("motor_gray", (0.055, 0.06, 0.06), RUST, 0.5, 0.9, 0.3, 0.0, 8.0, 0.66, 0.35, 0.6, 0.35)
M_FRAME = worn_mat("frame_rust", (0.09, 0.085, 0.08), RUST, 0.6, 0.9, 0.5, 0.0, 6.0, 0.42, 0.35, 0.8, 0.8)
M_ROOF = worn_mat("roof_corrugated", (0.20, 0.22, 0.22), RUST, 0.45, 0.9, 0.8, 0.0, 4.0, 0.47, 0.35, 0.6, 0.9)
M_HOSE = worn_mat("hose_rubber", (0.045, 0.047, 0.045), (0.11, 0.10, 0.08), 0.6, 0.8, 0.0, 0.0, 5.0, 0.6, 0.4, 0.3, 0.2)
M_SHED = worn_mat("shed_old_yellow_paint", (0.27, 0.19, 0.035), RUST, 0.65, 0.9, 0.0, 0.0, 6.5, 0.45, 0.5, 1.0, 1.0)
M_GRILLE = plain_mat("fan_grille_dark", (0.015, 0.015, 0.015), 0.6, 0.5)

# remove the stand-in plate, move the preview floor to the bottom of the skid
_stub = bpy.data.objects["skid_plate_stub"]
parts[:] = [p for p in parts if p is not _stub]
bpy.data.objects.remove(_stub)
bpy.data.objects["preview_floor"].location.z = 0.04

# ---------- skid frame (z 0.04 .. 0.20) ----------
SX0, SX1, SY = -0.72, 1.72, 0.40          # x extent, half width
SL = SX1 - SX0; SXC = (SX0 + SX1) / 2
box("skid_deck", (SL, 2 * SY, 0.018), (SXC, 0, 0.191), M_FRAME, 0.004)
for s in (-1, 1):
    # C-channel side beams: web + top/bottom flanges
    box(f"skid_beam_web{s}", (SL, 0.012, 0.16), (SXC, s * (SY - 0.006), 0.12), M_FRAME, 0.003)
    box(f"skid_beam_flange_top{s}", (SL, 0.07, 0.012), (SXC, s * (SY - 0.035), 0.194), M_FRAME, 0.003)
    box(f"skid_beam_flange_bot{s}", (SL, 0.07, 0.012), (SXC, s * (SY - 0.035), 0.046), M_FRAME, 0.003)
    # rivet row along the beam
    n = 22
    for i in range(n):
        x = SX0 + 0.06 + (SL - 0.12) * i / (n - 1)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.009, location=(x, s * (SY + 0.001), 0.12))
        o = bpy.context.active_object; o.name = f"skid_rivet{s}_{i}"; o.scale = (1, 0.45, 1)
        finish(o, M_FRAME, 0)
for x in (SX0 + 0.006, SX1 - 0.006):
    box(f"skid_end_web{x:.2f}", (0.012, 2 * SY, 0.16), (x, 0, 0.12), M_FRAME, 0.003)
for x in (-0.25, 0.42, 1.05):
    box(f"skid_cross{x:.2f}", (0.06, 2 * SY - 0.03, 0.10), (x, 0, 0.13), M_FRAME, 0.003)
# lifting lugs at the corners
for x in (SX0 + 0.12, SX1 - 0.12):
    for s in (-1, 1):
        box(f"skid_lug{x:.2f}{s}", (0.08, 0.012, 0.07), (x, s * (SY + 0.007), 0.17), M_FRAME, 0.004)

# ---------- electric motor (TEFC, shaft to -X, axis at SH) ----------
MX0, MX1, MR = 0.74, 1.32, 0.20
MXC = (MX0 + MX1) / 2
cyl("motor_body", MR, MX1 - MX0, (MXC, 0, SH), "X", M_MOTOR, 96, 0.006)
# cooling fins along the body
NF = 28
for i in range(NF):
    a = 2 * pi * i / NF
    if -0.35 < sin(a) < 0.35 and cos(a) < 0:      # leave the bottom free above the feet
        continue
    box(f"motor_fin{i}", (MX1 - MX0 - 0.06, 0.008, 0.035),
        (MXC, (MR + 0.014) * cos(a), SH + (MR + 0.014) * sin(a)), M_MOTOR, 0.002, rot=(a - pi / 2, 0, 0))
# drive-end bell + shaft
cyl("motor_end_bell_de", MR * 0.92, 0.07, (MX0 - 0.025, 0, SH), "X", M_MOTOR, 96, 0.012)
cyl("motor_bearing_cap", 0.07, 0.03, (MX0 - 0.07, 0, SH), "X", M_MOTOR, 48, 0.005)
cyl("motor_shaft", 0.03, 0.08, (MX0 - 0.10, 0, SH), "X", M_STEEL, 32, 0.002)
cyl("coupling_motor_half", 0.075, 0.05, (0.705, 0, SH), "X", M_STEEL, 48, 0.005)
# non-drive end + fan cowl with grille rings
cyl("motor_end_bell_nde", MR * 0.95, 0.05, (MX1 + 0.02, 0, SH), "X", M_MOTOR, 96, 0.01)
cyl("fan_cowl", MR * 1.04, 0.16, (MX1 + 0.12, 0, SH), "X", M_MOTOR, 96, 0.012)
cyl("fan_cowl_grille", MR * 0.95, 0.01, (MX1 + 0.202, 0, SH), "X", M_GRILLE, 96, 0)
for k, rr in enumerate((0.06, 0.10, 0.14, 0.175)):
    torus(f"fan_grille_ring{k}", rr, 0.006, (MX1 + 0.205, 0, SH), "X", M_MOTOR, 72, 10)
for i in range(6):
    a = 2 * pi * i / 6
    box(f"fan_grille_spoke{i}", (0.008, 0.01, 0.18), (MX1 + 0.205, 0.09 * cos(a), SH + 0.09 * sin(a)),
        M_MOTOR, 0.002, rot=(a - pi / 2, 0, 0))
# feet
for x in (MX0 + 0.08, MX1 - 0.08):
    box(f"motor_foot{x:.2f}", (0.08, 0.46, 0.035), (x, 0, 0.29), M_MOTOR, 0.006)
    for s in (-1, 1):
        box(f"motor_foot_web{x:.2f}{s}", (0.06, 0.025, 0.16), (x, s * 0.14, 0.37), M_MOTOR, 0.006)
        cyl(f"motor_foot_bolt{x:.2f}{s}", 0.014, 0.03, (x, s * 0.2, 0.32), "Z", M_STEEL, 6, 0.002)
box("motor_base_plinth", (0.72, 0.52, 0.08), (MXC + 0.04, 0, 0.23), M_FRAME, 0.008)
# terminal box with lid + cable gland + conduit going down
box("terminal_box", (0.16, 0.14, 0.10), (MXC - 0.05, 0, SH + MR + 0.05), M_MOTOR, 0.008)
box("terminal_lid", (0.175, 0.155, 0.018), (MXC - 0.05, 0, SH + MR + 0.108), M_MOTOR, 0.005)
cyl("cable_gland", 0.018, 0.04, (MXC - 0.05, 0.085, SH + MR + 0.04), "Y", M_BRASS, 24, 0.002)
pipe("conduit", [(MXC - 0.05, 0.10, SH + MR + 0.04), (MXC - 0.05, 0.16, SH + MR + 0.04),
                 (MXC - 0.05, 0.27, SH + MR - 0.06), (MXC - 0.05, 0.30, 0.32), (MXC - 0.05, 0.30, 0.20)],
     0.014, M_STEEL)
# lifting eye
torus("motor_lift_eye", 0.035, 0.009, (MXC + 0.12, 0, SH + MR + 0.06), "Y", M_STEEL, 32, 10)
# rating plate
box("motor_rating_plate", (0.09, 0.003, 0.05), (MXC + 0.08, -(MR + 0.03), SH + 0.02), M_BRASS, 0.001)
# coupling guard (half shell over the coupling)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.12, depth=0.20, location=(0.66, 0, SH), rotation=(0, pi / 2, 0))
g = bpy.context.active_object; g.name = "coupling_guard"
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
bm = bmesh.new(); bm.from_mesh(g.data)
# keep only the upper half of the side wall (no caps): an open half shell over the coupling
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z < 0.0 or abs(f.normal.x) > 0.5],
                 context="FACES")
bm.to_mesh(g.data); bm.free()
sol = g.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.006
finish(g, M_FRAME, 0)

# ---------- shed: posts, rails, corrugated gable roof (ridge along X) ----------
PX0, PX1, PY = 0.58, 1.62, 0.38             # post positions
EAVE, RIDGE = 1.45, 1.75
for x in (PX0, PX1):
    for s in (-1, 1):
        box(f"shed_post{x:.2f}{s}", (0.05, 0.05, EAVE - 0.2), (x, s * PY, 0.2 + (EAVE - 0.2) / 2), M_FRAME, 0.004)
        box(f"shed_post_base{x:.2f}{s}", (0.10, 0.10, 0.012), (x, s * PY, 0.206), M_FRAME, 0.003)
for s in (-1, 1):
    box(f"shed_eave_rail{s}", (PX1 - PX0 + 0.05, 0.05, 0.05), ((PX0 + PX1) / 2, s * PY, EAVE), M_FRAME, 0.004)
    box(f"shed_mid_rail{s}", (PX1 - PX0, 0.035, 0.035), ((PX0 + PX1) / 2, s * PY, 0.95), M_FRAME, 0.004)
for x in (PX0, PX1):
    box(f"shed_tie{x:.2f}", (0.05, 2 * PY, 0.05), (x, 0, EAVE), M_FRAME, 0.004)
    # gable rafters
    L = math.hypot(PY + 0.05, RIDGE - EAVE)
    ang = math.atan2(RIDGE - EAVE, PY)
    for s in (-1, 1):
        box(f"shed_rafter{x:.2f}{s}", (0.04, L, 0.04), (x, s * PY / 2, (EAVE + RIDGE) / 2 - 0.005), M_FRAME, 0.004,
            rot=(-s * ang, 0, 0))
box("shed_ridge_beam", (PX1 - PX0 + 0.05, 0.04, 0.04), ((PX0 + PX1) / 2, 0, RIDGE + 0.01), M_FRAME, 0.004)
# diagonal brace on the back wall
bl = math.hypot(PX1 - PX0, EAVE - 0.95)
box("shed_back_brace", (bl, 0.03, 0.03), ((PX0 + PX1) / 2, PY, (EAVE + 0.95) / 2), M_FRAME, 0.003,
    rot=(0, -math.atan2(EAVE - 0.95, PX1 - PX0), 0))

def corrugated_sheet(name, x0, x1, y_lo, z_lo, y_hi, z_hi, pitch=0.076, amp=0.012, thick=0.003):
    """Sheet from the low edge (eave) to the high edge (ridge); corrugations run down the slope (wave along X)."""
    bm = bmesh.new()
    nx = int((x1 - x0) / (pitch / 8)) + 1
    ny = 6
    grid = []
    v_up = Vector((0, y_hi - y_lo, z_hi - z_lo))
    nrm = Vector((0, -(z_hi - z_lo), (y_hi - y_lo))).normalized()
    if nrm.z < 0: nrm = -nrm
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            w = amp * sin(2 * pi * (x - x0) / pitch)
            p = Vector((x, y_lo, z_lo)) + v_up * (j / ny) + nrm * w
            row.append(bm.verts.new(p))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = thick; sol.offset = 0
    finish(o, M_ROOF, 0)
    # a few bent, uneven sheets: tilt slightly
    return o

OH = 0.14                                   # overhang
for s in (-1, 1):
    # each side made of 2 overlapping sheets, slightly different, one a bit lifted (old roof)
    corrugated_sheet(f"roof_sheet_a{s}", PX0 - OH, (PX0 + PX1) / 2 + 0.04, s * (PY + OH), EAVE + 0.035 - OH * 0.6,
                     0.0, RIDGE + 0.045)
    corrugated_sheet(f"roof_sheet_b{s}", (PX0 + PX1) / 2 - 0.04, PX1 + OH, s * (PY + OH), EAVE + 0.045 - OH * 0.6,
                     s * 0.01, RIDGE + 0.055)
# ridge cap
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.06, depth=PX1 - PX0 + 2 * OH, location=((PX0 + PX1) / 2, 0, RIDGE + 0.05),
                                    rotation=(0, pi / 2, 0))
rc = bpy.context.active_object; rc.name = "roof_ridge_cap"; rc.scale = (0.35, 1, 1)
bpy.ops.object.transform_apply(scale=True)
finish(rc, M_ROOF, 0)

# ---------- ribbed hose coiled on the ground (right of the skid) ----------
HR = 0.055                                  # hose radius
HZ = 0.04 + HR                              # lying on the floor
cx, cy, R = 2.36, -0.05, 0.50
pts = [(SX1 - 0.06, 0.15, 0.26), (SX1 + 0.08, 0.12, 0.17), (SX1 + 0.16, 0.02, HZ)]
for k in range(0, 49):
    a = pi + radians(250) * k / 48            # one open loop, counter-clockwise, no self-crossing
    pts.append((cx + R * cos(a), cy + R * sin(a), HZ))
a_end = pi + radians(250)
tang = Vector((-sin(a_end), cos(a_end), 0))
last = Vector(pts[-1])
pts += [tuple(last + tang * 0.25), tuple(last + tang * 0.45)]
cu = bpy.data.curves.new("hose_path", "CURVE"); cu.dimensions = "3D"
sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1)
for i, p in enumerate(pts):
    sp.points[i].co = (*p, 1)
sp.use_endpoint_u = True; sp.order_u = 4
path = bpy.data.objects.new("hose_path", cu); bpy.context.collection.objects.link(path)
# one rib segment, arrayed along X and bent onto the path
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=HR * 0.93, radius2=HR * 0.93, depth=0.03,
                      matrix=__import__("mathutils").Matrix.Rotation(pi / 2, 4, "Y"))
seg_me = bpy.data.meshes.new("hose_seg"); bm.to_mesh(seg_me); bm.free()
seg = bpy.data.objects.new("hose_ribbed", seg_me); bpy.context.collection.objects.link(seg)
bpy.context.view_layer.objects.active = seg
bpy.ops.mesh.primitive_torus_add(major_radius=HR * 0.93, minor_radius=HR * 0.14, major_segments=24, minor_segments=8,
                                 location=(0, 0, 0), rotation=(0, pi / 2, 0))
rib = bpy.context.active_object
bpy.ops.object.select_all(action="DESELECT"); rib.select_set(True); seg.select_set(True)
bpy.context.view_layer.objects.active = seg; bpy.ops.object.join()
arr = seg.modifiers.new("arr", "ARRAY"); arr.fit_type = "FIT_CURVE"; arr.curve = path
arr.use_relative_offset = False; arr.use_constant_offset = True; arr.constant_offset_displace = (0.03, 0, 0)
arr.use_merge_vertices = True; arr.merge_threshold = 0.002
crv = seg.modifiers.new("crv", "CURVE"); crv.object = path; crv.deform_axis = "POS_X"
finish(seg, M_HOSE, 0)
path.hide_render = True
# brass couplings at both ends
end = Vector(pts[-1]); prev = Vector(pts[-2]); d = (end - prev).normalized()
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=HR * 1.25, depth=0.13, location=end + d * 0.05)
c = bpy.context.active_object; c.name = "hose_coupling_end"
c.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); finish(c, M_BRASS, 0.004)
bpy.ops.mesh.primitive_torus_add(major_radius=HR * 1.3, minor_radius=0.012, major_segments=48, minor_segments=10,
                                 location=end + d * 0.10)
c2 = bpy.context.active_object; c2.name = "hose_coupling_ring"
c2.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); finish(c2, M_BRASS, 0)
cyl("hose_skid_nipple", HR * 1.2, 0.10, (SX1 - 0.08, 0.15, 0.26), "X", M_BRASS, 48, 0.004)

# shed frame: old faded yellow paint, mostly rusted through
for o in parts:
    if o.name.startswith(("shed_", "roof_")):
        o.data.materials.clear(); o.data.materials.append(M_SHED)

# ---------- render ----------
if not os.environ.get('LD_NO_RENDER2'):
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name == "key":
            o.location = (-1.2, -3.2, 3.2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"stage2_{TAG}.blend"))
    shoot(f"stage2_{TAG}_front.png", (0.75, -5.2, 1.15), (0.75, 0, 0.82))
    shoot(f"stage2_{TAG}_threequarter.png", (-2.6, -3.9, 2.3), (0.7, 0, 0.75))
    shoot(f"stage2_{TAG}_right.png", (4.2, -3.2, 2.0), (1.4, 0, 0.6))
    print("PARTS", len(parts))
