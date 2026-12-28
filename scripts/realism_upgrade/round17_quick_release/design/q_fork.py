import sys;sys.path.insert(0,'/root/w/scripts')
from qlib import *
rem=[]
ROT=lambda s,a:(lambda q:(q.rotate(V(0,0,1500),V(1,0,0),a),q)[1])(s.copy())
def sec(r0,r1,x0,x1,a0,a1):
    s=sect(r1,a0,a1,x1-x0);s=s.cut(Part.makeCylinder(r0,x1-x0+2,V(0,0,-1)));return at(s,M((x0,0,1500),(1,0,0),(0,1,0)))
U=math.tan(math.radians(15));T8=13/90.
# ---- foot joint: male dovetail on the arm, x 491..507, z 872..938, centre y=-330
YC=-330.0
def fw(z):return 72.5+T8*(z-872)
def fpro(x,z0,z1,g=0):
    d=(x-491)*U
    return [(x,YC-(fw(z0)-d+g),z0),(x,YC-(fw(z1)-d+g),z1),(x,YC+(fw(z1)-d+g),z1),(x,YC+(fw(z0)-d+g),z0)]
CY,CZ=YC+fw(905)-11.0,905.0         # latch shaft: lobe r 14 stands 5 mm beyond the flank when locked
CY2=2*YC-CY                        # second latch shaft, at the back of the foot, turned by a link from the first
CRK=145.0;CR=20.0                 # crank of the link: angle when locked, radius (the lever turns -110 deg: 145 -> 35)
yc26=-8.0                          # connector centre from YC
def foot_male():
    m=loft(fpro(491,872,938),fpro(507.5,872,938))
    return m
def dsh(W,h,z0,z1,off=0):
    return rnd(poly([(-W/2-off,h/2+off,z0),(W/2+off,h/2+off,z0),(W/2-1.4+off,-h/2-off,z0),(-W/2+1.4-off,-h/2-off,z0)],(0,0,z1-z0)),1.6,lambda e:abs(e.BoundBox.ZLength-(z1-z0))<.01)
def hd(W,F,rows,male):
    sh_=box(-F/2,F/2,-6.2,6.2,0,.9).fuse(dsh(W,8.3 if male else 7.4,.9,6.0)).removeSplitter()
    if male:ins=dsh(W-1.2,6.9,-9,.9);sh_=sh_.cut([dsh(W-.8,7.6,.8,8),dsh(W-1.1,7.0,-1,2)])
    else:ins=dsh(W-1.2,6.9,-9.0,6.0);sh_=sh_.cut(dsh(W-1.1,7.0,-1,8))
    pos=[((i-(c-1)/2)*2.29,(1-r)*1.98)for r,c in enumerate(rows)for i in range(c)]
    pins=[Part.makeCylinder(.38,(6.0 if male else 1.2)+9.5,V(x,y,-11 if not male else -10.5))for x,y in pos]
    if not male:ins=ins.cut([Part.makeCylinder(.5,5,V(x,y,2))for x,y in pos])
    return sh_,ins.cut([Part.makeCylinder(.38,30,V(x,y,-20))for x,y in pos]),Part.makeCompound(pins)
