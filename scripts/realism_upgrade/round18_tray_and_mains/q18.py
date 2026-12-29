"""Round 18: eyepiece tray 9 mm further out, mains inlet in its own box. Every part here sits in GB16_Mount, whose frame is the world frame."""
import sys;sys.path.insert(0,'/root/w/scripts')
import FreeCAD as A,Part,json,math,os,glob,numpy as np,MeshPart
import cablelib as cl
V=A.Vector;P=json.load(open('/root/w/parts.json'));Q={}
for f in glob.glob('/root/w/qr/*.json'):
    try:Q.update(json.load(open(f)).get('parts',{}))
    except AttributeError:pass
D='/root/w/r16/mods/r18/';os.makedirs(D,exist_ok=True)
for f in glob.glob(D+'*'):os.remove(f)
META={};C=V(0,-330,0);UZ=V(0,0,1);DR=9.0
def cur(n):
    s=Part.Shape();f='/root/w/qr/'+n+'.brep';s.importBrep(f if os.path.exists(f) else '/root/w/brep/'+n+'.brep');return s
def mass0(n):return Q[n]['mass'] if n in Q else P[n]['mass']
def put(n,s,mat=None,note=None,mass=None,std=None,like=None,asm=None,keep=False,rho=2.7):
    new=n not in P and n not in Q
    if len(s.Solids)==1:s=s.Solids[0]
    old=None if new else (Q.get(n) or P[n])
    m=mass if mass is not None else (mass0(n) if keep else mass0(n)*s.Volume/cur(n).Volume if not new else s.Volume*1e-6*rho)
    s.exportBrep(D+n+'.brep');q=MeshPart.meshFromShape(Shape=s,LinearDeflection=min(.2,max(.02,s.BoundBox.DiagonalLength*.0006)),AngularDeflection=math.radians(12),Relative=False)
    p,t=q.Topology;np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'))
    pr=dict(Mass_kg=round(m,5),Material=mat or old['mat'],Assembly=asm or (old or {}).get('asm','Supply'),Note=note if note is not None else (old or {}).get('note',''))
    if std is not None:pr['StandardPart']=std
    META[n]=dict(cont='GB16_Mount',group='GB16_Mount',props=pr,like=like or n,new=new)
    b=s.BoundBox;print('put',n,'NEW' if new else '','ok' if s.isValid() else 'INVALID',len(s.Solids),'kg',round(m,4),[round(x,1)for x in(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)],flush=True)
def az(p):return math.degrees(math.atan2(p.y+330,p.x))
def rad(a,r,z=0):return V(r*math.cos(math.radians(a)),r*math.sin(math.radians(a))-330,z)
# ---------- eyepieces, caps, labels: straight outwards by 9 mm
SL={}
for n in P:
    if n.startswith('Tray_Eyepiece_') and n.endswith('_Body'):SL[n[14:-5]]=az(cur(n).BoundBox.Center)
for n in Q:
    if n.startswith('Tray_Eyepiece_24mm') and n.endswith('DustCap'):SL[n[14:-8]]=az(cur(n).BoundBox.Center)
print('seats',{k:round(v,2)for k,v in SL.items()})
import re
for n in sorted(set(P)|set(Q)):
    if n.startswith('Tray_Eyepiece_'):
        k=n[14:-len(n.split('_')[-1])-1];s=cur(n);a=SL[k];s.translate(V(DR*math.cos(math.radians(a)),DR*math.sin(math.radians(a)),0));put(n,s,keep=True)
# ---------- tray and hood: turned bodies; their section moves out, then turned again
def section(s,a):
    f=Part.Face(Part.makePolygon([rad(a,60,480),rad(a,260,480),rad(a,260,660),rad(a,60,660),rad(a,60,480)]));q=s.common(f);assert q.Faces,a
    q.rotate(C,UZ,-a);return q                      # in the plane y=-330, x = radius
def move(f,cut,dr):
    """profile face: everything outside radius `cut` moves out by dr; the straight lines that cross it get longer"""
    E=[];mp=lambda p:V(p.x+(dr if p.x>cut else 0),-330,p.z)
    for e in f.OuterWire.OrderedEdges:
        x=[v.Point.x for v in e.Vertexes]
        if min(x)<cut<max(x):assert 'Line' in e.Curve.TypeId,e.Curve;E.append(Part.makeLine(*[mp(v.Point)for v in e.Vertexes]))
        else:
            q=e.copy()
            if min(x)>=cut:q.translate(V(dr,0,0))
            E.append(q)
    assert len(f.Wires)==1;return Part.Face(Part.Wire(Part.__sortEdges__(E)))
