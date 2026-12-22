# freecadcmd: lays the tube lead (Cbl_Tube_Trunk) back for the axis at y 11.1 (inverse of the finder step, keeping its path beside the heater lead), and the bulkhead cable hole back.
import os,sys,json,math
import numpy as np, FreeCAD as App, Part
V=App.Vector; W="C:/GB16/work/w7/"; DY=-4.3
sys.path.insert(0,"C:/GB16/Binocular Finder/scripts"); import cablelib
d=App.openDocument("C:/GB16/model/GB16_Binocular_Telescope.FCStd"); o=d.getObject("Cbl_Tube_Trunk")
f=max(o.Shape.Faces,key=lambda q:q.Area); s=f.Surface; u0,u1,v0_,v1=f.ParameterRange
def ring(u,v,al): return np.array(s.value(u,v) if al=="u" else s.value(v,u))
def line(al,n):
    a,b,c,e=(u0,u1,v0_,v1) if al=="u" else (v0_,v1,u0,u1)
    return np.array([np.mean([ring(a+(b-a)*i/n,c+(e-c)*k/24,al) for k in range(24)],axis=0) for i in range(n+1)])
best=max(("u","v"),key=lambda al:np.linalg.norm(np.diff(line(al,60),axis=0),axis=1).sum())
C=line(best,1500)
if C[0][2]<C[-1][2]: C=C[::-1]
L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); print("trunk length",L[-1],"start",C[0],"end",C[-1])
duct=d.getObject("Tube_CableDuct").Shape.BoundBox
i_h=next(i for i,c in enumerate(C) if c[2]<duct.ZMin-14)
sm=lambda t:(lambda q:q*q*(3-2*q))(min(max(t,0),1))
wy=np.array([1-sm((l-L[i_h]-8)/110) for l in L])
N=C.copy(); N[:,1]+=DY*wy; N=cablelib.resample(N,h=1.0)
t=cablelib.tube_solid(N,3.5,M=12); print("trunk",t.isValid(),round(t.Volume,1),round(o.Shape.Volume,1))
t.exportBrep(W+"brep/final_Cbl_Tube_Trunk.brep")
# bulkhead: pre-finder bulkhead round the cable hole, current one elsewhere (keeps the cover-post holes)
pre=Part.Shape(); pre.read(W+"brep/pre_Housing_Bulkhead.brep"); cur=d.getObject("Housing_Bulkhead").Shape.copy()
cb=cur.BoundBox; bb=o.Shape.common(Part.makeBox(cb.XLength,cb.YLength,cb.ZLength,V(cb.XMin,cb.YMin,cb.ZMin))).BoundBox; print("trunk through bulkhead at",bb)
R=Part.makeBox(bb.XLength+40,bb.YLength+40,bb.ZLength+4,V(bb.XMin-20,bb.YMin-24.3,bb.ZMin-2))
nb=cur.cut(R).fuse(pre.common(R)).removeSplitter(); nb=max(nb.Solids,key=lambda q:q.Volume)
print("bulkhead",nb.isValid(),round(nb.Volume,1),round(cur.Volume,1),"pre",round(pre.Volume,1))
nb.exportBrep(W+"brep/final_Housing_Bulkhead.brep")
for n in ("Cbl_Heater_Wall_L","Housing_Bulkhead","Tube_CableDuct"):
    q=nb if n=="Housing_Bulkhead" else (Part.Shape() if False else None)
    if n=="Tube_CableDuct": q=Part.Shape(); q.read(W+"brep/pre_Tube_CableDuct.brep")
    if q is None: q=d.getObject(n).Shape
    print("trunk vs",n,round(t.common(q).Volume,2))
