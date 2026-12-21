# GUI pass (freecad.exe, offscreen): colours by material, isometric view, saves the FCStd and two .
import FreeCAD as App, FreeCADGui as Gui, os, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
log = open(os.path.join(HERE, "color_fc.log"), "w")
C = {"mark_white": (0.92, 0.92, 0.9), "brass": (0.80, 0.62, 0.28), "alu_black": (0.10, 0.10, 0.115), "alu_black_knurl": (0.12, 0.12, 0.13), "alu_natural": (0.78, 0.80, 0.84), "alu_natural_knurl": (0.78, 0.80, 0.84),
     "stainless": (0.70, 0.71, 0.73), "steel": (0.62, 0.63, 0.65), "steel_bright": (0.85, 0.87, 0.90), "chrome": (0.90, 0.92, 0.95),
     "spring_steel": (0.66, 0.67, 0.70), "black_oxide": (0.16, 0.16, 0.17), "body_black": (0.13, 0.13, 0.14), "rubber_armour": (0.06, 0.06, 0.065),
     "rubber_grip": (0.07, 0.07, 0.07), "rubber_soft": (0.07, 0.07, 0.075), "glass_objective": (0.45, 0.70, 0.95), "glass_clear": (0.75, 0.90, 0.95),
     "flocking": (0.02, 0.02, 0.02), "flat_black": (0.04, 0.04, 0.04), "led_red": (1.0, 0.1, 0.05), "label_black": (0.03, 0.03, 0.03), "reference": (0.85, 0.86, 0.88)}
TR = {"glass_objective": 55, "glass_clear": 60, "reference": 70}
try:
    from PySide import QtCore
except Exception:
    from PySide6 import QtCore
def run():
    try:
        log.write("run\n"); log.flush()
        doc = App.openDocument(os.path.join(ROOT, "GB16_Binocular_Finder.FCStd"))
        log.write("opened\n"); log.flush()
        for o in doc.Objects:
            if hasattr(o, "material") and o.ViewObject is not None:
                c = C.get(o.material, (0.5, 0.5, 0.5))
                o.ViewObject.ShapeColor = c
                o.ViewObject.Transparency = TR.get(o.material, 0)
                o.ViewObject.LineColor = tuple(x * 0.6 for x in c)
        doc.save(); log.write("coloured+saved\n")
    except Exception:
        log.write(traceback.format_exc())
    log.close(); os._exit(0)
QtCore.QTimer.singleShot(2500, run)
