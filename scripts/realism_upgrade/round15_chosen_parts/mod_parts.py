"""Round 15 (27 December 2026): the owner's part choices. ODU MINI-SNAP connector pair, HIWIN Z1 guide blocks, five eyepiece pairs.
Shapes in their container's frame, mm.  Run: freecadcmd mod_parts.py"""
from r3lib import *
import cablelib as cl, numpy as np
M=Module("parts15"); P=IDX["parts"]
def note(n): return P[n]["props"].get("Note") or ""
def mass(n): return P[n]["props"].get("Mass_kg") or 0
SP=lambda t:dict(StandardPart=t)
# ================================================================ 1 tube connector
C0=V(0,330,710); D=V(0,-0.529,-0.849); D.normalize(); AXM=mat_axes(C0,D,V(1,0,0).cross(D),(1,0,0))      # local: z = +x of the fork, x = down the arm
Q=lambda s:place(s,AXM); L=lambda u,z,y=0:np.array(AXM.multVec(V(u,y,z)))
PR=640.0                # panel: inner face (the flange rests on it); 4 mm thick
FR=PR+11.0              # front end of the receptacle (C = 11)
cup=shp("Alt_BearingCover_L"); v0=cup.Volume
cup=cup.cut(Q(cyl(13.5,21,601.0)))
hub=revolve([(13.5,617.5),(22.0,617.5),(22.0,621.5),(19.5,621.5),(18.23,622.03),(17.5,623.3),(17.5,643.0),(16.5,644.0),(0,644.0),(0,PR),(13.5,PR)])
cut=cyl(10.05,8,PR-2).common(Part.makeBox(18.1,40,8,V(-9.05,-20,PR-2)))
cup=cup.fuse(Q(hub.cut(cut))).removeSplitter(); m=mass("Alt_BearingCover_L")*cup.Volume/v0
print("cup",cup.isValid(),len(cup.Solids),"dV",round(cup.Volume-v0),"kg",round(m,4))
M.put("Alt_BearingCover_L",cup,mass=round(m,5),note="cup over the end of the left trunnion: spigot holds the bearing, slotted boss carries the encoder stator, bore 27 mm so that the cup slides off over the receptacle; a collar, 35 mm, carries the tube connector on a 4 mm panel (cut-out 20.1 mm with 18.1 mm across the flats, flats square to the arm); gland hole in the tail for the fork-side lead")
clip=revolve([(3.6,605.5),(13.0,605.5),(13.45,605.95),(13.45,613.05),(13.0,613.5),(8.0,613.5),(3.6,609.5)]).cut(Part.makeBox(20,1.5,10,V(0,-.75,604.5)))
M.put("Alt_TwistClip",Q(clip),mass=0.0035,note="ends the free length of the tube lead; grommet in the trunnion flange to this clip = 125.5 mm is a controlled dimension on the drawing (twist rate at the stops follows from it, R7.3): unchanged by the new connector. The wires fan out in its cone to the solder cups behind it",
  extra=SP("Split bush PA6, 26.9 / 7.2 mm x 8 mm, slotted, with a cone in its outer half, pressed into the 27 mm bore of the encoder boss (machined)"))
# receptacle, style 8 size 3: L1 32, housing 26.5, M20 x 1, D2 26, across flats 18, C 11
rec=revolve([(7.4,FR-26.5),(8.5,FR-26.5),(8.5,PR-4.1),(12.2,PR-4.1),(13.0,PR-3.2),(13.0,PR-.3),(12.7,PR),(10.0,PR),(10.0,FR-.5),(9.5,FR),(7.7,FR),(7.7,PR-4.6),(7.4,PR-4.6)])
flat=Part.makeBox(20,40,FR-PR-5.4,V(9.0,-20,PR)); rec=rec.cut([flat,flat.mirror(V(),V(1,0,0))])
rec=rec.cut([revolve([(9.45,z),(10.3,z),(10.3,z+.5),(9.85,z+.5)]) for z in np.arange(PR+5.8,FR-.8,1.0)])
rec=rec.cut(Part.makeCylinder(.9,.4,V(-9.0,0,FR-.3),V(0,0,1)))
M.put("Alt_QD_Receptacle",Q(rec),mass=.0295,mat="chrome",note="tube connector, panel half, on the end of the tube's lead and on the altitude axis: put in from inside the cup, held by the nut on the outside; chosen on 27 December 2026. Watertight also when unplugged. The cup slides off over it once the nut is undone. Whole part 44.5 g (data sheet), here split over shell, insert, contacts and nut",
  extra=SP("ODU MINI-SNAP series F size 3, receptacle style 8, G83F1C-P24LFG0-0000: 24 sockets, solder cups, coding 1, IP68, M20 x 1, panel up to 6 mm, nut 6.5 N m, brass, matt chrome"))
