# ---------------- Glenair HiPer-D. local frame: x along the flange, y across, z toward the mate, flange front at z=0
def tray(L,h,z0,z1,r=2.6):                      # D-shaped body, sides 10 deg
    t=h*math.tan(math.radians(10));pts=[(-L/2,h/2,z0),(L/2,h/2,z0),(L/2-t,-h/2,z0),(-L/2+t,-h/2,z0)];pg=[V(*p)for p in pts]
    s=Part.Face(Part.makePolygon(pg+[pg[0]])).extrude(V(0,0,z1-z0))
    return s.makeFillet(r,[e for e in s.Edges if abs(e.BoundBox.ZLength-(z1-z0))<.01 and e.BoundBox.XLength<.01])
def hiperd(W,FL,FT,HP,rows,male,depth,guide=None,bush=False):
    """shell, insert, contacts. W = shell length, FL flange length, HP hole pitch, guide = pitch of guide holes"""
    sh=6.65 if male else 6.17;H=9.88 if male else 7.90
    fl=box(-FL/2,FL/2,-6.275,6.275,-FT,0);fl=fl.makeFillet(1.5,[e for e in fl.Edges if e.BoundBox.ZLength>FT-.01])
    bl=W+1.0 if bush else 27.76
    s=fuse([fl,tray(W,H,-FT,sh),tray(bl,10.97,-FT-depth+1.0,-FT)])
    if male:s=s.cut([tray(W-1.5,H-1.5,-1.41,sh+1),tray(bl-2.0,8.9,-40,-1.4,2.0)])
    else:s=s.cut([tray(W-1.5,H-1.5,-1.4,sh+1,2.0),tray(bl-2.0,8.9,-40,-1.39,2.0)])
    s=s.cut([zc((2.16 if bush else 1.525),q*HP/2,0,-9,9)for q in(-1,1)])
    if guide and bush:
        for q in(-1,1):
            if male:s=s.fuse(zc(2.54,q*guide/2,0,-FT,6.10)).cut(fuse([zc(1.25,q*guide/2,0,-3,7),Part.makeCone(1.25,2.2,1.5,V(q*guide/2,0,4.65),V(0,0,1))]))
            else:s=s.fuse(fuse([zc(2.54,q*guide/2,0,-FT,.5),zc(1.205,q*guide/2,0,0,8.6),Part.makeCone(1.205,.45,1.74,V(q*guide/2,0,8.6),V(0,0,1))]))
    pos=[((i-(c-1)/2)*2.29,(1-r)*1.98)for r,c in enumerate(rows)for i in range(c)]
    ins=tray(bl-2.1,8.8,-FT-depth,-1.45,2.0)
    if not male:ins=fuse([ins,tray(W-1.6,H-1.6,-1.46,5.9,1.9)]).cut([zc(.5,x,y,1.0,7)for x,y in pos])
    ins=ins.cut([zc(.39,x,y,-30,(20 if male else 1.0))for x,y in pos])
    pins=Part.makeCompound([zc(.38,x,y,-FT-depth-1.2,(5.6 if male else .95))for x,y in pos])
    return solid(s),solid(ins),pins
def capscrew(r,rh,h,l,z0,x=0,y=0,hexr=1.0):     # head on +z side, seat at z0
    return solid(fuse([zc(r,x,y,z0-l,z0+.01),zc(rh,x,y,z0,z0+h)]).cut(zc(hexr,x,y,z0+h-1.1,z0+h+1)))
