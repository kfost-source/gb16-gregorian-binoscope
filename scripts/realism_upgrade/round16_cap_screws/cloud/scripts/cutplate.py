import sys;sys.path.insert(0,'/root/work')
from lib import *
import cadquery as cq
s=cq.Shape.cast(shape('Alt_DrivePlate'))   # AZ_Axis frame, altitude axis at y330 z710
for zc in (0.,):
    b=cq.Workplane('XY').box(60,400,300,centered=(True,True,False)).translate((-572,330,710+zc)).val()
    r=s.cut(b); print('valid',r.isValid(),'solids',len(r.Solids()),'vol',s.Volume(),r.Volume(),'dm g',(s.Volume()-r.Volume())*2.7e-3)
    cq.exporters.export(cq.Workplane(obj=r),'/root/work/Alt_DrivePlate_new.step'); r.exportBrep('/root/work/Alt_DrivePlate_new.brep')
    v,t=r.tessellate(.08,.15);v=np.array([p.toTuple() for p in v])-[0,330,710]
    M=pickle.load(open('/root/work/mesh.pkl','rb'));M['Alt_DrivePlate']=(False,v,np.array(t),r.Volume());pickle.dump(M,open('/root/work/mesh_new.pkl','wb'))
    print(v.min(0),v.max(0)); c=r.Center(); print(c.toTuple())
