"""
Open the GB-16 model with the 3D viewport in Rendered shading (Cycles): real materials, studio lighting and
reflections, looking through the hero camera.

  blender model/GB16_Binocular_Telescope.blend --python scripts/open_rendered.py [-- --shot <png>]

What it does, once Blender's window is up:
  - switches to the Layout workspace and sets every 3D viewport there to Rendered, camera view, overlays off;
  - uses the graphics card for Cycles if Blender is not already set to (Preferences > System > Cycles Render Devices);
  - with "--shot <png>", saves a screenshot of the window after the view has had time to resolve.
"""
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHOT = argv[argv.index("--shot") + 1] if "--shot" in argv else None
state = {"step": 0, "gpu": None}


def pick_gpu():
    """Return the Cycles GPU backend in use, enabling one only if none is selected yet."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        return None
    try:
        prefs.get_devices()
    except Exception:
        pass
    if prefs.compute_device_type != 'NONE' and any(d.use and d.type != 'CPU' for d in prefs.devices):
        return prefs.compute_device_type
    for t in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            devs = [d for d in prefs.devices if d.type == t]
            if devs:
                for d in prefs.devices:
                    d.use = (d.type == t)
                return t
        except Exception:
            continue
    try:
        prefs.compute_device_type = 'NONE'
    except Exception:
        pass
    return None


def views(win):
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            yield area, area.spaces.active


def run():
    wm = bpy.context.window_manager
    if not wm.windows:
        return 0.5
    win = wm.windows[0]
    if state["step"] == 0:
        state["gpu"] = pick_gpu()
        ws = bpy.data.workspaces.get("Layout")
        if ws is not None and win.workspace != ws:
            win.workspace = ws
        state["step"] = 1
        return 0.4
    if state["step"] == 1:
        sc = win.scene
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'GPU' if state["gpu"] else 'CPU'
        sc.cycles.preview_samples = 256
        sc.cycles.use_preview_denoising = True
        sc.frame_set(1)                                   # frame 1 = Cam_Hero
        n = 0
        for area, sp in views(win):
            sp.shading.type = 'RENDERED'
            sp.overlay.show_overlays = False
            sp.region_3d.view_perspective = 'CAMERA'
            area.tag_redraw()
            n += 1
        print(f"[open_rendered] {n} viewport(s) set to Rendered; Cycles device: {state['gpu'] or 'CPU'}")
        state["step"] = 2
        return 25.0 if SHOT else None
    if state["step"] == 2 and SHOT:
        try:
            with bpy.context.temp_override(window=win, screen=win.screen):
                bpy.ops.screen.screenshot(filepath=SHOT)
            shading = [sp.shading.type for _, sp in views(win)]
            with open(SHOT + ".txt", "w") as f:
                f.write(f"workspace={win.workspace.name} shading={shading} engine={win.scene.render.engine} "
                        f"device={win.scene.cycles.device} backend={state['gpu']} camera={win.scene.camera.name}\n")
        except Exception as e:
            with open(SHOT + ".txt", "w") as f:
                f.write(f"screenshot failed: {e}\n")
    return None


bpy.app.timers.register(run, first_interval=0.6)
