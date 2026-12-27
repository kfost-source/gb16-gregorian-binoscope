"""Round 14: small corrections found while closing the open items (glue line of the carbon tubes, tapped holes, knobs, old label text).
Shapes in their container's frame, mm.  Run: freecadcmd mod_fix.py"""
from r3lib import *
M=Module("fix14"); P=IDX["parts"]; ALU=2.70e-6; STL=7.85e-6; EPX=1.2e-6
def note(n): return P[n]["props"].get("Note") or ""
def mass(n): return P[n]["props"].get("Mass_kg") or 0
def cy(r,h,o,d): return Part.makeCylinder(r,h,V(*o),V(*d))
def upd(n,s,txt=None,dens=None):
    a=shp(n); m=mass(n)*s.Volume/a.Volume if dens is None else mass(n)+(s.Volume-a.Volume)*dens
    print(n,"solids",len(a.Solids),len(s.Solids),s.isValid(),"dV",round(s.Volume-a.Volume,1),"mass",round(mass(n),5),"->",round(m,5)); M.put(n,s,mass=round(m,5),note=note(n) if txt is None else txt); return s
# ---- 1 glue line of the carbon tubes
RB=224.3; T0=441.0
for S,sx in (("L",1),("R",-1)):
    x=235.0*sx; ax=lambda r,z0,z1: Part.makeCylinder(r,z1-z0,V(x,0,z0),V(0,0,1))
    f=upd("Tube_RearFlange_"+S,shp("Tube_RearFlange_"+S).cut(ax(RB,430,480)),"6061-T6, bonded to the carbon tube: bore 448.6 mm on the tube's 448 mm outside, 33 mm long, 0.3 mm glue line; three ears carry the quick-release clamps of the cage; the ring stands 0.5 mm off the housing and the tube's end 1 mm, only the three pads touch")
    r=upd("Tube_FrontRing_"+S,shp("Tube_FrontRing_"+S).cut(ax(RB,1070,1135)),note("Tube_FrontRing_"+S).replace("bonded to the tube;","bonded to the tube: bore 448.6 mm, 52 mm long, 0.3 mm glue line;"))
    t=upd("Tube_"+S,shp("Tube_"+S).cut(ax(300,430,T0)),note("Tube_"+S)+"; its rear end is trimmed 1 mm clear of the housing's front plate, so that only the three clamp pads touch")
    for tag,z0,z1,o in (("RearFlange",T0,474.0,f),("FrontRing",1076.0,1128.0,r)):
        g=ax(RB,z0,z1).cut(ax(224.0,z0-1,z1+1)); c=App.BoundBox(x-226,-226,z0,x+226,226,z1); hit=[]
        for n,p in P.items():
            if p["cont"]!="OTA_Origin" or n in("Tube_"+S,"Tube_RearFlange_"+S,"Tube_FrontRing_"+S) or n.startswith("LightPath"): continue
            b=p["bb"]
            if not App.BoundBox(b[0],b[2],b[4],b[1],b[3],b[5]).intersect(c): continue
            q=shp(n)
            if q.common(g).Volume>.01: g=g.cut(q); hit.append(n)
        print("glue",tag,S,"cut by",hit,"solids",len(g.Solids),"kg",round(g.Volume*EPX,4))
        M.put("Tube_Glue_%s_%s"%(tag,S),g,like="Tube_RearFlange_"+S,mat="flat_black, toughened epoxy",mass=round(g.Volume*EPX,5),note="glue line, 0.3 mm: toughened two-part epoxy with 0.3 mm glass beads (2 % by mass); also keeps the carbon off the aluminium. Heat, cold and weight: dvp/revN/calc/flange_bond. Product [HUMAN]",extra=dict(Assembly="Tube",StandardPart=""))
