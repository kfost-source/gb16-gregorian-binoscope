import FreeCAD as App, json, os
J=json.load(open(os.environ["GBW"]+"/sweep_new.json"))["tube"]
d=App.openDocument(os.environ["IN"],True); out=[]
for p in sorted(J):
    a,b=p.split(" | ")
    if not (a.startswith(("PSC","Scr_PSC")) or b.startswith(("PSC","Scr_PSC")) or "Balance" in p or a=="Housing_FrontPlate"): continue
    A,B=d.getObject(a),d.getObject(b)
    if not A or not B: out.append((p,"missing")); continue
    v=A.Shape.common(B.Shape).Volume
    out.append((p,round(v,3)))
for o in out: print("OV",*o)
