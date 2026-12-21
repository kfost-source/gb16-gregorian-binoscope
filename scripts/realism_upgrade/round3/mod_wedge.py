"""Last exposed sharp edges: a 45 degree bevel cut along each edge (works where the kernel's own fillet gives up)."""
import json,time
from gbx import *
from gbx import IDX
from edgelib import *
K,NK=map(int,os.environ["GB_SHARD"].split("/")); VIS=json.load(open(W+"/vis4.json")); M=Module("wedge%d"%K); T_END=time.time()+330
SKIP=re.compile(r"^(Base_LevellingFoot_Rod|Spider_|M2_|Fan_Rotor|Eyepiece_Grip|Eyepiece_Body|Fork_Handset_(Display|Keys|Screen)|Chair_(SeatCushion|BackCushion)|Power_(Display|Mains_Plug)|Sw_|IPD_(Pointer|Shutter)|Alt_QD_LockRing|Focuser_)")
C={"Base_Caster_WheelRim":1.0,"Base_LevellingFoot_Sole":1.5,"Chair_Mast":.7,"Power_Body":.8,"Power_Rim":.8,"Power_PanelTrim":.3,"Housing_TrimFront":.8,"Chair_FootRest_Grip":.7}
def tri(s,e,c):
    a,b=e.ParameterRange; m=(a+b)/2; p=e.valueAt(m); t=e.tangentAt(m); fs=s.ancestorsOfType(e,Part.Face)
    if len(fs)!=2: return None
    n1,n2=N(fs[0],p),N(fs[1],p); d1=n1.cross(t).normalize(); d2=n2.cross(t).normalize()
    if d1.dot(n2)>0: d1=d1*-1
    if d2.dot(n1)>0: d2=d2*-1
    o=(n1+n2).normalize()*(.02); q=[p+o-d1*0,p+d1*c+n1*.01,p+d2*c+n2*.01]; q[0]=p+(n1+n2)*.05; q[1]=p+d1*c+n1*.0; q[2]=p+d2*c
    f=Part.Face(Part.makePolygon([q[0],q[1],q[2],q[0]])); ty=e.Curve.TypeId
    if ty=="Part::GeomLine": L=e.Length; return f.translated(t*(-L/2)).extrude(t*L)
    if ty=="Part::GeomCircle":
        A=math.degrees(abs(b-a)); cu=e.Curve; f=f.copy(); g=f.copy(); g.rotate(cu.Center,cu.Axis,-A/2); w=g.revolve(cu.Center,cu.Axis,min(A,360)); return w if w.isValid() else None
    return None
names=sorted(VIS,key=lambda n:-len(VIS[n]))
for i,n in enumerate(names):
    if i%NK!=K or SKIP.search(n): continue
    s0=s=shp(n)
    if n=="Housing_TrimFront":        # bevel all round the front lip: middle part and two round ends
        q=Part.Shape(); q.importBrep(W+"/ext3/"+n+".brep"); c=1.0
        def yz(x,L): return Part.Face(Part.makePolygon([V(x,-260,400),V(x,-260,440-c-20),V(x,-240,440-c-0),V(x,-240+c,440),V(x,240-c,440),V(x,240,440-c),V(x,260,440-c-20),V(x,260,400),V(x,-260,400)])).extrude(V(L,0,0))
        cone=revolve([(0,0),(260,0),(260,20),(240,40-c),(240-c,40),(0,40)]); out=[]
        ring=lambda x0,L: Part.makeBox(L,600,60,V(x0,-300,395))
        # only the lip above 438.9 is touched, everything lower stays as it is
        lip=[Part.makeBox(470,c+.1,c+.1,V(-235,-240.05,440-c)),Part.makeBox(470,c+.1,c+.1,V(-235,240-c-.05,440-c))]
        cut=[]
        for sy in(-1,1): cut.append(Part.Face(Part.makePolygon([V(-235,sy*240.05,440.05),V(-235,sy*(240-c),440),V(-235,sy*240,440-c),V(-235,sy*240.05,440.05)])).extrude(V(470,0,0)))
        for sx in(-1,1):
            f=Part.Face(Part.makePolygon([V(sx*235,240.05,440.05),V(sx*235,240-c,440),V(sx*235,240,440-c),V(sx*235,240.05,440.05)])); cut.append(f.revolve(V(sx*235,0,0),V(0,0,1),-180*sx))
        r=q.cut(cut); print("trim",r.isValid(),len(r.Solids),round(q.Volume-r.Volume,1),"s0",round(q.Volume-s0.Volume,1),flush=True)
        if r.isValid() and len(r.Solids)==1: M.put(n,r)
        continue
    c=next((v for k,v in C.items() if n.startswith(k)),.5); t=min(s.BoundBox.XLength,s.BoundBox.YLength,s.BoundBox.ZLength); ws=[]; bad=0
    for r in VIS[n]:
        try: w=tri(s0,s0.Edges[r["i"]],c)
        except Exception: w=None
        if w is None or w.isNull(): bad+=1; continue
        ws.append(w)
    ok=0
    def good(a,b): return b.isValid() and len(b.Solids)==len(a.Solids) and 0<a.Volume-b.Volume<.05*a.Volume
    try: q=s.cut(ws)
    except Exception: q=None
    if q is not None and good(s,q): s=q; ok=len(ws)
    else:
        for w in ws:
            if time.time()>T_END: break
            try: q=s.cut(w)
            except Exception: continue
            if good(s,q): s=q; ok+=1
    print(n,"edges",len(VIS[n]),"cut",ok,"unsupported",bad,round(s0.Volume-s.Volume,1),flush=True)
    if s is not s0: m0=IDX["parts"][n]["props"].get("Mass_kg"); M.put(n,s,mass=(float(m0)*s.Volume/s0.Volume if m0 else None))
M.save()
