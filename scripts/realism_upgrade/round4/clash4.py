import FreeCAD as App, Part, json, os, glob
W=os.path.dirname(os.path.abspath(__file__)); K,NK=map(int,os.environ["GB_SHARD"].split("/")); I=json.load(open(W+"/ext5/index.json")); O=json.load(open(W+"/ext/index.json"))["parts"]
new=set()
for m in("pcb","wire","probe"): new|=set(json.load(open(W+"/mods/%s/meta.json"%m))["parts"])
names=sorted(n for n in new if not(n.endswith(("_Text","_Mark","_Scale","_Index_L","_Index_R")) or "_Mark_" in n or "Text" in n))
def G(n,I=I["parts"]):
    p=I[n]; s=Part.Shape(); s.importBrep(W+"/ext5/"+n+".brep"); s.transformShape(App.Matrix(*json.load(open(W+"/ext5/index.json"))["containers"][p["cont"]]) if False else CM[p["cont"]],True); return s
CM={k:App.Matrix(*v) for k,v in I["containers"].items()}
def gb(p):
    b=p["bb"]; bb=App.BoundBox(); m=CM[p["cont"]]
    for x in b[:2]:
        for y in b[2:4]:
            for z in b[4:6]: bb.add(m.multVec(App.Vector(x,y,z)))
    return bb
BB={n:gb(p) for n,p in I["parts"].items()}; cache={}
def get(n):
    if n not in cache:
        cache[n]=G(n)
    return cache[n]
for i,n in enumerate(names):
    if i%NK!=K: continue
    s=get(n)
    if not s.isValid(): print("INVALID",n)
    for k in I["parts"]:
        if k==n or (k in new and k<n and k in names) or k.startswith("LightPath") or not BB[n].intersect(BB[k]): continue
        t=get(k)
        if not s.BoundBox.intersect(t.BoundBox): continue
        try:
            if s.Solids and t.Solids: v=s.common(t).Volume; u="mm3"
            elif s.Solids or t.Solids:
                a,b=(s,t) if s.Solids else (t,s); v=Part.makeCompound(a.Solids).common(b).Area; u="mm2"
            else: continue
        except Exception: v=-1; u="err"
        if abs(v)>.5: print("  ",n,"|",k,"|",round(v,1),u,flush=True)
print("shard done",K)
