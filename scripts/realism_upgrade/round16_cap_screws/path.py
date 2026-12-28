# planar path search (sideways x, height z, tilt) for a bearing cap with its two captive screws. env: FIX=1 leaves out the two trapped screws
ST=1.0
import bpy,os,sys,math,numpy as np,collections
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
W="C:/GB16/work/w24/"
D=bpy.data.objects; ota=D["OTA_Origin"]; A=Vector((0,0,1.5)); u=1.0
rot=Matrix.Translation(A)@Matrix.Rotation(math.radians(38-1),4,'X')@Matrix.Translation(-A)
def isT(o):
    while o and o!=ota: o=o.parent
    return o is not None
def mesh(o):
    M=(rot if isT(o) else Matrix())@o.matrix_world; n=len(o.data.vertices); a=np.empty(n*3); o.data.vertices.foreach_get("co",a); m=np.array(M); v=(a.reshape(-1,3)@m[:3,:3].T+m[:3,3]-np.array(A))*1000
    o.data.calc_loop_triangles(); t=np.empty(len(o.data.loop_triangles)*3,int); o.data.loop_triangles.foreach_get("vertices",t); return v,t.reshape(-1,3)
def inmount(o):
    while o:
        if o.name=="GB16_Mount": return True
        o=o.parent
ALL={}
for o in D:
    if o.type=='MESH' and o.data.polygons and not o.hide_render and inmount(o) and not o.name.startswith(("LightPath","CUTAWAY","Lbl_")):
        bb=[((rot if isT(o) else Matrix())@o.matrix_world@Vector(c)-A)*1000 for c in o.bound_box]
        lo=np.min(bb,0); hi=np.max(bb,0)
        if lo[1]<170 and hi[1]>-170 and hi[2]>-20 and lo[2]<330 and max(abs(lo[0]),abs(hi[0]))>420: ALL[o.name]=(mesh(o),isT(o))
print("obstacles",len(ALL))
R=["Alt_DriveCover","Scr_AltDriveCover","Lbl_"]; KN=["Alt_ClutchKnob","Alt_ClutchStopShim"]
def run(side,gone,tag,sc=16.5,start=None):
    gone=gone+['Alt_Seal']
    s=-1 if side=="R" else 1; mv=["Fork_BearingCap_"+side,"Scr_BearingCap_%s1"%side,"Scr_BearingCap_%s2"%side]
    mv=[n for n in ALL if (n in mv and not any(n.startswith(g) for g in gone)) or n.startswith("Ring_BearingCap_"+side) or n.startswith("Clip_BearingCap_"+side)]
    V=[];F=[];k=0
    for n in mv:
        (v,t),_=ALL[n]; v=v+np.array([0,0,sc if n.startswith('Scr_') else 0]); V.append(v); F.append(t+k); k+=len(v)
    V=np.vstack(V); xc=s*537.0; V[:,0]=xc+(V[:,0]-xc)*(1-.01); F=np.vstack(F).tolist(); lo0=V.min(0)-60; hi0=V.max(0)+90
    ov=[];of=[];own=[];k=0
    for n,((v,t),_) in ALL.items():
        if n in mv or any(n.startswith(g) for g in gone): continue
        if (v.max(0)<lo0-np.array([60,0,30])).any() or (v.min(0)>hi0+np.array([60,0,150])).any() or np.sign(v[:,0].mean())!=s: continue
        ov.append(v); of.append(t+k); own+= [n]*len(t); k+=len(v)
    tree=BVHTree.FromPolygons(np.vstack(ov).tolist(),np.vstack(of).tolist(),all_triangles=True)
    piv=np.array([s*567.0,0,1.5])
    def pose(x,z,a):                       # x outward, z up, a outward tilt, about the lower outer edge
        th=math.radians(a)*s; c,q=math.cos(th),math.sin(th); w=V-piv
        X=w[:,0]*c+w[:,2]*q; Z=-w[:,0]*q+w[:,2]*c
        return np.column_stack([X+piv[0]+s*x,w[:,1],Z+piv[2]+z])
    memo={}
    def hit(st,names=False):
        if st in memo and not names: return memo[st]
        x,z,a=st; ov2=BVHTree.FromPolygons(pose(x,z,a).tolist(),F,all_triangles=True).overlap(tree)
        if names: return collections.Counter(own[j] for i,j in ov2)
        memo[st]=len(ov2); return memo[st]
    st0=start or (0.0,1.0,0)
    print("==",tag,"moving",mv,"start hits",dict(hit(st0,True)))
    up=[z for z in range(1,40) if not hit((0.0,float(z),0))]; print("  straight up free to",max([0]+[z for i,z in enumerate(up) if z==i+1]), "then", dict(hit((0.0,float(len(up)+1),0),True)))
    if hit(st0): return
    import heapq; q=[(0,0,st0)]; cnt=0; prev={st0:None}; end=None; n=0
    while q and n<40000:
        st=heapq.heappop(q)[2]; n+=1; x,z,a=st
        if z>=120 or x>=140: end=st; break
        for d in [(a*ST,b*ST,c) for a in(-1,0,1) for b in(-1,0,1) for c in(-1,0,1) if a or b or c]:
            t=(round(x+d[0],2),round(z+d[1],2),a+d[2])
            if t in prev or not(-30<=t[0]<=140 and 1<=t[1]<=130 and -60<=t[2]<=60): continue
            if hit(t): prev[t]=0; continue
            prev[t]=st; cnt+=1; heapq.heappush(q,(-(t[1]+1.5*t[0]),cnt,t))
    print("  states",n,"END",end)
    ok=[k for k,v in prev.items() if v!=0]; print("  reach x %g..%g z %g..%g tilt %g..%g"%(min(k[0] for k in ok),max(k[0] for k in ok),min(k[1] for k in ok),max(k[1] for k in ok),min(k[2] for k in ok),max(k[2] for k in ok)))
    if not end:
        bl=collections.Counter()
        for k in [k for k,v in prev.items() if v==0][::3]:
            for q0 in hit(k,True): bl[q0]+=1
        print("  blocked by",dict(bl))
    if end:
        p=[];e=end
        while e: p.append(e); e=prev[e]
        p=p[::-1]; print("  path",[p[i] for i in range(0,len(p),max(1,len(p)//22))])
        print("  max tilt",max(abs(e[2]) for e in p),"height when first tilted",next((e for e in p if e[2]),None))
fx=["Scr_AltDrivePlate_1","Scr_AltDrivePlate_2"]
L=["Alt_BearingCover_L","Scr_AltCover_L","Alt_QD","Cbl_","Alt_Twist","Alt_Enc_Stator","Alt_Enc_CableBlock","Scr_Alt_Enc_Stator","Dowel_Alt_Enc_Stator"]
run("R",fx+R,"R, cover off")
run("R",fx+R+["Scr_BearingCap_R"],"R, cover off, M10 screws taken right out")
run("R",fx,"R, cover ON")
