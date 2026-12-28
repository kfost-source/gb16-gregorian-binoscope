import sys;sys.path.insert(0,'/root/work')
from lib import *
def job(n):
    try:
        import cadquery as cq
        c=chain(n); s=cq.Shape.cast(shape(n)); b=s.BoundingBox()
        org=c[0]=='OTA_Origin'; cy,cz=(11.1,240.7) if org else (330.,710.)
        lo=np.array([b.xmin,b.ymin-cy,b.zmin-cz]);hi=np.array([b.xmax,b.ymax-cy,b.zmax-cz])
        if hi[0]<400 and lo[0]>-400 : return None
        if max(abs(lo[0]),abs(hi[0]))<400: return None
        dy=max(lo[1],0,-hi[1]);dz=max(lo[2],0,-hi[2])
        if math.hypot(dy,dz)>300: return None
        v,t=s.tessellate(0.08,0.15); v=np.array([p.toTuple() for p in v])-[0,cy,cz]
        return n,org,v,np.array(t),s.Volume()
    except Exception as e: return n,repr(e)
if __name__=='__main__':
    N=[n for n,d in O.items() if d['type']=='Part::Feature' and d.get('brp') and chain(n) and chain(n)[0] in('OTA_Origin','AZ_Axis')]
    with Pool(4) as p: R=[r for r in p.imap_unordered(job,N,chunksize=8) if r]
    print([r for r in R if len(r)==2])
    pickle.dump({r[0]:r[1:] for r in R if len(r)>2},open('/root/work/mesh.pkl','wb'));print(len(N),len(R),sum(len(r[3]) for r in R if len(r)>2))
