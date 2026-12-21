# Pictures of the binocular finder on the telescope, from the main model (which is not changed).
#   blender -b "model/GB16_Binocular_Telescope.blend" --python render_in_context.py -- [--spp 128] [--res 1600]
import bpy, os, sys, math
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SPP = int(argv[argv.index("--spp") + 1]) if "--spp" in argv else 128
RES = int(argv[argv.index("--res") + 1]) if "--res" in argv else 1600
sc = bpy.context.scene
ota = bpy.data.objects["OTA_Origin"]
assert "Binocular_Finder" in bpy.data.objects, "the finder is part of the main model since the trunnions were moved"
bpy.context.view_layer.update()
M = ota.matrix_world
def cam(name, loc_ota, tgt_ota, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.01
    o = bpy.data.objects.new(name, cd); sc.collection.objects.link(o)
    loc = M @ Vector(loc_ota); tgt = M @ Vector(tgt_ota)
    f = (tgt - loc).normalized(); zc = -f; xc = Vector((0, 0, 1)).cross(zc).normalized(); yc = zc.cross(xc)
    o.matrix_world = Matrix.Translation(loc) @ Matrix((xc, yc, zc)).transposed().to_4x4()
    return o
shots = [("context_closeup", cam("Cam_Finder_Close", (0.62, 0.78, -0.45), (0.0, 0.29, 0.21), 55.0)),
         ("context_front", cam("Cam_Finder_Front", (-0.55, 0.85, 1.05), (0.0, 0.25, 0.25), 45.0)),
         ("context_trunnion", cam("Cam_Finder_Trunnion", (1.75, 0.75, 0.75), (0.45, 0.06, 0.22), 50.0)),
         ("context_rear", cam("Cam_Finder_Rear", (1.25, 1.45, -1.55), (0.0, 0.15, 0.05), 40.0))]
for mk in sc.timeline_markers:
    mk.camera = None          # the main file binds cameras to frames; take them off for these shots
sc.cycles.samples = SPP; sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "OPTIX"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print("device", e)
# cutaway off
cc = bpy.data.objects.get("CUTAWAY_CONTROL")
if cc is not None:
    for k in ("cutaway", "light_path"):
        if k in cc.keys(): cc[k] = 0
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
for name, c in shots:
    if c is None: continue
    sc.camera = c
    if name == "context_hero":
        sc.render.resolution_x, sc.render.resolution_y = int(RES * 0.8), RES
    else:
        sc.render.resolution_x, sc.render.resolution_y = RES, int(RES * 0.75)
    sc.render.filepath = os.path.join(ROOT, "renders", name + ".jpg")
    bpy.ops.render.render(write_still=True); print("rendered", sc.render.filepath)
