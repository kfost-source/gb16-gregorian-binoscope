"""Adjustable observing chair: aluminium mast with a sliding seat carriage, contoured cushions, back rest, height-adjustable arm rests, foot rest.
Frame: +y = where the observer faces, z = 0 on the floor, x = 0 the middle. Placed behind the eyepieces, facing the telescope."""
from r3lib import *
M=Module("chair"); CN="Observing_Chair"; R180=App.Matrix(-1,0,0,0, 0,-1,0,790.0, 0,0,1,0, 0,0,0,1); M.container(CN,R180)
def put(n,s,mat,mass,note=None,**k): M.put("Chair_"+n,s,cont=CN,group=CN,mat=mat,mass=mass,note=note or "observing chair",**k)
def cylx(r,x0,x1,y,z): return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def cyly(r,y0,y1,x,z): return Part.makeCylinder(r,y1-y0,V(x,y0,z),V(0,1,0))
SEAT=520.0; TH=math.radians(15); B=V(0,70,58); d=V(0,-math.sin(TH),math.cos(TH)); nf=V(0,math.cos(TH),math.sin(TH))
MM=mat_axes(tuple(B),(1,0,0),tuple(nf),tuple(d))       # mast frame: x across, y to the front, z along the mast
def at(z): return (z-B.z)/math.cos(TH)
al=2.7e-6
# --- base: two floor runners with levelling pads, two cross tubes
runner=[]
for sx in(-1,1):
    r=bent([(sx*225,-470,46),(sx*225,-300,46),(sx*272,60,46),(sx*272,470,46)],120,19.0,16.6); runner.append(r)
    side="L" if sx>0 else "R"; put("Runner_"+side,r,"powder_black",r.Volume*al,"floor runner, 38 mm aluminium tube, powder coated, no sharp ends")
    for k,(x,y) in enumerate(((sx*272,440),(sx*225,-440)),1):
        cap=cyly(19.0,470,476,sx*272,46) if k==1 else cyly(19.0,-476,-470,sx*225,46)
        cap=try_fillet(cap,4.5,[e for e in cap.Edges if abs(e.BoundBox.YMin-(476 if k==1 else -476))<1e-3 and e.BoundBox.YLength<1e-3],"cap")
        put("EndCap_%s%d"%(side,k),cap,"rubber",.01,"soft end cap")
        pad=revolve([(0,0),(29,0),(31,2.5),(31,7),(26,12),(12,15),(12,20),(0,20)]); put("Foot_%s%d"%(side,k),pad.translated(V(x,y,0)),"rubber",.05,"levelling pad, soft rubber, 62 mm: does not sink into grass")
        st=fuse([cyl(5,12,19.5),revolve([(0,20.5),(11,20.5),(11,24.5),(0,24.5)])]).cut(cyly(19.0,y-30,y+30,x,46)); put("FootStud_%s%d"%(side,k),st.translated(V(x,y,0)),"steel",.02,"M10 levelling stud")
