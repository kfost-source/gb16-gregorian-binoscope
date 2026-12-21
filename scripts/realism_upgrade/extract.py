# Export the parts this upgrade touches (and their neighbours) as BREP in their container's frame, plus container placements.
import FreeCAD as App, Part, json, os, re
W = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(W, "base", "GB16_Binocular_Telescope.FCStd")
OUT = os.path.join(W, "ext"); os.makedirs(OUT, exist_ok=True)
d = App.openDocument(BASE)
cont = {}
for n in ("GB16_Mount", "AZ_Axis", "GB16_OTA", "OTA_Origin"):
    o = d.getObject(n); cont[n] = list(o.getGlobalPlacement().toMatrix().A)  # flat 16
def container_of(o):
    for p in o.InListRecursive:
        if p.TypeId == "App::Part" and p.Name in ("GB16_Mount","AZ_Axis","OTA_Origin"):
            # innermost: the one whose Group recursion contains o directly via a group
            pass
    # find the group, then its App::Part
    for g in o.InList:
        if g.TypeId == "App::DocumentObjectGroup":
            for p in g.InList:
                if p.TypeId == "App::Part": return p.Name, g.Name
    return None, None
pat = re.compile(r"^(Az_Drive_|Alt_Drive_|Az_WormWheel|Alt_WormWheel|Alt_DriveHub|Az_GuardDeck|Az_FixedBase|Az_DriveCover|Base_|Lbl_|Fork_Handset|Scr_HandsetCradle|Cbl_Handset|Fork_Arm_|Fork_CrossBeam|Wsh_Scr_Caster|Scr_Caster|Pier_Base|Pier_LiftColumn_Outer|Pier_Housing|Pier_TopFlange|Az_Base|Alt_DrivePlate|Alt_DriveCover|Az_Bearing|Az_DriveTube)")
parts = {}
labels = [o for o in d.Objects if o.Name.startswith("Lbl_")]
for o in d.Objects:
    if o.TypeId != "Part::Feature": continue
    c, g = container_of(o)
    parts[o.Name] = {"cont": c, "group": g, "bb": [o.Shape.BoundBox.XMin, o.Shape.BoundBox.XMax, o.Shape.BoundBox.YMin, o.Shape.BoundBox.YMax, o.Shape.BoundBox.ZMin, o.Shape.BoundBox.ZMax],
                     "props": {p: getattr(o, p) for p in ("Material","Assembly","Mass_kg","Note","StandardPart","MaterialSpec") if hasattr(o, p)}}
want = set(n for n in parts if pat.match(n))
# label hosts: nearest other part (in global coordinates)
def gshape(o):
    s = o.Shape.copy(); s.Placement = o.getGlobalPlacement(); return s
gl = {}
hosts = {}
for L in labels:
    ls = gshape(L); bb = ls.BoundBox; bb.enlarge(2.0)
    best = None
    for o in d.Objects:
        if o.TypeId != "Part::Feature" or o is L or o.Name.startswith("Lbl_"): continue
        gp = o.getGlobalPlacement(); s = o.Shape.copy(); s.Placement = gp
        if not s.BoundBox.intersect(bb): continue
        dist = s.distToShape(ls)[0]
        if best is None or dist < best[0]: best = (dist, o.Name)
    hosts[L.Name] = best
    want.add(best[1])
    print(L.Name, best)
for n in sorted(want):
    o = d.getObject(n)
    o.Shape.exportBrep(os.path.join(OUT, n + ".brep"))
json.dump({"containers": cont, "parts": parts, "hosts": hosts, "exported": sorted(want)}, open(os.path.join(OUT, "index.json"), "w"), indent=0, default=str)
print("exported", len(want))
