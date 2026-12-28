import json
L=lambda f:json.load(open(f)); J=L("mods/parts15/meta.json"); ch=set(J["parts"]); rm=set(J["remove"])
for k,(a,b) in {"Blender":(L("lb_old.json"),L("lb_new.json")),"FreeCAD":(L("lf_old.json"),L("lf_new.json"))}.items():
    print("==",k,len(a),len(b),"gone not planned",[n for n in a if n not in b and n not in rm],"new not planned",[n for n in b if n not in a and n not in ch])
    un=[n for n in a if n in b and n not in ch and n!="__scene"]; print("untouched parts compared",len(un),"different:",[(n,[q for q in a[n] if a[n][q]!=b[n].get(q)]) for n in un if a[n]!=b[n]])
    print("scene",a.get("__scene"),b.get("__scene"))
    for n in sorted(ch):
        if n not in a: 
            continue
        x,y=a[n],b[n]; keys=["type","mw","loc","parent","coll","hide","mods","drv","act","mats","uvn"] if k=="Blender" else ["type","label","inl","pl","vis","tr","line","first","ncol"]
        df={q:(x[q],y[q]) for q in keys if x.get(q)!=y.get(q)}
        if k=="Blender" and set(x["used"])!=set(y["used"]): df["used"]=(x["used"],y["used"])
        if k=="FreeCAD" and y["na"] not in(1,y["nf"]): df["na"]=(y["na"],y["nf"])
        if df: print("  changed",n,str(df)[:260])
