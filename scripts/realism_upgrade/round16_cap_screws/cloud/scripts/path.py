"""Bearing-cap removal path search. cap + its two captive M10 screws move in (x,z,ry); obstacles are the as-built solids.
out>0 = away from the telescope. x,z in mm, tilt in deg (positive: top of cap tips outward) about the cap's centre."""
import sys;sys.path.insert(0,'/root/work')
from col import *
import heapq,time
def setup(side,alt,removed,captive=True,shr=0.03,screws_out=()):
    sg=1 if side=='L' else -1
    mv=[f'Fork_BearingCap_{side}']+([f'Scr_BearingCap_{side}{i}' for i in(1,2)] if captive else [])
    skip=set(mv)|{f'Scr_BearingCap_{side}{i}' for i in(1,2)}
    obs=[]
    for n in MS:
        if n in skip or n.startswith(removed) or n.startswith('LightPath'): continue
        lo,hi=aabb(n,P(n,alt))
        xo=(lo[0],hi[0]) if sg>0 else (-hi[0],-lo[0])
        if xo[1]<440 or hi[2]<-20 or lo[2]>420 or lo[1]>130 or hi[1]<-130: continue
        obs.append(n)
    return sg,mv,obs
C=np.array([537.,0.,45.])
def pose(sg,x,z,t):
    M=np.eye(4);a=math.radians(t)*sg;c,s=math.cos(a),math.sin(a);R=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    c0=C*[sg,1,1];M[:3,:3]=R;M[:3,3]=c0+[sg*x,0,z]-R@c0;return M
class W:
    def __init__(s,side,alt,removed,**k):
        s.sg,s.mv,s.obs=setup(side,alt,removed,**k)
        s.co=[]
        for n in s.mv:
            _,v,t,_v=MS[n]; c=(v.min(0)+v.max(0))/2; v2=c+(v-c)*(1-2*0.03/(v.max(0)-v.min(0)))  # 0.03 mm shrink: sliding contact is not a hit
            g=fcl.BVHModel();g.beginModel(len(v),len(t));g.addSubModel(v2,t);g.endModel();s.co.append(fcl.CollisionObject(g))
        s.ob=[(n,fcl.CollisionObject(bvh(n),tf(P(n,alt)))) for n in s.obs]
        s.bb=[(a,)+tuple(aabb(a,P(a,alt))) for a in s.obs]
        s.mb=[aabb(n,I) for n in s.mv]; s.cache={}; s.last=0
    def place(s,q):
        M=pose(s.sg,*q);U=np.eye(4);U[2,3]=max(0.,17.-q[1])   # unscrewed captive screws stand up in the cap until it has risen 17 mm
        s.co[0].setTransform(tf(M))
        for c in s.co[1:]: c.setTransform(tf(M@U))
    def hit(s,q):
        if q in s.cache: return s.cache[q]
        r=None;s.place(q)
        for i in range(len(s.ob)):
            j=(i+s.last)%len(s.ob)
            for c in s.co:
                if fcl.collide(c,s.ob[j][1],fcl.CollisionRequest(),fcl.CollisionResult()): r=s.ob[j][0];break
            if r: s.last=j;break
        s.cache[q]=r;return r
    def clear(s,q,skip=()):
        best=(1e9,'');s.place(q)
        for n,o in s.ob:
            if n.startswith(skip): continue
            for c in s.co:
                d=fcl.distance(c,o,fcl.DistanceRequest(),fcl.DistanceResult())
                if d<best[0]: best=(d,n)
        return best
    def search(s,xr=(-12,140),zr=(0,230),tr=(-60,60),dt=2,goal=lambda x,z,t:x>=110 or z>=200,limit=60):
        st=(0,1,0);t0=time.time();pq=[(0,st)];g={st:0};pr={}
        h=lambda q:min(max(0,110-q[0]),max(0,200-q[1]))
        while pq and time.time()-t0<limit:
            f,q=heapq.heappop(pq)
            if goal(*q):
                p=[q]
                while p[-1] in pr:p.append(pr[p[-1]])
                return p[::-1],len(s.cache)
            if f>g[q]+h(q)+1e-9: continue
            for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,dt),(0,0,-dt),(1,1,0),(1,0,dt),(0,1,dt),(1,1,dt),(-1,1,0),(0,1,-dt),(1,0,-dt),(-1,1,dt),(-1,0,dt),(1,1,-dt)):
                n=(q[0]+d[0],q[1]+d[1],q[2]+d[2])
                if not(xr[0]<=n[0]<=xr[1] and zr[0]<=n[1]<=zr[1] and tr[0]<=n[2]<=tr[1]): continue
                c=g[q]+math.hypot(d[0],d[1])+0.5*abs(d[2])
                if c<g.get(n,1e9) and not s.hit(n): g[n]=c;pr[n]=q;heapq.heappush(pq,(c+h(n),n))
        return None,len(s.cache),max(g,key=lambda q:q[1]),max(g,key=lambda q:q[0]),max(g,key=lambda q:abs(q[2]))
RL=('Alt_BearingCover_L','Scr_AltCover_L','Scr_AltCupTail','Alt_Enc_Stator','Alt_Enc_CableBlock','Scr_Alt_Enc_Stator','Dowel_Alt_Enc_Stator','Alt_QD_','Lbl_Tube_Quick','Cbl_AltEnc','Cbl_Tube_Fork','Alt_Lock_None')
RR=('Scr_AltDrivePlate_1','Scr_AltDrivePlate_2')
RC=('Alt_DriveCover','Scr_AltDriveCover','Alt_ClutchKnob','Alt_ClutchSpring','Alt_ClutchWasher','Alt_ClutchThrust','Alt_ClutchStopShim')
