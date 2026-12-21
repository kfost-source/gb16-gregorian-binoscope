# Round 2: export every part as BREP in its container's frame, plus container placements and an index.
import FreeCAD as App, Part, json, os
W=os.path.dirname(os.path.abspath(__file__)); BASE=os.environ.get("GB_BASE",W+"/base/GB16_Binocular_Telescope.FCStd")
OUT=os.path.join(W,os.environ.get("GB_EXT","ext")); os.makedirs(OUT,exist_ok=True)
d=App.openDocument(BASE); cont={}; parts={}
for o in d.Objects:
    if o.TypeId=="App::Part": cont[o.Name]=list(o.getGlobalPlacement().toMatrix().A)
def container_of(o):
    for g in o.InList:
        if g.TypeId=="App::DocumentObjectGroup":
            for p in g.InList:
                if p.TypeId=="App::Part": return p.Name,g.Name
        if g.TypeId=="App::Part": return g.Name,g.Name
    return None,None
for o in d.Objects:
    if o.TypeId!="Part::Feature": continue
    c,g=container_of(o); b=o.Shape.BoundBox
    parts[o.Name]={"cont":c,"group":g,"bb":[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax],
      "props":{p:getattr(o,p) for p in ("Material","Assembly","Mass_kg","Note","StandardPart","MaterialSpec") if hasattr(o,p)}}
    o.Shape.exportBrep(os.path.join(OUT,o.Name+".brep"))
json.dump({"containers":cont,"parts":parts},open(os.path.join(OUT,"index.json"),"w"),indent=0,default=str)
print("exported",len(parts),list(cont))