rings=((5.35,14),(3.1,8),(1.0,2)); pos=[(r*math.cos(2*math.pi*(k+.5*j)/n),r*math.sin(2*math.pi*(k+.5*j)/n)) for j,(r,n) in enumerate(rings) for k in range(n)]
ins=revolve([(0,FR-26.4),(7.35,FR-26.4),(7.35,PR-4.7),(6.3,PR-4.7),(6.3,PR+5.5),(0,PR+5.5)]).cut([Part.makeCylinder(.56,30,V(x,y,FR-28),V(0,0,1)) for x,y in pos])
M.put("Alt_QD_Insert",Q(ins),mass=.005,note="contact insert of the receptacle, 24 ways, PEEK",extra=SP("part of the ODU receptacle"))
cn=[Part.makeCylinder(.55,PR+5.3-(FR-32),V(x,y,FR-32),V(0,0,1)).cut(Part.makeCylinder(.36,4.5,V(x,y,PR+.9),V(0,0,1))).cut(Part.makeCylinder(.42,2.5,V(x,y,FR-32.1),V(0,0,1))) for x,y in pos]
M.put("Alt_QD_Contacts",Q(Part.makeCompound(cn)),mass=.003,note="24 gold-plated sockets, 0.7 mm, with solder cups",extra=SP("part of the ODU receptacle"))
nut=revolve([(10.02,PR+4),(12.0,PR+4),(12.5,PR+4.5),(12.5,PR+9.2),(11.4,PR+10.4),(10.02,PR+10.4)]); nut=nut.cut([Part.makeCylinder(2.2,12,V(13.9*math.cos(math.pi*k/3),13.9*math.sin(math.pi*k/3),PR+5.2),V(0,0,1)) for k in range(6)])
M.put("Alt_QD_LockRing",Q(nut),mass=.007,mat="chrome",note="nut of the receptacle, on the outside of the cup's collar: 6.5 N m with the maker's wrench; undone only when the cup comes off",extra=SP("part of the ODU receptacle: nut M20 x 1, 25 mm"))
# right-angle plug: L1 59.7, L2 44.6, 18 mm, cable outlet 17.4 mm from the back end, 32 mm below the axis
G=FR+.1; B=G+44.6; EL=B-17.4
body=revolve([(6.7,G-15.1),(7.0,G-15.1),(7.55,G-14.5),(7.55,G-9),(7.35,G-9),(7.35,G),(8.6,G),(9.0,G+.4),(9.0,B-4.6),(8.4,B-4.6),(8.4,B-4.0),(8.9,B-4.0),(8.9,B-1.0),(7.9,B),(0,B),(0,G+3),(6.7,G+3)])
body=body.cut([revolve([(8.45,G+z),(9.2,G+z),(9.2,G+z+1.1),(8.45,G+z+1.1)]) for z in (4.5,7.6,10.7,13.8,16.9)])
hx=lambda af,x0,h:Part.Face(Part.makePolygon([V(x0,af/math.sqrt(3)*math.cos(math.pi*k/3),EL+af/math.sqrt(3)*math.sin(math.pi*k/3)) for k in range(7)])).extrude(V(h,0,0))
xc=lambda r,x0,h:Part.makeCylinder(r,h,V(x0,0,EL),V(1,0,0))
arm=fuse([xc(8.0,0,10.5),hx(16.0,10.5,4.0).common(xc(9.0,10.5,4.0)),xc(8.0,14.5,4.0),xc(8.5,18.5,13.5),xc(6.4,32.0,8.5),Part.makeCone(6.4,7.4,1.2,V(40.5,0,EL),V(1,0,0)),xc(7.4,41.7,1.4)])
arm=arm.cut([Part.makeBox(5,20,20,V(24.5,-10,EL+s)) for s in (7.5,-27.5)])
pl=fuse([body,arm]).cut([xc(3.55,8.0,60),Part.makeCylinder(.9,.5,V(-9.0,0,G+2.2),V(1,0,0))])
mp=.075; print("plug",pl.isValid(),len(pl.Solids),"cm3",round(pl.Volume/1000,2),"solid brass would be",round(pl.Volume*8.5e-6,3),"kg")
M.put("Alt_QD_Plug",Q(pl),mass=mp,note="tube connector, cable half, right-angle, on the fork's lead: take the grooved sleeve and pull straight out, and the tube's lead is free, no tools; red dots in line to push it in; rated for 5,000 matings, watertight when mated; chosen on 27 December 2026. Mass is an estimate, the data sheet gives none",
  extra=SP("ODU MINI-SNAP series F size 3, right-angle push-pull plug, W43F1C-P24MFG0-700S: 24 pins, solder cups, coding 1, IP68 mated, for cable 6.5 to 7.0 mm, 59.7 x 41 x 18 mm, brass, matt chrome"))