t0=cur('Pier_AccessoryTray');f=section(t0,-100).Faces[0];f=move(f,205,DR);tray=f.revolve(C,UZ,360);tray=tray.Solids[0] if tray.Solids else tray
seat={'40mm':22.6,'32mm':20.9,'24mm':24.75,'15mm':23.1,'10mm':18.85}
cut=[]
for k,a in SL.items():
    p=rad(a,177+DR);R=seat[k[:4]];r=16.2 if k.startswith('10') else 16.5
    cut+=[Part.makeCylinder(R,5,V(p.x,p.y,518.5)),Part.makeCone(R,R+.7,.7,V(p.x,p.y,520.3)),Part.makeCylinder(r,8,V(p.x,p.y,514)),Part.makeCone(r+.7,r,.7,V(p.x,p.y,516)),Part.makeCone(r,r+.6,.6,V(p.x,p.y,517.9))]
k=Part.makeCylinder(135,5,V(0,-330,516)).cut(Part.makeCylinder(109.5,5,V(0,-330,516))).cut(t0);cut+=list(k.Solids);print('screw holes copied',len(k.Solids))
new=tray.cut(cut).removeSplitter()
chk=t0.common(Part.makeCylinder(140,40,V(0,-330,500)));chn=new.common(Part.makeCylinder(140,40,V(0,-330,500)));print('tray inner part old/new volume',round(chk.Volume),round(chn.Volume),'whole',round(t0.Volume),round(new.Volume))
put('Pier_AccessoryTray',new,note=P['Pier_AccessoryTray']['note']+'; round 18: seats on a 372 mm circle, 11 mm clear of the pier top when it is lowered')
for k in 'AB':
    o=cur('Pier_DewHood_'+k);h=cur('Pier_DewHood_'+k+'_Handle');ah=az(h.BoundBox.Center);
    pts=[az(v.Point)for v in o.Vertexes];m=ah
    d=[((x-m+180)%360)-180 for x in pts];a0,a1=m+min(d),m+max(d);f=section(o,m);f.translate(V(DR,0,0));f=f.Faces[0]
    s=f.revolve(C,UZ,a1-a0);s.rotate(C,UZ,a0);s=s.Solids[0]
    def ends(e):
        c=e.CenterOfMass if hasattr(e,'CenterOfMass') else e.BoundBox.Center;x=((az(c)-m+180)%360)-180;return min(abs(x-min(d)),abs(x-max(d)))<.05 and e.Length>8
    try:q=s.makeFillet(1.0,[e for e in s.Edges if ends(e)]);s=q if q.isValid() and q.Volume>0 else s;print('hood ends rounded')
    except Exception as e:print('hood ends left sharp',e)
    vz=cur('Pier_DewHood_'+k).cut(Part.makeBox(1,1,1));print('hood',k,'from',round(a0,1),'to',round(a1,1),'volume',round(o.Volume),round(s.Volume))
    put('Pier_DewHood_'+k,s,note=P['Pier_DewHood_'+k]['note'].replace('(the pier top passes it when the column is lowered)','(the pier top passes it with 11 mm to spare when the column is lowered)').replace('slides off sideways past the column','lifts 10 mm and slides off sideways, also with the column down'))
    h.translate(V(DR*math.cos(math.radians(ah)),DR*math.sin(math.radians(ah)),0));put('Pier_DewHood_'+k+'_Handle',h,keep=True)
    t=cur('Pier_DewHood_'+k+'_Trim');pt=[((az(v.Point)-m+180)%360)-180 for v in t.Vertexes];f=section(t,m);f.translate(V(DR,0,0));s=f.Faces[0].revolve(C,UZ,max(pt)-min(pt));s.rotate(C,UZ,m+min(pt));put('Pier_DewHood_'+k+'_Trim',s)
for n in P:
    if n.startswith('Lbl_Tray_'):
        c=cur(n);a=az(cur(n.replace('_Text','')).BoundBox.Center);c.translate(V(DR*math.cos(math.radians(a)),DR*math.sin(math.radians(a)),0));put(n,c,keep=True)
