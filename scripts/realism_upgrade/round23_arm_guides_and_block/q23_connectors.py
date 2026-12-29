"""Round 23: arm connectors on our own floating plate with two guide pins and two guide dowels; tube connector: centring springs and shim; new Glenair numbers."""
exec(open('/root/w/scripts/pre23.py').read())
_h=_c[_c.index('def hiperd'):_c.index('def capscrew')];assert '27.76' in _h
exec(_h.replace('def hiperd(','def hiperd2(').replace('bl=W+1.0 if bush else 27.76','bl=BL').replace('-FT-depth-1.2','-FT-depth-2.0'))
BL=41.53;OUT=''
XA,YA,ZF=498.2,-338.0,872.90;GAP=6.7;FT=1.24;XD=500.0
use=dict(L='tube lead, altitude encoder, lock switch and safety loop',R='altitude motor (three contacts for each lead), safety loop, and a link between two contacts that gives the control board its ANVIL_OK signal (J20 pins 1 and 2)')
B_=hiperd2(38.38,53.04,FT,47.04,(15,15,14),False,11.05);F_=hiperd2(40.49,53.04,FT,47.04,(15,15,14),True,11.05)
MR=M((XA,YA,ZF),(0,0,1),(0,-1,0));MT=M((XA,YA,ZF+GAP),(0,0,-1),(0,1,0))
one=[('L',lambda q:q),('R',mir)]
for S,g in one:
    for h,Q,m_,num,where in(('Fork_ArmSocket_',B_,MR,'280-019S3H44MTN','connector in the end of the cross-beam, sockets, on a floating plate that lets it move 1.3 mm each way'),('Fork_ArmPlug_',F_,MT,'280-018P3H44MTGN','connector in the foot of the arm, pins, screwed in fixed')):
        sk=h=='Fork_ArmSocket_'
        put(h+'Shell_'+S,g(at(Q[0],m_)),'W',note=where+': Glenair HiPer-D, aluminium shell, nickel-PTFE; two dowels lead the arm and two pins lead the plate, so it mates by itself when the arm drops in: '+use[S]+' [HUMAN part choice]',std='Glenair %s, 44 contacts #22, 5 A, IP67 mated, 500 matings'%num,mass=.015)
        put(h+'Insert_'+S,g(at(Q[1],m_)),'W',note='insert, crimp contacts can be changed one by one',mass=.012)
        put(h+('Contacts_' if sk else 'Pins_')+S,g(at(Q[2],m_)),'W',note='44 crimp contacts #22, gold',mass=.006)
    for j,q in((1,-1),(2,1)):
        put('Scr_ArmPlug_%s%d'%(S,j),g(at(capscrew(1.25,2.25,1.5,8,0,q*23.52),MT)),'W',mat='steel',note='holds the pin half to the foot of the arm, with thread lock',std='ISO 4762 - M2.5 x 8 - A2-70',mass=.0005)
        put('Scr_ArmSocket_%s%d'%(S,j),g(at(capscrew(1.25,2.25,1.5,4.1,0,q*23.52),MR)),'W',mat='steel',note='holds the socket half to the floating plate, with thread lock',std='ISO 4762 - M2.5 x 4 - A2-70',mass=.0003)
        y=YA+q*32.6
        put('Fork_ArmFloat_Bush_%s%d'%(S,j),g(solid(fuse([zc(2.0,XA,y,868.6,871.71),zc(4.3,XA,y,871.70,872.3)]).cut(zc(1.3,XA,y,860,880)))),'W',mat='steel',like='Fork_ArmSocket_Shell_'+S,note='stepped bush: 4 mm sleeve, 3.1 mm high, in a 6.6 mm hole of the floating plate, with an 8.6 mm rim that holds the plate down; gives the plate 1.3 mm each way',std='')
        s=fuse([zc(1.25,XA,y,862.3,872.31),zc(2.35,XA,y,872.3,873.8)]).cut(zc(.75,XA,y,873.0,875))
        put('Scr_ArmFloat_%s%d'%(S,j),g(solid(s)),'W',mat='steel',like='Fork_ArmSocket_Shell_'+S,note='holds the stepped bush of the floating plate to the cross-beam, with thread lock',std='ISO 7380-1 - M2.5 x 10 - A2-70',mass=.0005)
        y=YA+q*40.5
        put('Fork_ArmFloat_Pin_%s%d'%(S,j),g(solid(fuse([zc(1.98,XA,y,868.66,881.0),Part.makeCone(1.98,.7,2.4,V(XA,y,881.0),V(0,0,1))]))),'W',mat='steel',like='Fork_ArmSocket_Shell_'+S,note='guide pin of the arm connector, 4 mm, hardened, pressed into the floating plate; catches 3.3 mm off centre',std='')
        y0,y1=sorted((YA+q*21.4,YA+q*26.5))
        put('Fork_ArmPlug_Shim_%s%d'%(S,j),g(solid(box(XA-6.2,XA+6.2,y0,y1,880.84,882.02).cut(zc(1.6,XA,YA+q*23.52,870,890)))),'W',mat='steel',like='Fork_ArmSocket_Shell_'+S,note='spacer under the pin half, 1.18 mm; sets how far the two halves go together, change it if the real connector asks for it',std='')
    pl=box(XA-6.2,XA+6.2,YA-43.5,YA+43.5,868.66,871.66);pl=pl.makeFillet(1.0,[e for e in pl.Edges if e.BoundBox.ZLength>2.9])
    pl=pl.cut([box(XA-5.75,XA+5.75,YA-21.2,YA+21.2,860,880)]+[zc(r,XA,YA+q*o,860,880)for q in(-1,1)for r,o in((1.05,23.52),(3.3,32.6),(1.98,40.5))])
    put('Fork_ArmFloat_Plate_'+S,g(solid(pl)),'W',mat='steel',like='Fork_ArmSocket_Shell_'+S,note='floating plate of the arm connector, 17-4PH, 87 x 12.4 x 3 mm: slides 1.3 mm each way under two stepped bushes',std='')
    for j,y in((1,YA-53.0),(2,YA+62.0)):
        s=fuse([zc(4.0,XD,y,855.5,886.5),Part.makeCone(4.0,1.5,4.0,V(XD,y,886.5),V(0,0,1))])
        put('Fork_ArmDowel_%s%d'%(S,j),g(solid(s)),'W',mat='steel',like='Fork_ArmLatch_Ledge_L1',asm='Fork',note='guide dowel, 8 mm, hardened, pressed 15 mm into the cross-beam: leads the arm to within 0.5 mm over the last 11.5 mm, before the connector meets',std='')
