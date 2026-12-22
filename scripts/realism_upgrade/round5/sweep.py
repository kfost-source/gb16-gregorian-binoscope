import sys; sys.path.insert(0, r"C:/GB16/work/w3")
from gbx import *
import glob
new = {}
for f in glob.glob(os.path.join(W, "mods", "dewcover", "*.brep")):
    s = Part.Shape(); s.importBrep(f); new[os.path.basename(f)[:-5]] = s
zone = Part.makeCylinder(225, 140, V(0, -330, 520))
mov = []
for n, d in IDX["parts"].items():
    b = d["bb"]
    if n.startswith(("Tray_", "Lbl_Tray")): continue
    if not (b[4] >= 683.5 or n in ("Pier_TopFlange", "Pier_LiftColumn_Inner", "Pier_GaiterClamp_Top")): continue
    if b[4] > 900 or b[1] < -230 or b[0] > 230 or b[3] < -560 or b[2] > -100: continue
    s = shp(n); s = to_global(s, d["cont"]) if d["cont"] != "GB16_Mount" else s
    mov.append((n, s))
print("moving parts near the tray:", len(mov))
worst = []
for n, s in mov:
    for k, t in new.items():
        sw = s.copy()
        # swept volume of the descent: extrude-like check at 2 mm steps
        dmin = 1e9; hit = 0
        for dz in range(0, 117, 3):
            m = s.translated(V(0, 0, -dz))
            if not m.BoundBox.intersect(t.BoundBox): continue
            d = m.distToShape(t)[0]; dmin = min(dmin, d)
            if d < 1e-6: hit = dz; break
        if dmin < 3: worst.append((round(dmin, 2), n, k, hit))
for w in sorted(worst): print(w)
print("done")
