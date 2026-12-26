"""Round 11: quick-release joint between the carbon-fibre front cage (two tubes, front bridge, both secondaries) and the mirror housing,
quick-release camera, altitude service lock. Tube frame = OTA_Origin, mm; +z is where the telescope points, +y is up with the tube level.
Run: GB_EXT=ext freecadcmd mod_cage.py   (GB_REAR = kg of the rear balance bar)"""
from r3lib import *
HALF=os.environ.get("GB_HALF","cage")            # two modules, so that they can run side by side: cage (joint, balance), cam (camera, service lock)
class Mod(Module):
    def put(self,name,*a,**k):
        if (name.startswith(("PSC_","Scr_PSC_","Fork_","Alt_")))==(HALF=="cam"): return super().put(name,*a,**k)
    def remove(self,name):
        if HALF=="cage": super().remove(name)
M=Mod(HALF); P=IDX["parts"]; XA=235.0; ZJ=440.0; ALU=2.70e-6; STL=7.85e-6; PUR=1.4e-6
R0=255.0; XT,YT=205.0,255.0; ZL=421.0                 # clamps: outer side (y = 0), top and bottom (x = 205, y = +-255), all on lugs outside the housing wall
def keep(n): return P[n]["props"]
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def zc(r,z0,z1,x=0,y=0): return Part.makeCylinder(r,z1-z0,V(x,y,z0),V(0,0,1))
def xc(r,x0,x1,y,z): return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def mir(s): return s.mirror(V(0,0,0),V(1,0,0))
def side(s,t): return s if t=="L" else mir(s)
_p=M.put
def _put(n,*a,**kw):                      # a part made "like" another one must not inherit its catalogue entry
    if n.startswith(("Cage_Contact_","Balance_Weight_Rear")): kw["extra"]=dict(kw.get("extra") or {},StandardPart="")
    return _p(n,*a,**kw)
M.put=_put
def put(n,s,mat,mass,note,like,**ex): M.put(n,s,like=like,mat=mat,mass=round(mass,5),note=note,extra=dict(Assembly="Cage_Joint",**ex) if "Assembly" not in ex else ex)
def stad(L,w,z0,z1,along="x"):
    s=box(-(L-w)/2,(L-w)/2,-w/2,w/2,z0,z1).multiFuse([zc(w/2,z0,z1,-(L-w)/2),zc(w/2,z0,z1,(L-w)/2)]).removeSplitter()
    return s if along=="x" else place(s,App.Matrix(0,-1,0,0,1,0,0,0,0,0,1,0,0,0,0,1))
def fr(a,r):
    if a==90: return App.Matrix(0,-1,0,XT, 1,0,0,YT, 0,0,1,ZJ, 0,0,0,1)
    if a==270: return App.Matrix(0,1,0,XT, -1,0,0,-YT, 0,0,1,ZJ, 0,0,0,1)
    return fr0(a,r)
def fr0(a,r):                                       # local x outwards, y tangential, z along the tube from the joint face
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a)); return App.Matrix(c,-s,0,XA+r*c, s,c,0,r*s, 0,0,1,ZJ, 0,0,0,1)
CL=[(1,0.0,R0,-1),(2,90,R0,1),(3,270,R0,-1)]   # number, angle, radius, which way the closed handle points (tangential)

# ---- clamp set, local frame
bolt=fuse([zc(3.0,-12,33),stad(14.0,6.0,-15,-10)])
def disc(z,up): a=(6.2,3.1) if up else (3.1,6.2); return revolve([(3.1,z+(0 if not up else .3)),(6.2,z+(.3 if not up else 0)),(6.2,z+(1.0 if not up else .7)),(3.1,z+(.7 if not up else 1.0))])
spr=Part.makeCompound([disc(14.5+.85*i+.0,i%2==0) for i in range(4)])
spr=fuse([revolve([(3.2,14.5),(6.2,14.5),(6.2,17.9),(3.2,17.9)]).cut([revolve([(5.2+.0,15.2+.85*i),(6.3,15.2+.85*i),(6.3,15.5+.85*i)]) for i in range(3)])]); lift=revolve([(3.4,11.0),(4.6,11.0),(4.6,14.4),(3.4,14.4)])
plate=zc(9.0,17.9,20.9).cut(zc(3.2,17,22))
cam=Part.makeCylinder(8.1,13,V(-6.5,0,29.0),V(1,0,0)); prof=[(0,22.6),(20,25.5),(45,28.5),(62,31.5),(63,36),(45,34),(20,33.5),(0,37.1)]
hand=Part.Face(Part.makePolygon([V(-6.5,y,z) for y,z in prof]+[V(-6.5,prof[0][0],prof[0][1])])).extrude(V(13,0,0))
lev=cam.fuse(hand).removeSplitter().cut(zc(3.05,20,33.0)).cut(box(-3.3,3.3,-9,-0.0,19,33.2))
lev=try_steps(lev,lambda s:[e for e in s.Edges if e.BoundBox.YMin>15 and e.BoundBox.YLength>10 and e.BoundBox.XLength<.1],[1.5,1.0,.6],"lever")
pad=zc(12.0,0,3.0).cut(stad(14.6,6.8,-1,4,"y"))
slot=stad(14.6,6.8,-11,1,"y")

