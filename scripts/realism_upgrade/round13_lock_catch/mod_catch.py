"""Round 13: catch for the red altitude lock pin (push in, quarter turn, click), pin moved 4 deg along its circle and its tip shortened 3 mm.
World frame, mm. Pin axis along x. Angles about the pin's axis: 0 = towards the eyepieces (+y), 90 = up.  Run: GB_EXT=ext freecadcmd mod_catch.py"""
from r3lib import *
M=Module("catch"); P=IDX["parts"]; ALU=2.70e-6; STL=7.85e-6; FA="Fork_Arm_L"; C=cont_of(FA); E0=json.load(open(os.path.join(W,"ext0","index.json")))
EST="Part, size and mass are estimates until bought"
G_=15.6; g=math.radians(G_); LY,LZ=80*math.sin(g),1500-80*math.cos(g); OFF=22.0; EX=14.0; TIP=489.0; XG=574.0; XS=570.0; XB=578.5; SY=(-11.0,11.0); SX=(-3.25,3.25)
def old(n): s=Part.Shape(); s.importBrep(os.path.join(W,"ext0",n+".brep")); return to_global(s,cont_of(n))
def note(n): return P[n]["props"].get("Note") or ""
def xc(r,x0,x1,y=LY,z=LZ): return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def rad(r,x,a,r0,r1):       # cylinder of radius r pointing outwards from the pin's axis at angle a
    d=V(0,math.cos(math.radians(a)),math.sin(math.radians(a))); return Part.makeCylinder(r,r1-r0,V(x,LY,LZ)+d*r0,d)
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,LY+y0,LZ+z0))
def upd(n,cut,txt=None):
    a=old(n); c=a.cut(cut); m0=E0["parts"][n]["props"]["Mass_kg"]; m=m0*c.Volume/a.Volume; print(n,"solids",len(a.Solids),len(c.Solids),c.isValid(),"removed",round(a.Volume-c.Volume),"mass was",P[n]["props"]["Mass_kg"],"now",round(m,5)); M.put(n,to_local(c,C),mass=round(m,5),note=txt or note(n)); return c
