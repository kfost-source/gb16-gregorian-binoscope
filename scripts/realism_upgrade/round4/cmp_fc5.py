import FreeCAD as App, json, os
W=os.path.dirname(os.path.abspath(__file__)); d=App.openDocument(W+"/out5/GB16_Binocular_Telescope.FCStd"); r={}; inv=[]
for o in d.Objects:
    if o.TypeId=="Part::Feature":
        s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); b=s.BoundBox
        if s.isNull(): inv.append(o.Name); continue
        bb=s.optimalBoundingBox(False,False) if hasattr(s,"optimalBoundingBox") else b
        r[o.Name]=[[bb.XMin,bb.YMin,bb.ZMin,bb.XMax,bb.YMax,bb.ZMax],s.Volume,s.isValid()]
json.dump(r,open(W+"/cmp_fc.json","w")); print("FC",len(r),"null",inv,"invalid",[k for k in r if not r[k][2]])
