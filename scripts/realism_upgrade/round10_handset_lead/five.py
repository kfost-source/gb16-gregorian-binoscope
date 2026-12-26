import FreeCAD as A,json
d=A.openDocument("out/fc.FCStd",True); R={}
for n in ("Cbl_Handset","Cbl_HandsetCoil","Fork_CrossBeam","Fork_HandsetPort","Cbl_HandsetCoil_Plug"):
    o=d.getObject(n); s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); b=s.optimalBoundingBox(False,False); R[n]=[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
json.dump(R,open("five.json","w"))
