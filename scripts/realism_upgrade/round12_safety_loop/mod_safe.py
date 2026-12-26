"""Round 12: safety loop (a switch at each of the six cage clamps, a switch on the red altitude lock, the wiring between them) and strain relief of the
sky camera's cable. Tube frame = OTA_Origin, mm. Clamp frame: x outwards, y along the wall, z along the tube from the joint face (z = 440).
Run: GB_EXT=ext freecadcmd mod_safe.py"""
from r3lib import *
M=Module("safe"); P=IDX["parts"]; XA=235.0; ZJ=440.0; ALU=2.70e-6; STL=7.85e-6; R0=255.0; XT,YT=205.0,255.0
EST="Part, size and mass are estimates until bought"
SW="Omron D2HW class sealed subminiature snap-action switch, normally-closed contact, IP67, with moulded leads (2 A at 12 V DC, minimum load 1 mA at 5 V DC)"
def keep(n): return P[n]["props"]
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def zc(r,z0,z1,x=0,y=0): return Part.makeCylinder(r,z1-z0,V(x,y,z0),V(0,0,1))
def xc(r,x0,x1,y,z): return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def yc(r,x,y0,y1,z): return Part.makeCylinder(r,y1-y0,V(x,y0,z),V(0,1,0))
mir=lambda s: s.mirror(V(0,0,0),V(1,0,0)); side=lambda s,t: s if t=="L" else mir(s)
def new(n,s,like,mat,mass,note,asm,std=""): M.put(n,s,like=like,mat=mat,mass=round(mass,5),note=note,extra=dict(Assembly=asm,StandardPart=std))
def lead(pts,ro,r,dr=60.0):
    q=[V(*p) for p in pts]; E=[]; cur=q[0]; rm=1e9
    for i in range(1,len(q)-1):
        a=q[i-1]-q[i]; b_=q[i+1]-q[i]; la,lb=a.Length,b_.Length; a.normalize(); b_.normalize(); th=a.getAngle(b_)
        if math.pi-th<1e-3: continue
        rr=min(r.get(i,dr),(.9 if i==1 else .49)*la*math.tan(th/2),(.9 if i==len(q)-2 else .49)*lb*math.tan(th/2)); rm=min(rm,rr); t=rr/math.tan(th/2); p1,p2=q[i]+a*t,q[i]+b_*t
        bi=(a+b_).normalize(); c=q[i]+bi*(rr/math.sin(th/2)); E+=[Part.makeLine(cur,p1)] if (p1-cur).Length>1e-6 else []; E.append(Part.Arc(p1,c-bi*rr,p2).toShape()); cur=p2
    E.append(Part.makeLine(cur,q[-1])); w=Part.Wire(E); s=w.makePipeShell([Part.Wire([Part.makeCircle(ro,q[0],(q[1]-q[0]).normalize())])],True,False)
    if s.Volume<0: s.reverse()
    print("lead",round(w.Length),"mm tightest",round(rm,1),s.isValid(),len(s.Solids)); return s,w.Length
def fr(a): 
    if a==90: return App.Matrix(0,-1,0,XT, 1,0,0,YT, 0,0,1,ZJ, 0,0,0,1)
    if a==270: return App.Matrix(0,1,0,XT, -1,0,0,-YT, 0,0,1,ZJ, 0,0,0,1)
    return App.Matrix(1,0,0,XA+R0, 0,1,0,0, 0,0,1,ZJ, 0,0,0,1)
CL=[(1,0,"Cage_Lug"),(2,90,"Cage_Lug_Top"),(3,270,"Cage_Lug_Bottom")]
def stad(L,w,z0,z1): return box(-w/2,w/2,-(L-w)/2,(L-w)/2,z0,z1).multiFuse([zc(w/2,z0,z1,0,-(L-w)/2),zc(w/2,z0,z1,0,(L-w)/2)]).removeSplitter()

