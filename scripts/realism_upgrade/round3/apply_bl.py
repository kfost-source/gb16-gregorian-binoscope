"""blender -b base.blend --python apply_bl2.py -- --mods a,b [--shots s.json --out dir --samples n --res px] [--save f.blend]"""
import bpy, bmesh, sys, os, json, math, fnmatch
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d=None): return argv[argv.index(n) + 1] if n in argv else d
MODS = [m for m in (arg("--mods", "") or "").split(",") if m]
SHOTS, OUT, SAVE = arg("--shots"), os.path.abspath(arg("--out", os.path.join(HERE, "prev"))), arg("--save")
SAMPLES, RES = int(arg("--samples", "48")), int(arg("--res", "1000"))
sys.path.insert(0, HERE)
import bl_materials; bl_materials.ensure()
import bl_materials2; bl_materials2.ensure()

CM = {}
for _d in ("ext2", "ext1", "ext"):
    _p2 = os.path.join(HERE, _d, "index.json")
    if os.path.exists(_p2): CM.update(json.load(open(_p2))["containers"])

def new_mesh(name, v_local_mm, tris, cont_obj, obj_mw):
    # container-local mm -> world m -> object local
    vw = np.c_[np.asarray(v_local_mm) * 0.001, np.ones(len(v_local_mm))] @ np.array(cont_obj.matrix_world).T
    vh = vw @ np.array(obj_mw.inverted()).T
    me = bpy.data.meshes.new(name)
    nt = len(tris)
    me.vertices.add(len(vh)); me.loops.add(nt * 3); me.polygons.add(nt)
    me.vertices.foreach_set("co", vh[:, :3].astype(np.float32).ravel())
    me.loops.foreach_set("vertex_index", np.asarray(tris, dtype=np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, nt * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(nt, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(nt, dtype=bool))
    me.update(calc_edges=True); me.validate(verbose=False)
    try: me.set_sharp_from_angle(angle=math.radians(30))
    except Exception as e: print("sharp", e)
    return me

def mesh_stats(obj):
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.transform(obj.matrix_world)
    vol = bm.calc_volume() * 1e9
    xs = [v.co for v in bm.verts]
    bb = [min(c.x for c in xs) * 1000, max(c.x for c in xs) * 1000, min(c.y for c in xs) * 1000, max(c.y for c in xs) * 1000,
          min(c.z for c in xs) * 1000, max(c.z for c in xs) * 1000]
    bm.free(); return vol, bb

def apply_module(mname):
    d = os.path.join(HERE, "mods", mname)
    meta = json.load(open(os.path.join(d, "meta.json")))
    for cn, mat16 in meta.get("containers", {}).items():
        if bpy.data.objects.get(cn): continue
        e = bpy.data.objects.new(cn, None); e.empty_display_size = 0.1
        cl = bpy.data.collections.new(cn); bpy.context.scene.collection.children.link(cl); cl.objects.link(e)
        mw = np.array(mat16).reshape(4, 4); mw[:3, 3] *= 0.001; e.matrix_world = Matrix(mw.tolist()); bpy.context.view_layer.update()
    for n in meta["remove"]:
        o = bpy.data.objects.get(n)
        if o:
            me = o.data; bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0: bpy.data.meshes.remove(me)
    for name, m in meta["parts"].items():
        z = np.load(os.path.join(d, name + ".npz"))
        obj = bpy.data.objects.get(name)
        cont = bpy.data.objects.get(m["cont"])
        if cont is None:                       # finder slides: separate App::Parts in FreeCAD, one assembly in Blender
            if obj is None: raise RuntimeError("no container for " + name)
            class C: pass
            cont = C(); mw = np.array(CM[m["cont"]]).reshape(4, 4); mw[:3, 3] *= 0.001; cont.matrix_world = Matrix(mw.tolist())
        keep = list(obj.data.materials) if obj is not None and m.get("same_mat") else None
        if obj is None:
            like = bpy.data.objects.get(m.get("like") or "")
            me = new_mesh(name, z["v"], z["t"], cont, cont.matrix_world)
            obj = bpy.data.objects.new(name, me)
            coll = like.users_collection[0] if like else cont.users_collection[0]
            coll.objects.link(obj)
            obj.parent = cont
            obj.matrix_parent_inverse = cont.matrix_world.inverted()
            obj.matrix_world = cont.matrix_world.copy()
            if like:
                for k in like.keys():
                    if k not in ("mesh_volume_mm3", "mesh_bbox_mm", "cad_part", "note", "mass_kg", "_RNA_UI"):
                        try: obj[k] = like[k]
                        except Exception: pass
                obj.hide_render = like.hide_render; obj.hide_viewport = like.hide_viewport
        else:
            old = obj.data
            me = new_mesh(name, z["v"], z["t"], cont, obj.matrix_world)
            obj.data = me
            if old.users == 0: bpy.data.meshes.remove(old)
            me.name = name
        if m.get('uv'):   # planar carbon weave, metres, as the material expects
            q = np.asarray(z['v'])[np.asarray(z['t']).ravel()] * 0.001 @ np.array(m['uv']).T
            uvl = obj.data.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', q.astype(np.float32).ravel())
        matname = m["props"]["Material"].split(",")[0].strip()
        mat = bpy.data.materials.get(matname) if not keep else keep[0]
        if mat is None: raise RuntimeError("unknown material %s for %s" % (matname, name))
        obj.data.materials.clear(); obj.data.materials.append(mat)
        if m["props"].get("Note"): obj["note"] = m["props"]["Note"]
        if "Mass_kg" in m["props"]: obj["mass_kg"] = float(m["props"]["Mass_kg"])
        obj["cad_part"] = name
        bpy.context.view_layer.update()
        vol, bb = mesh_stats(obj); obj["mesh_volume_mm3"] = vol; obj["mesh_bbox_mm"] = bb
        if any(md.type == 'BOOLEAN' for md in obj.modifiers) and "cut_face" in bpy.data.materials:
            obj.data.materials.append(bpy.data.materials["cut_face"])
    print("applied", mname, len(meta["parts"]), "parts,", len(meta["remove"]), "removed")

for mname in MODS:
    apply_module(mname)

# flat faces next to small fillets shade cleanly with area-weighted normals (leg end caps, guard deck, handset)
for pat in ("Base_LegEndCap_*", "Az_GuardDeck", "Fork_Handset", "Fork_Handset_Bumper", "Rear_Cover", "*_Drive_Motor*", "Alt_QD_*"):
    for o in bpy.data.objects:
        if o.type == 'MESH' and fnmatch.fnmatch(o.name, pat) and not any(m.type == 'WEIGHTED_NORMAL' for m in o.modifiers):
            md = o.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.weight = 50

def setup_render():
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = t; prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices: d.use = (d.type == t)
                sc.cycles.device = 'GPU'; break
        except Exception: pass
    sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    for mk in list(sc.timeline_markers): sc.timeline_markers.remove(mk)

def shoot(shot):
    sc = bpy.context.scene
    objs = []
    for pat in shot["focus"]:
        objs += [o for o in bpy.data.objects if o.type == 'MESH' and fnmatch.fnmatch(o.name, pat)]
    if not objs: print("shot", shot["name"], "no focus"); return
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    c = (mn + mx) / 2 + Vector(shot.get("shift", (0, 0, 0)))
    rad = (mx - mn).length / 2 * shot.get("margin", 1.25)
    dvec = Vector(shot.get("dir", (1, -1, 0.6))); dvec.normalize()
    lens = shot.get("lens", 70)
    cam_d = bpy.data.cameras.new("PrevCam"); cam_d.lens = lens; cam_d.clip_start = 0.002; cam_d.clip_end = 100
    cam = bpy.data.objects.new("PrevCam", cam_d); sc.collection.objects.link(cam)
    ax, ay = shot.get("aspect", (4, 3))
    sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * ay / ax)
    fov = 2 * math.atan(min(36.0, 36.0 * ay / ax) / 2 / lens)
    dist = rad / math.sin(fov / 2)
    cam.location = c + dvec * dist
    fwd = (-dvec).normalized(); right = fwd.cross(Vector((0, 0, 1)))
    if right.length < 1e-6: right = Vector((1, 0, 0))
    right.normalize(); upv = right.cross(fwd)
    cam.rotation_euler = Matrix((right, upv, -fwd)).transposed().to_euler()
    sc.camera = cam
    hidden = []
    for pat in shot.get("hide", []):
        for o in bpy.data.objects:
            if fnmatch.fnmatch(o.name, pat) and not o.hide_render:
                o.hide_render = True; hidden.append(o)
    ld = bpy.data.lights.new("PrevFill", 'AREA'); ld.energy = shot.get("fill", 60) * (dist ** 2); ld.size = dist * 0.6
    lo = bpy.data.objects.new("PrevFill", ld); sc.collection.objects.link(lo)
    lo.location = cam.location + Vector((0, 0, dist * 0.25)); lo.rotation_euler = cam.rotation_euler
    sc.render.filepath = os.path.join(OUT, shot["name"] + ".jpg")
    bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    bpy.data.objects.remove(lo); bpy.data.objects.remove(cam)
    print("shot", shot["name"])

if SHOTS:
    os.makedirs(OUT, exist_ok=True); setup_render()
    for shot in json.load(open(SHOTS)): shoot(shot)
if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=SAVE, compress=True); print("saved", SAVE)