# ---- flange with ears (left), right mirrored apart from the seat
ring=revolve([(224,440.5),(236,440.5),(236,452),(228,452),(228,474),(224,474)]); ring.translate(V(XA,0,0))
def ear(a,r):
    e=zc(14.0,.5,14.5).fuse(Part.Face(Part.makePolygon([V(-(r-226),-24,.5),V(0,-14,.5),V(0,14,.5),V(-(r-226),24,.5),V(-(r-226),-24,.5)])).extrude(V(0,0,14))); return place(e.removeSplitter(),fr(a,r))
e0=place(rbox(44,53,14.0,8.0,.5,-9.0,10.5),fr(0,R0))
fl=fuse([ring,e0]+[ear(a,r) for k,a,r,d in CL[1:]]).cut(zc(224.0,430,480,XA,0)).cut(box(-60,0.5,-100,100,430,480))
cuts=[]
for k,a,r,d in CL: cuts+=[place(c,fr(a,r)) for c in (zc(12.02,0,3.0),stad(14.6,6.8,2.9,7.0,"y"),zc(3.2,6.9,15),zc(5.0,10.9,15))]
PY=26.0; cuts+=[place(zc(11.0,.2,6.0,0,PY),fr(0,R0)),place(zc(6.5,5.9,15,0,PY),fr(0,R0))]
fl=fl.cut(cuts); fl=try_steps(fl,lambda s:[e for e in s.Edges if abs(e.BoundBox.ZMin-454.5)<1e-3 and e.BoundBox.ZLength<1e-3 and e.BoundBox.DiagonalLength>15],[1.0,.6],"ears")
print("flange solids",len(fl.Solids),"valid",fl.isValid(),"kg",fl.Volume*ALU)
seat0=zc(11.0,.7,6.0,0,PY)
vee=Part.Face(Part.makePolygon([V(x,y+PY,0) for x,y in((0,7.071),(-6.2,.871),(-6.2,-6.2),(6.2,-6.2),(6.2,.871),(0,7.071))])).extrude(V(0,0,8)); flat=box(-6.2,6.2,PY-6.2,PY+5.0,0,8)
pin=fuse([zc(5.0,-20,8.0,0,PY),place(revolve([(0,8),(5,8),(3.2,11),(0,11)]),App.Matrix(1,0,0,0,0,1,0,PY,0,0,1,0,0,0,0,1))])
# ---- lug on the outside of the housing
LS=(-28.0,-14.5,14.5)
lug=box(460,503.5,-36,36,ZL,440).cut([zc(240.0,400,431,XA,0),zc(241.25,430.9,441,XA,0)])
lug=try_steps(lug,lambda s:[e for e in s.Edges if e.BoundBox.XMin>503 and (e.BoundBox.ZLength>15)],[5.0,3.0],"lug")
lug=lug.cut([place(slot,fr(0,R0)),place(zc(7.8,-23,-10),fr(0,R0)),place(zc(5.0,-23,1,0,PY),fr(0,R0))]+[xc(2.75,460,504,y,435) for y in LS]+[xc(4.6,498.5,504,y,435) for y in LS])
LX=(XT-15,XT+15)
def yc(r,x,y0,h,z): return Part.makeCylinder(r,h,V(x,y0,z),V(0,1,0))
lt=box(XT-23,XT+23,236,269,ZL,440).cut([box(0,400,200,240,400,431),box(0,400,200,241.25,430.9,441)])
lt=try_steps(lt,lambda s:[e for e in s.Edges if e.BoundBox.YMin>268.9 and e.BoundBox.ZLength>15],[6.0,4.0],"top lug")
lt=lt.cut([place(slot,fr(90,0)),place(zc(7.8,-23,-10),fr(90,0))]+[yc(2.75,x,230,45,435) for x in LX]+[yc(4.6,x,264,6,435) for x in LX])
def m5t(x): return yc(2.5,x,224,40,435).fuse(yc(4.25,x,264,5,435)).cut(yc(2.0,x,266.5,4,435))
def m5(y,x,L=40): return xc(2.5,x-L,x,y,435).fuse(xc(4.25,x,x+5,y,435)).cut(xc(2.0,x+2.5,x+6,y,435))
fp=shp("Housing_FrontPlate"); fp0=fp.Volume; sh=shp("Housing_Shell"); sh0=sh.Volume; tr=shp("Housing_TrimFront"); tr0=tr.Volume; add=[];cf=[];cs=[];ct=[]
for t in "LR":
    for a in range(0,360,20):
        if a==180: continue
        x,y=XA+232*math.cos(math.radians(a)),232*math.sin(math.radians(a)); add.append(side(zc(1.7,430,440,x,y),t))
    for sy in(1,-1):
        for x in LX: cf.append(side(yc(2.1,x,215 if sy>0 else -240,25,435),t)); cs.append(side(yc(2.75,x,236.9 if sy>0 else -240.5,3.6,435),t)); ct.append(side(yc(2.75,x,239 if sy>0 else -243,4,435),t))
    for y in LS: cf.append(side(xc(2.1,450,480,y,435),t)); cs.append(side(xc(2.75,462,480,y,435).cut(zc(236.9,400,450,XA,0)),t)); ct.append(side(xc(2.75,470,480,y,435),t))