# ================= clamp switch, clamp frame (drawn with the clamp closed)
YS=-10.65; SX=(-3.25,3.25)
cut=[zc(9.5,-23,-8.0),zc(9.35,-8.1,-7.0).cut(zc(7.7,-9,-6)),zc(10.1,-11.7,-10.7),box(-3,3,-12.1,-8,-19.5,-8.3),box(-6.9,6.9,-13.5,-7.8,-19.5,-12.6),xc(1.8,-19,-6.5,YS,-16.3)]+[yc(.8,x,-16.2,-13.4,-17.6) for x in SX]
hole=xc(1.8,-19,-14,YS,-16.3)
ring=zc(9.2,-10.0,-8.0).fuse(box(-2.5,2.5,-11.9,-8,-10.0,-8.5)).cut(stad(14.6,6.8,-12,-7)).removeSplitter()
wave=zc(9.2,-7.98,-7.05).cut(zc(7.8,-9,-6)); clip=zc(10.0,-11.6,-10.8).cut(zc(8.0,-13,-9)).cut(box(-4.2,4.2,-12,-5,-13,-9))
sw=box(-6.65,6.65,YS-2.65,YS+2.65,-19.8,-12.8).fuse(zc(.9,-12.8,-10.05,0,YS)).cut([yc(1.05,x,-14,-7,-17.6) for x in SX])
scr=Part.makeCompound([yc(1.0,x,-16.0,-8.0,-17.6).fuse(yc(1.9,x,-8.0,-6.7,-17.6)).cut(yc(.75,x,-7.5,-6,-17.6)) for x in SX])
pigw=[]
for dy in(-.75,.75): pigw.append(lead([(-6.65,YS+dy,-16.3),(-21.6,YS+dy,-16.3),(-21.6,YS+dy,-23.0),(-20.8,YS+dy,-27.2)],.6,{1:3.2,2:6})[0])
splice=yc(2.2,-20.8,YS-7,YS+7,-28.0)
for t in "LR":
    for k,a,L in CL:
        F=fr(a); o="%d_%s"%(k,t); LK=L+"_"+t; s0=shp(LK); s1=side(side(s0,t).cut([place(c,F) for c in cut]),t); print(LK,len(s1.Solids),s1.isValid(),round(s0.Volume-s1.Volume))
        M.put(LK,s1,mass=round(s1.Volume*ALU,5),note=keep(LK)["Note"]+"; the pocket under the slot holds the clamp switch of the safety loop: 8 mm of metal stays under the clamp force")
        new("Cage_Switch_Ring_"+o,side(place(ring,F),t),LK,"steel",ring.Volume*STL,"hardened floating ring, 2 mm: the T-head of the clamp bolt pulls on it. Only a closed, hooked clamp (about 1.3 kN) lifts it 0.6 mm onto its seat and frees the switch; a wave spring (about 60 N) pushes it back onto the switch as soon as the clamp lets go or is not hooked. [CALC, to be tried on the first real clamp]","Cage_Joint")
        new("Cage_Switch_Spring_"+o,side(place(wave,F),t),LK,"steel",.0008,"wave spring for a 19 mm bore, about 60 N, stainless, drawn pressed flat as a ring. "+EST,"Cage_Joint")
        new("Cage_Switch_Clip_"+o,side(place(clip,F),t),LK,"steel",clip.Volume*STL,"retaining ring for a 19 mm bore: keeps the floating ring in the lug when the cage is off","Cage_Joint")
        new("Sw_CageClamp_"+o,side(place(sw,F),t),LK,"delrin_black",.0012,"safety loop: opens when this clamp is not closed, not hooked or gone. The spring of the ring pushes the contact open; a closed clamp frees it. Set with a shim at assembly. "+EST,"Cage_Joint",SW)
        new("Scr_CageSwitch_"+o,side(place(scr,F),t),LK,"steel",.0005,"two ISO 1207 M2 x 8, A2-70, clamp switch into the lug","Cage_Joint","ISO 1207 - M2 x 8 - A2-70")
# ---- loop lead inside the housing: junction box -> bottom, outer, top clamp of the left side -> across the top -> right side -> junction box
RI=234.2; ZI=412.0; q=lambda a,r=RI,z=ZI:(XA+r*math.cos(math.radians(a)),r*math.sin(math.radians(a)),z)
pts=[(16,-198,-105),(16,-229.5,-105),(150,-229.5,-105),(150,-229.5,-60),(150,-234.2,-10),(150,-234.2,ZI),(XT,-234.2,ZI),(XA,-234.2,ZI)]
pts+=[q(a) for a in range(-84,90,6)]+[(XA,234.2,ZI),(XT,234.2,ZI),(0,234.2,ZI)]
s,LN=lead(pts,1.2,{1:8,2:10,3:10,5:10}); wm=1.45e-6
PG=[place(p,fr(a)) for k,a,L in CL for p in pigw+[splice]]
for t in "LR":
    c=Part.makeCompound([side(x,t) for x in [s]+PG]); m=s.Volume*wm+.002+.0009
    new("Cbl_Loop_"+t,c,"Cbl_Heater_Wall_"+t,"cable_pur",m,"safety loop, %s half, %.1f m: one 0.25 mm2 wire in a 2.4 mm sheath, 12 V through a 1 kohm resistor in the tube junction box, through the three clamp switches of this side one after the other, joined to the other half at the top. A broken wire, a short to the frame or a pulled plug stops the motors like an open clamp"%({"L":"left","R":"right"}[t],LN/1000),"Tube_Wiring")