AN=' [HUMAN part choice; float, joined distance and pin catch to be confirmed by the maker]'
# ---------------- arms (W): joint along z, long side along y
XA,YA,ZF=498.2,-338.0,872.90;GAP=6.7
B_=hiperd(38.38,72.49,2.39,63.60,(15,15,14),False,10.87,47.04,True);F_=hiperd(40.49,72.49,2.39,63.60,(15,15,14),True,10.88,47.04,True)
MR=M((XA,YA,ZF),(0,0,1),(0,-1,0));MT=M((XA,YA,ZF+GAP),(0,0,-1),(0,1,0))
use=dict(L='tube lead, altitude encoder, lock switch and safety loop',R='altitude motor (three contacts for each lead), safety loop, and a link between two contacts that gives the control board its ANVIL_OK signal (J20 pins 1 and 2)')
for S,g in(('L',lambda q:q),('R',mir)):
    for k,(n,nt,std) in enumerate((('Shell',"%s: Glenair HiPer-D, aluminium shell, electroless nickel; mates by itself when the arm drops in; both halves float on the maker's bushings: "+use[S]+AN,'Glenair %s, 44 contacts #22, 5 A, IP67 mated, 500 matings'),('%s','insert, crimp contacts can be changed one by one',None),('%s','44 crimp contacts #22, gold',None))):
        for h,Q,m_ in(('Fork_ArmSocket_',B_,MR),('Fork_ArmPlug_',F_,MT)):
            sk=h=='Fork_ArmSocket_';nn=h+('Shell' if k==0 else 'Insert' if k==1 else('Contacts' if sk else 'Pins'))+'_'+S
            put(nn,g(at(Q[k],m_)),'W',note=nt%('connector in the end of the cross-beam, sockets, guide pins' if sk else 'connector in the foot of the arm, pins, guide bushings') if k==0 else nt,std=(std%('280-031S3H44MEG' if sk else '280-030P3H44MEGB')) if std else None,mass=(.021,.012,.006)[k])
    for h,m_ in(('ArmSocket',MR),('ArmPlug',MT)):
        for j,q in((1,-1),(2,1)):
            s=fuse([zc(1.42,q*31.8,0,-9.4,.35),zc(2.12,q*31.8,0,-2.40,.35),zc(3.175,q*31.8,0,.35,1.15),zc(2.2,q*31.8,0,1.15,2.0)]).cut(zc(.9,q*31.8,0,1.2,3))
            put('Scr_%s_%s%d'%(h,S,j),g(at(solid(s),m_)),'W',mat='steel',like='Fork_ArmPlug_Shell_'+S,note="4-40 screw with the maker's float bushing: the connector can move about 0.5 mm each way",std='4-40 UNC x 3/8 in with Glenair float bushing',mass=.0009)
def fut(p):return box(p[0],p[1],p[2],p[3],p[4],p[5])
a=shp('Fork_Arm_L','W');wA=dict(L=a,R=mir(shp('Fork_Arm_R','W')))
# fill the old pocket of the foot, then cut the new one: open to the inner face, 10 mm deep for the flange, then body and wires
fill=box(491.0,505.0,YA-28,YA+28,872,896).common(shp('Fork_Arm_L','W').BoundBox and box(491,505.0,-420,-240,872,900))
cutA=[box(480,505.8,YA-37.4,YA+37.4,860,ZF+GAP+2.42),box(480,505.8,YA-22.0,YA+22.0,880,893.4),box(493,505,YA-23,YA+23,880,896.5)]+[zc(1.2,XA,YA+q*31.8,880,890.2)for q in(-1,1)]+[zc(2.2,XA,YA+q*23.52,880,886)for q in(-1,1)]
for S,g in(('L',lambda q:q),('R',mir)):
    q=wA[S].fuse(fill).cut(cutA+[Part.makeCylinder(8.5,44,V(494,YA,890),V(.86,0,.5))]);q=max(q.Solids,key=lambda w:w.Volume);put('Fork_Arm_'+S,g(q),'W',add='pocket in the foot for the floating HiPer-D connector (round 19)')
