# sample points (global mm) on every part near the altitude swing, for a nearest-distance check
import FreeCAD as App, Part, os, math, numpy as np
W=os.path.dirname(os.path.abspath(__file__)); V=App.Vector; d=App.openDocument(W+"/out/GB16_Binocular_Telescope.FCStd"); g=d.getObject
P=g("OTA_Origin").getGlobalPlacement(); c=P.multVec(V(0,15.4,240.7)); z=P.Rotation.multVec(V(0,0,1))
mv=lambda n:n.startswith("Rear_Cover") or n.startswith(("Focuser_","Eyepiece_","IPD_Knob","Balance","BF_"))
A=[];B=[];names=[]; r=[]
def samp(s,h=5.0):
    v,t=s.tessellate(0.5); v=np.array([p[:] for p in v]); t=np.array(t); out=[v]
    if len(t)==0: return v
    a,b,q=v[t[:,0]],v[t[:,1]],v[t[:,2]]; L=np.max([np.linalg.norm(a-b,axis=1),np.linalg.norm(b-q,axis=1),np.linalg.norm(q-a,axis=1)],0); n=np.ceil(L/h).astype(int)
    for k in np.unique(n):
        if k<2: continue
        i=np.where(n==k)[0]
        for u in range(k+1):
            for w in range(k+1-u): out.append(a[i]*(u/k)+b[i]*(w/k)+q[i]*((k-u-w)/k))
    return np.unique(np.round(np.vstack(out),1),axis=0)
for o in d.Objects:
    if o.TypeId!="Part::Feature" or o.Name.startswith(("LightPath","Chair_")): continue
    par=[p.Name for p in o.InListRecursive if p.TypeId=="App::Part"]; s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); b=s.BoundBox
    if "OTA_Origin" in par:
        lb=o.Shape.BoundBox
        if max(abs(lb.XMin),abs(lb.XMax))>480: r.append((round(max(abs(lb.XMin),abs(lb.XMax)),1),o.Name,[round(v) for v in(lb.YMin,lb.YMax,lb.ZMin,lb.ZMax)]))
        if mv(o.Name): A.append(samp(s,8))
    elif b.YMax>c.y-620 and b.YMin<c.y+620 and b.ZMax>c.z-620 and b.ZMin<c.z+620 and b.XMax>-620 and b.XMin<620 and b.DiagonalLength<4000:
        q=samp(s); B.append(q); names+= [o.Name]*len(q)
np.savez(W+"/smp.npz",A=np.vstack(A),B=np.vstack(B),n=np.array(names),c=np.array(c[:]),z=np.array(z[:]))
print("tube-side parts wider than 480 mm:"); [print("  ",x) for x in sorted(r,key=lambda t:-t[0]) if x[2][3]>260 or x[2][2]<200]
