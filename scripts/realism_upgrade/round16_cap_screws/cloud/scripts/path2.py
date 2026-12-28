"""Same search with a required clearance c to every part the cap does not normally touch."""
import sys;sys.path.insert(0,'/root/work')
from path import *
MATE=('Alt_Bearing_','Alt_Seal','Alt_PreloadSpring','Fork_','Pad_AltStop','Trunnion_S','Alt_DrivePlate')
def infl(n,c):
    _,v,t,_v=MS[n]; tm=trimesh.Trimesh(v,t,process=True); off=np.zeros_like(tm.vertices); fn=tm.face_normals
    for i,fs in enumerate(tm.vertex_faces):
        ns=[]
        for f in fs[fs>=0]:
            if tm.area_faces[f]<1e-6: continue
            if all(np.dot(fn[f],m)<0.9 for m in ns): ns.append(fn[f])
        if ns:
            A=np.array(ns);o=np.linalg.lstsq(A,np.ones(len(ns)),rcond=0.1)[0]; L=np.linalg.norm(o); off[i]=o*min(1,2.0/L)
    v2=tm.vertices+c*off; g=fcl.BVHModel();g.beginModel(len(v2),len(tm.faces));g.addSubModel(v2,tm.faces);g.endModel();return fcl.CollisionObject(g)
class W2(W):
    def __init__(s,side,alt,removed,c,**k):
        super().__init__(side,alt,removed,**k); s.sm=s.co; s.bg=[infl(n,c) for n in s.mv]
        s.ob.sort(key=lambda a:not a[0].startswith(('Lift','Lbl','Scr_Handle'))); s.isM=[n.startswith(MATE) for n,_ in s.ob]
    def hit(s,q):
        if q in s.cache: return s.cache[q]
        r=None
        s.co=s.bg;s.place(q);s.co=s.sm;s.place(q)
        for i in range(len(s.ob)):
            j=(i+s.last)%len(s.ob)
            for c in (s.sm if s.isM[j] else s.bg):
                if fcl.collide(c,s.ob[j][1],fcl.CollisionRequest(),fcl.CollisionResult()): r=s.ob[j][0];break
            if r: s.last=j;break
        s.cache[q]=r;return r
def simp(p):
    return [p[0]]+[p[i] for i in range(1,len(p)-1) if tuple(np.subtract(p[i+1],p[i]))!=tuple(np.subtract(p[i],p[i-1]))]+[p[-1]]
def f(a):
    side,rem,tag,alt,c=a; w=W2(side,alt,rem,c); t=time.time(); h0=w.hit((0,1,0)); r=w.search(limit=50,dt=1)
    o=(side,tag,alt,'clear>=',c,'s',round(time.time()-t),h0)
    if r[0]:
        pickle.dump(r[0],open(f'/root/work/q_{side}_{tag}_{alt}_{c}.pkl','wb'));return o+(r[1],simp(r[0]))
    return o+r