# ---------- the "Pier" label moves clear of the new inlet box: 8 degrees round, 30 mm up
for n in ('Lbl_L7_Pier','Lbl_L7_Pier_Text'):
    c=cur(n);c.rotate(C,UZ,-8);c.translate(V(0,0,30));put(n,c,keep=True)
# ---------- mains inlet: a small box on the column, the supply's own lead goes into it, the cable plugs in from below
TH=-68.0;ZB=348.0;RI=127.0;UI=-10.0;UG=17.0;W=29.0
def loc(s):                                      # x tangential (azimuth rising), y outwards, z up -> world
    s=s.copy();s.rotate(V(),UZ,TH-90);s.scale(1) if 0 else None;s.translate(C);return s
def lp(u,r,z):
    a=math.radians(TH);return V(r*math.cos(a)-u*math.sin(a),-330+r*math.sin(a)+u*math.cos(a),z)
# local axes: +y outwards, +x must point to rising azimuth, so x is mirrored against a plain rotation
def L(s):s=s.copy().mirror(V(),V(1,0,0));return loc(s)
def bx(u0,u1,r0,r1,z0,z1):return Part.makeBox(u1-u0,r1-r0,z1-z0,V(u0,r0,z0))
def cy(r,u,y,z0,z1):return Part.makeCylinder(r,z1-z0,V(u,y,z0))
def rot(pts,u,y,z):
    f=Part.Face(Part.makePolygon([V(r,0,h)for r,h in pts]+[V(pts[0][0],0,pts[0][1])])).revolve(V(),UZ,360);f=f.Solids[0] if f.Solids else f;f.translate(V(u,y,z));return f
R1=156.0;H=62.0
o=bx(-W,W,90,R1-3,ZB,ZB+H).cut(Part.makeCylinder(104.15,200,V(0,0,300)));o=o.makeFillet(5,[e for e in o.Edges if abs(e.BoundBox.ZLength-H)<.1 and e.CenterOfMass.y>140])
i_=bx(-W+3,W-3,113,R1,ZB+3,ZB+H-3);i_=i_.makeFillet(3,[e for e in i_.Edges if abs(e.BoundBox.ZLength-H+6)<.1 and e.CenterOfMass.y<120])
fl=[cy(13.4,UI,RI,ZB-1,ZB+4),cy(6.1,UG,RI,ZB-1,ZB+4)]+[cy(1.25,UI+s_*9.5,RI+t_*12,ZB-1,ZB+4)for s_,t_ in((-1,-1),(1,1))]
bh=[Part.makeCylinder(2.75,30,V(u,95,ZB+z),V(0,1,0))for u,z in((-17,46),(17,46))]
boss=[bx(u-4.5,u+4.5,138,R1-3,h-4.5,h+4.5)for u,h in((-W+5,ZB+5),(W-5,ZB+5),(-W+5,ZB+H-5),(W-5,ZB+H-5))];sh=[Part.makeCylinder(1.25,11,V(u,R1-12,h),V(0,1,0))for u,h in((-W+5,ZB+5),(W-5,ZB+5),(-W+5,ZB+H-5),(W-5,ZB+H-5))];o=o.cut(i_.cut(boss))
B=o.cut(fl+bh+sh).removeSplitter();NB='inlet box: takes the short lead of the power supply and carries the mains inlet, so the plug is held by a wall and not by the supply; bolted to the column beside the supply, opening at the bottom so that rain runs off'
put('Pwr_InletBox',L(B),'alu_black_matte',NB,std='die-cast or folded aluminium box, 58 x 52 x 62 mm, 3 mm wall, IP65 with its gasket',like='Pwr_SupplyBracket',asm='Supply')
lid=bx(-W,W,R1-3,R1,ZB,ZB+H);lid=lid.makeFillet(5,[e for e in lid.Edges if abs(e.BoundBox.YLength-3)<.01 and e.BoundBox.XLength<.01]).cut([Part.makeCylinder(1.7,9,V(u,R1-6,z),V(0,1,0))for u,z in((-W+5,ZB+5),(W-5,ZB+5),(-W+5,ZB+H-5),(W-5,ZB+H-5))])
put('Pwr_InletBox_Lid',L(lid),'alu_black_matte','lid of the inlet box; stays shut in use, mains inside',std='',like='Pwr_SupplyBracket',asm='Supply')
for j,(u,z) in enumerate(((-W+5,ZB+5),(W-5,ZB+5),(-W+5,ZB+H-5),(W-5,ZB+H-5)),1):
    put('Scr_InletBoxLid_%d'%j,L(Part.makeCylinder(2.75,1.9,V(u,R1,z),V(0,1,0)).fuse(Part.makeCylinder(1.23,8,V(u,R1-8,z),V(0,1,0))).cut(Part.makeCylinder(.9,1.2,V(u,R1+.8,z),V(0,1,0))).removeSplitter()),'steel','lid screw of the inlet box',std='ISO 7380 M3 x 8, A2',like='Pwr_SupplyBracket',asm='Supply',rho=7.8)