cb=shp('Fork_CrossBeam','W')
fb=[box(490.6,506,YA-28.5,YA+28.5,867,870.5),box(493,503.6,YA-21.6,YA+21.6,857,868)]
cc=[box(490.7,505.7,YA-22.8,YA+22.8,858.6,871),box(490.7,505.7,YA-22.8,YA+22.8,853.6,859),box(460,492,YA-7.5,YA+7.5,853.6,868.4)]+[zc(1.2,XA,YA+q*31.8,862,871)for q in(-1,1)]
cb=cb.fuse([g(solid(fuse(fb)))for g in(lambda q:q,mir)]);cb=cb.cut([g(c)for g in(lambda q:q,mir)for c in cc]);put('Fork_CrossBeam',solid(cb),'W',add='floor of each socket with the pocket of the floating HiPer-D connector; 3.6 mm of floor left under the wires (round 19)')
# ---------------- tube (T): joint along y, long side along z
XT,ZT,YS,GT=497.8,1500.0,-46.0,6.7
TS=hiperd(24.66,39.14,1.24,33.32,(9,9,8),False,11.05);TP=hiperd(26.77,39.14,1.24,33.32,(9,9,8),True,11.05)
MS=M((XT,YS,ZT),(0,1,0),(0,0,-1));MP=M((XT,YS+GT,ZT),(0,-1,0),(0,0,1))
nt='tube connector, %s: Glenair HiPer-D, aluminium shell, electroless nickel; mates by itself when the tube drops into the cradles'+AN
put('Alt_QD_Receptacle',at(TS[0],MS),'T',note=nt%'fork half, sockets, on a floating plate in the floor of the left cradle: sockets here because this side is the live one',std='Glenair 280-019S2H26MEN, 26 contacts #22, 5 A, IP67 mated, 500 matings',mass=.011)
put('Alt_QD_Insert',at(TS[1],MS),'T',mass=.007);put('Alt_QD_Contacts',at(TS[2],MS),'T',mass=.0035)
put('Tube_QD_Shell',at(TP[0],MP),'T',note=nt%'tube half, pins, screwed to the lug',std='Glenair 280-018P2H26MEGN, 26 contacts #22, 5 A, IP67 mated, 500 matings',mass=.011)
put('Tube_QD_Insert',at(TP[1],MP),'T',mass=.007);put('Tube_QD_Pins',at(TP[2],MP),'T',mass=.0035)
for j,q in((1,-1),(2,1)):
    put('Scr_TubeQD_%d'%j,at(capscrew(1.25,2.25,1.5,6.6,0,q*16.66),MP),'T',mat='steel',like='Tube_QD_Shell',note='holds the pin half to the lug, with thread lock',std='ISO 4762 - M2.5 x 6 - A2-70',mass=.0004)
    put('Scr_AltQD_%d'%j,at(capscrew(1.25,2.25,1.5,4.1,0,q*16.66),MS),'T',mat='steel',like='Alt_QD_Receptacle',note='holds the socket half to the floating plate, with thread lock',std='ISO 4762 - M2.5 x 4 - A2-70',mass=.0003)
yb=YS-1.24                                       # back of the socket flange = top of the plate
pl=fuse([box(491.6,504,yb-3,yb-.95,1470,1530),box(491.6,504,yb-.96,yb,1479.3,1520.7)])
pl=pl.cut([box(XT-5.8,XT+5.8,-60,-40,1485.8,1514.2)]+[yc(1.05,XT,-60,-40,ZT+q*16.66)for q in(-1,1)]+[yc(1.98,XT,-60,-40,ZT+q*23)for q in(-1,1)])
put('Alt_QD_Plate',solid(pl),'T',mat='steel',like='Alt_QD_Receptacle',note='floating plate of the tube connector, 17-4PH, 60 x 12.4 x 3 mm: slides 1.2 mm each way in a slot of the cradle whose sides hold its stepped ends down; two guide pins find the holes in the lug',std='')
for j,q in((1,-1),(2,1)):
    z=ZT+q*23;s=fuse([yc(1.98,XT,yb-3,-38.0,z),Part.makeCone(1.98,.7,2.4,V(XT,-38.0,z),V(0,1,0))]);put('Alt_QD_GuidePin_%d'%j,solid(s),'T',mat='steel',like='Alt_QD_Receptacle',note='guide pin of the tube connector, 4 mm, hardened, pressed into the floating plate; catches 1.2 mm off centre',std='')
