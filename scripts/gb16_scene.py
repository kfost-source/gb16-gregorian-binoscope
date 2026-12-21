"""
Studio (floor, world, softboxes), cameras, cutaway + light-path controls, render settings, README.
"""
import os
import math
from math import radians, sin, cos

import bpy
from mathutils import Vector, Matrix

import gb16_lib as L
from gb16_lib import MM


def area(name, loc, target, size, energy, color=(1, 1, 1), size_y=None, coll=None, visible=False, spread=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    if size_y:
        ld.shape = 'RECTANGLE'
        ld.size = size
        ld.size_y = size_y
    else:
        ld.shape = 'SQUARE'
        ld.size = size
    if spread is not None:
        ld.spread = radians(spread)
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = visible
    return ob


def camera(name, loc, target, lens, coll, fstop=None, ortho=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 200.0
    if ortho:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cd)
    coll.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = (Vector(target) - Vector(loc)).length
    return ob


def drive(target, path, ctrl, prop, expr='c'):
    fc = target.driver_add(path)
    d = fc.driver
    d.type = 'SCRIPTED'
    v = d.variables.new()
    v.name = 'c'
    v.type = 'SINGLE_PROP'
    v.targets[0].id = ctrl
    v.targets[0].data_path = f'["{prop}"]'
    d.expression = expr
    return fc


def configure_cycles(sc, samples=320):
    sc.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                prefs.compute_device_type = t
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == t]
                if devs:
                    for d in prefs.devices:
                        d.use = (d.type == t)
                    sc.cycles.device = 'GPU'
                    break
            except Exception:
                continue
    except Exception as e:
        print("cycles device setup:", e)
    cy = sc.cycles
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.012
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_use_gpu = True
    except Exception:
        pass
    cy.max_bounces = 12
    cy.glossy_bounces = 8
    cy.transmission_bounces = 12
    cy.transparent_max_bounces = 8
    cy.diffuse_bounces = 4
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.sample_clamp_indirect = 8.0
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 30
    for vt in ('AgX', 'Filmic', 'Standard'):
        try:
            sc.view_settings.view_transform = vt
            break
        except Exception:
            continue
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast', 'None'):
        try:
            sc.view_settings.look = lk
            break
        except Exception:
            continue
    sc.view_settings.exposure = 0.0


def viewport_preview(sc):
    """Settings for the 3D viewport in Cycles 'Rendered' shading (real materials, lights, reflections).
    Blender resets a saved Rendered viewport to Solid whenever it opens a file, so the mode itself is
    switched on after loading by scripts/open_rendered.py; this only makes that view resolve quickly."""
    cy = sc.cycles
    cy.preview_samples = 256
    cy.use_preview_denoising = True
    try:
        cy.preview_denoiser = 'AUTO'
        cy.preview_denoising_start_sample = 1
    except Exception:
        pass


