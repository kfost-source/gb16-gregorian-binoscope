"""Altitude drive plate: 9 screws (as drawn), 7 screws (1 and 2 left out), 7 screws with the two upper prongs cut off (cut).
Linear, second-order tetrahedra, 6061 69 GPa / 0.33. Screws: seat under the head held in X, clearance-hole wall held in Y,Z. The arm behind the plate is NOT counted as support (safe side)."""
import sys,gmsh,numpy as np,time
from skfem import *; from skfem.models.elasticity import linear_elasticity,lame_parameters
from skfem.helpers import *
import pypardiso
var=sys.argv[1]; step=sys.argv[2]; h=float(sys.argv[3]) if len(sys.argv)>3 else 6; t0=time.time()
gmsh.initialize(interruptible=False);gmsh.option.setNumber("General.Terminal",0);gmsh.model.occ.importShapes(step);gmsh.model.occ.synchronize()
bb=gmsh.model.getBoundingBox(-1,-1)
if bb[2]>200: gmsh.model.occ.translate(gmsh.model.getEntities(3),0,-330,-710);gmsh.model.occ.synchronize()
for k,v in dict(MeshSizeMax=h,MeshSizeMin=2.2,MeshSizeFromCurvature=8).items(): gmsh.option.setNumber("Mesh."+k,v)
gmsh.model.mesh.generate(3);nt,xyz,_=gmsh.model.mesh.getNodes();P=np.array(xyz).reshape(-1,3)
idx={t:i for i,t in enumerate(nt)}; _,_,en=gmsh.model.mesh.getElements(3);T=np.vectorize(idx.get)(np.array(en[0]).reshape(-1,4)); gmsh.finalize()
used=np.unique(T);mp=-np.ones(len(P),int);mp[used]=range(len(used));P=P[used];T=mp[T]
m=MeshTet(P.T,T.T); ib=Basis(m,ElementVector(ElementTetP2()),intorder=3)
K=linear_elasticity(*lame_parameters(69000.,.33)).assemble(ib)
@BilinearForm
def mass(u,v,w): return 2.7e-9*dot(u,v)
X=ib.doflocs                       # 3 x ndof
comp=np.zeros(ib.N,int)
nd=ib.nodal_dofs;ed=ib.edge_dofs
for c in range(3): comp[nd[c]]=c;comp[ed[c]]=c
Y,Z=X[1],X[2]; r=lambda c:np.hypot(Y-c[0],Z-c[1]); X0=-577.
S={1:(-48.5,28),2:(48.5,28),3:(48.5,-28),4:(0,-56),5:(-48.5,-28),6:(-28.35,-159.05),7:(-130.22,-95.62),8:(-57.42,-205.74),9:(-159.29,-142.31)}
use=[k for k in S if not(var!='9' and k<3)]
hold={k:((r(S[k])<5.02)&(X[0]<-567.01)&(X[0]>=-571.52)) if k<6 else ((r(S[k])<6.8)&(X[0]>-576.9)) for k in use}
fx=np.where(np.any(list(hold.values()),0))[0]; assert all(q.sum()>20 for q in hold.values()),{k:q.sum() for k,q in hold.items()}
blk=np.zeros(ib.N,bool)
for c in[(-43.73,-119.43),(-94.67,-87.72),(-147.45,-164.93)]: blk|=(r(c)<7)&(X[0]<X0+.01)
D=np.array([0,.849,-.528]);Q=np.array([0,-.528,-.849]); mesh=np.array([-604.,*(Q[1:]*82.5)])
def spread(sel,F,at):
    J=np.where(sel&(comp==0))[0]; p=X[:,J].T; c=p.mean(0);R=p-c;mm=np.cross(at-c,F);A=sum(q@q*np.eye(3)-np.outer(q,q) for q in R);w=np.linalg.solve(A,mm);f=np.zeros(ib.N)
    fn=F/len(J)+np.cross(w,R)
    for c_ in range(3):                       # dofs of one point are consecutive comps at the same location
        f[J+c_]+=fn[:,c_]
    return f
