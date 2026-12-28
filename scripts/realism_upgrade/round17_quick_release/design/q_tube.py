import sys;sys.path.insert(0,'/root/w/scripts')
from qlib import *
rem=[]
T8=13/90.;U=math.tan(math.radians(15))
def hw(h):return 35.5+T8*h                     # half width of the lug at x=505
def lugprof(x,h0,h1,g=0):                       # polygon in plane x, half width at x, extra gap g
    d=(505-x)*U
    return [(x,h0,1500-(hw(h0)-d+g)),(x,h1,1500-(hw(h1)-d+g)),(x,h1,1500+(hw(h1)-d+g)),(x,h0,1500+(hw(h0)-d+g))]
XS=498.5
def shaftM(s0=0):                               # shaft axis parallel to the front flank; origin at s=0 (h=0)
    n=math.hypot(1,T8);ax=(0,1/n,T8/n);o=(XS,0+s0/n,1500+hw(0)+4.5+s0*T8/n);return M(o,ax,(0,0,-1))   # local x = toward the lug (-t)
SM=shaftM()
def SH(s):return at(s,SM)
# ---------------------------------------------------------------- tube flange, flush face
for S in 'LR':
    f=shp('Trunnion_Flange_L') if S=='L' else mir(shp('Trunnion_Flange_R'))
    b=box(487,520,-120,120,1380,1620);f=f.cut(b)
    fill=[Part.makeCylinder(.1,.1)]
    dog=poly([(484,-60,1500-29),(484,-57.5,1457.6),(484,-72,1449),(484,-80.2,1463)],(3,0,0))
    ring=xc(78,484,487).common(box(484,487,-85,-52,1440,1475));f=f.fuse([ring,xc(1.7,471,485,-66.8,1466.7),xc(1.7,471,485,-62.3,1458.9)]).removeSplitter()
    scr=[]
    for k in range(1,9):
        o=shp('Scr_Trunnion_%d_L'%k) if S=='L' else mir(shp('Scr_Trunnion_%d_R'%k));bb=o.BoundBox;y,z=(bb.YMin+bb.YMax)/2,(bb.ZMin+bb.ZMax)/2;x0=bb.XMin
        f=f.cut(cone(4.4,9.0,482.4,487.01,y,z))
        s=fuse([xc(4.0,x0,482.8,y,z),cone(4.0,8.6,482.4,486.8,y,z)]).cut(at(Part.Face(Part.makePolygon([V(2.9*math.cos(k_*math.pi/3),2.9*math.sin(k_*math.pi/3),0)for k_ in range(7)])).extrude(V(0,0,4)),M((483,y,z),(1,0,0),(0,1,0))))
        scr.append(s);put('Scr_Trunnion_%d_%s'%(k,S),s if S=='L' else mir(s),'T',note='countersunk M8, head flush with the face of the flange so that the tube can drop into the cradle',mass=.019);rem.append('Wsh_Scr_Trunnion_%d_%s'%(k,S))
    f=f.cut([xc(3.4,472,488,y,1500+t)for y,t in((-24,-20.5),(-24,20.5),(30,-16),(30,16))])
    put('Trunnion_Flange_'+S,solid(f) if S=='L' else mir(solid(f)),'T',note='6061-T6; inner face milled to the 240 mm radius of the shell; flat outer face carries the hardened lug (spigot 60 mm, four M8); screw heads flush')
