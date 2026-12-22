# freecadcmd: per-part centre of mass in the OTA_Origin frame (chaining App::Part placements below OTA_Origin), container, mass. Env DUMP_IN, DUMP_OUT
import FreeCAD as App, Part, json, os
d=App.openDocument(os.environ["DUMP_IN"]); ota=d.getObject("OTA_Origin")
def chain(o):
    pl=App.Placement(); p=[q for q in o.InList if q.TypeId=="App::Part"]
    while p and p[0]!=ota:
        pl=p[0].Placement.multiply(pl); p=[q for q in p[0].InList if q.TypeId=="App::Part"]
    return pl
out={}
for o in d.Objects:
    if o.TypeId!="Part::Feature" or o.Shape.isNull(): continue
    isota=ota in o.InListRecursive
    s=o.Shape.copy()
    if isota: s.transformShape(chain(o).toMatrix())
    try: c=s.CenterOfMass if s.Solids else s.BoundBox.Center
    except Exception: c=s.BoundBox.Center
    bb=s.BoundBox
    out[o.Name]=dict(c=[c.x,c.y,c.z],bb=[bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax],m=getattr(o,"Mass_kg",0) or 0,ota=isota,par=[p.Label for p in o.InList if p.TypeId=="App::Part"],vol=s.Volume if s.Solids else 0,nf=len(s.Faces))
json.dump(dict(parts=out,ota=[list(ota.Placement.Base),list(ota.Placement.Rotation.Q)]),open(os.environ["DUMP_OUT"],"w"))
print("parts",len(out),"ota",ota.Placement)
