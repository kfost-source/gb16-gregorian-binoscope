import FreeCAD as A,json,os
W=os.environ["GBW"]+"/"; N=[n for q in("cage","cam") for n in json.load(open(W+"mods/%s/meta.json"%q))["parts"]]
d=A.openDocument(W+"out/fc.FCStd",True); R={}
for n in N:
    o=d.getObject(n); s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); b=s.optimalBoundingBox(False,False); R[n]=[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
json.dump(R,open(W+"cmp_new.json","w")); print("BOX",len(R))