HA=-60.0
# camera power connector at the joint: frame with x outwards from the left tube's axis, z as the tube
TH=-31.75; QC,QS=math.cos(math.radians(TH)),math.sin(math.radians(TH)); FQ=App.Matrix(QC,-QS,0,XA, QS,QC,0,0, 0,0,1,0, 0,0,0,1); RQ=251.0
def zr(r,r0,r1,y,z): return place(Part.makeCylinder(r,r1-r0,V(r0,y,z),V(1,0,0)),FQ)
cs+=[zr(2.25,230,245,0,z) for z in(377,423)]
for t in "LR":
    for q in(-5.5,5.5): cf.append(side(place(zc(1.25,-10.5,-3.0,0,q),fr(HA,228.5)),t))
fp=fp.fuse(add).removeSplitter().cut(cf); print("plate",len(fp.Solids),fp.isValid(),round(fp.Volume-fp0,1))
M.put("Housing_FrontPlate",fp,mass=round(keep("Housing_FrontPlate")["Mass_kg"]*fp.Volume/fp0,5),note="10 mm plate, front face hard-anodised and finish-machined flat within 0.02 mm together with the faces of the six lugs: the six pads of the carbon cage seat on it; no screws in the joint any more")
sh2=sh.cut(cs); tr2=tr.cut(ct)
M.put("Housing_Shell",sh2,mass=round(keep("Housing_Shell")["Mass_kg"]*sh2.Volume/sh0,5),note=keep("Housing_Shell")["Note"].replace("for the camera's cable gland","and two 4.5 mm holes for the camera's connector block")+"; seven 5.5 mm holes per side for the lugs of the cage clamps")
M.put("Housing_TrimFront",tr2,mass=round(keep("Housing_TrimFront")["Mass_kg"]*tr2.Volume/tr0,5))
for i in range(1,18):
    for t in "LR": M.remove("Scr_TubeFlange_%02d_%s"%(i,t))
