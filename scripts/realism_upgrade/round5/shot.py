import bpy, sys
OUT = sys.argv[sys.argv.index("--") + 1]
def go():
    w = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=w, screen=w.screen, area=w.screen.areas[0]):
        bpy.ops.screen.screenshot(filepath=OUT)
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(go, first_interval=40.0)
