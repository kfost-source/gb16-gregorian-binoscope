import numpy as np
from scipy.spatial import cKDTree
D=np.load("smp.npz"); A,B,n,c,z=D["A"],D["B"],D["n"],D["c"],D["z"]
def thin(P,h): _,i=np.unique(np.floor(P/h).astype(np.int32),axis=0,return_index=True); return i
i=thin(A,4); A=A[i]
r=np.hypot(B[:,1]-c[1],B[:,2]-c[2]); k=(r<620)&(np.abs(B[:,0])<560); B=B[k]; n=n[k]; i=thin(B,4); B=B[i]; n=n[i]; print(A.shape,B.shape)
T=cKDTree(B); a0=np.degrees(np.arctan2(z[2],abs(z[1]))); sg=np.sign(z[1]); print("altitude now",a0)
for a in range(-5,96,5):
    t=np.radians(a-a0)*sg; y,w=(A-c)[:,1],(A-c)[:,2]
    Q=np.c_[A[:,0],c[1]+y*np.cos(t)-w*np.sin(t),c[2]+y*np.sin(t)+w*np.cos(t)]
    d,i=T.query(Q,distance_upper_bound=400); k=d.argmin(); print(a,round(d[k],1),n[i[k]],Q[k].round())