# ---- contact blocks for the secondary heater and sensor
def rb(r0,r1,w,z0,z1): return box(r0-218,r1-218,-w,w,z0-ZJ,z1-ZJ)
FH=fr(HA,218.0); hb=rb(206.5,219.2,9,427,440.7).fuse(rb(206.5,233,9,424,430)).removeSplitter()
hb=hb.cut([zc(1.6,-17,-13.5,.3,0)]+[zc(.8,-9,2,-6,q) for q in(-6,-3,0,3,6)]+[c for q in(-5.5,5.5) for c in(zc(1.6,-17,-9,10.5,q),place(revolve([(0,-16.01),(3.05,-16.01),(1.5,-14.4),(0,-14.4)]),App.Matrix(1,0,0,10.5,0,1,0,q,0,0,1,0,0,0,0,1)))])
cb=place(rb(207.5,222,9,442.2,452),FH).common(zc(219.95,430,460,XA,0)).cut(place(zc(1.45,9.5,13,.3,0),FH)); hb=place(hb,FH)
hp=place(Part.makeCompound([zc(.75,-8,2.2,-6,q) for q in(-6,-3,0,3,6)]),FH)
fs=lambda q: place(zc(1.5,-16,-6,10.5,q).fuse(place(revolve([(0,-16),(2.9,-16),(1.5,-14.5),(0,-14.5)]),App.Matrix(1,0,0,10.5,0,1,0,q,0,0,1,0,0,0,0,1))).cut(zc(.9,-17,-14.8,10.5,q)),FH)
EST="Part, size and mass are estimates until bought"
for t in "LR":
    o="_"+t; LK="Tube_RearFlange"+o
    fx=fl.cut([place(zc(1.25,443.5,453,232*math.cos(q),232*math.sin(q)),FQ) for q in(-.066,.066)]) if t=="L" else fl.copy(); M.put(LK,side(fx,t),mass=round(fl.Volume*ALU,5),note="6061-T6, bonded to the carbon tube over 34 mm; three ears carry the quick-release clamps of the cage; the ring stands 0.5 mm off the housing, only the three pads touch")
    s=Part.makeCompound([]); 
    put("Cage_Seal"+o,side(zc(229.4,440,440.5,XA,0).cut(zc(225,439,441,XA,0)),t),"rubber",.0012,"closed-cell EPDM foam ring, 1 mm, squeezed to 0.5 mm: keeps light and dust out of the joint; bonded to the flange",LK)
    for k,a,r,d in CL:
        F=fr(a,r); dd=lev if d>0 else lev.mirror(V(0,0,0),V(0,1,0)); w="%d%s"%(k,o)
        put("Cage_Pad_"+w,side(place(pad,F),t),"steel",pad.Volume*STL,"seating pad, stainless 1.4301, 24 x 3 mm, in the ear; the three pads of a tube are lapped flat together after bonding",LK)
        put("Cage_Clamp_Bolt_"+w,side(place(bolt,F),t),"steel",bolt.Volume*STL,"clamp bolt M6 with T-head, stainless 1.4542; drops through the slot, a quarter turn puts the head behind the plate. Stays on the cage: a light spring pulls the head back inside the ear when it is open",LK)
        put("Cage_Clamp_Spring_"+w,side(place(Part.makeCompound([spr,lift]),F),t),"steel",.0022,"four disc springs 12.5 x 6.2 x 0.7 (DIN EN 16983), two and two, so the clamp force stays near 1.3 kN; conical lift spring underneath [CALC: catalogue formula]",LK)
        put("Cage_Clamp_Plate_"+w,side(place(plate,F),t),"steel",plate.Volume*STL,"contact plate of the cam lever",LK)
        put("Cage_Clamp_Lever_"+w,side(place(dd,F),t),"alu_black",.065,"cam lever, 63 mm, M6 internal thread (type Ganter GN 927.7-63-M6). "+EST,LK)
    HL="Housing_FrontPlate"
    put("Cage_Lug"+o,side(lug,t),"alu_black",lug.Volume*ALU,"6061-T6 lug bonded and screwed to the side of the housing; carries the outer clamp and the locating pin; face machined flush with the front plate",HL)
    put("Cage_LocatorPin"+o,side(place(pin,fr(0,R0)),t),"steel",pin.Volume*STL,"hardened locating pin 10 mm with a bullet nose, pressed into the lug; the weight of the cage rests on it while the clamps are closed",HL)
    for nm,sy in(("Top",1),("Bottom",-1)):
        f2=(lambda q:q) if sy>0 else (lambda q:q.mirror(V(0,0,0),V(0,1,0)))
        put("Cage_Lug_%s%s"%(nm,o),side(f2(lt),t),"alu_black",lt.Volume*ALU,"6061-T6 lug bonded and screwed to the edge of the front plate; carries a clamp; face machined flush with the front plate",HL)
        for i,x in enumerate(LX): put("Scr_Cage_Lug_%s_%d%s"%(nm,i+1,o),side(f2(m5t(x)),t),"steel",.0077,"ISO 4762 M5 x 40, A2-70, lug through trim and shell into the edge of the front plate",HL,StandardPart="ISO 4762 - M5 x 40 - A2-70")
    st=seat0.cut(vee if t=="L" else flat)
    put("Cage_Seat"+o,side(place(st,fr(0,R0)),t),"steel",st.Volume*STL,("hardened seat with a 90 degree notch: sets the cage up-down and sideways" if t=="L" else "hardened seat with a flat: sets the cage up-down, free sideways, so nothing is forced")+"; pressed and bonded into the ear",LK)
    for i,y in enumerate(LS): put("Scr_Cage_Lug_%d%s"%(i+1,o),side(m5(y,498.5),t),"steel",.0077,"ISO 4762 M5 x 40, A2-70, lug through trim and shell into the edge of the front plate",HL,StandardPart="ISO 4762 - M5 x 40 - A2-70")
    W1="Cbl_Heater_Wall"+o
    put("Cage_Contact_Housing"+o,side(hb,t),"delrin_black",hb.Volume*1.41e-6,"spring-contact block, 5 pins: joins the secondary's heater and sensor lead by itself when the cage is seated. "+EST,W1,Assembly="Tube_Wiring")
    put("Cage_Contact_Pins"+o,side(hp,t),"gold_pin",.001,"five gold-plated spring contacts, 1 mm working travel, rated 1 A or more; the heater takes 0.17 A. "+EST,W1,Assembly="Tube_Wiring")
    put("Cage_Contact_Cage"+o,side(cb,t),"delrin_black",cb.Volume*1.41e-6,"contact block with five gold pads, bonded to the inside of the carbon tube, outside the light. "+EST,W1,Assembly="Tube_Wiring")
    for i,q in enumerate((-5.5,5.5)): put("Scr_Cage_Contact_%d%s"%(i+1,o),side(fs(q),t),"steel",.0006,"ISO 10642 M3 x 10, A2-70, contact block into the back of the front plate",W1,Assembly="Tube_Wiring",StandardPart="ISO 10642 - M3 x 10 - A2-70")
    c=shp(W1); big=box(-600,600,-400,400,-400,426); a1=c.common(big); a2=c.common(box(-600,600,-400,400,451,1300)); m=keep(W1)["Mass_kg"]; print("heater lead",len(a1.Solids),len(a2.Solids))
    M.put(W1,a1,mass=round(m*a1.Volume/c.Volume,5),note=keep(W1)["Note"]+"; ends on the contact block at the cage joint")
    M.put("Cbl_Heater_Tube"+o,a2,like=W1,mass=round(m*a2.Volume/c.Volume,5),note="heater and sensor lead of the secondary inside the carbon tube, from the contact block of the cage joint to the spider; the temperature sensor on the front ring joins its sensor wires (left tube)")

