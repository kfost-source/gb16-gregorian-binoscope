import bpy,numpy as np,json,sys,time
sys.path.insert(0,'/root/w/pc/scripts/realism_upgrade/round18_tray_and_mains')
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def arclen(P):return np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))])
def resample(P,h):
    s=arclen(P);n=max(6,int(round(s[-1]/h)));t=np.linspace(0,s[-1],n+1);return np.stack([np.interp(t,s,P[:,k]) for k in range(3)],1)
J=json.load(open('/root/w/tmp/cc23.json'))
def world(q):
    G=np.array(q['glob']).reshape(4,4);C=np.array(q['C']);return C@G[:3,:3].T+G[:3,3]
bpy.ops.wm.open_mainfile(filepath='/root/w/out9/GB16_Binocular_Telescope.blend')
K=("OTA.Structure","OTA.Optics","OTA.Mechanics","OTA.Fasteners","Mount","Mount.Fasteners")
OB={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.name in J or o.name.startswith(('LiftFrame','PierTruck','PierBar','Cart_','Lbl_')) or not any(c.name in K for c in o.users_collection) or not o.visible_get():continue
    m=o.data;v=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',v);M=np.array(o.matrix_world);v=(v.reshape(-1,3)@M[:3,:3].T+M[:3,3])*1000;m.calc_loop_triangles();t=np.empty(len(m.loop_triangles)*3,'i4');m.loop_triangles.foreach_get('vertices',t);OB[o.name]=(v,t.reshape(-1,3),v.min(0),v.max(0))
H=1.5;SG=6
def rm(x):
    x=resample(gauss(x-x[0],2,1)*0+x,1.5);k=np.array([1,2,3,2,1.])/9;y=np.stack([np.convolve(x[:,j],k,'valid') for j in range(3)],1)[::2];a,b,c=y[:-2],y[1:-1],y[2:];cr=np.linalg.norm(np.cross(b-a,c-b),axis=1);K=2*cr/(np.linalg.norm(b-a,axis=1)*np.linalg.norm(c-b,axis=1)*np.linalg.norm(c-a,axis=1));return round(1/K[1:-1].max(),1)
X0={n:resample(world(q),H) for n,q in J.items() if not n.startswith(('Cbl_HandsetCoil','Cbl_ColumnInhibit_Coil'))};Rd={n:J[n]['r'] for n in X0}
x=X0['Cbl_Tube_Fork'];k=int(np.linalg.norm(x-np.array([553,-72,1385]),axis=1).argmin());a,b=k-16,k+16   # the lead doubled back 6 mm here: bridge it with one smooth curve
p0,p1=x[a],x[b];d0=(x[a]-x[a-5]);d1=(x[b+5]-x[b]);L=np.linalg.norm(p1-p0)/3;d0*=L/np.linalg.norm(d0);d1*=L/np.linalg.norm(d1);t=np.linspace(0,1,30)[:,None]
print('BRIDGE',p0.round(),p1.round(),d0.round(1),d1.round(1));X0['Cbl_Tube_Fork']=resample(np.concatenate([x[:a],(1-t)**3*p0+3*(1-t)**2*t*(p0+d0)+3*(1-t)*t*t*(p1-d1)+t**3*p1,x[b+1:]]),H)
GR=[['Cbl_AzEncoder','Cbl_Handset','Cbl_SlipRing_Fork'],['Cbl_AltEncoder','Cbl_Tube_Fork'],['Cbl_AltMotor'],['Cbl_Fan_Lower_L','Cbl_Fan_Upper_L','Cbl_MirrorSensor_L'],['Cbl_FineStage','Cbl_FineStage_X','Cbl_FineStage_Y'],['Cbl_PowerInlet','Cbl_SlipRing_Pier','Cbl_AzMotor']]
if len(sys.argv)>1:GR=[GR[int(a)] for a in sys.argv[1:]]
out={}
def gauss(D,s,npin):
    n=len(D);k=np.arange(-4*s,4*s+1);w=np.exp(-.5*(k/s)**2);w/=w.sum();E=np.stack([np.convolve(np.pad(D[:,j],(len(k)//2,)*2),w,'valid') for j in range(3)],1)
    f=np.ones(n);r=np.linspace(0,1,npin+1)[1:]**2;z=max(1,npin//3);ramp=np.concatenate([np.zeros(z),np.linspace(0,1,npin-z+1)[1:]]);f[:npin]=ramp;f[-npin:]=ramp[::-1];return E*f[:,None]
for g in GR:
    X={n:X0[n].copy() for n in g};D={n:np.zeros_like(X0[n]) for n in g}
    near={}
    for n in g:
        lo,hi=X0[n].min(0)-12,X0[n].max(0)+12;V=[];T=[];k=0;own=[]
        for m,(v,t,a,b) in OB.items():
            if (a>hi).any() or (b<lo).any():continue
            tri=v[t];ok=((tri.max(1)>lo)&(tri.min(1)<hi)).all(1)
            # only triangles within 14 mm of the line
            V.append(v);T.append(t[ok]+k);own+= [m]*ok.sum();k+=len(v)
        V=np.concatenate(V);T=np.concatenate(T);near[n]=(BVHTree.FromPolygons(V.tolist(),T.tolist()),own)
    others=[m for m in X0 if m not in g]
    npin={n:min(8,len(X[n])//4) for n in g}
    def viol(n,rep=False):
        x=X[n];P=np.zeros_like(x);r=Rd[n];bad=[]
        B,own=near[n]
        for i in range(npin[n],len(x)-npin[n]):
            h=B.find_nearest(Vector(x[i]),r+1)
            if h[0] is None:continue
            d=np.array(Vector(x[i])-h[0]);s=np.dot(d,h[1]);l=h[3]
            if s<0:q=np.array(h[1])*(l+r)
            elif l<r-.03:q=d/max(l,1e-9)*(r-l) if l>1e-6 else np.array(h[1])*r
            else:continue
            P[i]+=q;bad.append((np.linalg.norm(q),own[h[2]],i))
        for m in list(g)+others:
            if m==n:continue
            y=X[m] if m in g else X0[m];lo,hi=x.min(0)-8,x.max(0)+8;y=y[((y>lo)&(y<hi)).all(1)]
            if not len(y):continue
            q=x[:,None]-y[None];dd=np.linalg.norm(q,axis=2);j=dd.argmin(1);l=dd[np.arange(len(x)),j];need=r+Rd[m]+.12
            for i in np.flatnonzero(l<need):
                if i<npin[n] or i>=len(x)-npin[n]:continue
                e=q[i,j[i]];e=e/max(l[i],1e-6) if l[i]>.05 else np.array([.3,.5,.8])
                P[i]+=e*(need-l[i])*(.5 if m in g else 1);bad.append((need-l[i],m,i))
        return P,bad
    for n in g:
        b=viol(n)[1];s={}
        for q,m,i in b:s[m]=(max(s.get(m,(0,0))[0],round(float(q),2)),i,s.get(m,(0,0,0))[2]+1)
        print('BEFORE',n,len(X[n]),s)
    t0=time.time();best=None
    for it in range(260):
        tot=0
        for n in g:
            P,b=viol(n);tot+=sum(max(0,q-.05) for q,_,_ in b)
            D[n]+=gauss(P*1.9,SG,npin[n]);X[n]=X0[n]+D[n]
        if best is None or tot<best[0]:best=(tot,{n:X[n].copy() for n in g},it)
        if tot<.05:break
        if time.time()-t0>100:break
    X=best[1];print('GROUP',g,'iterations',it,'rest',round(best[0],2),'at',best[2],round(time.time()-t0),'s')
    for n in g:
        b=viol(n)[1];s={}
        for q,m,i in b:
            if q>.05:s[m]=(max(s.get(m,(0,0))[0],round(float(q),2)),i,s.get(m,(0,0,0))[2]+1)
        print('AFTER',n,'moved max',round(np.linalg.norm(X[n]-X0[n],axis=1).max(),1),'Rmin',rm(X[n]),'was',rm(X0[n]),'left',s);out[n]=X[n].tolist()
    if '_L' in g[0] and 'Fan' in g[0]:
        for n in g:out[n[:-1]+'R']=(X[n]*[-1,1,1]).tolist();m=X0[n]*[-1,1,1];m2=X0[n[:-1]+'R'];print('MIRROR',n,round(float(np.abs(resample(m,3)[:len(resample(m2,3))]-resample(m2,3)[:len(resample(m,3))]).max()),2))
json.dump(out,open('/root/w/tmp/route23_%s.json'%'_'.join(sys.argv[1:] or ['all']),'w'))
