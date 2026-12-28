"""Exact clearances along a simple hand route: true solids, 0.25 mm / 0.25 deg steps, no shrink/inflation"""
import sys;sys.path.insert(0,'/root/work')
from path2 import *
RT={'R':[(0,0,0),(0,22,0),(6,29,7),(6,31,7),(20,45,7),(20,50,7),(30,69,7),(31,76,6),(50,76,6),(54,80,6),(110,80,6)],
    'L':[(0,0,0),(0,23,0),(4,27,6),(5,29,7),(6,31,7.5),(7,32,8),(32,32,8),(42,42,8),(110,42,8)]}
def g(a):
    side,rem,alt=a; w=W(side,alt,rem); w.co=[fcl.CollisionObject(bvh(n)) for n in w.mv]
    best={};mate=set()
    R=RT[side]
    for p,q in zip(R,R[1:]):
        N=max(1,int(np.ceil(max(np.abs(np.subtract(q,p)))/0.5)))
        for i in range(N+(q==R[-1])):
            s=tuple(np.array(p)+(np.subtract(q,p))*i/N); w.place(s)
            T=[(c.getTransform().getRotation(),c.getTransform().getTranslation()) for c in w.co]
            for n,o in w.ob:
                m=n.startswith(MATE)
                for k,c in enumerate(w.co):
                    if m:
                        if s[1]<0.5: continue
                        if fcl.collide(c,o,fcl.CollisionRequest(),fcl.CollisionResult()):
                            M=np.eye(4);M[:3,:3],M[:3,3]=T[k]; mate.add((n,round(ovl(w.mv[k],M,n,P(n,alt)),3),tuple(np.round(s,1))))
                    else:
                        d=fcl.distance(c,o,fcl.DistanceRequest(),fcl.DistanceResult())
                        if d<best.get(n,(1e9,))[0]: best[n]=(round(d,2),tuple(np.round(s,1)),k)
    return a[0],alt,sorted((v,k) for k,v in best.items())[:6],'worst overlap with mating parts mm3',max(mate,key=lambda x:x[1],default=None)
if __name__=='__main__':
    J=[(s,r,a) for a in(0,1,2) for s,r in(('R',RR+RC),('L',RL))]
    with Pool(4) as p:
        for x in p.imap_unordered(g,J): print(x,flush=True)