br=Part.makeCylinder(8.6,8.5,V(33.0,0,EL),V(1,0,0)).fuse([Part.makeCone(8.6,7.9,3.0,V(41.5,0,EL),V(1,0,0)),Part.makeCone(7.9,4.7,30.5,V(44.5,0,EL),V(1,0,0))]).removeSplitter()
br=br.cut([xc(3.45,30,60),xc(6.45,32.9,7.6),Part.makeCone(6.45,7.45,1.2,V(40.5,0,EL),V(1,0,0)),xc(7.45,41.7,1.5)])
print("bend relief",br.isValid(),len(br.Solids),round(br.Volume*1.2e-6,4))
M.put("Alt_QD_PlugCollet",Q(br),mass=round(br.Volume*1.2e-6,4),mat="rubber",note="bend relief of the plug, pushed over the groove of its back nut; a separate order number",extra=SP("ODU silicone bend relief size 3, 703.023.208.965.060, black, 42 mm, for cable 6 to 7 mm"))
M.remove("Alt_QD_ReleaseRing")
# leads
def ring_path(n,k=400):
    f=[q for q in shp(n).Faces if type(q.Surface).__name__=="BSplineSurface"][0]; a,b,c,e=f.ParameterRange; R=[]
    for i in range(k+1):
        ps=[f.valueAt(a+(b-a)*i/k,c+(e-c)*j/12) for j in range(12)]; R.append([sum(getattr(p,q) for p in ps)/12 for q in "xyz"])
    return np.array(R)
T=cl.resample(ring_path("Cbl_Tube_Twist"),2.0); T=T if T[-1][0]>T[0][0] else T[::-1]; T=T[T[:,0]<609.0]; T=np.vstack([T,[[609.6,*T[-1][1:]]]])
tw=cl.tube_solid(T,3.5); cn_=cont_of("Cbl_Tube_Twist"); wires=[]
for x,y in pos:                                            # the 24 wires fan out to the solder cups
    a_,b_=V(x*.5,y*.5,609.2),V(x,y,FR-32.1); w=Part.makeCylinder(.47,(b_-a_).Length,a_,b_-a_).fuse(Part.makeCylinder(.3,1.6,V(x,y,FR-32.3),V(0,0,1))); wires.append(xform(Q(w),"AZ_Axis",cn_))