def setup(P, top, ota, mount, info):
    sc = bpy.context.scene
    studio = L.collection("Studio")
    ctrlc = L.collection("Controls")
    bpy.context.view_layer.update()
    H = ota.ALT.matrix_world.translation.z
    a = radians(ota.ALT.get("altitude_deg", 38.0))
    P0 = Vector((0, 0, H))
    zw = Vector((0, -cos(a), sin(a)))
    yw = Vector((0, sin(a), cos(a)))
    xw = Vector((1, 0, 0))
    zcg = info["trunnion_z_mm"] * MM

    # ---------------- floor + world ----------------
    fl = L.cylinder("Studio_Floor", 60000.0, -20.0, 0.0, 0.0, segs=128, mats=['backdrop'], coll=studio)
    fl["no_mass"] = True
    L.MAT['shadow_matte'].use_fake_user = True      # used by the renderer for transparent cut-outs
    w = bpy.data.worlds.new("Studio_World")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg_cam = nt.nodes.new('ShaderNodeBackground')
    bg_cam.inputs['Color'].default_value = (0.012, 0.013, 0.015, 1.0)
    bg_cam.inputs['Strength'].default_value = 1.0
    bg_env = nt.nodes.new('ShaderNodeBackground')
    bg_env.inputs['Strength'].default_value = 0.32
    bg_env.inputs['Color'].default_value = (0.16, 0.17, 0.19, 1.0)
    exr = os.path.join(bpy.utils.resource_path('LOCAL'), "datafiles", "studiolights", "world", "studio.exr")
    if os.path.exists(exr):
        try:
            img = bpy.data.images.load(exr)
            img.pack()
            env = nt.nodes.new('ShaderNodeTexEnvironment')
            env.image = img
            tc = nt.nodes.new('ShaderNodeTexCoord')
            mp = nt.nodes.new('ShaderNodeMapping')
            mp.inputs['Rotation'].default_value = (0, 0, radians(140))
            nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
            nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
            nt.links.new(env.outputs['Color'], bg_env.inputs['Color'])
        except Exception as e:
            print("env texture:", e)
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(bg_env.outputs[0], mix.inputs[1])
    nt.links.new(bg_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])

    # ---------------- softboxes ----------------
    tgt = (0.0, -0.15, 1.30)
    area("Light_Key", (-3.9, -4.4, 4.9), tgt, 3.2, 800.0, (1.0, 0.965, 0.92), coll=studio, spread=110)
    area("Light_Fill", (4.8, -3.2, 2.3), tgt, 3.6, 240.0, (0.86, 0.92, 1.0), size_y=2.6, coll=studio, spread=110)
    area("Light_Rim_Left", (-3.8, 4.4, 3.4), (0, 0, 1.4), 0.9, 700.0, (1.0, 0.97, 0.93), size_y=4.2, coll=studio, spread=100)
    area("Light_Rim_Right", (4.3, 3.9, 4.0), (0, 0, 1.4), 0.9, 760.0, (0.88, 0.93, 1.0), size_y=4.2, coll=studio, spread=100)
    area("Light_Top", (0.0, -0.4, 6.8), (0, -0.2, 1.0), 5.5, 420.0, (1.0, 1.0, 1.0), coll=studio, spread=95)
    area("Light_FrontStrip", (0.6, -6.5, 2.6), (0, -0.4, 1.6), 0.5, 200.0, (1.0, 0.98, 0.95), size_y=3.6, coll=studio, spread=100)

    # ---------------- cameras ----------------
    cams = {}
    cams["Cam_Hero"] = camera("Cam_Hero", (-3.55, -5.5, 1.50), (0.0, -0.22, 1.20), 70.0, studio, fstop=11)
    cams["Cam_Rear"] = camera("Cam_Rear", (2.75, 4.15, 3.55), (0.0, -0.22, 1.22), 52.0, studio, fstop=11)
    mid = P0 + zw * (0.44 - zcg)
    cams["Cam_Cutaway"] = camera("Cam_Cutaway", mid + yw * 3.6 + xw * 1.9 - zw * 1.3, mid + zw * 0.0, 58.0, studio, fstop=16)
    cell = P0 + xw * 0.235 + zw * (0.02 - zcg)
    cams["Cam_Detail_PrimaryCell"] = camera("Cam_Detail_PrimaryCell", cell + yw * 0.72 + xw * 0.42 - zw * 0.62, cell - zw * 0.03, 50.0, studio, fstop=16)
    ycg = info.get("trunnion_y_mm", 0.0) * MM
    eye = P0 + zw * (-0.20 - zcg) + yw * (0.05 - ycg)
    cams["Cam_Detail_Eyepieces"] = camera("Cam_Detail_Eyepieces", eye - zw * 0.95 + yw * 0.50 + xw * 0.5, eye, 60.0, studio, fstop=16)
    sec = P0 + xw * 0.235 + zw * (0.95 - zcg)
    cams["Cam_Detail_Secondary"] = camera("Cam_Detail_Secondary", sec + yw * 0.75 + xw * 0.5 + zw * 0.55, sec, 55.0, studio, fstop=16)
    tub = P0 - xw * 0.30 + zw * (0.55 - zcg) + yw * 0.16
    cams["Cam_Detail_Tube"] = camera("Cam_Detail_Tube", tub - xw * 0.55 + yw * 0.30 - zw * 0.35, tub, 85.0, studio, fstop=16)
    cams["Cam_Detail_Fork"] = camera("Cam_Detail_Fork", (-1.75, -1.25, 1.55), (-0.56, -0.12, 1.30), 50.0, studio, fstop=16)
    cams["Cam_Detail_Base"] = camera("Cam_Detail_Base", (1.9, 1.5, 1.25), (0.0, -0.33, 0.42), 45.0, studio, fstop=16)
    cams["Cam_Detail_Drives"] = camera("Cam_Detail_Drives", (-2.15, -2.05, 1.62), (-0.40, -0.26, 1.10), 50.0, studio, fstop=16)
    cams["Cam_Detail_Controller"] = camera("Cam_Detail_Controller", (0.95, 1.20, 0.66), (0.31, -0.33, 0.85), 82.0, studio, fstop=16)
    cams["Cam_Detail_Caster"] = camera("Cam_Detail_Caster", (0.50, 1.30, 0.40), (0.72, 0.08, 0.12), 62.0, studio, fstop=16)
    cams["Cam_Detail_Supply"] = camera("Cam_Detail_Supply", (1.25, -1.45, 0.95), (0.10, -0.42, 0.50), 70.0, studio, fstop=16)
    cams["Cam_Front"] = camera("Cam_Front", P0 + zw * 3.6 + yw * 0.55 + xw * 0.9, P0 + zw * 0.55, 60.0, studio, fstop=16)
    # plan view of the section for the instrument set HORIZONTAL (altitude 0): sky to the left, eyepieces right
    yc = -(0.500 - zcg)
    sec_cam = camera("Cam_Section", (0.0, yc + 0.62, H + 6.3), (0.0, yc, H), 91.5, studio)
    fwd = (Vector((0.0, yc, H)) - sec_cam.location).normalized()
    up = Vector((-1.0, 0.0, 0.0))
    right = fwd.cross(up).normalized()
    up = right.cross(fwd).normalized()
    sec_cam.rotation_euler = Matrix((right, up, -fwd)).transposed().to_euler()
    cams["Cam_Section"] = sec_cam
    # side elevation of the left-hand eyepiece diagonal (use with cutaway = 1, light_path = 1)
    c_ipd = P["IPD_NOM"] / 2 * MM
    # true side elevation; the near clip plane sits just outside the turret so nothing in front hides the section
    dg = P0 + xw * c_ipd + yw * (0.058 - ycg) + zw * (-0.196 - zcg)
    cams["Cam_Detail_Diagonal"] = camera("Cam_Detail_Diagonal", dg + xw * 1.60, dg, 150.0, studio)
    cams["Cam_Detail_Diagonal"].data.clip_start = 1.60 - 0.031
    cams["Cam_Detail_Diagonal"].data.clip_end = 1.60 + 0.105      # keeps both turrets, drops the clutter behind them
    cams["Cam_Detail_Diagonal"].rotation_euler = Matrix((-zw, yw, xw)).transposed().to_euler()  # sky to the left, OTA "up" is up
    # underside / rear of the housing: fans, collimation knobs and the vent banks
    rr = P0 + zw * (-0.10 - zcg) - yw * ycg
    cams["Cam_Detail_RearFans"] = camera("Cam_Detail_RearFans", rr - zw * 1.75 + yw * 0.50 - xw * 0.75, rr + zw * 0.02, 55.0, studio, fstop=16)
    # the foot of the left fork arm on the end of the cross-beam, with its bolt pattern
    if mount is not None:
        zb = (mount.z_xb0 + mount.z_xb1) / 2 * MM
        ft = Vector(((mount.XI + mount.XT / 2) * MM, -mount.RAKE * MM, zb + 0.03))
        cams["Cam_Detail_ForkFoot"] = camera("Cam_Detail_ForkFoot", ft + Vector((1.25, -0.80, 0.34)), ft, 75.0, studio, fstop=16)
    sc.camera = cams["Cam_Hero"]
    for i, (nm, cam) in enumerate(cams.items()):
        mk = sc.timeline_markers.new(nm, frame=i + 1)
        mk.camera = cam
    sc.frame_start = 1
    sc.frame_end = len(cams)
    sc.frame_set(1)

    # ---------------- cutaway + light path controls ----------------
    ctrl = L.empty("CUTAWAY_CONTROL", (1500, 0, 2300), coll=ctrlc, size=120, kind='CUBE')
    ctrl["cutaway"] = 0
    ctrl["light_path"] = 0
    try:
        ctrl.id_properties_ui("cutaway").update(min=0, max=1, soft_min=0, soft_max=1,
                                                description="1 = section the instrument with CUTAWAY_CUTTER (viewport and render)")
        ctrl.id_properties_ui("light_path").update(min=0, max=1, soft_min=0, soft_max=1,
                                                   description="1 = show the ray-traced light path through both telescopes")
    except Exception as e:
        print("prop ui:", e)
    cutter = L.box("CUTAWAY_CUTTER", 1340.0, 440.0, 1640.0, center=(0, 220.0, 475.0), mats=['cut_face'], coll=ctrlc)
    cutter.parent = ota.ORG
    cutter.display_type = 'WIRE'
    cutter.hide_render = True
    cutter.visible_camera = False
    cutter.visible_shadow = False
    cutter["no_mass"] = True
    # second cutter: sections the two eyepiece-diagonal turrets and focusers along their own optical planes
    # (the +x half of each is removed, so both open toward the Cam_Cutaway / Cam_Detail_Diagonal side)
    b1 = L.box("b1", 34.0, 170.0, 170.0, center=(c_ipd / MM + 17.0, 105.0, -215.0), mats=['cut_face'])
    b2 = L.box("b2", 34.0, 170.0, 170.0, center=(-c_ipd / MM + 17.0, 105.0, -215.0), mats=['cut_face'])
    cutter2 = L.join([b1, b2], "CUTAWAY_CUTTER_DIAGONALS")
    for cc in list(cutter2.users_collection):
        cc.objects.unlink(cutter2)
    ctrlc.objects.link(cutter2)
    cutter2.parent = ota.ORG
    cutter2.display_type = 'WIRE'
    cutter2.hide_render = True
    cutter2.visible_camera = False
    cutter2.visible_shadow = False
    cutter2["no_mass"] = True
    n_cut = 0
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob.get("cut"):
            md = ob.modifiers.new("Cutaway", 'BOOLEAN')
            md.operation = 'DIFFERENCE'
            md.object = cutter2 if int(ob["cut"]) == 2 else cutter
            md.solver = 'EXACT'
            try:
                md.material_mode = 'TRANSFER'
            except Exception:
                pass
            md.show_viewport = False
            md.show_render = False
            drive(md, "show_viewport", ctrl, "cutaway")
            drive(md, "show_render", ctrl, "cutaway")
            n_cut += 1
    for ob in ota.C["OTA.LightPath"].objects:
        ob.hide_render = True
        ob.hide_viewport = True
        drive(ob, "hide_render", ctrl, "light_path", "1-c")
        drive(ob, "hide_viewport", ctrl, "light_path", "1-c")
    print(f"[scene] cutaway modifiers on {n_cut} objects")

    configure_cycles(sc)
    sc.render.resolution_x = 2000
    sc.render.resolution_y = 2500
    sc.render.resolution_percentage = 100
    viewport_preview(sc)

    # ---------------- documentation inside the .blend ----------------
    txt = bpy.data.texts.new("README_GB16")
    txt.write(README.format(mass=info.get("ota_mass_kg", 0.0), total=info.get("total_mass_kg", 0.0),
                            tip=info.get("tip_angle_deg", 0.0), zcg=info.get("trunnion_z_mm", 0)))
    ota.ALT["product"] = "GB-16 Twin-Gregorian Binocular Telescope"
    ota.ALT["aperture_mm"] = P["D1"]
    ota.ALT["focal_length_mm"] = P["EFL"]
    ota.ALT["focal_ratio"] = P["FNUM"]
    ota.ALT["ota_mass_kg"] = info.get("ota_mass_kg", 0.0)
    return cams, ctrl, cutter