sh=shp("Housing_Shell"); sh2=sh.cut([side(place(hole,fr(a)),t) for k,a,L in CL for t in "LR"]); print("shell",len(sh.Solids),len(sh2.Solids),sh2.isValid(),round(sh.Volume-sh2.Volume))
M.put("Housing_Shell",sh2,mass=round(keep("Housing_Shell")["Mass_kg"]*sh2.Volume/sh.Volume,5),note=keep("Housing_Shell")["Note"]+"; six 3.6 mm holes behind the lugs for the clamp-switch wires, sealed")
bh=shp("Housing_Bulkhead"); b2=bh.cut([zc(2.0,-100,-60,x,-229.5) for x in(-150,150)]); print("bulkhead",round(bh.Volume-b2.Volume),b2.isValid())
M.put("Housing_Bulkhead",b2,mass=round(keep("Housing_Bulkhead")["Mass_kg"]*b2.Volume/bh.Volume,5),note=keep("Housing_Bulkhead")["Note"]+"; two 4 mm holes for the safety loop, sealed round the wire")
M.put("Tube_JunctionBox",shp("Tube_JunctionBox"),note=keep("Tube_JunctionBox")["Note"]+"; holds the 1 kohm, 0.5 W resistor that feeds the safety loop from the 12 V heater supply. The loop goes to the fork on contact J16-3 of the tube connector, which only doubled the 12 V supply of the eyepiece heaters (both heaters, 0.25 A, now share the wire of J16-1)")

