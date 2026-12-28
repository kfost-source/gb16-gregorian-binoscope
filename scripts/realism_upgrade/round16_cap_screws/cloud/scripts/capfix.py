import sys;sys.path.insert(0,'/root/work')
from lib import *
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Defeaturing
s=cq.Shape.cast(shape('Fork_BearingCap_R'));rm=[]
for f in s.Faces():
    b=f.BoundingBox();cy,cz=(b.ymin+b.ymax)/2-330,(b.zmin+b.zmax)/2-710
    if abs(abs(cy)-48.5)<.1 and abs(cz-28)<.1 and b.ylen<8 and b.zlen<8: rm.append(f);print(f.geomType(),round(b.xmin,2),round(b.xmax,2),round(b.ylen,2))
d=BRepAlgoAPI_Defeaturing();d.SetShape(s.wrapped)
for f in rm:d.AddFaceToRemove(f.wrapped)
d.Build();r=cq.Shape.cast(d.Shape());print(d.IsDone(),r.isValid(),len(r.Solids()),s.Volume(),r.Volume(),'dV',r.Volume()-s.Volume())
r.exportBrep('/root/work/Fork_BearingCap_R_new.brep');cq.exporters.export(cq.Workplane(obj=r),'/root/work/Fork_BearingCap_R_new.step')