for j,(u,z) in enumerate(((-17,46),(17,46)),1):
    put('Scr_InletBox_%d'%j,L(Part.makeCylinder(4.5,5,V(u,113,ZB+z),V(0,1,0)).cut(Part.makeCylinder(2.0,3,V(u,115.2,ZB+z),V(0,1,0))).fuse(Part.makeCylinder(2.1,17,V(u,96,ZB+z),V(0,1,0))).removeSplitter()),'steel','holds the inlet box on the column',std='ISO 4762 M5 x 16, A2, in a rivet nut of the column',like='Pwr_SupplyBracket',asm='Supply',rho=7.8)
# inlet, seen from below: flange under the box, socket going up into it
z=ZB
fr=bx(UI-13,UI+13,RI-15.5,RI+15.5,z-2,z);fr=fr.makeFillet(3,[e for e in fr.Edges if abs(e.BoundBox.ZLength-2)<.01])
inl=fr.fuse(rot([(0,-1),(13.2,-1),(13.2,30),(0,30)],UI,RI,z)).cut([rot([(0,-3),(12.2,-3),(12.2,24),(0,24)],UI,RI,z)]+[cy(1.6,UI+s_*9.5,RI+t_*12,z-3,z+1)for s_,t_ in((-1,-1),(1,1))])
key=bx(UI-1.5,UI+1.5,RI+10.6,RI+12.6,z+4,z+20);bl=[bx(UI-5,UI-3.4,RI-3,RI+3,z+7,z+25),bx(UI+3.4,UI+5,RI-3,RI+3,z+7,z+25),bx(UI-3,UI+3,RI+4.6,RI+6.2,z+7,z+25)]
inl=inl.fuse([key]+bl).removeSplitter()
put('Pwr_MainsInlet',L(inl),note='locking mains inlet, screwed under the inlet box: the mains cable twists off here and stays with the battery, so nothing has to be coiled up on the pier',mass=.03)
for j,(s_,t_) in enumerate(((-1,-1),(1,1)),1):
    u,y=UI+s_*9.5,RI+t_*12;put('Scr_MainsInlet_%d'%j,L(Part.makeCylinder(2.75,1.9,V(u,y,z-3.9)).fuse(Part.makeCylinder(1.23,8,V(u,y,z-2))).cut(Part.makeCylinder(.9,1.2,V(u,y,z-4))).removeSplitter()),'steel','holds the mains inlet',std='ISO 7380 M3 x 8, A2',like='Pwr_SupplyBracket',asm='Supply',rho=7.8)
# plug: nose 18 mm inside the inlet
g=[Part.makeCylinder(1.1,26,V(UI+14.4*math.cos(a),RI+14.4*math.sin(a),z-42))for a in np.arange(0,6.28,.3491)]
PL=[(0,18),(11.8,18),(11.8,-4.4),(14.2,-4.4),(14.2,-44),(12.6,-50),(9.2,-55),(7.6,-60),(6.2,-72),(3.7,-72),(3.7,-40),(0,-40)]
pl=rot(PL,UI,RI,z).cut([rot([(0,6.5),(8.2,6.5),(8.2,19),(0,19)],UI,RI,z),bx(UI-1.9,UI+1.9,RI+10.2,RI+13,z+2,z+19)]+g+[bx(UI-4.3,UI+4.3,RI+12.0,RI+16,z-24,z-5.5)])
put('Pwr_MainsPlug',L(pl),note='locking mains plug on the cable: pull the orange tab back, turn and pull down',mass=.08)
put('Pwr_MainsPlug_Tab',L(bx(UI-4,UI+4,RI+12.1,RI+15.6,z-23.7,z-6)),note='release tab of the mains plug',mass=.002)
# gland and the supply's own lead
gl=rot([(3.75,-16),(6.5,-16),(8.5,-13),(8.5,-5),(9.5,-5),(9.5,0),(6,0),(6,8),(3.75,8)],UG,RI,z)
put('Pwr_InletBox_Gland',L(gl),'delrin_black','cable gland of the supply lead',std='cable gland M12 x 1.5, polyamide, IP68, for 5 to 7.5 mm cable',like='Pwr_SupplyBracket',asm='Supply',rho=1.14)
bo=V(115.2,-396.5,0)
def pol(a,r,zz):p=rad(a,r,zz);return(p.x,p.y,p.z)
def bez(p0,d0,p1,d1,n=60):
    p0,d0,p1,d1=map(np.array,(p0,d0,p1,d1));a=p0+d0;b=p1-d1;t=np.linspace(0,1,n)[:,None];return(1-t)**3*p0+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*p1