def saddle(y,x): return cyly(19.05,y-60,y+60,x,46)
xf=bent([(-272,95,46),(0,95,46.001),(272,95,46)],5,22,19) if False else cylx(20,-255,255,70,46).cut(cylx(17.5,-256,256,70,46))
cuts=[r_ for r_ in (bent([(sx*225,-470,46),(sx*225,-300,46),(sx*272,60,46),(sx*272,470,46)],120,19.02) for sx in(-1,1))]
xf=cylx(20,-272,272,70,46).cut(cylx(17.5,-280,280,70,46)).cut(cuts); xr=cylx(17,-240,240,-330,46).cut(cylx(14.6,-280,280,-330,46)).cut(cuts)
xf=max(xf.Solids,key=lambda s:s.Volume); xr=max(xr.Solids,key=lambda s:s.Volume)
put("CrossTube_Front",xf,"powder_black",xf.Volume*al,"cross tube, welded to the runners"); put("CrossTube_Rear",xr,"powder_black",xr.Volume*al,"cross tube, welded to the runners")
# --- mast: extruded profile with grooves, index holes and scale
LM=860.0
mast=rbox(90,45,LM,7.0)
g=[Part.makeBox(8.2,8,LM+2,V(x-4.1,sy*22.5-(8 if sy>0 else 0),-1)) for x in(-22.5,22.5) for sy in(-1,1)]+[Part.makeBox(8,8.2,LM+2,V(sx*45-(8 if sx>0 else 0),-4.1,-1)) for sx in(-1,1)]
mast=mast.cut(g).cut([rbox(33,25,LM+2,3,-1,x,0) for x in(-19.5,19.5)])
hol=[Part.makeCylinder(4.2,20,V(30,0,at(330)+k*25.0),V(1,0,0)) for k in range(15)]
mast=mast.cut(hol); foot=rbox(112,66,60,9.0,-10).cut(rbox(90.2,45.2,70,7.1,4.0)); foot=place(foot,MM).fuse(rbox(112,74,24,9.0,46,0,72)).cut(cylx(20.05,-80,80,70,46)).removeSplitter()
mast_g=place(mast,MM); foot=foot.cut(cylx(20.05,-80,80,70,46)); foot=max(foot.Solids,key=lambda s:s.Volume)
put("Mast",mast_g,"alu_natural",mast.Volume*al,"extruded aluminium mast 90 x 45 mm, anodised; index holes every 25 mm along its side")
put("MastFoot",foot,"powder_black",foot.Volume*al*.6,"cast foot of the mast on the front cross tube")
cap=rbox(92,47,9,8.0,LM); cap=try_fillet(cap,3.5,edges_at(cap,LM+9),"mastcap"); put("MastCap",place(cap,MM),"delrin_black",.03,"end cap")
# rear strut, folding with a hinge pin at each end
sT=B+d*at(727)-nf*26; p1=V(0,-330,46); u=(p1-sT); L=u.Length; u.normalize()
strut=Part.makeCylinder(14,L-34,sT+u*17,u).cut(Part.makeCylinder(12,L,sT,u)); put("Strut",strut,"powder_black",strut.Volume*al,"rear strut: unpins at the mast, the chair then folds flat")
for nm,c in(("Top",sT),("Bottom",p1)):
    if nm=="Top":
        ck=[place(rbox(8,30,34,3.0,0),mat_axes(tuple(sT+V(x,0,0)+nf*8),(1,0,0),tuple(d),tuple(nf*-1))) for x in(-20,20)]
        ck.append(place(rbox(60,60,6,5.0),mat_axes(tuple(sT+nf*3.4),(1,0,0),tuple(d),tuple(nf*-1)))); ck=fuse(ck)
        ck=ck.cut(place(rbox(200,200,50,2),mat_axes(tuple(sT+nf*3.45),(1,0,0),tuple(d),tuple(nf))))
    else:
        ck=fuse([place(rbox(8,34,50,4.0),mat_axes(tuple(p1+V(x-4,0,0)-u*0),(0,0,1),(0,1,0),(1,0,0))) if False else Part.makeCylinder(24,8,p1+V(x-4,0,0),V(1,0,0)) for x in(-20,20)]).cut(cylx(17.02,-60,60,-330,46))
    put("StrutBracket_"+nm,ck,"powder_black",.12,"strut bracket")
    e=Part.makeCylinder(13.0,30,(sT+u*24 if nm=="Top" else p1-u*40)+V(-15,0,0),V(1,0,0)) 
    lug=fuse([Part.makeCylinder(13.0,30,(sT if nm=="Top" else p1-u*0)+V(-15,0,0),V(1,0,0)),Part.makeCylinder(12.0,32,(sT if nm=="Top" else p1),(u if nm=="Top" else u*-1))])
    lug=lug.cut(cylx(17.05,-60,60,-330,46)) if nm=="Bottom" else lug.cut(place(rbox(200,200,50,2),mat_axes(tuple(sT-nf*2.7),(1,0,0),tuple(d),tuple(nf))))
    lug=max(lug.Solids,key=lambda s:s.Volume); put("StrutEnd_"+nm,lug.cut(strut),"alu_black",.08,"strut end")
