# Blender part file of the GB-16 binocular finder: meshes from out/*.npz (written by build_finder_fc.py), materials matched to the
# main model, engraved/printed label text, a small studio, cameras; optionally renders the previews.
#
#   blender -b --factory-startup --python build_finder_bl.py -- [--render] [--spp 160] [--res 1600]
#
# The objects keep the telescope frame of the main model (metres): parent the empty "Binocular_Finder" to OTA_Origin with an
# identity local matrix to put the finder on the telescope.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out")
MAIN = os.path.join(os.path.dirname(ROOT), "model", "GB16_Binocular_Telescope.blend")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "--render" in argv
SPP = int(argv[argv.index("--spp") + 1]) if "--spp" in argv else 160
RES = int(argv[argv.index("--res") + 1]) if "--res" in argv else 1600

# ------------------------------------------------------------------------------------------------ clean scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0; sc.unit_settings.length_unit = 'MILLIMETERS'

# ------------------------------------------------------------------------------------------------ materials (the main model's, plus a few new)
WANT = ["brass", "alu_black", "alu_black_matte", "alu_natural", "steel", "chrome", "rubber", "rubber_grip", "glass_clear", "flocking", "flat_black",
        "led_red", "paint_graphite", "text_white", "backdrop"]
if os.path.exists(MAIN):
    with bpy.data.libraries.load(MAIN, link=False) as (src, dst):
        dst.materials = [m for m in WANT if m in src.materials]
        dst.worlds = [w for w in src.worlds if w == "Studio_World"]

def principled(name, base, metallic=0.0, rough=0.5, **kw):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        try:
            b.inputs[k].default_value = v
        except Exception as e:
            print("mat input", name, k, e)
    m.diffuse_color = (*base, 1.0)
    return m

