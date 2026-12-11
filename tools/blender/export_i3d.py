# Liquid Dumping - game export: turns the stage 3 scene into placeables/liquidDrain/liquidDrain.i3d.
# Bakes the procedural materials to textures (diffuse + normal), joins the parts into three meshes (pad, iron,
# station) plus the moving gauge needle, adds the placeable's helper nodes and collisions, exports with the GIANTS
# I3D exporter 10.0.2 (headless) and writes the i3dMappings into liquidDrain.xml.
#
# Run: blender.exe -b <docs/previews/stage3/stage3_v4.blend> -P export_i3d.py -- <mod_dir> <work_dir> [--dry]
import bpy, bmesh, os, sys, subprocess, re
import xml.etree.ElementTree as ET
from math import radians
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MOD = os.path.abspath(argv[0]); WORK = os.path.abspath(argv[1]); DRY = "--dry" in argv
OUT_DIR = os.path.join(MOD, "placeables", "liquidDrain")
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True); os.makedirs(WORK, exist_ok=True)
TEXTURE_TOOL = r"C:\Program Files\GIANTS Software\GIANTS_Editor_10.0.14\tools\textureTool.exe"
SHIFT = Vector((0.0, 1.5, 0.0))          # pad center (0, -1.5) -> placeable origin
GAUGE_TURN = radians(270 * 0.62)         # stage 1 modeled the needle at 62 % of the scale

scene = bpy.context.scene
# stage 3 stores how far the slab sits above the leveled ground and where the drive-on ramps are
RAISE = float(scene.get("ld_raise", 0.0))
RAMP = float(scene.get("ld_ramp", 0.4)); LANE_Y0 = float(scene.get("ld_lane_y0", -4.5)) + SHIFT.y
LANE_Y1 = float(scene.get("ld_lane_y1", -1.5)) + SHIFT.y; RAMP_SIDE = float(scene.get("ld_ramp_side", 0.1))
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev_type in ("HIP", "CUDA", "OPTIX"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
            if any(d.type == dev_type for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                scene.cycles.device = "GPU"
                break
        except TypeError:
            pass
except KeyError:
    pass


def log(*a):
    print("[export]", *a, flush=True)


# ---------- clean the preview scene ----------
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA") or o.name.startswith("preview_") or o.name == "gauge_glass":
        bpy.data.objects.remove(o)

needle_src = bpy.data.objects["gauge_needle"]
cap = bpy.data.objects["gauge_needle_cap"]
gauge_center = cap.matrix_world.translation.copy()


def descendants(o):
    out = []
    for c in o.children:
        out.append(c); out.extend(descendants(c))
    return out


meshy = lambda o: o.type in ("MESH", "CURVE")
station_objs = [o for o in descendants(bpy.data.objects["station"]) if meshy(o) and o is not needle_src]
pad_objs = [bpy.data.objects["pad_concrete"]]
sewage_objs = [o for o in bpy.data.objects if o.name.startswith("manhole_sewage")]
iron_objs = [o for o in bpy.data.objects if meshy(o) and o not in station_objs and o is not needle_src
             and o.name != "pad_concrete" and o not in sewage_objs]
# pad at 4096: the whole 6 x 7 m slab is one texture, the concrete detail needs the pixels (user-approved look)
# sewage on its own small texture so it can have its own wet, glossy material
GROUPS = [("station", station_objs, 2048), ("pad", pad_objs, 4096), ("iron", iron_objs, 2048),
          ("sewage", sewage_objs, 512)]
ROUGHNESS = {"sewage": 0.3}
for name, objs, _ in GROUPS:
    log(name, len(objs), "objects")


def to_single_mesh(name, objs):
    """Duplicates the objects, applies modifiers/curves and world transforms, joins them into one mesh."""
    bpy.ops.object.select_all(action="DESELECT")
    dg = bpy.context.evaluated_depsgraph_get()
    bm_all = bmesh.new()
    mats = []
    for o in objs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        if me is None:
            continue
        me.transform(o.matrix_world)
        offset = len(mats)
        local = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            local.append(mats.index(m))
        bm = bmesh.new(); bm.from_mesh(me)
        for f in bm.faces:
            f.material_index = local[f.material_index] if f.material_index < len(local) else 0
        tmp = bpy.data.meshes.new("tmp"); bm.to_mesh(tmp); bm.free()
        bm_all.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        ev.to_mesh_clear()
    me = bpy.data.meshes.new(name)
    bm_all.to_mesh(me); bm_all.free()
    for m in mats:
        me.materials.append(m)
    obj = bpy.data.objects.new(name, me); scene.collection.objects.link(obj)
    return obj


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


baked = {}
for name, objs, size in GROUPS:
    obj = to_single_mesh(name, objs)
    if name == "pad":
        # the slab's underside is never seen: drop it; then merge the flat inside of the grid
        bm = bmesh.new(); bm.from_mesh(obj.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9 and f.calc_center_median().z < -0.1],
                         context="FACES")
        bm.to_mesh(obj.data); bm.free()
        dec = obj.modifiers.new("dec", "DECIMATE"); dec.decimate_type = "DISSOLVE"; dec.angle_limit = radians(0.6)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier="dec")
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode="OBJECT")
    if name == "station":
        # 165k triangles from the stage scripts (hose rings, fins, bolts): collapse to about 40 %
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.select_all(action="DESELECT"); obj.select_set(True)
        dec = obj.modifiers.new("dec", "DECIMATE"); dec.decimate_type = "COLLAPSE"; dec.ratio = 0.4
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier="dec")
    log(name, "triangles", tri_count(obj))
    baked[name] = (obj, size)

