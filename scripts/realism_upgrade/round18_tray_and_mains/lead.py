import sys;sys.path.insert(0,'/root/w/scripts')
import numpy as np,math,cablelib as cl,itertools
R=lambda a,r,z:np.array([r*math.cos(math.radians(a)),-330+r*math.sin(math.radians(a)),z])
def bez(p0,d0,p1,d1,n=60):
    t=np.linspace(0,1,n)[:,None];a=p0+d0;b=p1-d1;return(1-t)**3*p0+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*p1
th=math.radians(-68);G=lambda z:np.array([130*math.cos(th)-16*math.sin(th),-330+130*math.sin(th)+16*math.cos(th),z])
B=lambda z:np.array([115.2,-396.5,z]);best=[]
OUT=16
for zl,r,al,h0,h1,h2,h3 in itertools.product((196,204,210),(170,178,186),(-42,-45,-48),(18,28,40),(26,36,46),(26,36,46),(25,40,60,80)):
    low=R(al,r,zl);t=R(al-1,r,0)-R(al+1,r,0);t/=np.linalg.norm(t)
    X=np.vstack([np.linspace(B(262),B(238),8)[:-1],bez(B(238),np.array([0,0,-h0])+(R(-35,1,0)-R(-35,0,0))*OUT,low,t*h1),bez(low,t*h2,G(328),np.array([0,0,h3]))[1:],np.linspace(G(328),G(362),10)[1:]])
    X=cl.gentle_smooth(cl.resample(X,2.),6,3);k=1/cl.curvature(X)[4:-4].max()
    rr=np.hypot(X[:,0],X[:,1]+330);c=min([138+3.5-q for q,z in zip(rr,X[:,2]) if z<218] or [0]);cl2=min(-c,9)
    zz=X[:,2];w=min(q-(141.5 if z<217 else 128.5+230-z if z<230 else 0) for q,z in zip(rr,zz))
    if w<2.8:continue
    best.append((k,round(w,1),zl,r,al,h0,h1,h2,h3,round(cl.arclen(X)[-1])))
for b in sorted(best)[-6:]:print(tuple(round(float(q),1) for q in b))
print(len(best))
