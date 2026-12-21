"""Balance weight behind the front bridge, soft bumpers on the leg ends, and the last sharp edges done by hand."""
from r3lib import *
M=Module("third"); br=shp("Front_Bridge")
# --- balance weight: two black steel bars on bosses in the rear pockets of the bridge, upper one heavier (balances up/down as well)
NEED_Z,NEED_Y=0.7583,0.0216; rho=7.85e-6; ZB=1128.0; XB=45.0; YB=218.0
br0=br.Volume; bos=[cyl(7.0,21,ZB).translated(V(sx*XB,sy*YB,0)) for sx in(-1,1) for sy in(-1,1)]
br=br.fuse(bos).removeSplitter(); br=br.cut([cyl(2.1,15,ZB-1).translated(V(sx*XB,sy*YB,0)) for sx in(-1,1) for sy in(-1,1)]); br=br.cut(Part.makeBox(1000,600,50,V(-500,-300,1153)))
print("bridge",br.isValid(),len(br.Solids)); add=(br.Volume-br0)*2.7e-6
def bar(t):
    b=rbox(132,26,t,8.0); b=try_fillet(b,2.0,edges_at(b,0)+edges_at(b,t),"bar"); return b.cut([cyl(2.75,t+2,-1).translated(V(sx*XB,0,0)) for sx in(-1,1)]+[cyl(4.8,5.2,-.2).translated(V(sx*XB,0,0)) for sx in(-1,1)])
def scr(t):
    s=fuse([cyl(2.48,t-5.2+10,5.0),cyl(4.25,5.0,0)]); s=s.makeChamfer(.4,edges_at(s,0)); return s.cut(place(Part.Face(Part.makePolygon([V(2.31*math.cos(math.pi*k/3),2.31*math.sin(math.pi*k/3),0) for k in range(7)])).extrude(V(0,0,2.6)),App.Matrix()))
t={1:19.0,-1:13.0}
for it in range(12):
    ms={s:bar(t[s]).Volume*rho+2*scr(t[s]).Volume*rho for s in t}; zc={s:ZB-t[s]/2 for s in t}
    dz=sum(ms[s]*(zc[s]-240.7) for s in t)/1e3+add*(ZB+10-240.7)/1e3-NEED_Z; dy=sum(ms[s]*(s*YB-15.4) for s in t)/1e3-NEED_Y
    a1,a2=(ZB-10-240.7)/1e3,(ZB-7-240.7)/1e3; b1,b2=(YB-15.4)/1e3,(-YB-15.4)/1e3; D=a1*b2-a2*b1; d1=(-dz*b2+a2*dy)/D; d2=(-a1*dy+b1*dz)/D
    k=bar(10).Volume*rho/10; t[1]+=d1/k; t[-1]+=d2/k
t={s:round(v,1) for s,v in t.items()}; print("bars",t,"masses",ms)
for s,nm in ((1,"Top"),(-1,"Bottom")):
    T=lambda q: q.translated(V(0,s*YB,ZB-t[s])); b=bar(t[s]); M.put("Balance_Weight_"+nm,T(b),like="Front_Bridge",mat="alu_black",mass=b.Volume*rho,note="balance weight, black-coated steel bar, %.2f kg: makes up for the rear cover and the dampers behind the bridge; trim the thickness after weighing the built tube"%(b.Volume*rho))
    for i,sx in enumerate((-1,1),1): q=scr(t[s]).translated(V(sx*XB,0,0)); M.put("Scr_Balance_%s_%d"%(nm,i),T(q),like="Scr_TMD_Front_X_1",mat="steel",mass=q.Volume*rho,note="ISO 4762 M5, A2-70, into the boss of the front bridge")
M.put("Front_Bridge",br,mass=float(IDX["parts"]["Front_Bridge"]["props"]["Mass_kg"])+add)
# --- soft bumpers on the leg ends
bp=rbox(104,72,17.5,16.0); bp=try_fillet(bp,10.0,edges_at(bp,17.5),"bumper"); bp=try_fillet(bp,1.5,edges_at(bp,0),"bumper rim")
bp=bp.cut([cyl(5.0,2.8,-.1).translated(V(sx*30,sz*26,0)) for sx in(-1,1) for sz in(-1,1)])
for k in range(3):
    T=App.Placement(V(0,-330,0),App.Rotation(V(0,0,1),0),V()).toMatrix(); q=place(bp,mat_axes((0,-1304.0,192),(1,0,0),(0,0,1),(0,-1,0))); q.rotate(V(0,-330,0),V(0,0,1),120*k)
    M.put("Base_LegBumper_%d"%(k+1),q,like="Base_LegEndCap_%d"%(k+1),mat="rubber",mass=bp.Volume*1.1e-6,note="soft rubber bumper bonded on the end cap: rounded, protects feet and shins")
# --- last sharp edges
def stad(R,z,hx=235.0):
    e=[Part.makeLine(V(-hx,-R,z),V(hx,-R,z)),Part.Arc(V(hx,-R,z),V(hx+R,0,z),V(hx,R,z)).toShape(),Part.makeLine(V(hx,R,z),V(-hx,R,z)),Part.Arc(V(-hx,R,z),V(-hx-R,0,z),V(-hx,-R,z)).toShape()]; return Part.Wire(e)
def envelope(n,env,lab):
    a=shp(n); q=a.common(env); ok=q.isValid() and len(q.Solids)==len(a.Solids) and 0<=a.Volume-q.Volume<.12*a.Volume; print(lab,ok,round(a.Volume-q.Volume,1)); 
    if ok: M.put(n,q,mass=float(IDX["parts"][n]["props"].get("Mass_kg") or 0)*q.Volume/a.Volume)
env=Part.Face(stad(260,420)).extrude(V(0,0,18.9)).fuse(Part.makeLoft([stad(240.0,438.9),stad(238.9,440.0)],True,False)); envelope("Housing_TrimFront",env,"trim")
def ax(R,L,c): return revolve([(0,0),(R-c,0),(R,c),(R,L-c),(R-c,L),(0,L)])
def rmax(n,o,d):
    s=shp(n); v,_=tessellate(s,.2); q=v-np.array(o); d=np.array(d); return np.sqrt(((q-np.outer(q@d,d))**2).sum(1)).max()
R=rmax("Alt_ClutchKnob",(0,15.4,240.7),(1,0,0)); print("alt knob R",R); envelope("Alt_ClutchKnob",place(ax(R+.01,34.0,1.5),mat_axes((-681,15.4,240.7),(0,1,0),(0,0,1),(1,0,0))),"alt knob")
e2=place(ax(35.01,24.0,1.5),mat_axes((0,166,36),(0,0,1),(1,0,0),(0,1,0))); b=shp("Az_ClutchKnob").BoundBox; e2=e2.fuse(Part.makeBox(200,400,200,V(-100,-200,-60)).cut(place(cyl(60,24.0,0),mat_axes((0,166,36),(0,0,1),(1,0,0),(0,1,0))))); envelope("Az_ClutchKnob",e2,"az knob")
envelope("Az_SlowMotionHandwheel",place(ax(30.01,24.0,1.2),mat_axes((-126.5,-472.35,731),(0,1,0),(0,0,1),(1,0,0))),"slow wheel")
pb=shp("Power_Body"); WR,WX=55.0,-182.0
co=[Part.makeCone(WR+6,WR+8,2.0,V(WX,s*128,WR),V(0,s,0)) for s in(-1,1)]; q=pb.cut(co); print("power body",q.isValid(),len(q.Solids),round(pb.Volume-q.Volume))
if q.isValid() and len(q.Solids)==1: M.put("Power_Body",q)
M.save()