# ---------------------------------------------------------------- lug
lug=loft(lugprof(487,-45,45),lugprof(505,-45,45))
e=[(-45,1),(45,1)]
lug=lug.fuse(xc(29.9,483.2,487)).removeSplitter()
bores=[xc(11,480,506),xc(24,482,484.2)]
BP=[(-24,-20.5),(-24,20.5),(30,-16),(30,16)]
for y,t in BP:bores+=[xc(4.3,480,506,y,1500+t),xc(7.0,497,506,y,1500+t)]
# notch for the latch: lobe r 10.5 at s -4..4, clear above by 1.5
bores+=[SH(Part.makeCylinder(11.0,9.5,V(0,0,-4))),SH(sect(6.0,0,360,150,-60))]
lugR=lug.cut(bores)
con=[box(491.5,504.5,-46,-29.5,1480,1520),box(487+3.5,504,-34,-22,1489,1511),Part.makeCylinder(4.8,30,V(497.5,-30,1500),V(0,1,0))]
lugL=lugR.cut(con)
sw=Part.makeCylinder(3.1,30,V(497.5,-1,1500+31),V(0,0,-1))
lugL=lugL.cut(sw);lugR=lugR.cut(sw)
nt='tapered lug of the tube, 17-4PH stainless H1025, 18 mm thick, 8.2 deg per side with 15 deg undercut, ground: drops into the cradle of the fork arm from above and centres itself; the notch in its front flank takes the latch'
put('Tube_Lug_L',solid(lugL),'T','steel','Trunnion_Flange_L',nt);put('Tube_Lug_R',mir(solid(lugR)),'T','steel','Trunnion_Flange_R',nt)
i=0
for y,t in BP:
        i+=1;s=fuse([xc(4,474,497.4,y,1500+t),xc(6.5,497.2,504.6,y,1500+t)]).cut(xc(3,500.6,505,y,1500+t));put('Scr_TubeLug_%d'%i,s,'T','steel','Scr_Trunnion_%d'%i,'M8 x 30 class 12.9, holds the lug to the flange; stays on the tube',both=True)
put('Sw_TubeLatch',Part.makeCylinder(3,12,V(497.5,-1,1500+28.6),V(0,0,-1)),'T','delrin_black','Trunnion_Flange','reed switch: closes only when the lobe of the tube latch stands in the notch of the lug; in the safety loop of the drives',both=True,std='reed switch 6 x 12 mm, normally open, potted, 12 V, 0.1 A',asm='Tube_Wiring',mass=.002)
# ---------------------------------------------------------------- receiver (turns with the tube, stays on the fork)
rc=xc(70,507,521).fuse(xc(33.8,521,526))
crd=xc(70,489,507)
g=.0
col_=loft([(489,30,1500+hw(30)-2),(489,96,1500+hw(96)-2),(489,96,1500+hw(96)+17),(489,30,1500+hw(30)+19)],[(506.5,30,1500+hw(30)-2),(506.5,96,1500+hw(96)-2),(506.5,96,1500+hw(96)+17),(506.5,30,1500+hw(30)+19)])
col_=col_.cut(SH(box(-60,60,-60,60,92,130)))
pocket=loft(lugprof(486,-48,140),lugprof(507,-48,140))
rcv=rc.fuse([crd,col_]).removeSplitter().cut([pocket])
cut=[SH(Part.makeCylinder(5.6,200,V(0,0,-26))),SH(Part.makeCylinder(10.9,9.4,V(0,0,-4.6))),xc(30,513,530),xc(44.1,507,514),xc(19.2,500,530)]
cut+=[xc(2.6,513,522,37*math.cos(math.radians(a)),1500+37*math.sin(math.radians(a)))for a in range(0,360,60)]
dogbox=None
rcvR=rcv.cut(cut)
conL=[box(490.5,504,-61.5,-47,1479,1521),box(500,514,-65,-40,1494,1506)]
def sec(r0,r1,x0,x1,a0,a1):                    # ring sector, angles from +y toward +z
    s=sect(r1,a0,a1,x1-x0);s=s.cut(Part.makeCylinder(r0,x1-x0+2,V(0,0,-1)));return at(s,M((x0,0,1500),(1,0,0),(0,1,0)))
