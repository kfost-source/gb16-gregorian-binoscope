"""
Render views of the saved GB-16 scene.

  blender -b model/GB16_Binocular_Telescope.blend --python gb16_render.py -- <out_dir> <job> [<job> ...]

job = semicolon-separated key=value pairs, e.g.
  cam=Cam_Hero;w=2400;h=3000;spp=600;cut=0;lp=0;mount=1;alt=38;alpha=0;name=Hero
Legacy positional form  camera:width:height:samples:cutaway:light_path  is still accepted.

  cut    1 = cutaway on          lp     1 = light path on        mount  0 = hide the mount
  alt    altitude in degrees     alpha  1 = transparent film, floor becomes a shadow catcher
  floor  0 = hide the floor      exposure  stops               marks  1 = also write <name>.json with the
  lens   focal length override (mm) for this job                image positions of the optical elements
"""
import sys
import os
import json
import math
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import gb16_scene

argv = sys.argv[sys.argv.index("--") + 1:]
out_dir = argv[0]
os.makedirs(out_dir, exist_ok=True)
sc = bpy.context.scene
ctrl = bpy.data.objects["CUTAWAY_CONTROL"]
ota = bpy.data.objects["GB16_OTA"]
org = bpy.data.objects["OTA_Origin"]
floor = bpy.data.objects.get("Studio_Floor")
ROT0 = ota.rotation_euler[0]
P = json.load(open(os.path.join(os.path.dirname(HERE), "design", "optical_design.json")))


def parse(job):
    if "=" not in job:
        f = job.split(":")
        d = dict(cam=f[0], w=f[1], h=f[2], spp=f[3], cut=f[4], lp=f[5])
        if len(f) > 6:
            d["mount"] = "0" if f[6] == "1" else "1"
        if len(f) > 7:
            d["name"] = f[7]
        return d
    return dict(kv.split("=", 1) for kv in job.split(";") if kv)


for job in argv[1:]:
    j = parse(job)
    cam = j["cam"]
    w, h, spp = int(j.get("w", 1600)), int(j.get("h", 1000)), int(j.get("spp", 128))
    gb16_scene.configure_cycles(sc, spp)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    ctrl["cutaway"] = int(j.get("cut", 0))
    ctrl["light_path"] = int(j.get("lp", 0))
    ctrl.update_tag()
    # altitude and lens are per job: anything not given falls back to the saved scene, not to the previous job
    ota.rotation_euler[0] = math.radians(90.0 - float(j["alt"])) if "alt" in j else ROT0
    cam_ob = bpy.data.objects[cam]
    lens0, shift0 = cam_ob.data.lens, cam_ob.data.shift_x
    if "lens" in j:
        cam_ob.data.lens = float(j["lens"])
    if "shiftx" in j:
        cam_ob.data.shift_x = float(j["shiftx"])      # fraction of the frame width; positive moves the subject left
    show_mount = j.get("mount", "1") == "1"
    for c in bpy.data.collections:
        if c.name.startswith("Mount"):
            c.hide_render = not show_mount
    alpha = j.get("alpha", "0") == "1"
    sc.render.film_transparent = alpha
    sc.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'
    if floor:
        floor.hide_render = j.get("floor", "1") == "0"
        catcher = alpha and j.get("shadow", "1") == "1"
        floor.is_shadow_catcher = catcher
        # a glossy floor would put reflections into the cut-out; use a pure matte catcher instead
        floor.data.materials[0] = bpy.data.materials['shadow_matte' if catcher else 'backdrop']
        # shadow=0 : the floor still lights and reflects in the product but is invisible to the camera
        floor.visible_camera = not (alpha and not catcher)
    sc.view_settings.exposure = float(j.get("exposure", 0.0))
    fr = [m.frame for m in sc.timeline_markers if m.camera and m.camera.name == cam]
    sc.frame_set(fr[0] if fr else sc.frame_current)
    sc.camera = bpy.data.objects[cam]
    bpy.context.view_layer.update()
    name = j.get("name", cam.replace("Cam_", ""))
    sc.render.filepath = os.path.join(out_dir, name + ".png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[render] {name} {w}x{h} spp={spp} {j} -> {time.time() - t0:.1f}s")
    if j.get("marks", "0") == "1":
        Mw = org.matrix_world
        XA, c = P["S"] / 2, P["IPD_NOM"] / 2
        c5 = Vector((0, 0, P["Z3"] - P["L45"]))
        c6 = c5 + Vector(P["D5"]) * P["L56"]
        cf = c6 + Vector(P["D6"]) * P["L6F"]
        ep = cf + Vector(P["D6"]) * 40.0
        pts = {"M1_L": (XA, 0, 0), "M1_R": (-XA, 0, 0), "M2_L": (XA, 0, P["z2"]), "M2_R": (-XA, 0, P["z2"]),
               "M3_L": (XA, 0, P["Z3"]), "M3_R": (-XA, 0, P["Z3"]), "M4_L": (c, 0, P["Z3"]), "M4_R": (-c, 0, P["Z3"]),
               "M5_L": (c, c5.y, c5.z), "M5_R": (-c, c5.y, c5.z), "M6_L": (c, c6.y, c6.z), "M6_R": (-c, c6.y, c6.z),
               "F_L": (c, cf.y, cf.z), "F_R": (-c, cf.y, cf.z), "EP_L": (c, ep.y, ep.z), "EP_R": (-c, ep.y, ep.z),
               "PF_L": (XA, 0, P["f1"]), "PF_R": (-XA, 0, P["f1"]), "FRONT_L": (XA, 0, P["TUBE_FRONT_Z"]), "FRONT_R": (-XA, 0, P["TUBE_FRONT_Z"])}
        marks = {}
        for k, p in pts.items():
            v = world_to_camera_view(sc, sc.camera, Mw @ (Vector(p) * 0.001))
            marks[k] = [round(v.x, 4), round(1.0 - v.y, 4)]      # fraction from left, fraction from top
        with open(os.path.join(out_dir, name + ".json"), "w") as f:
            json.dump(marks, f, indent=1)
    # restore defaults so the next job starts clean
    cam_ob.data.lens = lens0
    cam_ob.data.shift_x = shift0
    ota.rotation_euler[0] = ROT0
    sc.render.film_transparent = False
    if floor:
        floor.is_shadow_catcher = False
        floor.hide_render = False
        floor.visible_camera = True
        floor.data.materials[0] = bpy.data.materials['backdrop']