arm=upd(FA,[xc(6.05,490,580)]+[xc(1.65,557.5,568,LY+y,LZ-17) for y in SY]+[xc(3.5,556,570,10,1372)]); upd("Fork_DogPathPad_L",xc(6.5,490,580)); upd("Fork_StopGuard_L",xc(6.5,470,580))
# ---- the pin, drawn open
S0,S1=TIP+OFF,570+EX+OFF; END=S1+22
lp=fuse([xc(6.0,S0,S1),xc(8.0,S1,END)]); lp=try_steps(lp,lambda s:[e for e in s.Edges if abs(e.BoundBox.XMin-END)<.01 or abs(e.BoundBox.XMin-S0)<.01],[1.5,1.0],"lock")
gr=place(revolve([(5.0,-1.2),(7.0,-3.2),(7.0,3.2),(5.0,1.2)]),frame(V(XG,LY,LZ),V(1,0,0),V(0,1,0)))
SR,SD=1.4,3.8; XL=XS+OFF
slot=[rad(SR,XS,0,SD,8),rad(SR,XL,0,SD,8),box(XS,XL,SD,8,-SR,SR),rad(SR,XL,90,SD,8)]
f=Part.Face(Part.makePolygon([V(XL-SR,LY+SD,LZ),V(XL+SR,LY+SD,LZ),V(XL+SR,LY+8,LZ),V(XL-SR,LY+8,LZ),V(XL-SR,LY+SD,LZ)])); slot.append(f.revolve(V(XL,LY,LZ),V(1,0,0),90))
def dim(x,a): d=V(0,math.cos(math.radians(a)),math.sin(math.radians(a))); return Part.makeSphere(1.5,V(x,LY,LZ)+d*6.8)
mk=box(END-1.0,END+1,-.8,.8,0,9)
lp=lp.cut([gr]+slot+[dim(XB,180),dim(XB+OFF,270),mk]); print("pin",len(lp.Solids),lp.isValid(),lp.BoundBox)
M.put("Alt_ServiceLock",to_local(lp,C),mass=round(lp.Volume*STL,5),note="altitude service lock, 12 mm hardened steel pin with a red knob, captive in its block on the left arm. Push it in with the tube level before the carbon cage comes off, turn it a quarter clockwise until it clicks (white line on the knob from up to the eyepiece side): a guide screw in an L-shaped slot then holds it in, and the end of the slot keeps it from coming out when it is open. Then turn the tube nose-up by hand until it rests on the pin. Without the cage the tube is heavy at the back and would swing. Turn it back and pull it right out before slewing: the motors stay off until it is (switch Sw_AltLock). Drawn in the open position")
im=box(END-1.0,END,-.8,.8,0,9).common(xc(6.4,END-3,END)); M.put("Alt_ServiceLock_Mark",to_local(im,C),like="Alt_ServiceLock",mat="paint_white",mass=.00002,note="white paint line in a 1 mm groove of the red knob: up = open, towards the eyepieces = locked",extra=dict(Assembly="Fork",StandardPart=""))
# ---- block
XE=582.0
bk=xc(10.0,567,XE).fuse(box(567,XE,-15.5,15.5,-24,6)).removeSplitter()
bk=try_steps(bk,lambda s:[e for e in s.Edges if e.BoundBox.XLength>14 and (e.BoundBox.ZMax<LZ-23 or (e.BoundBox.ZMin>LZ+5.9 and abs(e.BoundBox.YMin-LY)>15))],[3.0,2.0],"block")
bk=bk.cut([xc(6.1,560,590),box(571.2,576.8,-6.8,6.8,-30,-6.0)]+[c for y in SY for c in(xc(2.25,560,590,LY+y,LZ-17),xc(4.1,577.8,590,LY+y,LZ-17))]+[xc(.8,576,582.5,LY+y,LZ-11.2) for y in SX]+[xc(1.05,576.7,590,LY+y,LZ-11.2) for y in SX]+[rad(1.65,XS,0,3,20),rad(1.65,XB,180,3,20)])
print("block",len(bk.Solids),bk.isValid(),round(bk.Volume*ALU,4))
M.put("Alt_Lock_SwitchBlock",to_local(bk,C),mass=round(bk.Volume*ALU,5),note="switch block of the red lock, 6061-T6, black anodised: sits on the outside of the left arm round the pin, two M4 screws; holds the lock switch from below, so water runs out, the guide screw that catches the pin (eyepiece side) and the spring ball that clicks it into its two positions (front side). Fit the pin, guide screw and spring ball on the bench, then screw the block to the arm")
gs=fuse([rad(1.25,XS,0,4.0,6.0),rad(2.0,XS,0,6.0,14.0)]).cut(rad(1.0,XS,0,12.0,15))
M.put("Scr_AltLock_Guide",to_local(gs,C),like="Scr_AltLock_1",mat="steel",mass=round(gs.Volume*STL,5),note="ISO 4028 M4 x 10 set screw with dog point, A2-70: its point runs in the L-shaped slot of the red lock pin. It stops the pin from being pulled out when open and from sliding out when locked. Set with thread locker, point 0.2 clear of the slot's bottom",extra=dict(Assembly="Fork",StandardPart="ISO 4028 - M4 x 10 - A2-70"))
bp=fuse([rad(2.0,XB,180,6.4,15.4),Part.makeSphere(1.25,V(XB,LY-6.6,LZ))]).cut(rad(.5,XB,180,14.4,16))
M.put("Alt_Lock_SpringBall",to_local(bp,C),like="Scr_AltLock_1",mat="steel",mass=round(bp.Volume*STL,5),note="spring plunger with ball, M4 x 9, stainless, about 10 N: clicks the red lock into its two positions, open and locked. It only holds the position; the guide screw takes the load. "+EST,extra=dict(Assembly="Fork",StandardPart="Spring plunger M4 with ball, stainless (GN 615 class)"))
M.put("Scr_AltLock_1",to_local(fuse([xc(2.0,559.8,577.8,LY+SY[0],LZ-17),xc(3.5,577.8,581.8,LY+SY[0],LZ-17)]).cut(xc(1.6,579.5,583,LY+SY[0],LZ-17)),C)); M.put("Scr_AltLock_2",to_local(fuse([xc(2.0,559.8,577.8,LY+SY[1],LZ-17),xc(3.5,577.8,581.8,LY+SY[1],LZ-17)]).cut(xc(1.6,579.5,583,LY+SY[1],LZ-17)),C))
bd=box(571.35,576.65,-6.65,6.65,-13.4,-6.4).fuse(Part.makeCylinder(.9,LZ-5.03-(LZ-6.4),V(XG,LY,LZ-6.4),V(0,0,1))).cut([xc(1.05,570,580,LY+y,LZ-11.2) for y in SX]); M.put("Sw_AltLock",to_local(bd,C))
M.put("Scr_AltLockSwitch",to_local(Part.makeCompound([xc(1.0,571.9,582.0,LY+y,LZ-11.2) for y in SX]),C))
exec(open(os.path.join(W,"lead.py")).read())
sl,L2=lead([(XG,LY,LZ-13.4),(XG,LY,LZ-32),(573,10,1372),(552,10,1372),(549,-20,1366),(546.5,-84,1361)],1.6,{1:14,2:7,3:9,4:30}); M.put("Cbl_LockSwitch",to_local(sl,C))
M.save()
# ================= checks of the moving pin
def pos(dx,rot): s=lp.copy(); s.rotate(V(0,LY,LZ),V(1,0,0),rot); s.translate(V(-dx,0,0)); return s
fixed={"arm":arm,"block":bk,"guide":gs,"ball":bp,"switch":bd,"cover":to_global(shp("Alt_BearingCover_L"),cont_of("Alt_BearingCover_L"))}
print("cover to block",round(fixed["cover"].distToShape(bk)[0],2))
for tag,dx,rot in [("open",0,0)]+[("push %g"%d,d,0) for d in(1,2,5,10,15,20,21,22)]+[("turn %d"%a,22,-a) for a in(15,30,45,60,75,85,90)]:
    s=pos(dx,rot); r={k:(round(s.distToShape(v)[0],2),round(s.common(v).Volume,2)) for k,v in fixed.items()}
    e=Part.makeLine(V(XG,LY,LZ-20),V(XG,LY,LZ)).common(s).Edges; r["surface under switch plunger"]=round(LZ-min(k.BoundBox.ZMin for k in e),2); print(tag,r)