arms={}
for S in 'LR':
    I=(lambda s:s) if S=='L' else mir
    a=I(shp('Fork_Arm_'+S));cap=shp('Fork_BearingCap_L')
    old=shp('Fork_AltStop_L2') if S=='L' else mir(shp('Fork_AltStop_R2'))
    head=fuse([xc(95,509.4,564.6),cone(92.6,95,507,509.4,0,1500),cone(95,92.6,564.6,567,0,1500)])
    # whole head solid: keep only what is above the old split and the old bearing seat, plus the pockets that are no longer needed
    a=a.fuse([head.common(box(500,570,-100,100,1470,1600)),xc(60,507,567)]).removeSplitter()
    a=a.cut([xc(47.5,526 if S=='L' else 525,568),xc(36,500,530),xc(72.5,500,523)])
    # foot
    sol=[xc(13,507,567,YC+dy,z)for dy in(-70,0,70)for z in(872,918)]+[xc(10,507,567,YC+dy,895)for dy in(-35,35)]+[xc(9.5,507,519.5,-295,918)]
    boss=[xc(17,507,567,CY,CZ),xc(17,507,567,CY2,CZ),box(550,567,CY2-30,CY+25,887,943)]
    a=a.fuse(sol+boss+[foot_male()]).removeSplitter()
    a=a.common(box(480,567,-450,100,800,1600))
    a=a.cut([xc(9.0,480,575,CY,CZ),xc(14.6,480,505.3,CY,CZ),xc(9.0,480,575,CY2,CZ),xc(14.6,480,505.3,CY2,CZ),box(491.5,505,YC+yc26-28,YC+yc26+28,871,886),box(493,505,YC+yc26-23,YC+yc26+23,880,896),Part.makeCylinder(8.5,44,V(494,YC+yc26,890),V(.86,0,.5)),box(518,551,YC+yc26-14,YC+yc26+20,890,936)])
    # pocket of the link, open to the outside, closed by a plate that sits flush
    PLT=lambda x0,x1,g=0:rnd(box(x0,x1,CY2-26-g,CY+23+g,890-g,940+g),4,lambda e:abs(e.BoundBox.XLength-(x1-x0))<.01)
    kr=lambda c,a_:(c+CR*math.cos(math.radians(a_)),CZ+CR*math.sin(math.radians(a_)))
    def swing(c,r0,r1,x0,x1,A_):
        out=[xc(r0,x0,x1,c,CZ)]
        for a_ in A_:
            y,z=kr(c,a_);out.append(xc(r1,x0,x1,y,z));k=math.radians(a_)
            n_=(-math.sin(k),math.cos(k));out.append(poly([(x0,c+n_[0]*r1,CZ+n_[1]*r1),(x0,y+n_[0]*r1,z+n_[1]*r1),(x0,y-n_[0]*r1,z-n_[1]*r1),(x0,c-n_[0]*r1,CZ-n_[1]*r1)],(x1-x0,0,0)))
        return out
    pk=[xc(12.8,557.4,565.1,c,CZ)for c in(CY,CY2)]+[box(557.4,565.1,CY2-16.4-6.6,CY+16.4-6.0,912.4,929.6)]
    for c in(CY,CY2):pk+=swing(c,12.8,6.4,557.4,565.1,range(145,34,-10))
    a=a.cut(fuse(pk).common(box(550,570,CY2-23.5,CY+23,880,931)))
    PS=[(CY2-17,896),(CY+18,896.5),(CY2-17,935),(CY+17,935),((CY+CY2)/2,898)]
    a=a.cut(PLT(565,568,.15)).cut([xc(1.65,557,566,y,z)for y,z in PS])
    pl=PLT(565,567).cut([xc(9.4,560,570,CY,CZ),xc(3.6,560,570,CY-26,CZ)]+[xc(2.1,560,570,y,z)for y,z in PS]+[cone(2.1,4.1,565.4,567.05,y,z)for y,z in PS])
    put('Fork_ArmLinkPlate_'+S,I(solid(pl)),'W','alu_natural','Dowel_ArmToBeam_L1','cover plate over the link of the two arm latches, 2 mm, flush with the arm',asm='Fork')
    sc=[]
    for y,z in PS:sc.append(fuse([cone(1.9,3.9,565.4,566.9,y,z),xc(1.95,557.5,565.5,y,z)]).cut(xc(1.1,565.9,568,y,z)))
    for k,s in enumerate(sc,1):put('Scr_ArmLatchPlate_%s%d'%(S,k),I(s),'W','steel','Scr_AltStop_L21','countersunk screw of the cover plate',asm='Fork',std='ISO 10642 M4 x 10 A2-70',mass=.001)
    # the anvil of the +95 deg stop
    da=-16.3 if S=='L' else 0
    an=ROT(old,da).cut(xc(73.6,503.5,520));an=solid(an)
    if S=='L':
        a=a.fuse(ROT(old,0).common(box(507,511,-100,0,1400,1600)).fuse([xc(2.6,509,531,-76.3,1489.9),xc(2.6,509,531,-86.2,1488.6)])).removeSplitter()
    a=a.cut(an)
    put('Fork_AltStop_%s2'%S,I(an),'W',mass=an.Volume*7.8e-6)
    for k in(1,2):
        n='Scr_AltStop_%s2%d'%(S,k);s=ROT(I(shp(n)),da)
        b=s.BoundBox;a=a.cut(xc(2.1,507,528,(b.YMin+b.YMax)/2,(b.ZMin+b.ZMax)/2))
        put(n,I(s),'W')
    put('Pad_AltStop_%s2'%S,I(ROT(I(shp('Pad_AltStop_%s2'%S)),da)),'W')
    # threads of the bearing cover: six M5 at the old places
    if S=='L':a=a.cut([xc(2.1,555,568,y,z)for y,z in((52,1530),(0,1560),(-52,1530),(-52,1470),(0,1440),(52,1470))])
    else:a=a.cut([xc(2.1,555,568,y,z)for y,z in((48.5,1472),(0,1444),(-48.5,1472),(48.5,1528),(-48.5,1528))])
    if S=='L':
        a=a.cut([xc(6,500,570,21.5,1423)]);
    a=solid(a);arms[S]=a
    put('Fork_Arm_'+S,I(a),'W',mass=a.Volume*2.68e-6,note='cored A356-T6 casting, 6 mm skins, 8 mm walls; bearing head in one piece (no caps to take off): both bearings go in from outside; shallow recess for the cradle of the tube; foot with a tapered dovetail (8.2 deg per side, 15 deg undercut) that drops into the end of the cross-beam and is held by one lever; wiring inside, joined by a connector in the foot')
    # latch of the arm
    lob=xc(14,492,504.5,CY,CZ);
    ls=at(sect(14,-52,38,12.4,0),M((492,CY,CZ),(1,0,0),(0,1,0)))        # local x = +y, angles toward +z
    s=fuse([xc(8.8,506,588,CY,CZ),xc(7,492,507,CY,CZ),ls]);put('Fork_ArmLatch_Shaft_'+S,I(solid(s)),'W','steel','Dowel_ArmToBeam_L1','latch shaft of the fork arm, 17-4PH: its cam turns out of the dovetail under a hardened ledge of the beam and pulls the foot down with about 5 kN; past centre, so it cannot open by itself',asm='Fork')
    ck=lambda c:fuse(swing(c,12.0,5.5,558,561,[CRK]))
    ls2=at(sect(14,142,232,12.4,0),M((492,CY2,CZ),(1,0,0),(0,1,0)))
    s2=fuse([xc(8.8,506,561.2,CY2,CZ),xc(7,492,507,CY2,CZ),ls2,ck(CY2)]+[xc(3,561,564.4,*kr(CY2,CRK))]).removeSplitter()
    put('Fork_ArmRearLatch_Shaft_'+S,I(solid(s2)),'W','steel','Dowel_ArmToBeam_L1','second latch shaft, at the back of the foot, 17-4PH: turned by the link, so the one red lever works both; each cam alone can hold the arm',asm='Fork')
    s=fuse([solid(s),ck(CY),xc(3,561,564.4,*kr(CY,CRK))]).removeSplitter();put('Fork_ArmLatch_Shaft_'+S,I(solid(s)),'W','steel','Dowel_ArmToBeam_L1',META['Fork_ArmLatch_Shaft_'+S]['note'],asm='Fork')
    (y1,z1),(y2,z2)=kr(CY,CRK),kr(CY2,CRK);ln=fuse([xc(5.5,561.3,564.3,y1,z1),xc(5.5,561.3,564.3,y2,z2),box(561.3,564.3,y2,y1,z1-1.9,z1+4.1)]).cut([xc(3.05,560,566,y1,z1),xc(3.05,560,566,y2,z2)])
    put('Fork_ArmLink_'+S,I(solid(ln)),'W','steel','Dowel_ArmToBeam_L1','link between the two latch shafts of the arm: both turn together',asm='Fork')
    b,g=lever(150,19,10,15,13,8.9);b=b.cut(Part.makeCylinder(3.6,40,V(26,0,-10)));LM=M((571,CY,CZ),(1,0,0),(0,-1,0))
    put('Fork_ArmLatch_Lever_'+S,I(at(b,LM)),'W','wire_red','Dowel_ArmToBeam_L1','red lever of the fork arm: lies along the foot when locked, turn it up 110 deg to release, then lift the arm straight up',asm='Fork');put('Fork_ArmLatch_Grip_'+S,I(at(g,LM)),'W','rubber_grip','Dowel_ArmToBeam_L1','soft grip',asm='Fork',mass=.035)
    c=Part.makeCylinder(3.4,21,V(26,0,-8)).fuse(Part.makeCylinder(6,5,V(26,0,12.2))).removeSplitter();put('Fork_ArmLatch_Catch_'+S,I(at(c,LM)),'W','alu_black','Dowel_ArmToBeam_L1','sprung catch: pull out to free the lever',asm='Fork')
    a2=a.cut(xc(3.6,562.5,568,CY-26,CZ));put('Fork_Arm_'+S,I(solid(a2)),'W',mass=a.Volume*2.68e-6,note=META['Fork_Arm_'+S]['note'])
    m,mi,mp=hd(38.96,53.0,(15,15,14),True);f_,fi,fp=hd(37.8,53.0,(15,15,14),False)
    MT=M((498.2,YC+yc26,878.6),(0,0,-1),(0,1,0));MR=M((498.2,YC+yc26,871.2),(0,0,1),(0,-1,0))
    std='D-sub HD-44, IP67 machined contacts, 0.76 um gold, rated 500+ matings, float-mount hardware +-1 mm';asm='Fork'
    w=dict(L='tube lead, altitude encoder and lock switch',R='altitude motor (contacts in parallel) and latch switch')[S]
    for n,s,mt,mat,no,ms in(('Fork_ArmPlug_Shell_',m,MT,'chrome','connector in the foot of the arm, mates by itself when the arm drops in: '+w,.016),('Fork_ArmPlug_Insert_',mi,MT,'delrin_black','insert',.006),('Fork_ArmPlug_Pins_',mp,MT,'gold_pin','44 pins; two short ones close the safety loop last',.004),('Fork_ArmSocket_Shell_',f_,MR,'chrome','connector in the end of the cross-beam, float mounted: '+w,.016),('Fork_ArmSocket_Insert_',fi,MR,'delrin_black','insert',.006),('Fork_ArmSocket_Contacts_',fp,MR,'gold_pin','44 sockets',.004)):
        put(n+S,I(at(s,mt)),'W',mat,'Dowel_ArmToBeam_L1',no,asm=asm,mass=ms,std=std if 'Shell' in n else '')
    for k in range(1,7):rem+=['Scr_ArmToBeam_%s%d'%(S,k),'Wsh_Scr_ArmToBeam_%s%d'%(S,k)]