print("wire end gap to sleeve",[round(w.distToShape(tw)[0],3) for w in wires[:3]]); tw=tw.fuse(wires); tw=tw if len(tw.Solids)==1 else Part.makeCompound(tw.Solids); print("twist with wires",tw.isValid(),len(tw.Solids))
M.put("Cbl_Tube_Twist",tw,mass=round(mass("Cbl_Tube_Twist")*1.0,5),ang=14); print("twist lead end",tw.BoundBox.XMax,"solids",len(tw.Solids))
R=ring_path("Cbl_Tube_Fork"); R=R if R[-1][0]>R[0][0] else R[::-1]; GR=122.0; e=L(GR,592.0); k=int(np.argmin(np.linalg.norm(R-e,axis=1))); print("old path passes the gland at",np.round(R[k]-e,2)); l0=cl.arclen(R)[-1]
RB=46.0; new=[L(GR,z) for z in np.arange(604.0,EL-RB,2.5)]+[L(GR-RB+RB*math.cos(a),EL-RB+RB*math.sin(a)) for a in np.arange(0,math.pi/2+1e-6,math.radians(3))]+[L(u,EL) for u in np.arange(GR-RB-2.5,14,-2.5)]
k1=int(np.argmin(np.linalg.norm(R-L(GR,588.0),axis=1))); X=np.vstack([R[k1-1:k1+1],new]); X=cl.gentle_smooth(cl.resample(X,2.0),6,3); cs=cl.centre_curve(X)
z0=(np.array(AXM.inverse().multVec(V(*X[1]))))[2]; old=shp("Cbl_Tube_Fork").cut(Q(Part.makeBox(150,40,90,V(-20,-20,z0+1.0))))
old=max(old.Solids,key=lambda q:q.Volume); piece=cl.tube_solid(X,3.4); s=old.fuse(piece); s=s if len(s.Solids)==1 else Part.makeCompound(s.Solids)
l1=old.Volume/(math.pi*3.4**2)+cs.length()-z0*0; print("fork lead solids",len(s.Solids),s.isValid(),"length",round(l0),"->",round(s.Volume/shp("Cbl_Tube_Fork").Volume*l0),"smallest radius of the new part",round(cl.curve_rmin(cs),1))
M.put("Cbl_Tube_Fork",s,mass=round(mass("Cbl_Tube_Fork")*s.Volume/shp("Cbl_Tube_Fork").Volume,5),note=note("Cbl_Tube_Fork").replace("quick-disconnect plug","ODU plug"),ang=14)
pl_,ink=sticker(58,15,2.0,[("Tube Cable",5.0,0,2.9,"c",FONT),("Pull grooved sleeve to release",3.3,0,-3.4,"c",FONT)],0.25)
LM=mat_axes((621.5,330,710+35),(0,1,0),(0,0,1),(1,0,0)); M.put("Lbl_Tube_Quick_Disconnect",place(pl_,LM)); M.put("Lbl_Tube_Quick_Disconnect_Text",place(ink,LM),lin=0.02)
# ================================================================ 2 guide blocks: same shape, other preload class
for n in [q for q in P if q.startswith("IPD_GuideBlock_")]:
    M.put(n,shp(n),mass=mass(n),note="light preload Z1, chosen on 27 December 2026: no maker offers medium preload in this size. 94.4 % of units then meet every alignment limit at every corner, against the target of 95 %: a deviation accepted by the owner, not a pass (dvp/revN/calc/align_light_preload)",
      extra=SP("Miniature linear guide block HIWIN MGN9C, stainless, accuracy class P, light preload Z1 (0.02 C)"))
# ================================================================ 3 eyepieces
LK="Pier_AccessoryTray"; C=V(0,-330,0); ZT=521.0; REC=2.5; RPC=177.0; dp=17.6
O=V(32.5,101.234744,-215.067191); A=V(0,1,-1); A.normalize(); IM=frame(O,A,V(1,0,0)).inverse(); barrel=place(shp("Eyepiece_Barrel_L"),IM)
SRC="Chosen on 27 December 2026"
# f: shoulder r, body r, body height, eye lens r, eyecup r, mass, product, description, grip start/end, accent
EP={40:(20.0,22.0,56,15.0,22.5,.18,"Celestron Omni 40 mm","Ploessl type, 132x; body size NOT published: drawn 44 mm wide, provisional until a sample is measured",9.6,34.72,37.92),
    32:(18.6,20.3,44,12.5,20.8,.18,"Tele Vue Ploessl 32 mm","50 deg apparent field, 27.0 mm field stop, eye relief 22 mm, 165x; body 40.6 mm, height estimated",9.6,27.28,30.48),
    15:(20.5,22.5,33.8,14.0,22.5,.147,"Celestron Ultima Edge 15 mm","60 deg apparent field, eye relief 16 mm, 352x; body 45 mm, 70 mm long over all",9.6,20.9,24.0),
    10:(17.8,18.25,21.8,11.0,18.25,.08,"Celestron Ultima Edge 10 mm","60 deg apparent field, eye relief 16 mm, 528x; body 36.5 mm, 58 mm long over all",9.0,13.4,14.2)}