# cradle, left
r=shp('Alt_Receiver_L','T');sl=1.2
rf=r.fuse([xc(2.7,513.9,520.5,-37,1500),box(489,506,-62.5,-48,1478,1522).common(xc(60.4,489,507))])
c=[box(480,505.4,-50.45,-47.95,1468.8,1531.2),box(480,505.4,-50.45,-44,1477.9,1522.1),box(480,505.3,-60.4,-48,1500-15.3,1500+15.3),box(480,504,-63.4,-59,1494.3,1514),box(500,514,-65,-40,1494,1506)]
k_=box(487.5,489.0,-63.6,-46.2,1466,1534).common(xc(66,487,490)).cut(loft([(489.5,-90,1493.5),(489.5,-60.0,1493.5),(489.5,-52,1466),(489.5,-90,1466)],[(487,-90,1493.5),(487,-60.0,1493.5),(487,-52,1466),(487,-90,1466)]))
KS=[(-55.0,1529.0),(-51.2,1471.0)];KS=[(-55.5,1526.5),(-53.0,1475.5)]
r2=rf.cut(c+[xc(1.05,488,495.5,y,z)for y,z in KS])
# plastic pads on the inner face: stop the tube from sitting off to one side while it comes down
hw=lambda h:35.5+13/90*h;U=math.tan(math.radians(15))
def lp(x,h0,h1,g):
    d=(505-x)*U;return [(x,h0,1500-(hw(h0)-d+g)),(x,h1,1500-(hw(h1)-d+g)),(x,h1,1500+(hw(h1)-d+g)),(x,h0,1500+(hw(h0)-d+g))]
XS=498.5;T8=13/90;nn_=math.hypot(1,T8);SM=M((XS,0,1500+hw(0)+4.5),(0,1/nn_,T8/nn_),(0,0,-1))
ring=xc(69.3,487.5,489.0).cut([loft(lp(487,-80,80,1.5),lp(490,-80,80,1.5)),at(Part.makeCylinder(12.2,11.5,V(0,0,-6)),SM),box(486,490,-80,-46,1400,1600)])
dogc=Part.makeCylinder(80,4,V(486.5,0,1500),V(1,0,0),36.5);dogc.rotate(V(0,0,1500),V(1,0,0),0)
# groove of the stop dog: angles from +y toward +z, 184 to 222 deg
sec=Part.makeCylinder(95,4,V(),V(0,0,1),40);sec.rotate(V(),V(0,0,1),183);sec=at(sec,M((486.5,0,1500),(1,0,0),(0,1,0)));ring=ring.cut(sec.cut(xc(59.8,480,495)))
pp=sorted([q for q in ring.Solids if q.Volume>60],key=lambda q:q.CenterOfMass.z);print('pads',[round(q.Volume)for q in pp])
for j,q in enumerate(pp,1):two('Alt_ReceiverPad_%d_%%s'%j,q,'T',mat='delrin_black',like='Alt_Receiver_%s',note='slide pad, acetal, 1.5 mm, bonded to the inner face of the cradle: leaves the tube 0.5 mm to each side while it comes down',std='')
put('Alt_Receiver_L',solid(r2),'T',add='slot for the floating plate of the HiPer-D connector (round 19)')
ko=solid(k_.cut([fuse([xc(1.4,480,490,y,z),Part.makeCone(2.5,1.4,1.1,V(487.49,y,z),V(1,0,0))])for y,z in KS]))
put('Alt_QD_Keeper',ko,'T',mat='steel',like='Alt_QD_Receptacle',note='cover of the slot, 1.5 mm stainless: keeps the floating plate from sliding out',std='')
for j,(y,z)in enumerate(KS,1):
    s=fuse([xc(1.25,488.4,494.9,y,z),Part.makeCone(2.4,1.25,1.1,V(487.55,y,z),V(1,0,0))]).cut(xc(.75,487,488.2,y,z));put('Scr_QDKeeper_%d'%j,solid(s),'T',mat='steel',like='Alt_QD_Receptacle',note='holds the cover of the connector slot',std='ISO 10642 - M2.5 x 8 - A2-70',mass=.0004)