# stop dog: right as before; left wider with the hole for the red service lock (195.6 deg, r 80)
AN=dict(L=(186.2,219.5),R=(202.5,219.5));dogs={}
for S,rr in(('L',rcvR.cut(conL)),('R',rcvR)):
    a0,a1=AN[S];d=sec(60.6,88,490,503,a0+2,a1-2).fuse(sec(60.6,71.5,502.9,510,a0+2,a1-2)).removeSplitter();rr=rr.cut(sec(60.5,79,488,510.05,a0+1.9,a1-1.9))
    aa=[206.5,215.5]
    if S=='L':aa=[191.5,204,214.5]
    pts=[(66*math.cos(math.radians(a)),1500+66*math.sin(math.radians(a)))for a in aa]
    if S=='L':
        q=math.radians(195.6);LK=(80*math.cos(q),1500+80*math.sin(q));d=d.cut(xc(6.15,480,512,*LK))
    for k,(y,z)in enumerate(pts,1):
        d=d.cut([xc(2.2,480,512,y,z),xc(3.9,489,494,y,z)]);rr=rr.cut(xc(1.7,509,520,y,z))
        s=fuse([xc(2,493.9,519,y,z),xc(3.6,490.2,494,y,z)]).cut(xc(1.7,490,492.3,y,z));put('Scr_TrunnionStopDog_%d_%s'%(k,S),s if S=='L' else mir(s),'T',like=None if (k<3) else 'Scr_TrunnionStopDog_1_L',mass=.003,note='M4 x 25, class 12.9')
    d=solid(d);put('Trunnion_StopDog_'+S,d if S=='L' else mir(d),'T',mass=d.Volume*7.8e-6,note='hardened steel stop dog, now on the cradle that stays in the fork: keyed 3 mm into its disc'+('; its 12.3 mm hole takes the red service lock, which holds the cradle and the tube in both directions' if S=='L' else '')+'; 3 mm polyurethane 90 Shore A pads on both contact faces')
    for k,(u0,u1)in((1,(a1-2,a1)),(2,(a0,a0+2))):
        p=sec(73,87.5,490,502.8,u0+.02,u1);put('Pad_StopDog_%d_%s'%(k,S),p if S=='L' else mir(p),'T',mass=p.Volume*1.2e-6)
    rr=solid(rr);put('Alt_Receiver_'+S,rr if S=='L' else mir(rr),'T','alu_natural','Trunnion_Shaft_'+S,'cradle that takes the tube: 7075-T651, hard-anodised; tapered pocket open upwards (8.2 deg per side, 15 deg undercut); turns in the sealed head of the fork arm and stays there when the tube is lifted out; carries the latch, the stop dog and, on the left, the socket of the tube connector',asm='Trunnions')
# ---------------------------------------------------------------- spindle
sh=fuse([xc(30,514,575),xc(44,508,514)]).cut([xc(19,500,580)]+[xc(2.1,561,576,sy*17.3,1500+st*17.3)for sy in(-1,1)for st in(-1,1)]+[xc(3.2,505,515,37*math.cos(math.radians(a)),1500+37*math.sin(math.radians(a)))for a in range(0,360,60)]+[cone(3.2,5.9,511,508-.01,0,0)for a in()])
sh=sh.cut([cone(5.9,3.2,507.99,510.8,37*math.cos(math.radians(a)),1500+37*math.sin(math.radians(a)))for a in range(0,360,60)])
sh=sh.cut(SH(Part.makeCylinder(10.9,9.4,V(0,0,-4.6))))        # room for the latch lobe while it turns
shL=sh.cut(box(507.9,514.1,-46,0,1494.5,1505.5));nt='60 mm ground stainless spindle (h6), 38 mm bore, with a flange let into the cradle: runs in two 6012 bearings of the arm head and stays in the fork'
put('Trunnion_Shaft_L',solid(shL),'T',note=nt,mass=shL.Volume*7.75e-6);put('Trunnion_Shaft_R',mir(solid(sh)),'T',note=nt,mass=sh.Volume*7.75e-6)
for k in range(1,4):rem+=['Scr_TrunnionShaft_%d_L'%k,'Scr_TrunnionShaft_%d_R'%k]
for k,a in enumerate(range(0,360,60),1):
    y,z=37*math.cos(math.radians(a)),1500+37*math.sin(math.radians(a));s=fuse([xc(2.5,508.3,520.9,y,z),cone(5.6,2.5,508.2,511,y,z)]).cut(xc(1.8,508,509.6,y,z));put('Scr_Spindle_%d'%k,s,'T','steel','Scr_TrunnionShaft_1','M6 countersunk, class 10.9, spindle to cradle',both=True,mass=.004)