# ---- balance: the front bar goes, a bar at the top of the back takes its place
[M.remove(n) for n in("Balance_Weight_Top","Scr_Balance_Top_1","Scr_Balance_Top_2")]      # the camera and the clamps now do its work
REAR=float(os.environ.get('GB_REAR','.32')); L=REAR/STL/(18*20)+2*(math.pi*(2.75**2*7+4.6**2*13))/(18*20); rear=box(-L/2,L/2,214,232,-108,-88)
rear=try_steps(rear,lambda s:[e for e in s.Edges if e.BoundBox.ZMax<-107.9],[1.5,1.0],"rear").cut([zc(2.75,-109,-87,x,223) for x in(-35,35)]+[zc(4.6,-109,-95,x,223) for x in(-35,35)])
AD=dict(Assembly="Dampers"); M.put("Balance_Weight_Rear",rear,like="TMD_Rear_X",mat="alu_black",mass=round(rear.Volume*STL,5),note="balance weight, black-coated steel bar %.0f x 18 x 20 mm on the back of the bulkhead, above the dampers, under the rear cover"%L)
bh=shp("Housing_Bulkhead"); b3=bh.cut([zc(2.1,-89,-78,x,223) for x in(-35,35)]); M.put("Housing_Bulkhead",b3,mass=round(keep("Housing_Bulkhead")["Mass_kg"]*b3.Volume/bh.Volume,5),note=keep("Housing_Bulkhead")["Note"]+"; two M5 holes at the top for the rear balance weight")
for i,x in enumerate((-35,35)): M.put("Scr_Balance_Rear_%d"%(i+1),zc(2.5,-95,-79,x,223).fuse(zc(4.25,-100,-95,x,223)).cut(zc(2.0,-101,-97.5,x,223)),like="Scr_TMD_Rear_X_2",mat="steel",mass=.0044,note="ISO 4762 M5 x 16, A2-70, into the bulkhead",extra=dict(StandardPart="ISO 4762 - M5 x 16 - A2-70"))

# ================= camera
DX=10.0; AS=dict(Assembly="Plate_Solver"); LK="Tube_FrontRing_L"; RC=(235.0,0.0); TH=-31.75
def new(n,s,mat,mass,note,**ex): M.put(n,s,like="PSC_Bracket",mat=mat,mass=round(mass,5),note=note,extra=dict(AS,**ex))
SKIP=("PSC_Bracket","PSC_Gland","PSC_Cbl_24V","PSC_CableClip_1","PSC_CableClip_2","PSC_CableClip_3","PSC_ConvBox_Base")
for n in sorted(P):
    if n.startswith(("PSC_","Scr_PSC_")) and n not in SKIP and not n.startswith("Scr_PSC_Bracket"): M.put(n,shp(n).translated(V(DX,0,0)))