# ---- cross-beam
b=shp('Fork_CrossBeam')
for I in((lambda s:s),mir):
    q=[box(467,502,YC-103,YC+103,855,935),xc(5,487,507,-260,871.9),]
    q+=[xc(4.4,486.5,507,YC+dy,z)for dy in(-70,0,70)for z in(872,918)]+[xc(5.2,490,507,YC+dy,895)for dy in(-35,35)]+[xc(9.1,486.5,507,-295,918)]
    b=b.fuse([I(s)for s in q[:1]+q[2:]]).removeSplitter()
    c=[loft(fpro(490,870.5,960,.03),fpro(508,870.5,960,.03)),*[q_ for c_ in(CY,CY2) for q_ in(xc(17.5,491.5,505,c_,CZ),xc(14.2,489,505.5,c_,CZ),xc(9.3,504.6,509,c_,CZ),box(504.6,509,c_-9.3,c_+9.3,CZ,945))],box(491.4,505,YC+yc26-27.5,YC+yc26+27.5,868,871.5),box(493.5,503,YC+yc26-21,YC+yc26+21,857.5,872),box(460,499,YC+yc26-7,YC+yc26+7,857.4,868.4)]
    b=b.cut([I(s)for s in c])
soc=loft(fpro(490,870.5,960,.03),fpro(508,870.5,960,.03))
for S,I in(('L',lambda s:s),('R',mir)):
    for k,c_ in((1,CY),(2,CY2)):
        q=xc(17.45,491.6,504.9,c_,CZ).cut([xc(14.2,489,506,c_,CZ),soc]);q=max(q.Solids,key=lambda w:w.Volume)
        put('Fork_ArmLatch_Ledge_%s%d'%(S,k),I(q),'W','steel','Dowel_ArmToBeam_L1','ledge of the arm latch, 17-4PH H900, pressed and bonded into the end of the cross-beam: the cam bears against it, not on the aluminium',asm='Fork')
