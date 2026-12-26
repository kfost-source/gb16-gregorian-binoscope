import FreeCAD as A, json, math
W=__import__("os").environ["GBW"]+"/"; R={}
for k,f in(("old","in.FCStd"),("new","out/fc.FCStd")):
    d=A.openDocument(W+f,True); ota=d.getObject("OTA_Origin"); inv=ota.getGlobalPlacement().inverse(); ax=A.Vector(0,-ota.Placement.Base.y,-ota.Placement.Base.z); m=0;c=A.Vector();al=0;psc=0;bb={}
    for o in d.Objects:
        if o.TypeId!="Part::Feature" or o.Shape.isNull(): continue
        s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); b=s.optimalBoundingBox(False,False) if o.Name.startswith(("PSC","Scr_PSC")) else s.BoundBox
        bb[o.Name]=[[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax],s.Volume,s.isValid()]
        w=getattr(o,"Mass_kg",0) or 0; al+=w; psc+=w if o.Assembly=="Plate_Solver" else 0
        if ota not in o.InListRecursive or not w or o.Assembly in("Alt_Drive","Alt_Encoder") or not o.Shape.Solids: continue
        s.Placement=inv.multiply(o.getGlobalPlacement()); v=sum(x.Volume for x in s.Solids); c+=sum((x.CenterOfMass*x.Volume for x in s.Solids),A.Vector())*(w/v); m+=w
    g=c*(1/m); y,z=g.y-ax.y,g.z-ax.z; print(k,"parts",len(bb),"all kg",round(al,4),"tube",round(m,4),"cam",round(psc,4),"x",round(g.x,3),"dy",round(y,3),"dz",round(z,3),"Nm",round(9.81e-3*m*math.hypot(y,z),3)); R[k]=bb
ch=[n for n in R["new"] if n not in R["old"] or abs(R["new"][n][1]-R["old"][n][1])>.01 or max(abs(a-b) for a,b in zip(R["new"][n][0],R["old"][n][0]))>.01]
print("changed",len(ch),ch); print("gone",[n for n in R["old"] if n not in R["new"]],"invalid new",[n for n in R["new"] if not R["new"][n][2] and R["old"].get(n,[0,0,1])[2]])
json.dump(R["new"],open(W+"cmp_fc.json","w"))