# ---- 2 eye-spacing knob extension: M3 x 25 now reaches 7 mm into a tapped hole in the end of the shaft
Y=V(0,1,0); ex=shp("IPD_Knob_Extension"); ex=ex.cut(cy(3.0,8.5,(0,-90.5,-196),(0,1,0))); upd("IPD_Knob_Extension",ex)
sc=shp("Scr_IPD_KnobExtension"); sc.translate(V(0,5.5,0)); upd("Scr_IPD_KnobExtension",sc,"M3 x 25, through the extension, 6.9 mm into the end of the shaft")
upd("IPD_Shaft",shp("IPD_Shaft").cut(fuse([cy(1.25,9.5,(0,-64,-196),(0,1,0)),Part.makeCone(1.25,0,.7,V(0,-54.5,-196),Y)])),"M3 tapped hole in the end, 8 mm of thread, for the knob extension")
# ---- 3 weather shield: the beam's floor is 6 mm thick, so the screws go into tapped holes; countersinks in the mounting plate
WS=(444,472); upd("Fork_CrossBeam",shp("Fork_CrossBeam").cut([cy(1.65,8,(x,-40,59),(0,0,1)) for x in WS]),note("Fork_CrossBeam")+"; two M4 holes tapped through the floor for the weather shield")
upd("Ctl_WeatherShield_Mount",shp("Ctl_WeatherShield_Mount").cut([Part.makeCone(4.15,2.15,2.0,V(x,-40,57),V(0,0,1)) for x in WS]),"stainless mounting plate, 72 mm, two M4 countersunk screws into tapped holes in the 6 mm floor of the cross-beam")
for i in (1,2): M.put("Scr_WeatherShield_%d"%i,shp("Scr_WeatherShield_%d"%i),mass=mass("Scr_WeatherShield_%d"%i),note="ISO 10642 M4 x 10, A2, into a tapped hole in the beam floor")
# ---- 4 base hub: M5 tapped holes, drill 4.2
hb=shp("Base_Hub"); PC=[(0,-448),(102.19,-389),(102.19,-271),(0,-212),(-102.19,-271),(-102.19,-389)]
def exact(n): 
    s=[f for f in shp(n).Faces if f.Surface.TypeId.endswith("Cylinder")][0].Surface.Center; return s.x,s.y
PC=[exact("Scr_HubCap_%d"%i) for i in range(1,7)]
hb=hb.fuse([cy(2.56,11.5,(x,y,100),(0,0,1)) for x,y in PC]).removeSplitter().cut([cy(2.1,11.5,(x,y,100),(0,0,1)) for x,y in PC]); upd("Base_Hub",hb,dens=0)
# ---- 5 legs 2 and 3: tapped holes for the end caps, as in leg 1
for i in (2,3):
    cu=[]
    for j in (1,2,3,4):
        f=[f for f in shp("Scr_LegEndCap_%d_%d"%(i,j)).Faces if f.Surface.TypeId.endswith("Cylinder") and abs(f.Surface.Radius-2)<.01][0]; d=V(f.Surface.Axis); d.normalize()
        cm=shp("Scr_LegEndCap_%d_%d"%(i,j)).BoundBox.Center; tip=[v.Point for v in f.Vertexes]; tm=min(p.dot(d) for p in tip); tx=max(p.dot(d) for p in tip)
        if abs((V(0,-330,0)-cm).normalize().dot(d))<.5 or (V(0,-330,0)-cm).dot(d)<0: d=d*-1; tm,tx=-tx,-tm
        c=V(f.Surface.Center); c=c+d*(tm-c.dot(d)); cu.append(Part.makeCylinder(1.65,8.1,c+d*6.0,d))     # 6 mm cap, then the leg
    upd("Base_Leg_%d"%i,shp("Base_Leg_%d"%i).cut(cu),dens=0)
# ---- 6 rear-cover posts and studs: M6 threads drawn at their real size
for i in range(1,7):
    n="Rear_Cover_Post_%d"%i; f=[f for f in shp(n).Faces if f.Surface.TypeId.endswith("Cylinder") and abs(f.Surface.Radius-7)<.01][0]; x,y=f.Surface.Center.x,f.Surface.Center.y; Z=(0,0,1)
    p=shp(n).fuse([cy(3.0,9.0,(x,y,-88),Z),cy(2.6,13.8,(x,y,-146.3),Z)]).removeSplitter().cut(cy(2.5,13.8,(x,y,-146.3),Z)); upd(n,p,"post, 14 mm, screwed into the bulkhead (M6 x 9, blind) with thread lock; M6 tapped 13.8 mm deep for the knob; stays on the telescope",dens=ALU)
    s=shp("Rear_Cover_KnobStud_%d"%i).fuse(cy(3.0,11.5,(x,y,-146.5),Z)).removeSplitter(); s=try_steps(s,lambda q:[e for e in q.Edges if e.BoundBox.ZLength<1e-3 and abs(e.BoundBox.ZMin+135)<1e-3 and e.BoundBox.XLength>5.9],[.4],"stud"); upd("Rear_Cover_KnobStud_%d"%i,s,dens=STL)