def eyepiece(f):
    rb,r,H,rl,rc,ms,prod,desc,g0,g1,a0=EP[f]; tp=H-7 if f!=10 else H-4.6
    body=revolve([(13.6,0),(rb,0),(r,3.0),(r,g0-.6),(r-1.0,g0),(r-1.0,g1),(r,g1+.6),(r,a0),(r-.35,a0),(r-.35,a0+1.8),(r,a0+1.8),(r,tp),(r-2.0,H-1),(r-2.6,H),(rl+1.0,H),(rl,H-1.6),(rl,H-6),(13.6 if f!=10 else rl,H-8),(13.6,max(H-10,4))])
    grip=revolve([(r-1.0,g0+.2),(r-.2,g0+.2),(r+.25,g0+.7),(r+.25,g1-.5),(r-.2,g1),(r-1.0,g1)]); e=2.2 if f!=10 else .9
    grip=scallop(grip,36 if f in(40,15) else 28,r+.75,.95,g0+e,g1-g0-2*e+.2)
    acc=revolve([(r-.35,a0),(r+.12,a0),(r+.12,a0+1.8),(r-.35,a0+1.8)])
    if f==40: cup=[(r-2.4,H),(r-2.0,H-.95),(rc,H+3.5),(rc+.0,H+10),(rc-.5,H+10.6),(rc-1.4,H+10.2),(rc-1.8,H+4.5),(rl+1.6,H+.6),(rl+1.6,H)]
    elif f==32: cup=[(r-2.4,H),(r-2.0,H-.95),(rc,H+2.5),(rc,H+7.5),(rc-.5,H+8.1),(rc-1.3,H+7.7),(rc-1.6,H+3.5),(rl+1.4,H+.6),(rl+1.4,H)]
    else: cup=[(r-2.4,H),(r-2.0,H-.95),(rc-.3,H+1.5),(rc,H+6),(rc-.3,H+6.6),(rc-2.4,H+7.2),(rl+2.6,H+3.0),(rl+1.4,H+.6),(rl+1.4,H)]
    cup=revolve(cup); sag=3.0; R_=(rl*rl+sag*sag)/(2*sag); lens=cyl(rl-.02,5.5,H-6).common(Part.makeSphere(R_,V(0,0,H-.8-R_)))
    fl=cyl(13.4,3.0,3.0).common(Part.makeSphere(40,V(0,0,3.6+36.4))); tx=cyl_text("%d mm"%f,3.6,r,-90,6.2)
    return {"Body":(body,"alu_black",ms*.55,"%s, 1.25 inch barrel: %s. %s. One of a matched pair (docs/Eyepiece_Purchase_Spec.md)"%(prod,desc,SRC)),
      "Grip":(grip,"rubber_grip",ms*.04,None),"Barrel":(barrel,"chrome",ms*.2,None),"Accent":(acc,"copper_anod",ms*.01,None),"EyeCup":(cup,"rubber",ms*.04,None),
      "EyeLens":(lens,"lens_coated",ms*.1,None),"FieldLens":(fl,"lens_coated",ms*.06,None),"Mark":(tx,"text_white",0,None)}
order=[40,32,24,15,10]; mid=[-27.0+dp/2+k*(dp+20.0) for k in range(6)]; REQ={40:45.2,32:41.8,24:49.5,15:46.2,10:37.7}
tray=shp(LK); v0=tray.Volume
tray=tray.fuse(cyl(207.0,5.0,516.0).cut(cyl(135.0,7,515)).translated(C)).removeSplitter(); cut=[]; pos2={}
for f,am in zip(order,mid):
    pos2[f]=[]
    for s_ in(-1,1):
        a=math.radians(am+s_*dp/2); p=V(RPC*math.cos(a),RPC*math.sin(a),0)+C; pos2[f].append((p,math.degrees(a))); rr=REQ[f]/2
        h_=16.5 if f!=10 else 16.2; e_=.6 if f!=10 else .3; cut.append(revolve([(0,515),(h_+.7,515),(h_+.7,516.0),(h_,516.7),(h_,ZT-REC-e_),(h_+e_,ZT-REC),(rr,ZT-REC),(rr,ZT-.7),(rr+.7,ZT),(rr+.7,ZT+1),(0,ZT+1)]).translated(p))
