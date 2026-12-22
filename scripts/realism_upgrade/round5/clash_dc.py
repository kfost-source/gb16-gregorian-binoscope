import sys; sys.path.insert(0, r"C:/GB16/work/w3")
from gbx import *
import glob
new = {os.path.basename(f)[:-5]: f for f in glob.glob(os.path.join(W, "mods", "dewcover", "*.brep"))}
NS = {}
for n, f in new.items():
    s = Part.Shape(); s.importBrep(f); NS[n] = s
allp = [(n, d) for n, d in IDX["parts"].items() if d["cont"] == "GB16_Mount"]
for n, s in NS.items():
    bb = s.BoundBox; bb.enlarge(2.0)
    hits = []
    for m, d in allp:
        b = d["bb"]
        if b[1] < bb.XMin or b[0] > bb.XMax or b[3] < bb.YMin or b[2] > bb.YMax or b[5] < bb.ZMin or b[4] > bb.ZMax: continue
        try: t = shp(m)
        except Exception: continue
        if not t.BoundBox.intersect(bb): continue
        v = s.common(t).Volume
        dmin = s.distToShape(t)[0]
        if v > 0.01 or dmin < 0.5: hits.append((m, round(v, 2), round(dmin, 2)))
    for m, t in NS.items():
        if m <= n: continue
        if not t.BoundBox.intersect(bb): continue
        v = s.common(t).Volume; dmin = s.distToShape(t)[0]
        if v > 0.01 or dmin < 0.5: hits.append(("NEW " + m, round(v, 2), round(dmin, 2)))
    print(n, hits)
