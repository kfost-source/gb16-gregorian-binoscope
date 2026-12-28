import sys;sys.path.insert(0,'/root/w/scripts');from qlib import *
for f in('/root/w/qr/Base_Leg_1.brep',):
    s=Part.Shape();s.importBrep(f)
    for y in(-520,-530,-510):
        for x in(0,30):
            l=s.common(xc(.2,x,x+.4,y,0).fuse(Part.makeCylinder(.2,60,V(x,y,170))));print(x,y,[(round(q.BoundBox.ZMin,1),round(q.BoundBox.ZMax,1))for q in l.Solids])