# ---- 7 levelling-foot knobs: the bore was 4 mm wider than the rod's end; now a close fit, pinned
for i,(x,y) in {1:(0,-1250),2:None,3:None}.items() if False else []: pass
for i in (1,2,3):
    r=shp("Base_LevellingFoot_Rod_%d"%i); f=[f for f in r.Faces if hasattr(f.Surface,"Radius") and abs(f.Surface.Radius-10)<.01 and f.BoundBox.ZMin>400][0]; x,y=f.Surface.Center.x,f.Surface.Center.y
    k=shp("Base_LevellingFoot_Knob_%d"%i); pin=cy(2.0,40,(x-20,y,410),(1,0,0)); k=k.fuse(cy(12.5,16.9,(x,y,402.05),(0,0,1))).removeSplitter().cut([cy(10.02,20,(x,y,398),(0,0,1)),cy(12.2,4.05,(x,y,398),(0,0,1))]); upd("Base_LevellingFoot_Knob_%d"%i,k,"star knob, 72 mm, 20 mm bore: pushed onto the turned end of the rod against its shoulder, held by a 4 mm spring pin (pin not drawn)",dens=ALU)
# ---- 8 dampers: start values that belong to rev N
for t in ("Front_X","Front_Y","Rear_X","Rear_Y"):
    n="TMD_"+t; M.put(n,shp(n),mass=mass(n),note="rev N start values, to be tuned on the built telescope: %s (dvp/revN/calc, simulation). Earlier: "%("5.0 Hz, damping 0.15" if t[-1]=="X" else "11.0 Hz, damping 0.15")+note(n))
# ---- 10 front plate: the 34 old flange holes were filled and left hair-thin steps on both faces; same plate drawn cleanly
fp=shp("Housing_FrontPlate"); hz=[]
for f in fp.Faces:
    q=f.Surface
    if hasattr(q,"Radius") and q.TypeId.endswith("Cylinder") and q.Radius<9:
        d=V(q.Axis); d.normalize(); u=[(v.Point-q.Center).dot(d) for v in f.Vertexes]
        if max(u)-min(u)<1: continue
        m=q.Center+d*((max(u)+min(u))/2); out=V(m.x-(235 if m.x>0 else -235) if abs(m.x)>235 else 0,m.y,0) if abs(d.z)<.5 else V(0,0,-1)
        if out.dot(d)<0: d=d*-1; u=[-x for x in u]
        hz.append(Part.makeCylinder(q.Radius,max(u)-min(u)+20,q.Center+d*min(u),d))
def ob(r,z0,h): return fuse([Part.makeCylinder(r,h,V(235,0,z0)),Part.makeCylinder(r,h,V(-235,0,z0)),Part.makeBox(470,2*r,h,V(-235,-r,z0))])
C1=236.8-235.575; pl=fuse([ob(236.8,430,10)]); ed=[e for e in pl.Edges if abs(e.BoundBox.ZMin-440)<1e-6 and e.BoundBox.ZLength<1e-6]; pl=pl.makeChamfer(C1,ed)
pl=pl.cut([Part.makeCylinder(220.5,20,V(x,0,425)) for x in (235,-235)]+hz); print("front plate holes",len(hz),"difference in volume",round(pl.cut(fp).Volume+fp.cut(pl).Volume,3),"faces",len(fp.Faces),len(pl.Faces)); upd("Housing_FrontPlate",pl,dens=0)
# ---- 11 cable clamp of the camera: tapped holes for its two screws
rb=shp("PSC_Relief_Base"); cu=[]
for i in (1,2):
    f=[f for f in shp("Scr_PSC_Relief_%d"%i).Faces if hasattr(f.Surface,"Radius") and abs(f.Surface.Radius-1.5)<.01][0]; d=V(f.Surface.Axis); d.normalize(); c=V(f.Surface.Center); c=c+d*(459.5-c.dot(d)); cu.append(Part.makeCylinder(1.25,20,c,d))
upd("PSC_Relief_Base",rb.cut(cu),note("PSC_Relief_Base")+"; two M3 tapped holes, 6.5 deep")
# ---- 9 old text beside the lift handles (the sticker L4 gives the right figure)
for n in ("Label_Lift_L","Label_Lift_R"): M.remove(n)
M.save()
