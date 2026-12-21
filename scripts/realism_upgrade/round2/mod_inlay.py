"""Matching carbon inlays on both fork arms: outer, inner, front and rear faces, the right set the exact mirror of the left."""
from r2lib import *
M=Module("inlay"); T=2.2; RHO=1550e-9
AX=V(0,0.529,0.849); AX.normalize()
arm=shp("Fork_Arm_L")
of=max((f for f in arm.Faces if type(f.Surface).__name__=="Plane" and f.normalAt(0,0).x>0.99),key=lambda f:f.Area)
base=Part.Face(of.OuterWire)            # arm outline, x = 567
MARG=15.0
off=base.makeOffset2D(-MARG)
off=off if off.ShapeType=="Face" else Part.Face(off.Wires[0])
def panel(a_top,z_bot,r=20.0):
    """arm outline inset by MARG, cut across the arm at a_top (mm along the arm) and level at z_bot; a flat plate, x = 0..T"""
    f=off.copy(); f.translate(V(-567,0,0)); s=f.extrude(V(T,0,0))
    s=s.common(Part.makeBox(10,2000,2000,V(-1,-1000,z_bot)))
    big=Part.makeBox(3000,3000,3000,V(-1500,-1500,0)); big.transformShape(mat_axes((0,AX.y*a_top,AX.z*a_top),(1,0,0),AX.cross(V(1,0,0)),AX),True)
    s=s.cut(big).removeSplitter().Solids[0]
    # round the four sharp corners only (edges along x between two straight sides)
    ed=[]
    for e in s.Edges:
        if type(e.Curve).__name__!="Line" or abs(abs(e.tangentAt(e.FirstParameter).x)-1)>1e-6: continue
        fs=[q for q in s.Faces if any(k.isSame(e) for k in q.Edges)]
        if len(fs)==2 and all(type(q.Surface).__name__=="Plane" for q in fs):
            if fs[0].normalAt(0,0).getAngle(fs[1].normalAt(0,0))>math.radians(25): ed.append(e)
    s=s.makeFillet(r,ed)
    face=[e for e in s.Edges if e.BoundBox.XLength<1e-6 and abs(e.BoundBox.XMin-T)<1e-6]
    return s.makeChamfer(0.5,face)
outer=panel(527.0,157.0); outer.translate(V(567,0,0))
inner=panel(622.0,166.0)
inner=inner.mirror(V(0,0,0),V(1,0,0)); inner.translate(V(507,0,0))
def strip(sign,cut0,cut1,w=42.0,r=10.0):
    """plate on the front (sign -1) or rear (+1) face of the arm, between cut0 and cut1 mm from the ends of that face"""
    f=max((q for q in arm.Faces if type(q.Surface).__name__=="Plane" and abs(q.normalAt(0,0).x)<1e-3 and q.normalAt(0,0).y*sign>0.8 and q.normalAt(0,0).y*sign<0.9 and q.BoundBox.XLength>59),key=lambda q:q.Area)
    n=f.normalAt(0,0); c=f.CenterOfMass; u=V(1,0,0).cross(n); u=u if u.z>0 else u*-1; u.normalize()
    t=[(v.Point-c).dot(u) for v in f.Vertexes]; a,b=min(t)+cut0,max(t)-cut1
    s=Part.Face(rounded_rect_wire(w,b-a,r)).extrude(V(0,0,T)); s=s.makeChamfer(0.5,edges_at(s,T))
    m=c+u*((a+b)/2); m.x=537.0
    return place(s,mat_axes(m,u.cross(n),u,n))
front=strip(-1,22,58); rear=strip(1,22,160)   # stops below the Docking Anvil label of the right arm; same on the left
note="carbon-fibre inlay, 2.2 mm 2x2 twill, clear-coated, bonded; left and right arms carry the same mirrored set"
tot=0
for tag,s in (("",outer),("_Inner",inner),("_Front",front),("_Rear",rear)):
    a=max(s.Faces,key=lambda f:f.Area).Area; tot+=a; print(tag or "outer","face area cm2",round(a/100,1))
    for sd in "LR":
        q=s if sd=="L" else s.mirror(V(0,0,0),V(1,0,0))
        n="Fork_CarbonInlay%s_%s"%(tag,sd)
        d=M.put(n,q,like="Fork_CarbonInlay_L",mat="cf_gloss",note=note,mass=s.Volume*RHO)
        # weave runs along the arm; the right side is the mirror image
        pv=V(0,AX.z,-AX.y); d['uv']=[[0,pv.y,pv.z] if tag in('','_Inner') else [1 if sd=='L' else -1,0,0],[0,AX.y,AX.z]]
print("area per arm cm2",round(tot/100,1),"mass both arms kg",round(2*RHO*sum(s.Volume for s in(outer,inner,front,rear)),2))
M.save()