# foot
wA=dict(L=shp('Fork_Arm_L','W'),R=mir(shp('Fork_Arm_R','W')))
fill=[box(491.0,505.8,YA+min(q*21.3,q*26),YA+max(q*21.3,q*26),882.02,893.4)for q in(-1,1)]+[zc(1.3,XA,YA+q*31.8,882.02,890.3)for q in(-1,1)]
cut=[zc(1.05,XA,YA+q*23.52,870,889)for q in(-1,1)]+[zc(2.1,XA,YA+q*40.5,860,884.5)for q in(-1,1)]+[Part.makeCone(4.05,2.1,1.95,V(XA,YA+q*40.5,871.95),V(0,0,1))for q in(-1,1)]
cut+=[zc(4.5,XD,y,860,891)for y in(YA-53,YA+62)]+[Part.makeCone(7.55,4.5,3.05,V(XD,y,871.95),V(0,0,1))for y in(YA-53,YA+62)]
for S,g in one:
    q=wA[S].fuse(fill).cut(cut);qs=sorted(q.Solids,key=lambda w:-w.Volume);print('arm solids',S,[round(w.Volume,1)for w in qs][:4],'was',round(wA[S].Volume,1));put('Fork_Arm_'+S,g(qs[0]),'W',add='two holes for the guide dowels, two for the guide pins of the connector (round 23)')
cb=shp('Fork_CrossBeam','W');v0=cb.Volume
cb=cb.fuse([g(zc(1.3,XA,YA+q*31.8,861.9,870.5))for g in(lambda q:q,mir)for q in(-1,1)])
cc=[box(490.7,505.7,YA-45,YA+45,868.6,872)]+[zc(1.05,XA,YA+q*32.6,861.3,872)for q in(-1,1)]+[zc(4.0,XD,y,855.5,872)for y in(YA-53,YA+62)]
cb=cb.cut([g(c)for g in(lambda q:q,mir)for c in cc]);print('beam',len(cb.Solids),round(v0),round(cb.Volume));put('Fork_CrossBeam',solid(cb),'W',add='slot for the floating plate and two guide dowels at each end (round 23)')
# tube
XT,ZT,YS=497.8,1500.0,-46.0;yb=YS-1.24
for n in('Alt_QD_Receptacle','Tube_QD_Shell'):
    sk=n[0]=='A';z=P[n];nt=z['note'].split(' [HUMAN')[0].replace('electroless nickel','nickel-PTFE')
    put(n,shp(n,'T'),'T',note=nt+' [HUMAN part choice]',std='Glenair %s, 26 contacts #22, 5 A, IP67 mated, 500 matings'%('280-019S2H26MTN' if sk else '280-018P2H26MTGN'),mass=z['mass'])
