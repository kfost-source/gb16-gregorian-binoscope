"""overlap volumes of meshes (manifold) between new parts and everything near them; ALT list; prints pairs > tol mm3"""
import sys,os;sys.path.insert(0,'/root/w/scripts')
import numpy as np,json,re,manifold3d as md
from pv import P,load,rot
from qv import meta
R,rem=meta();ob={}
for n in P:
    if n in R or n in rem or not os.path.exists('/root/w/tes/%s.npz'%n):continue
    if re.match('(Lbl_|LightPath|Ray|Ctl_|Chair|Power_|Ins_)',n) or P[n]['cont'] in('Observing_Chair','Power_Station'):continue
    v,t=load(n);ob[n]=[v,t,'T' if P[n]['cont']=='OTA_Origin' else 'W',0]
for n,m in R.items():
    z=np.load('/root/w/qtes/%s.npz'%n);ob[n]=[z['v'],z['t'],m['frame'],1]
LAT={}
for f in('tube','arm','leg'):LAT.update(json.load(open('/root/w/qr/latch_%s.js'%f)))
def latch_of(n):
    for k,l in LAT.items():
        b,s=k.rsplit('_',1)
        if n.startswith(b+'_') and n.endswith('_'+s):return l
def open_latches(rx='.',frac=1):
    for n in ob:
        l=latch_of(n)
        if l and re.search(rx,n):
            d=np.array(l['d']);d=d/np.linalg.norm(d);a=np.radians(l['a']*frac);v=ob[n][0]-np.array(l['o']);c,s=np.cos(a),np.sin(a)
            ob[n][0]=v*c+np.cross(d,v)*s+np.outer(v@d,d)*(1-c)+np.array(l['o'])
def man(v,t):
    # weld
    u,i=np.unique(np.round(v,3),axis=0,return_inverse=True);t=i.reshape(-1)[t];t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
    m=md.Mesh(vert_properties=u.astype('f4'),tri_verts=t.astype('u4'));m.merge()
    try:return md.Manifold(m)
    except Exception:return None
cache={}
def getm(n,alt):
    k=(n,alt if ob[n][2]=='T' else None)
    if k not in cache:
        v,t=ob[n][:2];cache[k]=man(rot(v,90-alt) if ob[n][2]=='T' else v,t)
    return cache[k]
def run(alt,onlyTW=False,shift=None,tol=1.0,verbose=True):
    """shift: (set of names, vector) moved rigidly in the world"""
    bb={};out=[]
    for n,(v,t,f,q) in ob.items():
        w=rot(v,90-alt) if f=='T' else v;s=np.array(shift[1]) if shift and n in shift[0] else 0;bb[n]=(w.min(0)+s,w.max(0)+s)
    N=list(ob);mn=np.array([bb[n][0]for n in N]);mx=np.array([bb[n][1]for n in N])
    for i,n in enumerate(N):
        if not shift and not ob[n][3]:continue
        if shift and n not in shift[0]:continue
        hit=np.where(((mn<mx[i]-.05)&(mx>mn[i]+.05)).all(1))[0]
        for j in hit:
            k=N[j]
            if k==n or (not shift and ob[k][3] and k<n):continue
            if shift and k in shift[0]:continue
            if onlyTW and ob[n][2]==ob[k][2]:continue
            a,b=getm(n,alt),getm(k,alt)
            if a is None or b is None:
                out.append((-1,n,k));continue
            if shift:a=a.translate(tuple(float(x) for x in shift[1]))
            vol=(a^b).volume()
            if vol>tol:out.append((round(vol,1),n,k))
    return sorted(out,reverse=True)
if __name__=='__main__':
    a=float(sys.argv[1]);r=run(a,len(sys.argv)>2)
    bad={}
    for v,n,k in r:
        if v<0:
            for q in(n,k):
                if getm(q,a) is None:bad[q]=1
        else:print(a,v,n,k)
    print('alt',a,'non-manifold (not checked):',sorted(bad))