cbx=shp("PSC_ConvBox_Base").translated(V(DX,0,0)).cut(zc(4.0,1012,1016,496,27)); M.put("PSC_ConvBox_Base",cbx,note=keep("PSC_ConvBox_Base")["Note"]+"; 8 mm hole in the lower end for the power socket")
KY,KZ=66.0,1102.0; BL=[(82.0,1087.0),(82.0,1117.0),(-37.0,1102.0)]; CEN=(42.3,1102.0); BX=478.8
shoe=fuse([box(449,479,-42,42,1082,1122),box(470,479,41,93,1082,1122),xc(8,462,475,KY,KZ)]).cut(zc(231.0,1070,1130,*RC))
shoe=shoe.cut([box(440,474,-34,-13,1088,1116),box(440,474,9,36,1088,1116),box(469,480,-24,-12,1090,1114),box(469,480,12,48,1090,1114)])
SCR=[(-2.85,1090.0),(-2.85,1112.0)]
shoe=shoe.cut([xc(2.25,440,480,y,z) for y,z in SCR]+[xc(4.0,472,480,y,z) for y,z in SCR]+[xc(2.5,455,480,KY,KZ)]+[Part.makeSphere(4.0,V(BX,y,z)) for y,z in BL])
print("shoe",len(shoe.Solids),shoe.isValid(),shoe.Volume*ALU)
new("PSC_Shoe",shoe,"alu_black",shoe.Volume*ALU,"camera shoe, 6061-T6, black anodised: stays on the front ring with the two M4 screws; three balls and one thread for the camera bracket")
new("PSC_Shoe_Balls",Part.makeCompound([Part.makeSphere(4.0,V(BX,y,z)) for y,z in BL]),"chrome",3*4/3*math.pi*64*7.8e-6,"three 8 mm hardened steel balls bonded into the shoe; with the three grooves of the bracket they bring the camera back to the same direction every time")
for i,(y,z) in enumerate(SCR): new("Scr_PSC_Bracket_%d"%(i+1),xc(2,460,472,y,z).fuse(xc(3.5,472,476,y,z)).cut(xc(1.6,474,477,y,z)),"steel",.0019,"ISO 4762 M4 x 12, A2-70, camera shoe into the front ring (same tapped holes, 6 mm engaged)",StandardPart="ISO 4762 - M4 x 12 - A2-70")
pl=box(482,486,-82,60,1008,1126).fuse([box(482,486,59,95,1080,1124),box(480,482.1,-46,95,1080,1124)])
camp=box(482,531,8,52,1050,1056); camp=camp.makeFillet(5.0,[e for e in camp.Edges if e.BoundBox.ZLength>5 and e.BoundBox.XMin>521])
gus=Part.Face(Part.makePolygon([V(486,49.5,1056),V(516,49.5,1056),V(486,49.5,1086),V(486,49.5,1056)])).extrude(V(0,2.5,0))
br=fuse([pl,camp,gus]); PI=[(y,z) for y in(-67.35,-18.35) for z in(1110.5,1052.5)]; BO=[(8.0,1022.0),(45.5,1022.0)]
def veeg(y,z):
    d=V(0,CEN[0]-y,CEN[1]-z); d.normalize(); n=V(1,0,0).cross(d); w=8.5; o=V(BX+4*math.sqrt(2),y,z)-d*6.5
    return Part.Face(Part.makePolygon([o,o-V(w,0,0)+n*w,o-V(w,0,0)-n*w,o])).extrude(d*13).cut(box(483.6,500,-200,200,1000,1200))
br=br.cut([xc(1.025,479,487,y,z) for y,z in PI+BO]+[zc(1.025,1049,1057,509+a,30+b_) for a in(-15,15) for b_ in(-15,15)]+[xc(3.4,479,487,KY,KZ),box(481,487,-74,-8,1014,1044)]+[veeg(y,z) for y,z in BL])
print("bracket",len(br.Solids),br.isValid(),br.Volume*ALU)
new("PSC_Bracket",br,"alu_black",br.Volume*ALU,"plate-solving camera bracket: one 6061-T6 plate, black anodised, 6 mm between its three grooves and 4 mm elsewhere; lifts off the shoe with one hand knob; 6 mm camera shelf with gusset; ten M2.5 tapped holes carry the camera, the Raspberry Pi 5 and the converter box. The camera and Pi hole patterns are assumed: check them against the real parts before machining")
kn=xc(10,488,500,KY,KZ); kn=kn.cut([xc(1.0,487,501,KY+10.4*math.cos(q*math.pi/12),KZ+10.4*math.sin(q*math.pi/12)) for q in range(24)]).fuse(xc(7,486,488,KY,KZ)); kn=kn.fuse(xc(2.5,466,487,KY,KZ)).removeSplitter()
new("PSC_Knob",kn,"alu_black",kn.Volume*ALU*1.6,"captive hand knob M6, 20 mm knurled, five turns: holds the camera bracket on the shoe; a retaining ring keeps it on the bracket")
def pol(R,a,z): a=math.radians(a); return (RC[0]+R*math.cos(a),RC[1]+R*math.sin(a),z)
def lead(pts,ro,r):
    q=[V(*p) for p in pts]; E=[]; cur=q[0]; rm=1e9
    for i in range(1,len(q)-1):
        a=q[i-1]-q[i]; b_=q[i+1]-q[i]; la,lb=a.Length,b_.Length; a.normalize(); b_.normalize(); th=a.getAngle(b_)
        if math.pi-th<1e-3: continue
        rr=min(r.get(i,60.0),(.9 if i==1 else .49)*la*math.tan(th/2),(.9 if i==len(q)-2 else .49)*lb*math.tan(th/2)); rm=min(rm,rr); t=rr/math.tan(th/2); p1,p2=q[i]+a*t,q[i]+b_*t
        bi=(a+b_).normalize(); c=q[i]+bi*(rr/math.sin(th/2)); E+=[Part.makeLine(cur,p1)] if (p1-cur).Length>1e-6 else []; E.append(Part.Arc(p1,c-bi*rr,p2).toShape()); cur=p2
    E.append(Part.makeLine(cur,q[-1])); w=Part.Wire(E); s=w.makePipeShell([Part.Wire([Part.makeCircle(ro,q[0],(q[1]-q[0]).normalize())])],True,False)
    if s.Volume<0: s.reverse()
    print("lead",round(w.Length),"mm tightest",round(rm,1),s.isValid(),len(s.Solids)); return s,w.Length
