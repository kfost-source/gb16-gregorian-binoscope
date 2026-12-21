# freecadcmd: balance before/after and exact overlap volumes of the changed parts (pairs found by 4a_sweep_bl.py). Env GBW, IN, OUT.
import os,json,math,functools
import FreeCAD as App, Part
print=functools.partial(print,flush=True); V=App.Vector; W=os.environ["GBW"]
J={k:json.load(open(W+"/sweep_%s.json"%k))["tube"] for k in("old","new")}
S={}
for k,path in(("old",os.environ["IN"]),("new",os.environ["OUT"])):
    d=App.openDocument(path,True); ota=d.getObject("OTA_Origin"); inv=ota.getGlobalPlacement().inverse(); ax=V(0,-ota.Placement.Base.y,-ota.Placement.Base.z); T={}; m=0; c=V()
    for o in d.Objects:
        if o.TypeId!="Part::Feature" or ota not in o.InListRecursive or not o.Shape.Solids: continue
        s=o.Shape.copy(); s.Placement=inv.multiply(o.getGlobalPlacement()); T[o.Name]=s
        w=getattr(o,"Mass_kg",0) or 0
        if w and o.Assembly not in("Alt_Drive","Alt_Encoder"): m+=w; c+=sum((x.CenterOfMass*x.Volume for x in s.Solids),V())*(w/sum(x.Volume for x in s.Solids))
    c=c*(1/m); r=c-ax; print(k,"tube kg",round(m,3),"cg",c,"axis",ax,"out of balance N.m",round(m*9.81e-3*math.hypot(r.y,r.z),3)); S[k]=T
for p in sorted(J["new"]):
    a,b=p.split(" | "); v=S["new"][a].common(S["new"][b]).Volume
    w=S["old"][a].common(S["old"][b]).Volume if a in S["old"] and b in S["old"] else 0
    if v>.05 and abs(v-w)>.05: print("  ",p,"now",round(v,2),"before",round(w,2))
print("checked",len(J["new"]))
