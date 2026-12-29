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

BB = {}
for _d in ("ext2", "ext1", "ext"):
    _p2 = os.path.join(HERE, _d, "index.json")
    if os.path.exists(_p2): BB.update({k: v["bb"] for k, v in json.load(open(_p2))["parts"].items()})
def scene_offset(obj):
    """True for a part the night scene has moved away from its CAD place (levelling feet, chair...): its mesh holds the CAD coordinates and the
    object the move. A re-made mesh must then keep CAD coordinates, or the move is lost (the foot knobs, round 14)."""
    if obj.name not in BB: return False
    v = np.array([c.co for c in obj.data.vertices]); b = np.array(BB[obj.name]).reshape(3, 2) * .001
    e = lambda q: np.abs(np.c_[q.min(0), q.max(0)] - b).max()
    return e(v) < .002 and e((np.c_[v, np.ones(len(v))] @ np.array(CONT[0].matrix_world.inverted() @ obj.matrix_world).T)[:, :3]) > .005
CONT = [None]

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

def carry_look(old, new):
    """A re-made part keeps the look of the old one: the material of every face and its texture map, both taken from the nearest old
    face that looks the same way. Without this a part with more than one material comes out in its first one (the carbon tubes, round 14)."""
    from mathutils.bvhtree import BVHTree
    uvo = old.uv_layers.active; used = {p.material_index for p in old.polygons}
    if uvo is None and len(used) < 2: return False
    vs = [v.co.copy() for v in old.vertices]; mats = list(old.materials); new.materials.clear()
    for m in mats: new.materials.append(m)
    old.calc_loop_triangles(); tris = [t for t in old.loop_triangles if t.area > 1e-12]
    tree = BVHTree.FromPolygons(vs, [tuple(t.vertices) for t in tris], all_triangles=True)
    uvn = new.uv_layers.new(name=uvo.name).data if uvo else None
    for p in new.polygons:
        c = p.center; near = sorted(tree.find_nearest_range(c, tree.find_nearest(c)[3] + 2e-3), key=lambda h: h[3])
        hit = next((h for h in near if tris[h[2]].normal.dot(p.normal) > .8), near[0]); t = tris[hit[2]]; p.material_index = t.material_index
        if uvn is None: continue
        a, b, d = (vs[i] for i in t.vertices); ua, ub, ud = (uvo.data[i].uv for i in t.loops); e, f = b - a, d - a
        ee, ff, ef = e.dot(e), f.dot(f), e.dot(f); det = ee * ff - ef * ef
        for li in p.loop_indices:
            w = new.vertices[new.loops[li].vertex_index].co - a; x, y = w.dot(e), w.dot(f)
            k, l = (x * ff - y * ef) / det, (y * ee - x * ef) / det; uvn[li].uv = ua + (ub - ua) * k + (ud - ua) * l
    return True

def copy_modifiers(src, dst):
    """Modifiers of src with their settings and drivers on dst: a new part opens up in the section view like its neighbours (the glue rings, round 14)."""
    for m in src.modifiers:
        if dst.modifiers.get(m.name): continue
        q = dst.modifiers.new(m.name, m.type)
        for p in m.bl_rna.properties:
            if p.identifier in ("name", "type", "rna_type") or p.is_readonly: continue
            try: setattr(q, p.identifier, getattr(m, p.identifier))
            except Exception: pass
    if src.animation_data:
        for f in src.animation_data.drivers:
            if not f.data_path.startswith("modifiers["): continue
            if not dst.animation_data: dst.animation_data_create()
            if any(g.data_path == f.data_path and g.array_index == f.array_index for g in dst.animation_data.drivers): continue
            dst.animation_data.drivers.from_existing(src_driver=f)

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
            cont = C(); cont.matrix_world = None; mw = np.array(CM[m["cont"]]).reshape(4, 4); mw[:3, 3] *= 0.001; cont.matrix_world = Matrix(mw.tolist())
        keep = list(obj.data.materials) if obj is not None and m.get("same_mat") else None
        carried = False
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
                copy_modifiers(like, obj)
                if not any(md.type == 'BOOLEAN' for md in obj.modifiers): print('CHECK: no section view on', name, 'because', like.name, 'has none')
                obj.hide_render = like.hide_render; obj.hide_viewport = like.hide_viewport
        else:
            old = obj.data
            CONT[0] = cont; moved = scene_offset(obj)
            if moved: print("scene offset kept", name)
            me = new_mesh(name, z["v"], z["t"], cont, cont.matrix_world if moved else obj.matrix_world)
            if not m.get('uv') and old.materials and old.materials[0].name == m["props"]["Material"].split(",")[0].strip(): carried = carry_look(old, me)
            obj.data = me
            if old.users == 0: bpy.data.meshes.remove(old)
            me.name = name
        if m.get('uv'):   # planar carbon weave, metres, as the material expects
            q = np.asarray(z['v'])[np.asarray(z['t']).ravel()] * 0.001 @ np.array(m['uv']).T
            uvl = obj.data.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', q.astype(np.float32).ravel())
        matname = m["props"]["Material"].split(",")[0].strip()
        mat = bpy.data.materials.get(matname) if not keep else keep[0]
        if mat is None: raise RuntimeError("unknown material %s for %s" % (matname, name))
        if carried: print('look kept', name, [x.name for x in obj.data.materials])
        else: obj.data.materials.clear(); obj.data.materials.append(mat)
        if m["props"].get("Note"): obj["note"] = m["props"]["Note"]
        if "Mass_kg" in m["props"]: obj["mass_kg"] = float(m["props"]["Mass_kg"])
        obj["cad_part"] = name
        bpy.context.view_layer.update()
        vol, bb = mesh_stats(obj); obj["mesh_volume_mm3"] = vol; obj["mesh_bbox_mm"] = bb
        if any(md.type == 'BOOLEAN' for md in obj.modifiers) and not carried and "cut_face" in bpy.data.materials:
            obj.data.materials.append(bpy.data.materials["cut_face"])
    for n, t in meta.get("notes", {}).items(): bpy.data.objects[n]["note"] = t["Note"]
    print("applied", mname, len(meta["parts"]), "parts,", len(meta["remove"]), "removed")

