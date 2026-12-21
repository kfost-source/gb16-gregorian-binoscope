import FreeCAD as App, Part, json, os
W=os.path.dirname(os.path.abspath(__file__)); E=W+"/ext5"
B=json.load(open(W+"/kboard.json")); P={q["ref"]:q for q in B["parts"]}
s=Part.Shape(); s.importBrep(E+"/Ctl_PCB_Pads.brep")
core=Part.Shape(); core.importBrep(E+"/Ctl_PCB.brep")
holes=[e for e in core.Edges if e.Curve.TypeId=="Part::GeomCircle"]
for r in ["DRV1","MOD2","J4","C8"]:
    for p in P[r]["pads"][:3]:
        v=App.Vector(212.75+p[1],p[2]-60.25,41.3)
        d=min((abs(e.Curve.Center.x-v.x)+abs(e.Curve.Center.y-v.y)) for e in holes)
        print(r,p[0],[round(x,2) for x in v],"nearest hole centre offset",round(d,3))