b=b.cut(Part.makeCylinder(7,8,V(206,-321,849)));b=solid(b);put('Fork_CrossBeam',b,'W',mass=b.Volume*2.7e-6,note='6061-T6 rectangular hollow section 216 x 90 x 6 mm with 40 mm solid ends, machined after welding: tapered dovetail sockets for the fork arms, two hardened latch ledges and one floating connector in each')
for S in 'LR':rem+=['Dowel_ArmToBeam_%s1'%S,'Dowel_ArmToBeam_%s2'%S,'Fork_BearingCap_'+S]
rem+=[n for n in P if 'BearingCap_' in n and not n.startswith(('Alt_Drive','Az_Drive'))]
rem+=['Fork_CapShim_R1','Fork_CapShim_R2','Sw_AnvilPresent','Cbl_AnvilSwitch']
# ---- second bearings, preload ring
br=shp('Alt_Bearing_L').copy();br.translate(V(-21,0,0));put('Alt_Bearing2_L',br,'W',like='Alt_Bearing_L',mass=.385,note='second bearing: with two per arm the spindle and cradle stay true when the tube is lifted out',std=P['Alt_Bearing_L']['std']);put('Alt_Bearing2_R',mir(br),'W',like='Alt_Bearing_R',mass=.385,note='second bearing of the right arm; both outer rings float',std=P['Alt_Bearing_R']['std'])
put('Alt_BearingRing_L',xc(47.4,544,547).cut(xc(41,540,550)),'W','steel','Alt_PreloadSpring','spacer between the outer rings of the left bearings',std='')
# ---- path pad, dock anvil now fixed
s=shp('Fork_DogPathPad_L').cut(xc(73.5,490,520));put('Fork_DogPathPad_L',s,'W')
s=mir(shp('Fork_DockAnvil_R')).cut(xc(73.6,503.5,540));s=solid(s);put('Fork_DockAnvil_R',mir(s),'W',note='altitude hard stop at -5 deg, now fixed: the stop dog stays in the fork with the cradle, so nothing has to be moved to lift the tube out')
# ---- drive plate closed over the top
p=mir(shp('Alt_DrivePlate'));up=xc(89.8,567,577).common(box(560,580,-95,95,1499.9,1600));p=p.fuse(up).removeSplitter().cut(xc(36.0,560,580))
p=p.cut([xc(2.75,560,580,y,1528)for y in(48.5,-48.5)]+[xc(5,571.5,580,y,1528)for y in(48.5,-48.5)]);put('Alt_DrivePlate',mir(solid(p)),'W',note='10 mm plate on the outer face of the right arm: covers the whole bearing seat (the bearing floats 2 mm behind it) and carries worm block and motor; closed all round, so wheel, worm, belt and motor stay sealed behind the cover for good')
for k,y in((1,48.5),(2,-48.5)):
    s=mir(shp('Scr_AltDrivePlate_3')).copy();s.translate(V(0,y-48.5,56));put('Scr_AltDrivePlate_%d'%k,mir(s),'W',like='Scr_AltDrivePlate_3')