tray=tray.cut(cut); print("tray",tray.isValid(),len(tray.Solids),"dV",round(tray.Volume-v0),"kg",round(tray.Volume*2.7e-6,4),"narrowest web between two seats %.1f"%(2*RPC*math.sin(math.radians(dp/2))-REQ[24]-1.4))
M.put(LK,tray,mass=tray.Volume*2.7e-6,note="eyepiece tray: five pairs of seats, each pair sized to one chosen eyepiece pair: 33 mm hole for the 1.25 inch barrel, 2.5 mm deep recess 45.2 (40 mm pair, PROVISIONAL: measure a Celestron Omni 40 mm first), 41.8 (32 mm), 49.5 (24 mm), 46.2 (15 mm), 37.7 mm (10 mm pair, whose hole is 32.4 mm because its body is only 36.5 mm wide)")
for f,am in zip(order,mid):
    if f not in(15,10): continue
    stk,ink=sticker(24,8.5,2.0,[("%d mm"%f,4.6,0,0)],t=0.15); a=math.radians(am); p=V(202.0*math.cos(a),202.0*math.sin(a),ZT)+C; m_=mat_axes(tuple(p),(-math.sin(a),math.cos(a),0),(-math.cos(a),-math.sin(a),0),(0,0,1))
    M.put("Lbl_Tray_%d"%f,place(stk,m_),like="Lbl_Tray_40",mat="label_white",mass=0,note='sticker "%d mm": seat of this eyepiece pair'%f); M.put("Lbl_Tray_%d_Text"%f,place(ink,m_),like="Lbl_Tray_40_Text",mat="label_ink",mass=0,note="printed text")
for f in (19,13):
    for n in [q for q in P if q.startswith(("Tray_Eyepiece_%dmm_"%f,"Lbl_Tray_%d"%f))]: M.remove(n)
for f in (32,15,10,40):
    e=eyepiece(f)
    for (p,ang),side in zip(pos2[f],"AB"):
        a=math.radians(ang); T_=mat_axes((p.x,p.y,ZT-REC),(-math.sin(a),math.cos(a),0),(-math.cos(a),-math.sin(a),0),(0,0,1))
        for k_,(s,mat,ms,nt) in e.items():
            n="Tray_Eyepiece_%dmm_%s_%s"%(f,side,k_); g=shp(n) if f==40 else place(s,T_)       # the 40 mm pair keeps its shape
            M.put(n,g,like=None if n in P else "Tray_Eyepiece_40mm_%s_%s"%(side,k_),mat=mat,mass=round(ms,5),note=nt or "part of the %d mm eyepiece"%f,lin=0.03)
        if f==40: continue
        E=place(e["EyeCup"][0],T_); bb=E.BoundBox; R0=EP[f][4]; zt=bb.ZMax; sk=min(8.0,bb.ZLength-.3); ri,ro=R0+.25,R0+1.45
        c=revolve([(0,zt+1.8),(ro-1.0,zt+1.8),(ro,zt+.8),(ro,zt-sk),(ri,zt-sk),(ri,zt),(0,zt)])
        c=c.cut([Part.makeCylinder(.55,4.0,V((ro+.25)*math.cos(2*math.pi*k/24),(ro+.25)*math.sin(2*math.pi*k/24),zt-2.0),V(0,0,1)) for k in range(24)])
        c=c.fuse(revolve([(R0*.55,zt+1.8),(R0*.62,zt+1.8),(R0*.62,zt+2.3),(R0*.55,zt+2.3)])).removeSplitter().translated(V(p.x,p.y,0)); n="Tray_Eyepiece_%dmm_%s_DustCap"%(f,side)
        M.put(n,c,like=None if n in P else "Tray_Eyepiece_40mm_%s_DustCap"%side,mat="rubber",mass=round(c.Volume*1.15e-6,4),
          note="rubber dust cap over the eye cup of the %dmm %s eyepiece (moulded EPDM, push-on, for a cup of %.1f mm, 1.2 mm wall, %d mm skirt): keeps dew and dust off the eye lens while the eyepiece waits in the tray"%(f,side,2*R0,round(sk)),
          extra=SP("Push-on rubber dust cap for the eye cup of the %d mm eyepiece (moulded EPDM, 1.2 mm wall) [HUMAN part: catalogue cap of this size]"%f))