rem+=['Trunnion_Sleeve_L','Trunnion_Sleeve_R']
put('Alt_BearingSpacer',xc(34,544,547).cut(xc(30,540,550)),'T','steel','Trunnion_Spacer','ring between the inner rings of the two bearings',both=True)
# ---------------------------------------------------------------- latch
s0,s1=-24,92
lob=sect(10.5,-40,40,7.8,-4)
bev=Part.makeCone(10.6,4.6,1.0,V(0,0,-4),V(0,0,1))
sf=Part.makeCylinder(5.5,s1+13-s0,V(0,0,s0)).fuse(lob).removeSplitter()
put('Alt_TubeLatch_Shaft',SH(solid(sf)),'T','steel','Trunnion_Shaft','latch shaft, 11 mm, 17-4PH, with a hardened lobe that turns into the notch of the lug: its ramped under side pulls the tube down with about 2.5 kN, and it stands over a ledge, so the tube cannot rise even if the preload is lost',both=True,asm='Trunnions')
b,gp=lever(118,17,9,10.8);an=-50        # local x = toward -t ; x (outward) is local? compute
def LV(s,ang):q=s.copy();q.rotate(V(),V(0,0,1),ang);return at(q,shaftM(92.6))
# local y axis = z x xdir ; find sign so that the lever points outward (+x)
cb0=Part.makeCylinder(3.1,40,V(19,0,-10));b=b.cut(cb0);yd=SM.multVec(V(0,1,0))-SM.multVec(V());sg=1 if yd.x>0 else -1;ANG=sg*40
nt='red lever of the tube latch, on top of the arm: lies back over the arm when locked, turn 110 deg to the front to release; sprung catch keeps it shut'
put('Alt_TubeLatch_Lever',LV(b,ANG),'T','wire_red','Trunnion_Shaft',nt,both=True,asm='Trunnions');put('Alt_TubeLatch_Grip',LV(gp,ANG),'T','rubber_grip' ,'Trunnion_Shaft','soft grip of the latch lever',both=True,asm='Trunnions',mass=.03)
cb=Part.makeCylinder(3.0,16,V(19,0,-.0)).fuse(Part.makeCylinder(5.2,5,V(19,0,11.2))).removeSplitter()
put('Alt_TubeLatch_Catch',LV(cb.cut(Part.makeCylinder(3.1,20,V(19,0,-5)).common(box(0,1,0,1,0,1))),ANG),'T','alu_black','Trunnion_Shaft','sprung catch: pull up to free the lever',both=True,asm='Trunnions')
put('Alt_Seal',xc(42,521.1,523).cut(xc(33.8,520,527)),'T','rubber',None,'V-ring on the hub of the cradle; its lip runs on the inner shoulder of the bearing head and keeps dew and dust out of bearings, encoder and drive',both=True,std='V-ring VA-36 or equal',mass=.006)
# ---------------------------------------------------------------- tube connector: 26-way high density D-sub, float mounted
def dsub(W,F,y0,up):                           # local: contact face along +z
    fl=box(-F/2,F/2,-6.25,6.25,0,1).cut([Part.makeCylinder(1.6,3,V(s*F*.5-s*3.1,0,-1))for s in(-1,1)])
    return fl
def dshell(W,h,z0,z1,off=0):
    return rnd(poly([(-W/2-off,h/2+off,z0),(W/2+off,h/2+off,z0),(W/2-1.4+off,-h/2-off,z0),(-W/2+1.4-off,-h/2-off,z0)],(0,0,z1-z0)),1.6,lambda e:abs(e.BoundBox.ZLength-(z1-z0))<.01)