# ---- bearing cover left: closed dome, channel for the lead inside
D=V(0,-.529,-.849);D.normalize();CM_=M((0,0,1500),(1,0,0),(D.x,D.y,D.z))
XC=lambda r,x0,x1:Part.makeCylinder(r,x1-x0,V(0,0,x0))          # local: z = x of the telescope, x = down the arm
tail=box(0,120,-22.5,22.5,567,579).fuse(Part.makeCylinder(22.5,12,V(120,0,567))).cut(XC(50,560,585))
body=fuse([XC(66,567,617),Part.makeCone(66,61.5,4.5,V(0,0,617)),tail])
body=body.cut([XC(54,571,617.5),XC(36,560,575)]).fuse([XC(47.4,565,571).cut(XC(36,560,575)),XC(31,601.5,618),XC(47,617.6,641),Part.makeCone(47,42,5,V(0,0,641))]).removeSplitter()
body=body.cut([XC(13.5,600,622),XC(43.5,621.5,643),box(0,40,-6,6,601.4,621.6),box(30,53,-7,7,601.4,621.6),box(28,53,-7,7,617,622),box(50,135,-10,10,560,576.2),box(44,72,-10,10,570,613)])
b_=at(body,CM_);b_=b_.cut([t for y,z in((52,1530),(0,1560),(-52,1530),(-52,1470),(0,1440),(52,1470))for t in(xc(2.8,560,630,y,z),xc(5.2,616,630,y,z))]+[xc(1.3,601,607,y,z)for y,z in((-27.6,1501),(1,1527.5),(27.5,1499),(-1,1472.5))])
tb=shp('Scr_AltCupTail').BoundBox;b_=b_.cut(xc(13.2,560,568.3,-65.5,1394.7)).cut(xc(2.2,560,585,(tb.YMin+tb.YMax)/2,(tb.ZMin+tb.ZMax)/2))
S_=sorted(b_.Solids,key=lambda q:-q.Volume);print('cup solids',[round(q.Volume)for q in S_],b_.isValid());c=S_[0]
put('Alt_BearingCover_L',c,'W',mass=c.Volume*2.7e-6,note='closed cover over the end of the left spindle: spigot holds the bearing, slotted boss carries the encoder stator, dome gives the tube lead its bend; no connector outside any more: it stays on when the telescope is taken apart')
s=shp('Alt_TwistClip').copy();s.translate(V(6,0,0));put('Alt_TwistClip',s,'W')
json.dump({k_:dict(o=[0,c_,CZ],d=[1,0,0],a=-110,f='W')for k_,c_ in(('Fork_ArmLatch_L',CY),('Fork_ArmLatch_R',CY),('Fork_ArmRearLatch_L',CY2),('Fork_ArmRearLatch_R',CY2))},open(OUT+'latch_arm.js','w'))
save('fork',rem)