pin=Part.makeCylinder(4,62,sT+V(-31,0,0),V(1,0,0)).fuse(Part.makeCylinder(9,5,sT+V(31,0,0),V(1,0,0))).removeSplitter()
# --- carriage: sleeve on the mast with cam lever and index plunger
SC=at(SEAT-88); slv=rbox(118,74,132,11.0,SC-66); slv=try_fillet(slv,4.0,edges_at(slv,SC+66)+edges_at(slv,SC-66),"sleeve"); slv=slv.cut(rbox(92.0,47.0,140,7.6,SC-70))
lin=rbox(91.9,46.9,128,7.5,SC-64).cut(rbox(90.3,45.3,140,7.0,SC-70))
put("Carriage",place(slv,MM),"powder_black",slv.Volume*al*.8,"seat carriage, slides on the mast; seat height 400 to 710 mm in 24 mm steps (covers the 418 to 693 mm of the ergonomics study)"); put("CarriageLiner",place(lin,MM),"delrin_white",.04,"low-friction liner")
ax=mat_axes((59,0,SC+20),(0,1,0),(0,0,1),(1,0,0))
hub=revolve([(0,0),(17,0),(17,12),(15,15),(0,15)]); lev=Part.makeCone(8.5,7.0,95,V(0,0,8),V(0,-1,-.35)); lev=lev.fuse(Part.makeSphere(9.5,V(0,0,8)+V(0,-1,-.35).normalize()*95)).removeSplitter()
put("ClampLever",place(place(fuse([hub,lev]),ax),MM),"delrin_black",.09,"cam lever: clamps the carriage without play, worked with gloves")
ax2=mat_axes((59,0,SC-30),(0,1,0),(0,0,1),(1,0,0)); kn=scallop(revolve([(0,14),(13,14),(15,16),(15,30),(12,34),(0,34)]),6,18.5,5.0,13,30); bd=fuse([revolve([(0,0),(11,0),(11,9),(8,9),(8,14),(0,14)])])
put("IndexKnob",place(place(kn,ax2),MM),"copper_anod",.05,"spring plunger: pull, slide the seat, let go in the next hole"); put("IndexBody",place(place(bd,ax2),MM),"steel",.05,"index plunger body")
# --- seat frame
zf=SEAT-88.0; tubes=[]
for sx in(-1,1):
    s_="L" if sx>0 else "R"
    t=bent([(sx*78,405,zf),(sx*78,-34,zf),(sx*78,-34-.139*(420),zf+420)],55,12.5,10.5); put("SeatRail_"+s_,t,"powder_black",t.Volume*7.8e-6*.6,"seat and back frame, one bent tube per side")
    br=Part.makeBox(20,26,40,V(min(sx*58.5,sx*78.5),20,zf-20)); br=br.cut(Part.makeCylinder(12.52,900,V(sx*78,-200,zf),V(0,1,0))).cut(place(rbox(118.05,74.05,300,11.0,SC-150),MM)); br=max(br.Solids,key=lambda s:s.Volume); put("SeatRailBracket_"+s_,br,"powder_black",.06,"bolted bracket between carriage and seat frame")
for k,y in enumerate((110,360),1):
    c=cylx(10,-296 if k==1 else -140,296 if k==1 else 140,y+0,zf+0.0); c=c.cut([Part.makeCylinder(12.52,900,V(sx*78,-200,zf),V(0,1,0)) for sx in(-1,1)]); put("SeatCross_%d"%k,c,"powder_black",.25,"cross tube of the seat frame")
pan=rbox(430,396,10,60,zf+12.6,0,262); pan=try_fillet(pan,3.0,edges_at(pan,zf+12.6),"pan"); put("SeatPan",pan,"abs_dark",.9,"moulded seat pan")
# --- cushions
def cushion(w,dp,h,rc,rt,rb,dish,R,grooves,nm,pad_h):
    s=rbox(w,dp,h,rc); s=try_fillet(s,rt,edges_at(s,h),nm+" top"); s=try_fillet(s,rb,edges_at(s,0.0),nm+" bottom")
    sph=Part.makeSphere(R,V(0,0,h-dish+R)); s=s.cut(sph)
    for gy in grooves:
        rr=math.sqrt(R*R-gy*gy); s=s.cut(Part.makeTorus(rr,3.4,V(0,gy,h-dish+R),V(0,1,0)))
    pw=Part.Wire(rounded_rect_wire(w+1.2,dp+1.2,rc+.6,h*0.52).Edges); q=pw.Edges[0]; p0=q.Vertexes[0].Point; t0=q.tangentAt(q.FirstParameter)
    pipe=Part.Wire([Part.makeCircle(2.6,p0,t0)]); pp=pw.makePipeShell([pipe],True,False)
    if pp.Volume<0: pp.reverse()
    return s,pp
