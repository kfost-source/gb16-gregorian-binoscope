import FreeCAD as App, Part, json, os
W=os.path.dirname(os.path.abspath(__file__)); names=[]
for m in "inlay,motor,tmd,qd,cover".split(","): names+=list(json.load(open(W+"/mods/%s/meta.json"%m))["parts"])
d=App.openDocument(W+"/out/GB16_Binocular_Telescope.FCStd"); G={}
for o in d.Objects:
    if o.TypeId=="Part::Feature":
        s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); G[o.Name]=s
print("parts",len(G)); names=[n for n in names if not n.endswith("_Text") and "RatingText" not in n]
for n in names:
    s=G[n]
    if not s.isValid(): print("INVALID",n)
    for k,t in G.items():
        if k==n or (k in names and k<n) or k.startswith("LightPath"): continue
        if not s.BoundBox.intersect(t.BoundBox): continue
        try: v=s.common(t).Volume
        except Exception as e: v=-1
        if abs(v)>0.5: print("  ",n,k,round(v,1))
