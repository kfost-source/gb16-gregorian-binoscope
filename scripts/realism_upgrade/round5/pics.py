import bpy, sys, mathutils
V = mathutils.Vector
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
for m in sc.timeline_markers: m.camera = None
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
try: sc.eevee.taa_render_samples = 48
except Exception: pass
cd = bpy.data.cameras.new("tmp"); co = bpy.data.objects.new("tmp", cd); sc.collection.objects.link(co); sc.camera = co; cd.clip_start = 0.01; cd.clip_end = 3000
# a soft red observing lamp to show the tray details
def shot(name, e, t, lens, hide=()):
    for n in hide: sc.objects[n].hide_render = True
    co.location = V(e); co.rotation_euler = (V(t) - V(e)).to_track_quat("-Z", "Y").to_euler(); cd.lens = lens
    sc.render.filepath = out + name + ".png"; bpy.ops.render.render(write_still=True)
    for n in hide: sc.objects[n].hide_render = False
lamp = bpy.data.lights.new("tmp_lamp", "POINT"); lamp.energy = 6.0; lamp.color = (0.85, 0.9, 1.0); lamp.shadow_soft_size = 0.3
lo = bpy.data.objects.new("tmp_lamp", lamp); sc.collection.objects.link(lo)
lo.location = (0.35, -0.05, 0.95)
shot("r5_hood", (0.62, 0.02, 0.92), (0.0, -0.33, 0.57), 40)
hood = [o.name for o in sc.objects if o.name.startswith("Pier_DewHood")]
shot("r5_caps", (0.62, 0.02, 0.92), (0.0, -0.33, 0.57), 40, hide=hood)
lo.location = (1.5, -2.2, 0.8); lamp.energy = 25
shot("r5_feet", (2.2, -3.4, 0.55), (0.1, -0.4, 0.15), 35)
lamp.energy = 0
shot("r5_wide", (-9.0, -14.0, 2.6), (0.0, 0.0, 2.0), 28)
