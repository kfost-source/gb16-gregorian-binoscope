import bpy, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
out = argv[0]; views = argv[1:] 
sc = bpy.context.scene
print("markers", [(m.name, m.frame, m.camera and m.camera.name) for m in sc.timeline_markers]); [setattr(m, "camera", None) for m in sc.timeline_markers]
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 900, 100
try: sc.eevee.taa_render_samples = 32
except Exception: pass
cd = bpy.data.cameras.new("tmp"); co = bpy.data.objects.new("tmp", cd); sc.collection.objects.link(co); sc.camera = co
cd.lens = 50; cd.clip_start = 0.02; cd.clip_end = 3000
V = mathutils.Vector
VIEWS = {"open": ((-3.75, -5.85, 1.50), (0.05, -0.10, 1.12), 50),
         "feet": ((2.2, -3.4, 0.55), (0.1, -0.4, 0.15), 35),
         "tray": ((0.55, -1.05, 0.95), (0.0, -0.33, 0.57), 50),
         "wide": ((-9.0, -14.0, 2.6), (0.0, 0.0, 2.0), 28),
         "sky":  ((-3.45, -5.35, 1.6), (6.0, 6.0, 6.0), 24)}
for v in views:
    e, t, lens = VIEWS[v]; e, t = V(e), V(t)
    co.location = e; co.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler(); cd.lens = lens
    sc.render.filepath = out + "_" + v + ".png"
    bpy.ops.render.render(write_still=True)