README = """GB-16 TWIN-GREGORIAN BINOCULAR TELESCOPE  --  Blender model
=================================================================
Units: metres (displayed in mm). All parts are modelled at true size.

HIERARCHY
  GB16_Mount            root of the mount (move it to move everything)
    AZ_Axis             rotate about Z to slew in azimuth
      GB16_OTA          the binocular telescope as ONE unit: rotate about X to change altitude
                        (rotation_x = 90 deg - altitude).  It sits on its centre of gravity.
        OTA_Origin      optical datum: z = 0 is the plane of the two primary-mirror vertices

COLLECTIONS
  OTA.Structure   housing, carbon tubes, baffles, bridges, diagonal turrets, handles, trunnions
  OTA.Optics      M1 primaries, M2 secondaries, M3 tertiaries, M4 quaternaries, M5 + M6 eyepiece diagonals
  OTA.Mechanics   flotation cells, collimation hardware, spiders, IPD slides, focusers, eyepieces, fans
  OTA.Fasteners   screws
  OTA.LightPath   ray-traced light path (off by default)
  Mount           fork, azimuth bearing, lifting pier, outrigger base
  Studio          floor, softboxes, cameras
  Controls        CUTAWAY_CONTROL, CUTAWAY_CUTTER and CUTAWAY_CUTTER_DIAGONALS

CUTAWAY VIEW
  Select CUTAWAY_CONTROL -> Object Properties -> Custom Properties:
     cutaway    = 1   sections every shell part with the box CUTAWAY_CUTTER (viewport + render)
     light_path = 1   shows the real ray paths M1 -> M2 -> M3 -> M4 -> M5 -> M6 -> eyepiece
  Move / rotate / scale CUTAWAY_CUTTER to section the instrument anywhere you like.
  The two eyepiece-diagonal turrets and their focusers are sectioned by their own cutter,
  CUTAWAY_CUTTER_DIAGONALS (two boxes, one per turret), along the plane of each eyepiece axis.
  Optics and their adjustable mounts are never cut, so they stay whole inside the section.
  Cut faces are painted signal red (material 'cut_face').

CAMERAS
  Frames 1.. are bound by timeline markers to Cam_Hero, Cam_Rear, Cam_Cutaway, Cam_Detail_PrimaryCell,
  Cam_Detail_Eyepieces, Cam_Detail_Secondary, Cam_Detail_Tube, Cam_Detail_Fork, Cam_Detail_Base,
  Cam_Detail_Drives, Cam_Detail_Controller, Cam_Detail_Caster, Cam_Detail_Supply, Cam_Front, Cam_Section, Cam_Detail_Diagonal, Cam_Detail_RearFans
  and Cam_Detail_ForkFoot.
  Cam_Section is a plan view of the section: set GB16_OTA rotation X to 90 deg (altitude 0), cutaway = 1,
  light_path = 1 and hide the Mount collection. Cam_Detail_Diagonal is a side view of the left eyepiece
  diagonal (cutaway = 1, light_path = 1). Render engine: Cycles.

VIEWING GEOMETRY
  Each eyepiece sits on a 45 deg erecting diagonal (flats M5 + M6): the observer looks down at 45 deg to
  the pointing direction and the image stays upright and correct-reading.

KEY DATA
  OTA mass {mass:.1f} kg, complete instrument {total:.1f} kg, static tip-over angle {tip:.1f} deg.
  Altitude trunnions are on the centre of gravity, {zcg} mm in front of the primary vertices.
  Each part carries 'mass_kg' (labels and scale marks excepted); mirrors also carry an 'optic' description.
"""