M.remove("PSC_Gland")
A=[pol(248,TH,392),pol(212.5,TH,392),pol(233,TH-1,340)]+[pol(234.2,a,z) for a,z in((-37,290),(-42,240),(-47,190),(-52,140),(-57,90))]+[pol(234.2,-57,0),pol(218.5,-57,-55),pol(218.5,-57,-102),(300,-222.9,-102),(95,-222.9,-102),(62,-222.9,-111),(30,-222.9,-111),(30,-199,-111)]
ra={1:16.,10:14.,len(A)-2:16.}; s,LA=lead(A,2.4,ra); m24=keep("PSC_Cbl_24V")["Mass_kg"]/shp("PSC_Cbl_24V").Volume
M.put("PSC_Cbl_24V",s,mass=round(s.Volume*m24,5),note="24 V lead, 2 x 0.5 mm2 PUR, 4.8 mm, housing part, %.1f m: from the tube junction box through a sealed 6 mm hole in the bulkhead, along the inside of the shell, out through the shell into the connector block at the cage joint"%(LA/1000))
Bp=[pol(RQ,TH,482),pol(RQ,TH,503),pol(229,TH,565),pol(229,TH,905),pol(234.5,-21,935),pol(238,-9,948),(496,27,958),(496,27,982)]; s,LB=lead(Bp,2.4,{1:60,2:60,6:14.,5:30.})
M.put("PSC_Cbl_24V_Cam",s,like="PSC_Cbl_24V",mass=round(s.Volume*m24,5),note="24 V lead, camera part, %.1f m, along the left tube in three clips, with a plug at each end"%(LB/1000))
CM=App.Matrix(1,0,0,pol(RQ,TH,0)[0],0,1,0,pol(RQ,TH,0)[1],0,0,1,0,0,0,0,1)
SN="M8 snap-in cable connector, 3-pole, IP67, 60 V (type binder 768/718 snap-in); pushes on, pulls off without turning. "+EST
q0=lambda sh: place(sh,FQ)
rv=lambda pr: q0(revolve(pr).translated(V(RQ,0,0)))
fem=rv([(0,411),(5,411),(5,430),(7,430),(7,433.5),(6,433.5),(6,438),(4.05,438),(4.05,431),(0,431)])
mal=rv([(0,431.2),(4,431.2),(4,438.3),(6,438.3),(6,474),(4.2,476),(3.4,484),(2.42,484),(2.42,480),(0,480)])
new("PSC_QD_Joint_Socket",fem,"delrin_black",.008,"housing half of the camera's power connector, screwed into the connector block on the white housing. "+SN)
new("PSC_QD_Joint_Plug",mal,"steel",.008,"cage half of the camera's power connector, held in the rubber bush of the holder on the cage flange: goes in by itself over the last 7 mm as the cage closes, after the locating pins have caught, and pulls out with the cage. "+SN)
bk=box(236,263,-11,11,368,430); bk=try_steps(bk,lambda s:[e for e in s.Edges if e.BoundBox.XMin>262.9],[4.0,2.5],"block").cut([zc(240.0,360,440),box(230,257.5,-7,7,385,411),zc(5.0,405,431,RQ,0)]+[Part.makeCylinder(1.65,7.5,V(238,0,z),V(1,0,0)) for z in(377,423)])
new("PSC_Joint_Block",q0(bk),"alu_black",bk.Volume*ALU,"connector block, 6061-T6, black anodised: sits on the outside of the white housing over the hole of the camera's lead, sealed and held by two M4 screws from inside; carries the socket. Takes the place of the cable gland")
for i,z in enumerate((377,423)): new("Scr_PSC_Joint_Block_%d"%(i+1),fuse([zr(2,237,245,0,z),zr(3.5,233,237,0,z)]).cut(zr(1.6,232,235,0,z)),"steel",.0015,"ISO 4762 M4 x 8, A2-70, from inside the housing through the shell into the connector block",StandardPart="ISO 4762 - M4 x 8 - A2-70")
hd=fuse([box(225,238.5,-20,20,452,459),box(225,261,-11,11,452,468)]).common(zc(262,440,480)); hd=try_steps(hd,lambda s:[e for e in s.Edges if e.BoundBox.XMin>258 and e.BoundBox.ZLength>10],[5.0,3.0],"holder").cut([zc(228.05,440,480),zc(7.5,440,480,RQ,0)]+[zc(1.7,450,470,232*math.cos(q),232*math.sin(q)) for q in(-.066,.066)])
new("PSC_Joint_Holder",q0(hd),"alu_black",hd.Volume*ALU,"plug holder, 6061-T6, black anodised: two M3 screws into the flange of the left carbon tube; carries the camera's plug in line with the socket on the housing")
bu=zc(7.5,452,468,RQ,0).cut(zc(6.0,440,480,RQ,0)); new("PSC_Joint_Bush",q0(bu),"rubber",bu.Volume*1.2e-6,"rubber bush: holds the plug and lets it move 0.5 mm, so the connector finds its own centre")
for i,q in enumerate((-.066,.066)):
    x,y=232*math.cos(q),232*math.sin(q); new("Scr_PSC_Joint_Holder_%d"%(i+1),q0(zc(1.5,445,459,x,y).fuse(zc(2.75,459,462,x,y)).cut(zc(1.25,460.5,463,x,y))),"steel",.0012,"ISO 4762 M3 x 14, A2-70, plug holder into the flange, 7 mm engaged",StandardPart="ISO 4762 - M3 x 14 - A2-70")