# ================= lock switch, world frame
w=lambda n: to_global(shp(n),cont_of(n)); FA="Fork_Arm_L"; C=cont_of(FA); g=math.radians(19.6); LY,LZ=80*math.sin(g),1500-80*math.cos(g); OFF=22.0; EX=14.0; XG=574.0
lp=fuse([xc(6.0,486+OFF,570+EX+OFF,LY,LZ),xc(8.0,570+EX+OFF,592+EX+OFF,LY,LZ)])
gr=revolve([(5.0,-1.2),(7.0,-3.2),(7.0,3.2),(5.0,1.2)]); gr=place(gr,frame(V(XG,LY,LZ),V(1,0,0),V(0,1,0)))
lp=lp.cut([gr,xc(.8,486,600+EX,LY,LZ-6.4) if False else xc(.8,596+EX,650,LY,LZ)]); lp=try_steps(lp,lambda s:[e for e in s.Edges if abs(e.BoundBox.XMin-592-EX-OFF)<.01 or abs(e.BoundBox.XMin-486-OFF)<.01],[1.5,1.0],"lock")
print("lock",len(lp.Solids),lp.isValid(),lp.BoundBox)
M.put("Alt_ServiceLock",to_local(lp,C),mass=round(lp.Volume*STL,5),note=keep("Alt_ServiceLock")["Note"].replace("Pull it out before slewing.","Pull it right out before slewing: the motors stay off until it is (switch Sw_AltLock)."))
bk=xc(10.0,567,582,LY,LZ).fuse(box(567,582,LY-15,LY+15,LZ-24,LZ-4)).removeSplitter(); SY=(-11.0,11.0)
bk=bk.cut([xc(6.1,560,590,LY,LZ),box(571.2,576.8,LY-6.8,LY+6.8,LZ-30,LZ-6.0)]+[c for y in SY for c in(xc(2.25,560,590,LY+y,LZ-17),xc(4.1,577.8,590,LY+y,LZ-17))]+[xc(.8,576,582.5,LY+y,LZ-11.2) for y in SX]+[xc(1.05,576.7,590,LY+y,LZ-11.2) for y in SX])
bk=try_steps(bk,lambda s:[e for e in s.Edges if e.BoundBox.XLength>14 and e.BoundBox.ZMax<LZ-23],[3.0,2.0],"block"); print("block",len(bk.Solids),bk.isValid(),round(bk.Volume*ALU,4))
new("Alt_Lock_SwitchBlock",to_local(bk,C),FA,"alu_black",bk.Volume*ALU,"switch block, 6061-T6, black anodised: sits on the outside of the left arm round the red lock pin, two M4 screws; holds the lock switch from below, so water runs out","Fork")
arm=w(FA); a2=arm.cut([xc(1.65,557.5,568,LY+y,LZ-17) for y in SY]+[xc(3.5,556,570,10,1372)]); print("arm",len(arm.Solids),len(a2.Solids),a2.isValid(),round(arm.Volume-a2.Volume))
M.put(FA,to_local(a2,C),mass=round(keep(FA)["Mass_kg"]*a2.Volume/arm.Volume,5),note=keep(FA)["Note"]+"; two M4 holes for the switch block of the lock and a 7 mm hole with a grommet for its lead")
for i,y in enumerate(SY): new("Scr_AltLock_%d"%(i+1),to_local(fuse([xc(2.0,559.8,577.8,LY+y,LZ-17),xc(3.5,577.8,581.8,LY+y,LZ-17)]).cut(xc(1.6,579.5,583,LY+y,LZ-17)),C),FA,"steel",.0024,"ISO 4762 M4 x 18, A2-70, switch block into the arm, 7 mm engaged","Fork","ISO 4762 - M4 x 18 - A2-70")
bd=box(571.35,576.65,LY-6.65,LY+6.65,LZ-13.4,LZ-6.4).fuse(zc(.9,LZ-6.4,LZ-5.03,XG,LY)).cut([xc(1.05,570,580,LY+y,LZ-11.2) for y in SX])
new("Sw_AltLock",to_local(bd,C),FA,"delrin_black",.0012,"safety loop: closed only while the red lock is pulled right out, when the plunger stands in the groove of the pin. The first 1 to 2 mm of pushing the pin in forces the contact open and switches both motors off. "+EST,"Fork",SW)
new("Scr_AltLockSwitch",to_local(Part.makeCompound([xc(1.0,571.9,581.9,LY+y,LZ-11.2).fuse(xc(1.0,581.9,582.0,LY+y,LZ-11.2)) for y in SX]),C),FA,"steel",.0005,"two set screws ISO 4766 M2 x 10, through the block into the switch's mounting holes","Fork","ISO 4766 - M2 x 10 - A2-70")
sl,L2=lead([(XG,LY,LZ-13.4),(XG,LY,LZ-32),(573,10,1372),(552,10,1372),(549,-20,1366),(546.5,-84,1361)],1.6,{1:14,2:7,3:9,4:30})
new("Cbl_LockSwitch",to_local(sl,C),"Cbl_AnvilSwitch","cable_pur",.0035,"lead of the lock switch, 2 x 0.25 mm2, PUR, 3.2 mm, %.2f m: through a grommet into the hollow left arm, where the loop wire of the tube lead is cut and both ends are joined to it"%(L2/1000),"Cables")
gm=xc(5.0,567.05,568.6,10,1372).fuse(xc(3.45,561,567.05,10,1372)).cut(xc(1.65,555,575,10,1372)); new("Fork_LockLeadGrommet",to_local(gm,C),FA,"rubber",.0002,"rubber grommet, 7 mm hole, 3.2 mm lead","Fork")
M.put("Cbl_Tube_Fork",shp("Cbl_Tube_Fork"),note=keep("Cbl_Tube_Fork")["Note"]+"; the conductor of J16-3 now carries the safety loop: it passes through the lock switch in the arm and ends on J20-3 of the board")

# ================= strain relief of the sky camera's cable
AS="Plate_Solver"; LKC="PSC_CableClip_1"
def pol(R,a,z): a=math.radians(a); return (XA+R*math.cos(a),R*math.sin(a),z)
TH=-31.75; RC=233.0; AC=math.degrees(math.asin(27/RC)); XC=pol(RC,AC,0)[0]; ZC=(830.0,852.0); PX,PY=496.0,27.0
Bp=[pol(251,TH,482),pol(251,TH,503),pol(229,TH,565),pol(229,TH,698)]
n=5; Bp+=[pol(229.6+(RC-229.6)*i/n,TH+(AC-TH)*i/n,698+(792-698)*i/n) for i in range(1,n)]+[(XC,27,792),(XC,27,870),(PX,PY,926),(PX,PY,982)]
s,LB=lead(Bp,2.4,{1:60,2:60,3:40,8:40},60)
M.put("PSC_Cbl_24V_Cam",s,mass=round(s.Volume*keep("PSC_Cbl_24V_Cam")["Mass_kg"]/shp("PSC_Cbl_24V_Cam").Volume,5),note="24 V lead, camera part, %.1f m, along the left tube in three clips and a clamp, with a plug at each end; the last 125 mm to the camera run in one easy curve, so the plug can be pulled without moving the clamp"%(LB/1000))
for i,z0 in((1,664),(2,628),(3,592)):
    n_="PSC_CableClip_%d"%i; c=shp(n_); M.put(n_,c.translated(V(0,0,z0-c.BoundBox.Center.z)))