assert np.allclose(X[:,nd[0]],X[:,nd[0]+1]) and np.allclose(X[:,ed[0]],X[:,ed[0]+1])
def worm(Tq,s): ft=Tq/82.5e-3; return spread(blk,np.array([.35*ft*s,0,0])+s*ft*D+.37*ft*Q,mesh)
g=np.array([0,0,-9.81]); grav=spread(blk,2.9*g,np.array([-605.,-85,-125]))
L={}
for Tq,n in((36.2,'clutch at top of its window 36.2 N.m'),(49.,'no stop shim, facing 15 % grippier: 49 N.m')):
    for s in(1,-1): L[f'{n}, worm {"+" if s>0 else "-"}']=worm(Tq,s)+grav
hw=np.array([-604.,30.9,-133.9])
L['300 N pull outwards on the hand knob']=spread(blk,np.array([-300.,0,0]),hw)
L['300 N push along the worm on the hand knob']=spread(blk,-300*D,hw)
L['600 N down on the motor (person leaning)']=spread(blk,np.array([0,0,-600.]),np.array([-620.,-100,-130]))
if var!='cut':
    for k in(-1,1): L[f'200 N pull on prong {"front" if k>0 else "rear"}']=spread((Z>78)&(Y*k>0)&(X[0]<X0+.01),np.array([-200.,0,0]),np.array([-577.,k*38.,80.]))
I=np.setdiff1d(np.arange(ib.N),fx); Kii=K[I][:,I].tocsr(); so=pypardiso.PyPardisoSolver(); 
B=np.array([f[I] for f in L.values()]).T; U=np.zeros((ib.N,B.shape[1])); U[I]=pypardiso.spsolve(Kii,B)
print(var,'dof',ib.N,'%.0fs'%(time.time()-t0))
mu,lam=lame_parameters(69000.,.33)[::-1] if False else (69000/2/1.33,69000*.33/1.33/.34)
out={}
for i,n in enumerate(L):
    u=U[:,i];e=sym_grad(ib.interpolate(u));tr_=e[0,0]+e[1,1]+e[2,2];s=2*mu*e
    for a in range(3): s[a,a]+=lam*tr_
    vm=np.sqrt(.5*((s[0,0]-s[1,1])**2+(s[1,1]-s[2,2])**2+(s[2,2]-s[0,0])**2)+3*(s[0,1]**2+s[1,2]**2+s[0,2]**2)); v=vm.ravel();w=ib.dx.ravel();o=np.argsort(v);q=v[o][np.searchsorted(np.cumsum(w[o]),.9995*w.sum())]
    R=K@u-B0 if False else K@u-L[n]
    F={k:[R[np.where(hold[k]&(comp==c))[0]].sum() for c in range(3)] for k in use}
    J=np.where(blk&(comp==0))[0]; d=np.sqrt(sum(u[J+c]**2 for c in range(3))).max()*1000
    ax={k:round(f[0]) for k,f in F.items()};sh={k:round(np.hypot(f[1],f[2])) for k,f in F.items()}
    eq=np.abs(np.sum(list(F.values()),0)+[L[n][comp==c].sum() for c in range(3)]).max()
    print(f'{n:52s} block {d:7.2f} um  stress {q:5.1f} MPa  axial {ax}  shear {sh} eq {eq:.1e}')
    out[n]=(d,q,ax,sh)
import json;json.dump(out,open(f'fe_{var}.json','w'),indent=1)
M=mass.assemble(ib)
if len(sys.argv)>4:
    from scipy.sparse.linalg import eigsh,LinearOperator
    fac=pypardiso.PyPardisoSolver(); A=Kii.tocsr(); fac.factorize(A); op=LinearOperator(A.shape,matvec=lambda b:fac.solve(A,b)); 
    w_=eigsh(A,k=3,M=M[I][:,I],sigma=0,OPinv=op,return_eigenvectors=False); print(var,'natural frequencies of the bare plate Hz',np.sort(np.sqrt(w_)/2/np.pi).round())