M.put("PSC_CableClip_1",shp("PSC_CableClip_1").translated(V(0,0,-30))); c3=shp("PSC_CableClip_3").translated(V(0,0,110)); M.put("PSC_CableClip_3",c3)
hx=lambda af,z0,z1,x,y: Part.Face(Part.makePolygon([V(x+af/math.sqrt(3)*math.cos(k*math.pi/3),y+af/math.sqrt(3)*math.sin(k*math.pi/3),z0) for k in range(7)])).extrude(V(0,0,z1-z0))
so=fuse([hx(12,1009.5,1013,496,27),zc(3.95,1003,1016.5,496,27)]); pg=place(revolve([(0,978),(3.4,978),(4.2,986),(6,988),(6,1008.5),(0,1008.5)]),App.Matrix(1,0,0,496,0,1,0,27,0,0,1,0,0,0,0,1)).cut([zc(4.0,1003,1010,496,27),zc(2.42,970,983,496,27)])
new("PSC_QD_Camera_Socket",so,"alu_black",.006,"power socket of the camera in the lower end of the converter box. "+SN); new("PSC_QD_Camera_Plug",pg,"delrin_black",.008,"plug of the camera's power lead: unplug it here to take only the camera off. "+SN)

# ================= altitude service lock (world frame built, stored in each part's own container)
w=lambda n: to_global(shp(n),cont_of(n)); g=math.radians(19.6); LY,LZ=80*math.sin(g),1500-80*math.cos(g)
def upd(n,cut,note):
    a=w(n); c=a.cut(cut); print(n,"lock hole removed",round(a.Volume-c.Volume),c.isValid(),len(a.Solids),len(c.Solids)); M.put(n,to_local(c,cont_of(n)),mass=round(keep(n)["Mass_kg"]*c.Volume/a.Volume,5),note=(keep(n).get("Note") or "")+note)
upd("Fork_Arm_L",xc(6.05,490,580,LY,LZ),"; 12 mm reamed hole for the altitude service lock"); upd("Fork_DogPathPad_L",xc(6.5,490,580,LY,LZ),"; hole for the service lock"); upd("Fork_StopGuard_L",xc(6.5,470,580,LY,LZ),"; hole for the service lock")
OFF=22.0      # drawn in the open (parked) position
lp=fuse([xc(6.0,486+OFF,570+OFF,LY,LZ),xc(8.0,570+OFF,592+OFF,LY,LZ)]).cut([xc(.8,486,600,LY,LZ-6.4)]); lp=try_steps(lp,lambda s:[e for e in s.Edges if abs(e.BoundBox.XMin-592-OFF)<.01 or abs(e.BoundBox.XMin-486-OFF)<.01],[1.5,1.0],"lock")
M.put("Alt_ServiceLock",to_local(lp,cont_of("Fork_Arm_L")),like="Fork_StopGuard_L",mat="wire_red",mass=round(lp.Volume*STL,5),note="altitude service lock, 12 mm hardened steel pin with a red knob, captive in the left arm (ball detent, two positions). Push it in with the tube level before the carbon cage comes off: without the cage the tube is heavy at the back and would swing. Pull it out before slewing. Drawn in the open position",extra=dict(Assembly="Fork"))
M.save()
# engaged check: angle at which the dog meets the pin
eng=xc(6,486,570,LY,LZ); dg=to_global(shp("Trunnion_StopDog_L"),"OTA_Origin")
for alt in(-4,-2,0,1,2,3,4,5,6):
    q=dg.copy(); q.rotate(V(0,0,1500),V(1,0,0),38-alt); print("lock: altitude",alt,"gap",round(q.distToShape(eng)[0],2),"parked gap",round(q.distToShape(lp)[0],2))