# the pair in the focusers: Tele Vue Panoptic 24 mm, body 48.3 mm instead of 46
W_=frame(O,A,V(1,0,0)); d=1.15; r=23.0+d
bd=revolve([(13.5,0),(20.5+d,0),(r,3),(r,9),(r-1,9.6),(r-1,31),(r,31.6),(r,40),(21+d,47),(14,47),(13.5,45)])
gr=scallop(revolve([(r-1.0,10.2),(r-.2,10.2),(r+.25,10.7),(r+.25,29.9),(r-.2,30.4),(r-1.0,30.4)]),36,r+.75,.95,12.4,15.8)
ac=revolve([(r,34),(r+.25,34),(r+.25,36),(r,36)]); ec=revolve([(18,47),(21,47),(20.5+d,47.0),(22.5+d,52),(23.5+d,60),(23.5+d-.6,60.5),(21.9+d,60),(20.5,53),(18,50)])
s0=place(shp("Eyepiece_HeaterStrap_L"),IM); print("old strap valid",s0.isValid())
ears=s0.common(Part.makeBox(20,30,20,V(20,-15,28))).cut(cyl(25.06,20,28)); ears.translate(V(d-.30,0,0)); ears=[q for q in ears.Solids if q.Volume>.5]; print("ears",len(ears),[round(q.Volume,1) for q in ears],[str(q.BoundBox) for q in ears])
st=fuse([revolve([(24.45,31.7),(26.0,31.7),(26.0,39.7),(24.45,39.7)])]+ears)
mk=place(shp("Eyepiece_Mark_L"),IM); mk=mk.transformGeometry(mat_axes((0,-d-.02,0),(1,0,0),(0,1,0),(0,0,1)))
for k2,(s,ms) in {"Body":(bd,.135),"Grip":(gr,.008),"Accent":(ac,.001),"EyeCup":(ec,.006),"HeaterStrap":(st,.015),"Mark":(mk,0)}.items():
    for S in "LR":
        n="Eyepiece_%s_%s"%(k2,S); 
        if S=="L": g=place(s,W_)
        elif k2=="Mark": g=place(s,W_).translated(V(-65,0,0))
        else: g=place(s,W_).mirror(V(),V(1,0,0))
        old=shp(n); print(n,"valid",g.isValid(),"solids",len(old.Solids),len(g.Solids),"cm3",round(old.Volume/1e3,3),round(g.Volume/1e3,3))
        nt=note(n)
        if k2=="Body": nt="Tele Vue Panoptic 24 mm, 1.25 inch barrel: 68 deg apparent field, 27.0 mm field stop, eye relief 15 mm, 220x; body 48.3 mm, height estimated. %s. One of a matched pair (docs/Eyepiece_Purchase_Spec.md)"%SRC
        if k2=="HeaterStrap": nt="keeps the eye lens at or above 21 C (above the dew point); hook-and-loop band, must close on bodies from 36.5 mm (10 mm pair) to 48.3 mm (24 mm pair): 115 to 152 mm round; with the 24 mm pair 1.7 mm stay between the straps at the smallest eye spacing of 54 mm"
        ex=SP("Dew heater strap for eyepiece bodies of 36.5 to 48.3 mm, 8 mm wide, 96 ohm (1.5 W at 12 V), with 1 m lead and a 3.5 mm plug [HUMAN part choice: check the fit on the 10 mm and 24 mm pairs]") if k2=="HeaterStrap" else None
        M.put(n,g,mass=ms,note=nt,extra=ex)
for S in "LR":
    n="Eyepiece_Barrel_"+S; M.put(n,shp(n),mass=mass(n),extra=SP(P[n]["props"]["StandardPart"].replace("Wide-field eyepiece 24 mm, 68 degrees","Tele Vue Panoptic 24 mm (EPO-24.0), 68 degrees")))
M.save()