def hd(W,F,rows,male):
    sh_=box(-F/2,F/2,-6.2,6.2,0,.9).fuse(dshell(W,8.3 if male else 7.4,.9,6.0)).removeSplitter()
    ins=dshell(W-1.2,6.9,-9.0,.0 if male else 6.0);
    if male:sh_=sh_.cut(dshell(W-.8,7.6,.8,8));ins=dshell(W-1.2,6.9,-9,.9);sh_=sh_.cut(dshell(W-1.1,7.0,-1,2))
    else:sh_=sh_.cut(dshell(W-1.1,7.0,-1,8));
    pos=[];n=sum(rows);p=2.29
    for r,c in enumerate(rows):
        for i in range(c):pos.append(((i-(c-1)/2)*p,(1-r)*1.98))
    pins=[Part.makeCylinder(.38,(6.0 if male else 1.2)+9.5,V(x,y,-11 if not male else -10.5))for x,y in pos]
    if not male:ins=ins.cut([Part.makeCylinder(.5,5,V(x,y,2))for x,y in pos])
    ins=ins.cut([Part.makeCylinder(.38,30,V(x,y,-20))for x,y in pos])
    return sh_,ins,Part.makeCompound(pins)
if __name__!='x':
    m,mi,mp=hd(25.3,39.2,(9,9,8),True);f_,fi,fp=hd(24.1,39.2,(9,9,8),False)
    MT=M((498,-39,1500),(0,-1,0),(0,0,1));MR=M((497.3,-46.9,1500),(0,1,0),(0,0,1))
    MT=M((497.8,-39.2,1500),(0,-1,0),(0,0,1));MR=M((497.8,-46.6,1500),(0,1,0),(0,0,-1))
    std='D-sub HD-26, IP67 machined contacts, 0.76 um gold, rated 500+ matings, float-mount hardware +-1 mm'
    a='Tube_Wiring'
    put('Tube_QD_Shell',at(m,MT),'T','chrome','Trunnion_Flange_L','tube connector, tube half: mates by itself when the tube drops into the cradles; replaces the ODU round connector and its plug',asm=a,std=std,mass=.012);put('Tube_QD_Insert',at(mi,MT),'T','delrin_black','Trunnion_Flange_L','insert of the tube connector',asm=a,mass=.004);put('Tube_QD_Pins',at(mp,MT),'T','gold_pin','Trunnion_Flange_L','26 pins; the four of the safety loop are shorter, so the drives are off before any other contact opens',asm=a,mass=.003)
    put('Alt_QD_Receptacle',at(f_,MR),'T','chrome','Trunnion_Shaft_L','tube connector, fork half, float mounted in the floor of the left cradle: sockets on this side because it is the live one',asm='Alt_Encoder',std=std,mass=.012);put('Alt_QD_Insert',at(fi,MR),'T','delrin_black','Trunnion_Shaft_L','insert of the fork half',asm='Alt_Encoder',mass=.004,std='');put('Alt_QD_Contacts',at(fp,MR),'T','gold_pin','Trunnion_Shaft_L','26 sockets',asm='Alt_Encoder',mass=.003,std='')
rem+=['Alt_QD_LockRing','Alt_QD_Plug','Alt_QD_PlugCollet','Alt_QD_Gland','Lbl_Tube_Quick_Disconnect','Lbl_Tube_Quick_Disconnect_Text']
o=SM.multVec(V());d=SM.multVec(V(0,0,1))-o
json.dump(dict(Alt_TubeLatch_L=dict(o=list(o),d=list(d),a=sg*110,f='T'),Alt_TubeLatch_R=dict(o=[-o.x,o.y,o.z],d=[-d.x,d.y,d.z],a=-sg*110,f='T')),open(OUT+'latch_tube.js','w'))
save('tube',rem)