pl=shp('Alt_QD_Plate','T');W_=[Part.Face(Part.makePolygon([V(XT-1.2,-52,ZT+q*30.2),V(XT+1.2,-52,ZT+q*30.2),V(XT,-52,ZT+q*29.0),V(XT-1.2,-52,ZT+q*30.2)])).extrude(V(0,6,0))for q in(-1,1)]
put('Alt_QD_Plate',solid(pl.cut(W_)),'T',add='a small V notch in each end for the centring springs (round 23)')
r=shp('Alt_Receiver_L','T');nb=[box(480,504.4,-50.45,-48.35,min(ZT+q*31.1,ZT+q*32.6),max(ZT+q*31.1,ZT+q*32.6))for q in(-1,1)]
r2=r.cut(nb);print('receiver',len(r2.Solids),round(r.Volume-r2.Volume,1),'keeper touch',round(sum(shp('Alt_QD_Keeper','T').common(b).Volume for b in nb),2));put('Alt_Receiver_L',solid(r2),'T',add='two notches for the centring springs of the connector plate (round 23)')
for j,q in((1,-1),(2,1)):
    c=[(489.3,32.3),(491.8,32.3),(494.6,31.0),(496.9,30.0),(497.8,29.25),(498.7,30.0),(501.0,31.0),(503.6,32.3),(504.2,32.3)]
    b=Part.BSplineCurve();b.interpolate([V(x,0,ZT+q*z)for x,z in c]);t=np.linspace(b.FirstParameter,b.LastParameter,160);A_=[];B2=[]
    for u in t:
        p=b.value(u);d=b.tangent(u)[0];n_=V(-d.z,0,d.x);A_.append(p+n_*.06);B2.append(p-n_*.06)
    a1=Part.BSplineCurve();a1.interpolate(A_);a2=Part.BSplineCurve();a2.interpolate(B2);w=Part.Wire([a1.toShape(),Part.makeLine(A_[-1],B2[-1]),a2.toShape(),Part.makeLine(A_[0],B2[0])]) if 0 else Part.Wire(Part.__sortEdges__([a1.toShape(),Part.makeLine(A_[-1],B2[-1]),a2.toShape(),Part.makeLine(A_[0],B2[0])]))
    s=Part.Face(w).extrude(V(0,1.8,0));s.translate(V(0,-50.35,0));print('spring clash plate/receiver',[round(solid(s).common(k).Volume,3)for k in(solid(pl.cut(W_)),r2,shp('Alt_QD_Keeper','T'))])
    put('Alt_QD_Spring_%d'%j,solid(s),'T',mat='steel',like='Alt_QD_Receptacle',note='centring spring, 1.4310 strip 0.12 x 1.8 mm: rests in the V notch of the floating plate and holds it near the middle while the tube is off; the plate can still move 1.2 mm each way',std='')
    z0,z1=sorted((ZT+q*14.4,ZT+q*19.5))
    put('Tube_QD_Shim_%d'%j,solid(box(XT-6.2,XT+6.2,-38.05,-37.65,z0,z1).cut(yc(1.6,XT,-50,-20,ZT+q*16.66))),'T',mat='steel',like='Tube_QD_Shell',note='shim under the pin half, 0.4 mm, laminated stainless: take layers out if the real connector goes together less far',std='')
l=shp('Tube_Lug_L','T');put('Tube_Lug_L',solid(l.cut(box(491.2,506,-46,-37.64,ZT-19.9,ZT+19.9))),'T',add='connector pocket 0.4 mm deeper for a shim (round 23)')
json.dump(META,open('/root/w/tmp/meta23a.json','w'),indent=1);print(len(META),'parts, new',sum(m['new'] for m in META.values()))
