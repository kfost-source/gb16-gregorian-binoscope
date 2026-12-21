# freecadcmd: finishes the replacement shapes (shell holes for the finder, tube cable following the trunnion). Env GBW = work folder of step 1.
import os,sys,json,math
import numpy as np, FreeCAD as App, Part
V=App.Vector; W=os.environ["GBW"]; HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.dirname(HERE)); import cablelib
MODEL=os.path.abspath(os.path.join(HERE,"..","..","..","Backup Files","Superseded models","Before binocular finder","GB16_Binocular_Telescope.FCStd"))
DY=4.3
def rd(n):
    s=Part.Shape(); s.read(os.path.join(W,"brep",n+".brep")); return s
sh=rd("new_Housing_Shell")
v0=sh.Volume
for x in(-24,24):
    for z in(175,297): sh=sh.cut(Part.makeCylinder(3.5,6,V(x,236,z),V(0,1,0)))
print("shell",sh.isValid(),len(sh.Solids),v0-sh.Volume,"expect",4*math.pi*3.5**2*3)
if sh.ShapeType!="Solid" and len(sh.Solids)==1: sh=sh.Solids[0]
sh.exportBrep(os.path.join(W,"brep","final_Housing_Shell.brep"))
d=App.openDocument(MODEL); o=d.getObject("Cbl_Tube_Trunk")
f=max(o.Shape.Faces,key=lambda q:q.Area); s=f.Surface; u0,u1,v0_,v1=f.ParameterRange
def ring(u,v,al): return np.array(s.value(u,v) if al=="u" else s.value(v,u))
# find which parameter runs along the cable
def line(al,n):
    a,b,c,e=(u0,u1,v0_,v1) if al=="u" else (v0_,v1,u0,u1)
    return np.array([np.mean([ring(a+(b-a)*i/n,c+(e-c)*k/24,al) for k in range(24)],axis=0) for i in range(n+1)])
best=max(("u","v"),key=lambda al:np.linalg.norm(np.diff(line(al,60),axis=0),axis=1).sum())
C=line(best,1500); 
if C[0][2]<C[-1][2]: C=C[::-1]
L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); print("trunk length",L[-1],"start",C[0],"end",C[-1])
duct=rd("new_Tube_CableDuct").BoundBox; zb=d.getObject("Housing_Bulkhead").Shape.BoundBox
i_h=next(i for i,c in enumerate(C) if c[2]<duct.ZMin-14); 
sm=lambda t:(lambda q:q*q*(3-2*q))(min(max(t,0),1))
wy=np.array([1-sm((l-L[i_h]-8)/110) for l in L])
wx=np.array([sm((l-1)/6)*(1-sm((l-L[i_h]+22)/20)) for l in L])
N=C.copy(); N[:,1]+=DY*wy; N[:,0]-=.35*wx
N=cablelib.resample(N,h=1.0)
# lay the lead beside the heater lead at the back of the bulkhead (they overlapped slightly in the earlier model too)
hs=d.getObject("Cbl_Heater_Wall_L").Shape; push=np.zeros_like(N)
for i,q in enumerate(N):
    if q[2]>-80 or i>len(N)-12: continue
    r=hs.distToShape(Part.Vertex(V(*q))); h=np.array(r[1][0][0]); inside=hs.isInside(V(*q),1e-6,True); g=(-r[0] if inside else r[0])
    if g<3.6:
        u=(q-h)*(-1 if inside else 1); push[i]=u/np.linalg.norm(u)*(3.62-g)
k=np.hanning(41); k/=k.max(); amp=np.linalg.norm(push,axis=1)
if amp.max()>0:
    mx=np.array([max(amp[max(0,i-14):i+15]) for i in range(len(N))]); ker=np.hanning(29); ker/=ker.sum(); w=np.convolve(mx,ker,"same")*1.05
    dirs=np.stack([np.convolve(push[:,j],np.hanning(61),"same") for j in range(3)],1); dirs/=np.maximum(np.linalg.norm(dirs,axis=1),1e-9)[:,None]
    print("heater lead: moved aside by up to",w.max(),"over",int((w>.01).sum()),"mm"); N=cablelib.resample(N+dirs*w[:,None],h=1.0)
t=cablelib.tube_solid(N,3.5,M=12); print("trunk",t.isValid(),t.Volume,o.Shape.Volume,"rmin",1/np.max(cablelib.curvature(N)[3:-3]),1/np.max(cablelib.curvature(cablelib.resample(C,h=1.0))[3:-3]))
t.exportBrep(os.path.join(W,"brep","final_Cbl_Tube_Trunk.brep"))
SP={"Housing_Shell":sh,"Cbl_Tube_Trunk":t}
for n in("Housing_Bulkhead","Trunnion_Flange_L","Trunnion_Flange_R","Trunnion_Saddle_L","Trunnion_Saddle_R","Tube_CableDuct"):
    SP[n]=rd("new_"+n); SP[n].exportBrep(os.path.join(W,"brep","final_"+n+".brep")); print(n,SP[n].isValid(),SP[n].ShapeType)
ch=[c["n"] for c in json.load(open(W+"/changed.json"))]
json.dump(dict(dy=DY,special=list(SP),shift=[n for n in ch if n not in SP and not n.startswith("Lbl_")]),open(W+"/plan.json","w"))
# trunk against its neighbours in the tube
ota=d.getObject("OTA_Origin"); plan=json.load(open(W+"/plan.json"))
for q in d.Objects:
    if q.TypeId!="Part::Feature" or ota not in q.InListRecursive or q.Name=="Cbl_Tube_Trunk" or q.Name.startswith("LightPath"): continue
    s2=SP.get(q.Name) or (q.Shape.translated(V(0,DY,0)) if q.Name in plan["shift"] else q.Shape)
    if s2.BoundBox.intersect(t.BoundBox):
        v=s2.common(t).Volume; 
        vo=q.Shape.common(o.Shape).Volume
        if v>.05 or vo>.05: print("trunk vs",q.Name,"new",round(v,2),"was",round(vo,2))