for mname in MODS:
    apply_module(mname)

def black_inside():
    ota = bpy.data.objects["OTA_Origin"].matrix_world.inverted(); fl = bpy.data.materials.get("flocking") or bpy.data.materials["flat_black"]
    for n in [x for x in ("Housing_Shell", "Rear_Cover", "Rear_Cover_Upper") if x in bpy.data.objects]:
        o = bpy.data.objects[n]; me = o.data; M_ = ota @ o.matrix_world; R_ = M_.to_3x3()
        if fl.name not in [m.name for m in me.materials]: me.materials.append(fl)
        ix = [m.name for m in me.materials].index(fl.name); k = rs = 0
        for p in me.polygons:
            c = M_ @ p.center; nn = (R_ @ p.normal).normalized(); cx = max(-.235, min(.235, c.x)); r = Vector((c.x - cx, c.y, 0))
            if r.length > .2 and nn.dot(r) < -.3 * r.length or n != "Housing_Shell" and nn.z > .3: p.material_index = ix; k += 1
            elif p.material_index == ix: p.material_index = 0; rs += 1        # black carried over from the old shape's cut edges
        print("black inside", rs, "back to white,", n, k, "of", len(me.polygons), fl.name)
black_inside()

def drape_mains():                             # the mains cable lies on the uneven grass in Blender; the CAD model has flat ground
    from mathutils.bvhtree import BVHTree
    G = bpy.data.objects["Field_Ground"]; T = BVHTree.FromPolygons([G.matrix_world @ v.co for v in G.data.vertices], [p.vertices for p in G.data.polygons])
    o = bpy.data.objects["Cbl_Mains"]; M_ = o.matrix_world; Mi = M_.inverted(); new = []
    for v in o.data.vertices:
        w = M_ @ v.co; hit = T.ray_cast(Vector((w.x, w.y, 50)), Vector((0, 0, -1)))[0]; k = max(0.0, min(1.0, (.15 - w.z) / .12))
        if hit: w.z += hit.z * k
        new.append(Mi @ w)
    o.data.vertices.foreach_set("co", [c for p in new for c in p]); o.data.update(); print("mains cable laid on the grass:", len(new), "points")

drape_mains()
for cn in ('Housing_Cart','Lifting_Frame','Pier_Truck','Pier_LiftingBar','Pier_HubBlock'):      # hidden container: accessories
    c_=bpy.data.collections.get(cn)
    if c_: c_.hide_render = c_.hide_viewport = True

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
for i_ in bpy.data.images:                    # no path of a private computer in the public file; the picture itself is packed
    if i_.packed_file and "Program Files" in i_.filepath: i_.filepath = i_.filepath_raw = "//studio.exr"; [setattr(p_, "filepath", "//studio.exr") for p_ in i_.packed_files]
for sc_ in bpy.data.screens:
    for ar_ in sc_.areas:
        for sp_ in ar_.spaces:
            if sp_.type == "FILE_BROWSER" and sp_.params: print("file browser", sp_.params.directory); sp_.params.directory = b"//"
if SAVE:
    bpy.ops.wm.save_as_mainfile(filepath=SAVE, compress=True); print("saved", SAVE)