def bump(m, scale, strength, kind="noise", dist=0.0002):
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "noise":
        tx = nt.nodes.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = scale; tx.inputs["Detail"].default_value = 6.0
        out = tx.outputs["Fac"]
    else:
        tx = nt.nodes.new("ShaderNodeTexVoronoi"); tx.inputs["Scale"].default_value = scale
        out = tx.outputs["Distance"]
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist
    nt.links.new(tc.outputs["Object"], tx.inputs["Vector"]); nt.links.new(out, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

for n, args in (("brass", ((0.78, 0.60, 0.25), 1.0, 0.3)), ("alu_black", ((0.02, 0.02, 0.022), 1.0, 0.33)), ("alu_natural", ((0.80, 0.82, 0.85), 1.0, 0.28)), ("steel", ((0.62, 0.62, 0.63), 1.0, 0.25)),
                ("chrome", ((0.90, 0.92, 0.94), 1.0, 0.05)), ("rubber", ((0.015, 0.015, 0.016), 0.0, 0.75)), ("rubber_grip", ((0.02, 0.02, 0.02), 0.0, 0.62)),
                ("glass_clear", ((1, 1, 1), 0.0, 0.0)), ("flocking", ((0.004, 0.004, 0.004), 0.0, 1.0)), ("flat_black", ((0.02, 0.02, 0.02), 0.0, 0.85)),
                ("led_red", ((1.0, 0.05, 0.02), 0.0, 0.3)), ("paint_graphite", ((0.10, 0.10, 0.105), 0.6, 0.45))):
    if not bpy.data.materials.get(n):
        principled(n, *args)
m = principled("paint_black_satin", (0.010, 0.010, 0.011), 0.0, 0.55, **{"Specular IOR Level": 0.35})
if not m.node_tree.nodes.get("Bump"):
    bump(m, 2600.0, 0.18, "voronoi", 0.00015)                                   # fine crinkle / powder-coat texture
m = principled("rubber_armour", (0.010, 0.010, 0.011), 0.0, 0.72, **{"Specular IOR Level": 0.25})
if not m.node_tree.nodes.get("Bump"):
    bump(m, 1800.0, 0.25, "noise", 0.0002)                                      # leather-grain rubber
m = principled("rubber_soft", (0.011, 0.011, 0.012), 0.0, 0.66, **{"Specular IOR Level": 0.3})
m = principled("black_oxide", (0.05, 0.05, 0.055), 1.0, 0.38)
m = principled("glass_mc", (1.0, 1.0, 1.0), 0.0, 0.0, **{"Transmission Weight": 1.0, "IOR": 1.52, "Thin Film Thickness": 360.0, "Thin Film IOR": 1.38})
m = principled("label_black", (0.012, 0.012, 0.012), 0.0, 0.55)
m = principled("text_red", (0.85, 0.04, 0.02), 0.0, 0.5)
m = principled("text_engraved", (0.75, 0.76, 0.78), 0.0, 0.45)

MAT = {"mark_white": "text_engraved", "brass": "brass", "alu_black": "alu_black", "alu_black_knurl": "alu_black", "alu_natural": "alu_natural", "alu_natural_knurl": "alu_natural",
       "stainless": "steel", "steel": "steel", "steel_bright": "chrome", "chrome": "chrome", "spring_steel": "steel", "black_oxide": "black_oxide",
       "body_black": "paint_black_satin", "rubber_armour": "rubber_armour", "rubber_grip": "rubber_grip", "rubber_soft": "rubber_soft",
       "glass_objective": "glass_mc", "glass_clear": "glass_clear", "flocking": "flocking", "flat_black": "flat_black", "led_red": "led_red",
       "label_black": "label_black"}

# ------------------------------------------------------------------------------------------------ meshes
meta = json.load(open(os.path.join(OUT, "parts.json")))
col = bpy.data.collections.new("GB16_Binocular_Finder"); sc.collection.children.link(col)
cols = {g: bpy.data.collections.new(g) for g in ("Finder_Mount", "Finder_Binocular")}
for c in cols.values():
    col.children.link(c)
root = bpy.data.objects.new("Binocular_Finder", None); root.empty_display_size = 0.05; col.objects.link(root)
root["note"] = "Telescope frame of the main model (metres). Parent to OTA_Origin with an identity local matrix."
root["mass_kg"] = round(meta["total_mass_g"] / 1000.0, 3)

# eye spacing: root["ipd_mm"] (54 .. 76) drives both sides and the pinion, as on the main binoscope
I = meta["ipd"]
root["ipd_mm"] = float(I["nominal"])
root.id_properties_ui("ipd_mm").update(min=I["min"], max=I["max"], soft_min=I["min"], soft_max=I["max"], default=I["nominal"],
                                       description="Eye spacing (interpupillary distance) in mm")
movers = {}
def mover(key, name, loc, path, index, expr):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.02; col.objects.link(e); e.parent = root; e.location = loc
    d = e.driver_add(path, index).driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = "ipd"; v.targets[0].id = root; v.targets[0].data_path = '["ipd_mm"]'
    d.expression = expr; movers[key] = e
half = "(min(max(ipd,%g),%g)-%g)/2" % (I["min"], I["max"], I["nominal"])
mover("L", "Finder_Slide_L", (0, 0, 0), "location", 0, half + "/1000")
mover("R", "Finder_Slide_R", (0, 0, 0), "location", 0, "-" + half + "/1000")
mover("P", "Finder_IPD_Drive", (0, I["pinion_y"] / 1000, 0), "rotation_euler", 2, "-" + half + "/%g" % I["pinion_r"])

def new_mesh(name, v, t):
    v = np.asarray(v, dtype=np.float64) * 0.001
    me = bpy.data.meshes.new(name); nt = len(t)
    me.vertices.add(len(v)); me.loops.add(nt * 3); me.polygons.add(nt)
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.foreach_set("vertex_index", np.asarray(t, dtype=np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, nt * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(nt, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(nt, dtype=bool))
    me.update(calc_edges=True); me.validate(verbose=False)
    try:
        me.set_sharp_from_angle(angle=math.radians(30))
    except Exception as e:
        print("sharp", e)
    return me

for p in meta["parts"]:
    d = np.load(os.path.join(OUT, p["name"] + ".npz"))
    d = dict(v=d["v"] - ([0, I["pinion_y"], 0] if p["side"] == "P" else [0, 0, 0]), t=d["t"])
    me = new_mesh(p["name"], d["v"], d["t"])
    me.materials.append(bpy.data.materials[MAT[p["material"]]])
    o = bpy.data.objects.new(p["name"], me)
    cols[p["group"]].objects.link(o)
    o.parent = movers.get(p["side"], root)
    o["mass_kg"] = round(p["mass_g"] / 1000.0, 4)
    o["description"] = p["description"]
    o["cad_part"] = p["name"]

# ------------------------------------------------------------------------------------------------ label text (in the telescope frame)
A = 312.0
def label_text(name, body, size_mm, x_mm, y_mm, z_mm, mat, rot_z=0.0, extrude=0.03):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size_mm * 0.001; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = extrude * 0.001
    o = bpy.data.objects.new(name, cu); cols["Finder_Binocular"].objects.link(o)
    # text lies in its XY plane; the label top faces +y (telescope up); reading direction +x, text up = -z (read from the eyepiece end)
    o.matrix_world = Matrix.Translation((x_mm * 0.001, y_mm * 0.001, z_mm * 0.001)) @ Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    o.data.materials.append(bpy.data.materials[mat])
    o.parent = movers["L"] if "_L" in name else movers["R"] if "_R" in name else root
    o.matrix_parent_inverse = Matrix.Identity(4)
    return o
YL = A + 19.22
label_text("BF_LabelText_L1", "NEVER point at the Sun", 2.3, 32.5, YL, 170.0, "text_red")
label_text("BF_LabelText_L2", "caps ON in daylight", 2.3, 32.5, YL, 166.0, "text_red")
label_text("BF_LabelText_L3", "L18", 2.0, 32.5, YL, 161.0, "text_red")
label_text("BF_LabelText_R1", "6 x 30", 3.2, -32.5, YL, 170.0, "text_engraved")
label_text("BF_LabelText_R2", "7.5°  erect 45°", 2.0, -32.5, YL, 165.0, "text_engraved")
label_text("BF_LabelText_R3", "GB-16 FINDER", 1.8, -32.5, YL, 161.0, "text_engraved")

for v_ in (54, 64, 76):
    label_text("BF_ScaleText_L_%d" % v_, str(v_), 2.6, -(v_ - I["nominal"]) / 2, 287.03, 232.6, "text_engraved")

# ------------------------------------------------------------------------------------------------ studio (own scene, only for the part file)
stu = bpy.data.collections.new("Studio"); sc.collection.children.link(stu)
C0 = Vector((0.0, 0.29, 0.24))        # centre of the finder (m)
bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0.2375, 0.24)); pl = bpy.context.object
pl.name = "Ref_ShellTop"; pl.scale = (0.08, 1, 0.12)
for c in pl.users_collection: c.objects.unlink(pl)
stu.objects.link(pl)
# a plane in the x-z plane at y = 240 mm (the shell top) - plane is XY by default -> rotate about X by -90 deg
pl.rotation_euler = (math.radians(-90), 0, 0); pl.location = (0, 0.2399, 0.24); pl.scale = (0.09, 0.11, 1)
sm = principled("shell_paint", (0.62, 0.63, 0.64), 0.0, 0.45)            # the housing shell's graphite/silver paint stand-in
pl.data.materials.append(bpy.data.materials.get("paint_graphite") or sm)
bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0.234, 0.24)); bd = bpy.context.object; bd.name = "Backdrop"
for c in bd.users_collection: c.objects.unlink(bd)
stu.objects.link(bd); bd.rotation_euler = (math.radians(-90), 0, 0)
bdm = bpy.data.materials.get("backdrop") or principled("backdrop", (0.8, 0.8, 0.8), 0.0, 0.8)
bd.data.materials.append(bdm)