FC=App.Matrix(math.cos(math.radians(AC)),-math.sin(math.radians(AC)),0,XA, math.sin(math.radians(AC)),math.cos(math.radians(AC)),0,0, 0,0,1,0, 0,0,0,1)
def prism(r0,r1,hw,rr):
    b=box(r0,r1,-hw,hw,*ZC); return try_steps(b,lambda s:[e for e in s.Edges if e.BoundBox.XLength>r1-r0-.01],[rr],"clamp")
base=prism(215,RC-.4,14,4).cut([zc(224.25,800,900),zc(3.4,800,900,RC,0)]+[xc(1.25,226.6,240,y,z) for y in(-8.5,8.5) for z in(841.0,)])
cap=prism(RC+.4,RC+5.4,14,4); cap=try_steps(cap,lambda s:[e for e in s.Edges if e.BoundBox.XMin>RC+5.3],[1.2,.8],"cap").cut([zc(3.4,800,900,RC,0)]+[xc(1.7,230,250,y,841.0) for y in(-8.5,8.5)])
slv=zc(3.38,ZC[0]-1.5,ZC[1]+1.5,RC,0).cut(zc(2.42,800,900,RC,0))
new("PSC_Relief_Base",place(base,FC),LKC,"alu_black",base.Volume*ALU,"cable clamp of the sky camera, lower half, 6061-T6, black anodised, bonded to the left carbon tube with 3M VHB tape 125 mm below the plug: a pull on the cable ends here and never reaches the plug",AS)
new("PSC_Relief_Cap",place(cap,FC),LKC,"alu_black",cap.Volume*ALU,"cable clamp, upper half, two M3 screws; 0.8 mm gap left so that the screws grip the cable",AS)
new("PSC_Relief_Sleeve",place(slv,FC),LKC,"rubber",slv.Volume*1.2e-6,"rubber sleeve round the cable in the clamp",AS)
for i,y in enumerate((-8.5,8.5)): new("Scr_PSC_Relief_%d"%(i+1),place(xc(1.5,RC-4.6,RC+5.4,y,841).fuse(xc(2.75,RC+5.4,RC+8.4,y,841)).cut(xc(1.25,RC+7,RC+9,y,841)),FC),LKC,"steel",.0009,"ISO 4762 M3 x 10, A2-70, cap into the lower half of the cable clamp",AS,"ISO 4762 - M3 x 10 - A2-70")
bt=revolve([(2.42,944),(3.3,944),(4.7,972),(5.6,974),(5.6,977.9),(2.42,977.9)]).cut([revolve([(2.9+.05*(z-946)*.9,z),(7,z),(7,z+1.6),(2.9+.05*(z-946)*.9,z+1.6)]) for z in(949,953.5,958,962.5,967)])
bt=bt.translated(V(PX,PY,0)); print("boot",len(bt.Solids),bt.isValid())
new("PSC_Relief_Boot",bt,LKC,"rubber",bt.Volume*1.2e-6,"ribbed bend-relief boot, 34 mm, moulded to the back of the camera's plug: the cable cannot fold where it enters the plug",AS)
rc=box(499.0,520.5,-7.0,-1.2,1053.5,1064.5).cut([box(490,517.3,-10,3,1058.7,1059.4)]); rc=try_steps(rc,lambda s:[e for e in s.Edges if e.BoundBox.YLength>5.7 and e.BoundBox.XMin>520],[2.0],"ribbon")
new("PSC_Relief_Ribbon",rc,LKC,"delrin_black",rc.Volume*1.41e-6,"clip for the camera's flat cable, bonded to the side of the Raspberry Pi case: holds the flat cable so that its small connector on the camera board carries no pull",AS)
M.save()
# checks of the moving parts
eng=lp.translated(V(-OFF,0,0)); print("lock pushed in: gap to the block",round(eng.distToShape(bk)[0],2),"knob to block",round(584-582,2))
for mv in(0,-1,-1.5,-2,-3,-10,-22):
    q_=lp.translated(V(mv,0,0)); l=Part.makeLine(V(XG,LY,LZ-14),V(XG,LY,LZ)); e=[k for k in l.common(q_).Edges]; print("pin moved",mv,"pin surface under the plunger at radius",round(LZ-min(k.BoundBox.ZMin for k in e),2))