_mw = needle_src.matrix_world.copy()      # keep the needle where it is when its parents go
needle_src.parent = None; needle_src.matrix_world = _mw
if DRY:
    log("dry run done"); sys.exit(0)


# ---------- UVs and bake ----------
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.bake.margin = 8
scene.render.bake.use_clear = True


def bake(obj, size, name):
    log("uv", name)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=radians(60), island_margin=0.004, area_weight=0.0, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    log("uv done", name)
    # a metallic surface has no diffuse color (bakes black): bake brass and steel as if painted their base color
    for m in obj.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                inp = n.inputs["Metallic"]
                for link in list(inp.links):
                    m.node_tree.links.remove(link)
                inp.default_value = 0.0
    results = {}
    for kind, bake_type, colorspace in (("diffuse", "DIFFUSE", "sRGB"), ("normal", "NORMAL", "Non-Color")):
        img = bpy.data.images.new(f"{name}_{kind}", size, size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = colorspace
        for m in obj.data.materials:
            nt = m.node_tree
            n = nt.nodes.get("__bake__") or nt.nodes.new("ShaderNodeTexImage")
            n.name = "__bake__"; n.image = img
            nt.nodes.active = n
        kw = {"type": bake_type, "margin": 8, "use_clear": True}
        if bake_type == "DIFFUSE":
            kw["pass_filter"] = {"COLOR"}
        else:
            kw["normal_space"] = "TANGENT"
        log("bake", name, kind)
        bpy.ops.object.bake(**kw)
        png = os.path.join(WORK, f"liquidDrain_{name}_{kind}.png")
        img.filepath_raw = png; img.file_format = "PNG"; img.save()
        results[kind] = png
    for m in obj.data.materials:
        nt = m.node_tree
        n = nt.nodes.get("__bake__")
        if n is not None:
            nt.nodes.remove(n)
    return results


def to_dds(png, kind):
    dds = os.path.join(TEX_DIR, os.path.splitext(os.path.basename(png))[0] + ".dds")
    r = subprocess.run([TEXTURE_TOOL, "-inputs", png, "-targetFile", dds, "-ignoreTimestamp", "-silent"],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not os.path.exists(dds):
        raise RuntimeError("textureTool failed: " + r.stdout + r.stderr)
    log("wrote", dds, os.path.getsize(dds))
    return dds


def game_material(name, diffuse_dds, normal_dds, roughness=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(diffuse_dds)
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(normal_dds)
    tn.image.colorspace_settings.name = "Non-Color"
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Emission Color"].default_value = (0, 0, 0, 1)
    return m


for name, (obj, size) in baked.items():
    pngs = bake(obj, size, name)
    mat = game_material(f"liquidDrain_{name}_mat", to_dds(pngs["diffuse"], "diffuse"), to_dds(pngs["normal"], "normal"),
                        ROUGHNESS.get(name, 0.85))
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.material_index = 0
    obj.name = f"{name}Visual"
    obj["i3D_collision"] = False

# ---------- needle: back to zero, on a pivot at the gauge center ----------
rot_back = (Matrix.Translation(gauge_center) @ Matrix.Rotation(-GAUGE_TURN, 4, "Y")
            @ Matrix.Translation(-gauge_center))
needle_src.matrix_world = rot_back @ needle_src.matrix_world
for mod in list(needle_src.modifiers):
    pass
nmat = bpy.data.materials.new("liquidDrain_needle_mat"); nmat.use_nodes = True
nb = next(n for n in nmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
nb.inputs["Base Color"].default_value = (0.03, 0.03, 0.03, 1)
nb.inputs["Emission Color"].default_value = (0, 0, 0, 1)
needle_src.data.materials.clear(); needle_src.data.materials.append(nmat)
needle_src.name = "gaugeNeedleVisual"
needle_src["i3D_collision"] = False

# Carry only the baked meshes and the needle into an empty file: deleting or unlinking the ~400 source
# objects crashed Blender 5.2 headless, and a partial write of the ORIGINAL materials remapped them all to one
# ('loopback usage' error). After the bake the meshes only use the simple image materials, which carry fine.
names = {g: o.name for g, (o, _) in baked.items()}; sizes = {g: s for g, (_, s) in baked.items()}
needle_name = needle_src.name
joined = os.path.join(WORK, "joined.blend")
bpy.data.libraries.write(joined, {o for o, _ in baked.values()} | {needle_src}, fake_user=False)
bpy.ops.wm.read_homefile(use_empty=True)
with bpy.data.libraries.load(joined, link=False) as (src, dst):
    dst.objects = list(src.objects)
scene = bpy.context.scene
for o in dst.objects:
    scene.collection.objects.link(o)
baked = {g: (bpy.data.objects[names[g]], sizes[g]) for g in names}
needle_src = bpy.data.objects[needle_name]
scene.render.engine = "CYCLES"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "HIP"; prefs.get_devices()
    for d_ in prefs.devices:
        d_.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    log("GPU setup", e)
bpy.context.view_layer.update()
log("fresh scene", [o.name for o in scene.objects])

# ---------- helper nodes (final coordinates: pad centered on the origin) ----------
for obj, _ in baked.values():
    obj.location += SHIFT
needle_src.location += SHIFT
gauge_center += SHIFT
bpy.context.view_layer.update()


def empty(name, loc=(0, 0, 0), parent=None, rot_z=0.0):
    e = bpy.data.objects.new(name, None); scene.collection.objects.link(e)
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.parent = parent
    return e


def box_mesh(name, lo, hi, parent, props):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((lo[i] + (v.co[i] + 0.5) * (hi[i] - lo[i]) for i in range(3)))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.parent = parent
    for k, v in props.items():
        o[k] = v
    return o


def ramp_drop(x, y):
    """How far the pad top drops below RAISE at (x, y): the drive-on ramps (same rule as stage 3)."""
    tt = (abs(x) - (3.0 - RAMP)) / RAMP
    if tt <= 0: return 0.0
    tt = min(tt, 1.0); tt = tt * tt * (3 - 2 * tt)
    d = min(y - LANE_Y0, LANE_Y1 - y)
    w = max(0.0, min(1.0, d / RAMP_SIDE + 1.0))
    return (RAISE - 0.01) * tt * w


def pad_collision_mesh(name, parent, props, bottom=-0.3):
    """Closed static collision of the slab whose top follows the pad: RAISE high, the lane ramps at both ends."""
    xs = [-3.0 + RAMP * i / 6 for i in range(7)] + [3.0 - RAMP + RAMP * i / 6 for i in range(7)]
    xs = sorted(set(round(x, 4) for x in xs))
    ys = sorted(set(round(y, 4) for y in (-3.5, LANE_Y0 - RAMP_SIDE, LANE_Y0, LANE_Y1, LANE_Y1 + RAMP_SIDE, 3.5)))
    bm = bmesh.new()
    top = {(i, j): bm.verts.new((x, y, RAISE - ramp_drop(x, y))) for i, x in enumerate(xs) for j, y in enumerate(ys)}
    bot = {(i, j): bm.verts.new((x, y, bottom)) for i, x in enumerate(xs) for j, y in enumerate(ys)}
    nx, ny = len(xs), len(ys)
    for i in range(nx - 1):
        for j in range(ny - 1):
            bm.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1]))
            bm.faces.new((bot[i, j], bot[i, j + 1], bot[i + 1, j + 1], bot[i + 1, j]))
    ring = [(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, ny)] + \
           [(i, ny - 1) for i in range(nx - 2, -1, -1)] + [(0, j) for j in range(ny - 2, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        bm.faces.new((top[a], bot[a], bot[b], top[b]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.parent = parent
    for k, v in props.items():
        o[k] = v
    return o


root = empty("liquidDrain")
ca = empty("clearAreas", parent=root)
s = empty("clearAreaStart01", (-3.2, 3.7, 0), ca)
empty("clearAreaWidth01", (6.4, 0, 0), s); empty("clearAreaHeight01", (0, -7.4, 0), s)
la = empty("levelAreas", parent=root)
s = empty("levelAreaStart01", (-3.6, 4.1, 0), la)
empty("levelAreaWidth01", (7.2, 0, 0), s); empty("levelAreaHeight01", (0, -8.2, 0), s)
ta = empty("testAreas", parent=root)
s = empty("testAreaStart01", (-3.0, 3.5, 0), ta); empty("testAreaEnd01", (6.0, -7.0, 2.2), s)
toa = empty("tipOcclusionUpdateAreas", parent=root)
s = empty("tipOcclusionUpdateAreaStart01", (-3.6, 4.1, 0), toa); empty("tipOcclusionUpdateAreaEnd01", (7.2, -8.2, 0), s)

STATIC = {"i3D_static": True, "i3D_collision": True, "i3D_nonRenderable": True}
un = empty("unloading", parent=root)
# DRAIN-014: the lane strip beside the manholes, across the whole pad (holes at y = 0.7, lane center y = -1.5).
# 4.5 m tall (DRAIN-052): tankers that tip by a trigger volume high on the tank (Man Milk dischargeTrigger at about
# 2.5 m) must overlap it; tankers that raycast down still hit its top. It only collides with discharge triggers.
FILL_TOP = 4.5
box_mesh("exactFillRootNode", (-3.0, -3.2, 0.0), (3.0, 1.3, FILL_TOP), un,
         {"i3D_static": False, "i3D_kinematic": True, "i3D_compound": True, "i3D_collision": True,
          "i3D_nonRenderable": True, "i3D_collisionFilterGroup": str(0x40000000),
          "i3D_collisionFilterMask": str(0x20000000)})
empty("aiUnloadNode", (-2.6, -1.5, RAISE), un, radians(90))   # AI drives along +X through the lane
empty("markerUnload", (0.0, -0.9, RAISE + 0.05), un)
empty("mapPosition", (0.0, 0.0, 0.0), un)

vis = empty("visuals", parent=root)
for obj, _ in baked.values():
    mw = obj.matrix_world.copy(); obj.parent = vis; obj.matrix_world = mw
pivot = empty("gaugeNeedle", tuple(gauge_center), vis)
bpy.context.view_layer.update()
mw = needle_src.matrix_world.copy(); needle_src.parent = pivot; needle_src.matrix_world = mw

col = empty("collisions", parent=root)
st = baked["station"][0]
bpy.context.view_layer.update()   # matrix_world is stale after the location shift until the depsgraph updates
bb = [st.matrix_world @ Vector(c) for c in st.bound_box]
lo = (min(v.x for v in bb), min(v.y for v in bb), 0.0); hi = (max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb))
pad_collision_mesh("collisionPad", col,
                   dict(STATIC, i3D_collisionFilterGroup=str(0x1034), i3D_collisionFilterMask=str(0xfffffbff)))
box_mesh("collisionStation", lo, hi, col,
         dict(STATIC, i3D_collisionFilterGroup=str(0x1034), i3D_collisionFilterMask=str(0xfffffbff)))
box_mesh("tipCollisionStation", lo, hi, col,
         dict(STATIC, i3D_collisionFilterGroup=str(0x8), i3D_collisionFilterMask=str(0x1)))
empty("pumpSoundNode", (0.4, 2.5, 0.6 + RAISE), root)
log("station box", lo, hi, "gauge", tuple(gauge_center))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "liquidDrain_export.blend"))

# ---------- export ----------
from io_export_i3d import i3d_export
from io_export_i3d.dcc import dccBlender as d
import io_export_i3d.dcc as dccpkg
d.isNodeVisible = lambda n: bpy.data.objects[n].visible_get() if n in bpy.data.objects else True
dccpkg.isNodeVisible = d.isNodeVisible
target = os.path.join(OUT_DIR, "liquidDrain.i3d")
d.UISetAttrBool("i3D_exportUseSoftwareFileName", False)
d.UISetAttrString("i3D_exportFileLocation", target)
d.UISetAttrBool("i3D_binaryFiles", True)
d.UISetAttrBool("i3D_exportRelativePaths", True)
i3d_export.I3DExportAll()
try:
    from io_export_i3d.util import logUtil
    log("exporter:", logUtil.ActionLog.message)
except Exception as e:
    log("no exporter log", e)
log("i3d exists", os.path.exists(target))
