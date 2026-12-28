import sys;sys.path.insert(0,'/root/work')
from lib import *
import fcl,trimesh,manifold3d as m3
MS=pickle.load(open(os.environ.get('MESH','/root/work/mesh.pkl'),'rb'))
_b={};_m={}
def bvh(n):
    if n not in _b:
        _,v,t,_v=MS[n]; g=fcl.BVHModel();g.beginModel(len(v),len(t));g.addSubModel(v,t);g.endModel();_b[n]=g
    return _b[n]
def tf(M): return fcl.Transform(M[:3,:3],M[:3,3])
def dist(a,Ma,b,Mb):
    r=fcl.DistanceResult();d=fcl.distance(fcl.CollisionObject(bvh(a),tf(Ma)),fcl.CollisionObject(bvh(b),tf(Mb)),fcl.DistanceRequest(),r)
    return d
def man(n):
    if n not in _m:
        _,v,t,vol=MS[n]; tm=trimesh.Trimesh(v,t,process=True,merge_tex=True); 
        m=m3.Manifold(m3.Mesh(np.asarray(tm.vertices,np.float32),np.asarray(tm.faces,np.uint32)))
        assert abs(m.volume()-vol)<0.02*vol+5,(n,m.volume(),vol,m.status()); _m[n]=m
    return _m[n]
def ovl(a,Ma,b,Mb):
    return (man(a).transform(Ma[:3])^man(b).transform(Mb[:3])).volume()
def aabb(n,M):
    v=MS[n][1]@M[:3,:3].T+M[:3,3]; return v.min(0),v.max(0)
I=np.eye(4)
def P(n,alt): return otaM(alt) if MS[n][0] else I
