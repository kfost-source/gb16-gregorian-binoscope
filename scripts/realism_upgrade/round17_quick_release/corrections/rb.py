import FreeCAD as A, Import, json, os, time, collections
t=time.time(); d=A.newDocument("r"); Import.insert(os.path.expanduser('~/w/on/GB-16 Gregorian Binoscope.step'),"r")
L=[o for o in d.Objects if hasattr(o,'Shape') and o.TypeId=='Part::Feature']; n=collections.Counter(o.Label for o in L)
sol=sum(len(o.Shape.Solids) for o in L); bb={}
for o in L:
    s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); b=s.BoundBox; bb[o.Label]=[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax,o.Shape.Volume]
json.dump(bb,open(os.path.expanduser('~/w/on/rb.json'),'w')); print('RB objs',len(L),'solids',sol,round(time.time()-t))
