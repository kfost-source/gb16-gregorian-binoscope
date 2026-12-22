import FreeCAD as App, os
d=App.openDocument(os.environ["IN"],True); ota=d.getObject("OTA_Origin"); inv=ota.getGlobalPlacement().inverse()
ax=App.Vector(0,-ota.Placement.Base.y,-ota.Placement.Base.z); m=0; c=App.Vector(); allm=0; n=0; psc=0
grp={}
for o in d.Objects:
    if o.TypeId!="Part::Feature" or not o.Shape.Solids: continue
    w=getattr(o,"Mass_kg",0) or 0
    a=getattr(o,"Assembly","")
    grp[a]=grp.get(a,0)+w; allm+=w; n+=1
    if a=="Plate_Solver": psc+=w
    if ota not in o.InListRecursive or not w or a in ("Alt_Drive","Alt_Encoder"): continue
    s=o.Shape.copy(); s.Placement=inv.multiply(o.getGlobalPlacement()); vol=sum(x.Volume for x in s.Solids)
    c+=sum((x.CenterOfMass*x.Volume for x in s.Solids),App.Vector())*(w/vol); m+=w
cg=c*(1/m); print("BAL tube %.3f kg cg y %.3f z %.3f off %.3f mm torque %.3f N.m"%(m,cg.y-ax.y,cg.z-ax.z,((cg.y-ax.y)**2+(cg.z-ax.z)**2)**.5,9.81e-3*m*((cg.y-ax.y)**2+(cg.z-ax.z)**2)**.5))
print("ALL %.3f kg parts %d psc %.4f"%(allm,n,psc))
import json; json.dump(grp,open("grp_new.json","w"),indent=0)
