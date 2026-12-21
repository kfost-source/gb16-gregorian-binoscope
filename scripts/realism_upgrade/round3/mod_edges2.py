"""Rounds every convex sharp edge that shows on the assembled telescope (list from vis.py)."""
import os, sys, time, json
from gbx import *
from gbx import IDX
from edgelib import *
K,NK=map(int,os.environ["GB_SHARD"].split("/")); VIS=json.load(open(W+"/vis2.json")); M=Module("second%d"%K); T_END=time.time()+float(os.environ.get("GB_TIME","520"))
SKIP=re.compile(r"^(Base_LevellingFoot_Rod|Base_Caster_WheelRim|Base_LevellingFoot_Sole|Spider_|M2_|Fan_Rotor|Eyepiece_Grip|Eyepiece_Body|Fork_Handset_(Display|Keys|Screen)|Chair_(FootRest_Grip|SeatCushion|BackCushion|Mast$|ArmPad)|Power_(PanelTrim|Rim|Display|FrontPanel|Mains_Plug)|Sw_|IPD_(Pointer|Shutter)|Chair_CarriageLiner|Pwr_Plug|Alt_QD_LockRing|Focuser_)")
RAD=[(r"^Base_CasterPad",6),(r"^Base_Leg_",6),(r"^Base_LegEndCap",4),(r"^Base_Caster_Fork",1.6),(r"^Base_Caster_Plate",4),(r"^Base_LevellingFoot_Pad",3),(r"^Base_LevellingFoot_(Knob|Nut)",3),(r"^Base_Hub$",3),(r"^Fork_Arm",5),(r"^Fork_CrossBeam",5),(r"^Front_Bridge",4),
  (r"^Housing_Shell",3),(r"^Housing_(Trim|Front)",2.5),(r"^Rear_Cover$",.55),(r"^Pier_TopFlange",3),(r"ControlBox",3),(r"^Pwr_Supply$",3),(r"Cover$|Cap_[LR]$",3)]
def rad(n,s):
    b=s.BoundBox; t=min(b.XLength,b.YLength,b.ZLength); r=None
    for p,q in RAD:
        if re.search(p,n): r=q; break
    if r is None: r=max(.3,min(2.0,.22*t))
    return r
def area_ok(a,b,L,r):
    dv=a.Volume-b.Volume; return b.isValid() and len(b.Solids)==len(a.Solids) and -1e-3<dv<=1.3*L*r*r+1 and b.BoundBox.DiagonalLength<=a.BoundBox.DiagonalLength+1e-3
def find(s,mids,tol=2e-3):
    out=[]; bbs=[(e,e.BoundBox) for e in s.Edges]
    for m in mids:
        v=Part.Vertex(m); best=None
        for e,b in bbs:
            if b.XMin-tol>m.x or b.XMax+tol<m.x or b.YMin-tol>m.y or b.YMax+tol<m.y or b.ZMin-tol>m.z or b.ZMax+tol<m.z: continue
            d=e.distToShape(v)[0]
            if d<tol and (best is None or d<best[0]): best=(d,e)
        if best and not any(best[1].isSame(q) for q in out): out.append(best[1])
    return out
def attempt(s,ed,rs):
    L=sum(e.Length for e in ed)
    for r in rs:
        try:
            q=s.makeFillet(r,ed)
            if area_ok(s,q,L,r): return q,r
        except Exception: pass
    for r in rs[1:4]:
        try:
            q=s.makeChamfer(r*.7,ed)
            if area_ok(s,q,L,r): return q,-r
        except Exception: pass
    return None,0
def comps(s,L):
    ed=s.Edges; key=lambda p:(round(p.x,2),round(p.y,2),round(p.z,2)); par=list(range(len(L)))
    def f(i):
        while par[i]!=i: i=par[i]
        return i
    vm={}
    for k,e in enumerate(L):
        for v in ed[e["i"]].Vertexes: vm.setdefault(key(v.Point),[]).append(k)
    for l in vm.values():
        for k in l[1:]: par[f(k)]=f(l[0])
    g={}
    for k in range(len(L)): g.setdefault(f(k),[]).append(L[k])
    return sorted(g.values(),key=lambda l:-sum(e["len"] for e in l))
rep={}
names=sorted(VIS,key=lambda n:-len(VIS[n]))
for i,n in enumerate(names):
    if i%NK!=K or SKIP.search(n): continue
    if os.environ.get("GB_ONLY") and not re.search(os.environ["GB_ONLY"],n): continue
    s=shp(n); s0=s; R=rad(n,s); done=fail=0; used={}
    L=VIS[n]
    if False:        # large corner radii on the plate above the caster first
        cor=[e for e in s.Edges if e.Curve.TypeId=="Part::GeomLine" and abs(e.tangentAt(e.FirstParameter).z)>.999 and e.BoundBox.ZMax>257.9 and 10<e.Length<30]
        leg={"1":(0,1),"2":None,"3":None}
        for e in cor:
            q,r=attempt(s,find(s,[e.valueAt(sum(e.ParameterRange)/2)]),[24,18,12,8])
            if q: s=q; used[r]=used.get(r,0)+1
        M2=App.Matrix(*IDX["containers"][IDX["parts"][n]["cont"]]); vis=[V(*e["mid"]) for e in L]
        L=[{"i":a,"len":b,"mid":(c.x,c.y,c.z)} for a,b,c,_ in sharp(s) ]
    if False:
        for e in [e for e in s.Edges if e.Curve.TypeId=="Part::GeomLine" and abs(e.tangentAt(e.FirstParameter).z)>.999 and e.BoundBox.ZMax>237.9 and e.Length<15]:
            q,r=attempt(s,find(s,[e.valueAt(sum(e.ParameterRange)/2)]),[14,10,6])
            if q: s=q; used[r]=used.get(r,0)+1
        L=[{"i":a,"len":b,"mid":(c.x,c.y,c.z)} for a,b,c,_ in sharp(s) if min(abs(c.x-0),1)>0]
    for g in comps(s,L):
        if time.time()>T_END: fail+=len(g); continue
        ln=min(e["len"] for e in g); rs=sorted({round(R*k,2) for k in(.8,.55,.35,.2,.12,.08)}|{.3,.2,.12},reverse=True); rs=[r for r in rs if r>=.1]
        ed=find(s,[V(*e["mid"]) for e in g])
        if not ed: done+=len(g); continue
        q,r=attempt(s,ed,rs)
        if q is not None: s=q; done+=len(g); used[r]=used.get(r,0)+len(g); continue
        if len(g)==1: fail+=1; continue
        for e in sorted(g,key=lambda e:-e["len"]):
            if time.time()>T_END: fail+=1; continue
            ed=find(s,[V(*e["mid"])])
            if not ed: done+=1; continue
            q,r=attempt(s,ed,rs)
            if q is not None: s=q; done+=1; used[r]=used.get(r,0)+1
            else: fail+=1
    rep[n]=(done,fail,used); print(n,"R",round(R,2),"done",done,"failed",fail,used,flush=True)
    if s is not s0:
        b0,b1=s0.BoundBox,s.BoundBox; m0=IDX["parts"][n]["props"].get("Mass_kg"); M.put(n,s,mass=(float(m0)*s.Volume/s0.Volume if m0 else None))
M.save()