s0=(115.2,-396.5,262.);s1=(115.2,-396.5,238.);low=pol(-45,186,210);G0=lp(UG,RI,ZB-20);G1=lp(UG,RI,ZB+14)
tl=np.array(pol(-46,186,0))-np.array(pol(-44,186,0));tl/=np.linalg.norm(tl);ou=(np.array(pol(-35,1,0))-np.array(pol(-35,0,0)))*8
X=np.vstack([np.linspace(s0,s1,8)[:-1],bez(s1,(ou[0],ou[1],-40),low,tuple(tl*36)),bez(low,tuple(tl*46),tuple(G0),(0,0,80))[1:],np.linspace(tuple(G0),tuple(G1),10)[1:]])
X=cl.gentle_smooth(cl.resample(X,2.),6,3);print('supply lead: length',round(cl.arclen(X)[-1]),'smallest bend',round(1/cl.curvature(X)[4:-4].max(),1))
hole=shp0=cur('Pwr_Supply')
lead=cl.tube_solid(X,3.5);put('Cbl_SupplyMains',lead,'cable_pur','the power supply\'s own mains lead, cut to 0.3 m, into the inlet box',mass=.03,std='part of the mains adaptor; shortened, wired in the inlet box with a crimped splice',like='Cbl_Mains',asm='Supply')
# mains cable: out of the plug, over the edge of the hub, down between the legs, then the old way along the ground
m=json.load(open('/root/w/mains.json'));kk=46;e1=np.array(m[kk]);d1=np.array(m[kk+1])-np.array(m[kk-1]);d1=d1/np.linalg.norm(d1)
c0=lp(UI,RI,ZB-44);c1=lp(UI,RI,ZB-74);k1=pol(-69,172,205);k2=pol(-64,180,70)
Y=np.vstack([np.linspace(tuple(c0),tuple(c1),16)[:-1],bez(tuple(c1),(0,0,-34),k1,(0,0,-34)),bez(k1,(0,0,-50),k2,(0,0,-50))[1:],bez(k2,(0,0,-62),tuple(e1),tuple(d1*170),90)[1:],np.array(m[kk+1:kk+4])])
Y[:,2]=np.maximum(Y[:,2],3.65);Y=cl.gentle_smooth(cl.resample(Y,2.),8,3);print('mains cable: smallest bend',round(1/cl.curvature(Y)[4:-4].max(),1))
c=cur('Cbl_Mains');p=e1;n_=d1;big=Part.makeBox(900,900,900,V(-450,-450,-900));big.Placement=A.Placement(V(*p),A.Rotation(UZ,V(*n_)))
near=Part.makeSphere(420,V(*p));keep=c.cut(big.common(Part.makeBox(p[0]+60,700,320,V(-40,-760,-10)))) if 0 else c
half=c.cut(Part.makeBox(float(e1[0])+20+0,420,300,V(-20,-640,-5)))
q=[float(e1[0])+20]
print('kept part',len(half.Solids),half.BoundBox)
Yk=Y;t=cl.tube_solid(Y,3.6);t=t.cut(Part.makeBox(300,900,300,V(q[0],-900,-10)))
s=half.fuse(t);print('cable solids',len(s.Solids),[round(x.Volume)for x in s.Solids]);put('Cbl_Mains',s.Solids[0] if len(s.Solids)==1 else Part.makeCompound(s.Solids),mass=.35041654109241)
json.dump(dict(near=Y.tolist(),lead=X.tolist(),plug=[tuple(lp(UI,RI,ZB-72)),tuple(lp(UI,RI,ZB))]),open('/root/w/r16/mods/r18_paths.json','w'))
json.dump(dict(parts=META,remove=[]),open(D+'meta.json','w'),indent=1)
