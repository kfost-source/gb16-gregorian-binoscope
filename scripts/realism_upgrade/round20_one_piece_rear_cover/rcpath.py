import json,base64,numpy as np,fcl,sys
D=json.load(open('/root/w/t/cdump.json'));d=D['32'];m=lambda e:np.array(e).reshape(4,4).T
def g(a,b):return np.frombuffer(base64.b64decode(a),'f4').reshape(-1,3).astype(float),np.frombuffer(base64.b64decode(b),'u4').reshape(-1,3)
M=m([x for x in d['mv'] if x[0]=='cv'][0][2]);Mi=np.linalg.inv(M)
loc=lambda v:(v@Mi[:3,:3].T+Mi[:3,3])*1000
cv=np.concatenate([loc(g(a,b)[0]) for k,L,_ in d['mv'] if k=='cv' for _,_,a,b in L])
off=None
off=np.array([0,-82.94,-179.28])
def bv(L):
    vs=[];fs=[];o=0
    for a,b in L:vs.append(a);fs.append(b+o);o+=len(a)
    v=np.concatenate(vs);f=np.concatenate(fs);q=fcl.BVHModel();q.beginModel(len(v),len(f));q.addSubModel(v,f);q.endModel();return fcl.CollisionObject(q,fcl.Transform()),v
def near(v):lo,hi=v.min(0),v.max(0);return hi[2]>-420 and lo[2]<-60 and hi[1]>-320 and lo[1]<420
fx=[];names=[]
for k,mt,a,b in d['fixed']:
    v,f=g(a,b);v=loc(v)+off
    if not k.startswith(('cart','seat','cx')) and near(v) and (v.min(0)[2]<-88): 
        tri=v[f];keep=(tri[:,:,2].min(1)<-90.5);
        if keep.any():fx.append((v,f[keep]));names.append((k+'/'+mt,v[f[keep]].reshape(-1,3).min(0).round(1),v[f[keep]].reshape(-1,3).max(0).round(1)))
F,_=bv(fx);E=[]
for f,i,L in d['eyes']:
    q,v=bv([(loc(g(a,b)[0])+off,g(a,b)[1]) for _,_,a,b in L]);E.append(((f,i),q,v.min(0).round(1),v.max(0).round(1)))
def cover(n):
    z=np.load('/root/w/rc/%s.npz'%n);return bv([(z['v'],z['t'])])[0]
def dist(a,b):
    r=fcl.DistanceResult();return fcl.distance(a,b,fcl.DistanceRequest(),r)
def hit(a,b):return fcl.collide(a,b,fcl.CollisionRequest(),fcl.CollisionResult())>0