# holding: guide point against slot walls in the two end positions
for tag,dx,rot,mv in(("open, pulled 0.3 further out",0,0,.3),("locked, pulled 0.3 out",22,-90,.3),("locked, pushed 0.3 in",22,-90,-.3),("pushed in but not turned, pulled 0.3 out",22,0,.3)):
    s=pos(dx-mv,rot); print("hold:",tag,"overlap with the guide point",round(s.common(gs).Volume,2))
T=[n for n in P if P[n]["cont"]=="OTA_Origin" and n.endswith("_L") and n.startswith(("Trunnion","Pad_StopDog","Scr_Trunnion","Wsh_Scr_Trunnion","Dowel_Trunnion"))]+[n for n in P if n.startswith("Scr_TrunnionStopDog") and n.endswith("_L")]
TS={n:to_global(shp(n),cont_of(n)) for n in set(T)}; en=pos(22,-90)
for alt in(-5,-4,-3,-2,-1,0,1,1.5,2,2.2,2.4,3):
    b=[]
    for n,s in TS.items():
        q=s.copy(); q.rotate(V(0,0,1500),V(1,0,0),38-alt); b.append((round(q.distToShape(en)[0],2),n))
    print("altitude",alt,sorted(b)[:2])
b=[]
for alt in range(-5,96,5):
    for n,s in TS.items():
        q=s.copy(); q.rotate(V(0,0,1500),V(1,0,0),38-alt); b.append((round(q.distToShape(lp)[0],2),n,alt))
print("open pin, nearest turning part",sorted(b)[:2])