def light(name, kind, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'AREA':
        ld.size = size
    o = bpy.data.objects.new(name, ld); stu.objects.link(o); o.location = loc
    d = C0 - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o
light("Key", 'AREA', (0.45, 0.75, -0.05), 22.0, 0.6)
light("Fill", 'AREA', (-0.6, 0.55, 0.15), 8.0, 0.9, (0.9, 0.95, 1.0))
light("Rim", 'AREA', (0.0, 0.6, 0.85), 16.0, 0.5)
light("Low", 'AREA', (-0.3, 0.30, -0.3), 3.0, 0.4)
if bpy.data.worlds.get("Studio_World"):
    sc.world = bpy.data.worlds["Studio_World"]
else:
    w = bpy.data.worlds.new("World"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.055, 1); sc.world = w

def camera(name, loc, target, lens=70.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.01
    o = bpy.data.objects.new(name, cd); stu.objects.link(o); o.location = loc
    f = (Vector(target) - Vector(loc)).normalized()
    zc_ = -f; xc_ = Vector((0, 1, 0)).cross(zc_).normalized(); yc_ = zc_.cross(xc_)      # telescope frame: y is up in the pictures
    o.matrix_world = Matrix.Translation(loc) @ Matrix((xc_, yc_, zc_)).transposed().to_4x4()
    return o
cams = [camera("Cam_Hero", (0.42, 0.56, -0.12), (0.0, 0.295, 0.215), 60.0),
        camera("Cam_Front", (-0.30, 0.42, 0.72), (0.0, 0.29, 0.25), 70.0),
        camera("Cam_Side", (0.70, 0.31, 0.22), (0.0, 0.29, 0.22), 60.0),
        camera("Cam_Mount", (0.26, 0.33, 0.47), (0.0, 0.262, 0.28), 85.0),
        camera("Cam_IPD", (0.0, 0.52, 0.09), (0.0, 0.287, 0.212), 110.0),
        camera("Cam_Eyepieces", (-0.18, 0.47, 0.02), (0.0, 0.33, 0.13), 70.0)]
sc.camera = cams[0]
sc.render.engine = 'CYCLES'
sc.cycles.samples = SPP; sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = dev; prefs.get_devices()
            if any(d.type == dev for d in prefs.devices):
                for d in prefs.devices: d.use = True
                sc.cycles.device = 'GPU'; print("GPU", dev); break
        except Exception:
            pass
except Exception as e:
    print("device", e)
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 0.75)
sc.view_settings.view_transform = 'AgX' if 'AgX' in [v for v in ('AgX',)] else 'Filmic'
sc.view_settings.exposure = -0.6
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "GB16_Binocular_Finder.blend"))
print("saved blend")
if RENDER:
    os.makedirs(os.path.join(ROOT, "renders"), exist_ok=True)
    def shot(c, name):
        sc.camera = c; sc.render.filepath = os.path.join(ROOT, "renders", name + ".jpg")
        bpy.ops.render.render(write_still=True); print("rendered", name)
    for c in cams:
        shot(c, "finder_" + c.name[4:].lower())
    # the two ends of the eye-spacing range, seen from the observer's side
    c = camera("Cam_Rear", (0.0, 0.47, -0.32), (0.0, 0.312, 0.16), 85.0)
    for v_ in (I["min"], I["max"]):
        root["ipd_mm"] = float(v_); root.update_tag(); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        xs = []
        for t in "LR":
            e = bpy.data.objects["BF_EyeLens_" + t].evaluated_get(dg)
            xs.append(sum((e.matrix_world @ Vector(b)).x for b in e.bound_box) / 8 * 1000)
        print("Blender ipd_mm=%g: eye lenses %.2f mm apart, centre %.3f" % (v_, xs[0] - xs[1], sum(xs) / 2))
        shot(c, "finder_ipd_%d" % v_)
