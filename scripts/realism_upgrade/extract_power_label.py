import FreeCAD as App, Part, os
W = os.path.dirname(os.path.abspath(__file__)); os.chdir(W)
d = App.openDocument(os.path.join(W, "base", "GB16_Binocular_Telescope.FCStd"))
L = d.getObject("Pwr_Supply_Label"); gp = L.getGlobalPlacement(); ls = L.Shape.copy(); ls.Placement = gp
best=None
for o in d.Objects:
    if o.TypeId!="Part::Feature" or o is L: continue
    s=o.Shape.copy(); s.Placement=o.getGlobalPlacement()
    bb=ls.BoundBox; bb.enlarge(2)
    if not s.BoundBox.intersect(bb): continue
    dd=s.distToShape(ls)[0]
    if best is None or dd<best[0]: best=(dd,o.Name)
print("HOST", best)
L.Shape.exportBrep("ext/Pwr_Supply_Label.brep"); d.getObject(best[1]).Shape.exportBrep("ext/%s.brep" % best[1])
for g in L.InList: print("IN", g.Name, [p.Name for p in g.InList])
h=d.getObject(best[1])
for g in h.InList: print("HIN", g.Name, [p.Name for p in g.InList])