d=shp('Trunnion_StopDog_L','T');v0=d.Volume;d=d.cut(box(489,505.5,-59.9,-50,1484.2,1500));print('dog loses mm3',v0-d.Volume);put('Trunnion_StopDog_L',solid(d),'T',add='inner corner relieved 1 mm for the floating connector')
# lug, left
l=shp('Tube_Lug_L','T');l=l.fuse(box(491.4,504.6,-45,-30.2,1479.9,1520.1).common(box(480,505,-45,-29,1470,1530)))
c=[box(491.2,506,-46,YS+GT+1.26,1500-19.9,1500+19.9),box(XT-5.85,506,-46,-26.8,1500-14.3,1500+14.3),box(490.5,504,-34,-22,1489,1511),yc(4.8,497.5,-30,0,1500)]
c+=[yc(1.05,XT,-40,-31.2,ZT+q*16.66)for q in(-1,1)]+[yc(2.1,XT,-46,-34.8,ZT+q*23)for q in(-1,1)]+[Part.makeCone(3.0,2.1,1.0,V(XT,-45.01,ZT+q*23),V(0,1,0))for q in(-1,1)]
sw=box(491,504,-4,30,1528,1532)
c+=[xc(7.0,497,506,-24,1500+q)for q in(-20.5,20.5)]
put('Tube_Lug_L',solid(l.cut(c)),'T',add='pocket and two guide holes for the HiPer-D connector (round 19)')
# leads: trimmed to the new bodies
bodyS=box(XT-7,XT+7,-58.29,-45,1484,1516);bodyP=box(XT-7,XT+7,-46,-26.9,1484,1516);w26='26 single 24 AWG ETFE wires in a screened sleeve since round 19 (two of them carry 24 V to the camera computer)'
def big(s):return max(s.Solids,key=lambda q:q.Volume) if s.Solids else s
put('Cbl_Tube_Twist',big(shp('Cbl_Tube_Twist','T').cut(bodyS)),'T',add=w26);put('Cbl_Tube_Pigtail',big(shp('Cbl_Tube_Pigtail','T').cut(bodyP)),'T',add=w26)
for n in('Cbl_Tube_Fork',):put(n,shp(n,'W'),'W',add=w26)
put('Cbl_Tube_Trunk',shp('Cbl_Tube_Trunk','T'),'T',note=P['Cbl_Tube_Trunk']['note'].replace('the 24 single','the 26 single'))
bodyF=box(491,506,YA-22,YA+22,870,ZF+GAP+2.39+10.92)
put('Cbl_ArmLoom_L',big(shp('Cbl_ArmLoom_L','W').cut(bodyF)),'W');put('Cbl_AltMotor',mir(big(mir(shp('Cbl_AltMotor','W')).cut(bodyF))),'W')
import cablelib as cl
def beam(n,r,f):
    s=f(shp(n,'W'));old=s.cut(box(452,520,-400,-280,800,900))
    pts=np.array([(498.0,-338,858.9),(497.0,-338,857.4),(493,-338,856.9),(487,-338,857.0),(480,-337.8,858.0),(472,-337.4,860.3),(464,-336.5,862.4),(456,-333.6,863.4),(451.5,-331.2,863.4)],float)
    X=cl.resample(pts,1.0);X=cl.gentle_smooth(X,5,3);X=cl.resample(X,2.0);t=cl.tube_solid(X,r);q=big(old).fuse(t.cut(box(400,452,-400,-280,800,900)))
    print(n,'solids',len(q.Solids),'rmin',round(cl.curve_rmin(cl.centre_curve(X)),1));put(n,f(q if len(q.Solids)>1 else solid(q)),'W')
beam('Cbl_Beam_L',3.2,lambda q:q);beam('Cbl_Beam_R',2.6,mir)