seat,sp=cushion(472,432,66,85,24,9,13,1500,(-110,-40,30,100),"seat",0)
Ts=App.Matrix(1,0,0,0,0,1,0,262,0,0,1,zf+22.7,0,0,0,1)
put("SeatCushion",place(seat,Ts),"upholstery",1.6,"contoured seat cushion, 66 mm of two-density foam under marine vinyl, stitched channels, waterfall front edge",lin=.3); put("SeatPiping",place(sp.cut(seat),Ts),"text_copper",.03,"piping",lin=.1)
bk,bp=cushion(410,400,62,75,22,8,16,900,(-120,-60,0,60,120),"back",0)
al8=math.atan(.139); ub=V(0,-math.sin(al8),math.cos(al8)); nb=V(0,math.cos(al8),math.sin(al8)); cb=V(0,-34-.139*(330),zf+330)+nb*23
Tb=mat_axes(tuple(cb),(-1,0,0),tuple(ub),tuple(nb))
put("BackCushion",place(bk,Tb),"upholstery",1.2,"contoured back cushion, wraps round the sides",lin=.3); put("BackPiping",place(bp.cut(bk),Tb),"text_copper",.03,"piping",lin=.1)
bpn=rbox(372,362,9.9,60,-10); bpn=try_fillet(bpn,4,edges_at(bpn,-10),"bpan"); bpn=bpn.cut([Part.makeCylinder(12.55,900,V(x,-450,-23),V(0,1,0)) for x in(-78,78)]); put("BackPan",place(bpn,Tb),"abs_dark",.7,"moulded back shell")
hd=bent([(-60,0,0),(-60,0,34),(60,0,34),(60,0,0)],16,8.0); hd=place(hd,mat_axes(tuple(cb+ub*150-nb*9.5),(1,0,0),tuple(ub),tuple(nb*-1))); put("CarryHandle",hd.cut(place(bpn,Tb)),"rubber_grip",.08,"carrying handle on the back shell")
# --- arm rests: post in a sleeve, five heights, soft pads
for sx in(-1,1):
    s_="L" if sx>0 else "R"; X=sx*296
    sl=rbox(44,34,120,10.0,zf-22,X,110); sl=try_fillet(sl,3.0,edges_at(sl,zf-22)+edges_at(sl,zf+98),"armsleeve"); sl=sl.cut(rbox(30.4,20.4,200,6.2,zf-40,X,110)); put("ArmSleeve_"+s_,sl.cut(cylx(10.02,-296,296,110,zf)),"powder_black",.2,"sleeve of the arm rest")
    po=rbox(30,20,236,6.0,zf-14,X,110); put("ArmPost_"+s_,po,"alu_natural",po.Volume*al*.4,"arm rest post, five heights, 20 mm apart, 200 to 280 mm above the seat")
    bt=Part.makeCylinder(7,9,V(X+sx*22,110,zf+70),V(sx,0,0)); bt=try_fillet(bt,2.0,[e for e in bt.Edges if e.BoundBox.XLength<1e-6 and abs(e.BoundBox.XMin-(X+sx*31))<1e-3],"btn"); put("ArmButton_"+s_,bt,"copper_anod",.01,"push button of the arm rest height")
    pl=rbox(62,210,8,16.0,zf+222,X,190); put("ArmPlate_"+s_,pl,"powder_black",pl.Volume*al,"carrier of the arm pad")
    pd=rbox(92,290,36,38.0,zf+230,X,190); pd=try_fillet(pd,13,edges_at(pd,zf+266),"armpad"); pd=try_fillet(pd,5,edges_at(pd,zf+230),"armpad b"); pd=pd.cut(Part.makeCylinder(600,500,V(X,-60,zf+263+600),V(0,1,0))); put("ArmPad_"+s_,pd,"upholstery",.35,"soft arm pad, 92 x 290 mm, slightly dished",lin=.2)
# --- foot rest
fr=bent([(-252,330,60),(-215,372,168),(215,372,168),(252,330,60)],45,14,12) ; fr=fr.cut(cuts); fr=max(fr.Solids,key=lambda s:s.Volume); put("FootRest",fr,"powder_black",fr.Volume*al,"foot rest")
gr=cylx(18.5,-145,145,372,168).cut(cylx(14.05,-150,150,372,168)); gr=gr.cut([cylx(19.5,x,x+3,372,168).cut(cylx(17.4,x-1,x+4,372,168)) for x in range(-135,136,12)]); put("FootRest_Grip",gr,"rubber_grip",.12,"rubber sleeve")
for sx in(-1,1):
    cl=place(rbox(30,44,52,8.0,-26),mat_axes((sx*260,330,46),(0,0,1),(1,0,0),(0,1,0))) ; cl=cl.cut(cuts).cut(bent([(-252,330,60),(-215,372,168),(215,372,168),(252,330,60)],45,14.05)); cl=max(cl.Solids,key=lambda s:s.Volume); put("FootRest_Clamp_"+("L" if sx>0 else "R"),cl,"powder_black",.1,"clamp of the foot rest")
# scale on the mast front: seat height in cm
ink=[]
for h in range(40,72,1):
    z=at(h*10-88)+70
    if z<10 or z>LM-10: continue
    w=16 if h%5==0 else 8; ink.append(Part.makeBox(w,.06,1.0,V(-5.0-0,22.5,z-.5)))
    if h%5==0: tf=text_at(str(h),9,0,0).extrude(V(0,0,.06)); ink.append(place(tf,mat_axes((0,22.5,z+8),(-1,0,0),(0,0,1),(0,1,0))))
put("Scale",place(comp(ink),MM),"text_dark",0,"seat height scale in centimetres, read at the top edge of the carriage")
pl,ik=sticker(92,20,3.0,[("GB-16 Observing Chair",7.0,0,0)]); T=mat_axes(tuple(cb-nb*10.0-ub*60),(1,0,0),tuple(ub),tuple(nb*-1)); put("Label",place(pl,T),"label_white",0,'sticker "GB-16 Observing Chair"'); put("Label_Text",place(ik,T),"label_ink",0,"printed text")
tot=sum(p["props"].get("Mass_kg",0) for p in M.meta["parts"].values()); print("chair mass kg",round(tot,1)); M.save()
