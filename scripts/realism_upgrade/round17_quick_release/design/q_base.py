import sys;sys.path.insert(0,'/root/w/scripts')
from qlib import *
rem=[]
R3=lambda s,k:(lambda q:(q.rotate(V(0,-330,0),V(0,0,1),k*120),q)[1])(s.copy())
# which leg is which turn
YL,ZL=-520.0,199.8
hub=shp('Base_Hub')
for k in range(3):
    fill=[xc(3.6,-40,40,y,z)for y,z in((-480,138),(-480,178),(-540,136),(-540,172))]+[box(-14.5,14.5,-548,-492,168,192)]
    hub=hub.fuse([R3(q,k)for q in fill]).removeSplitter()
    c=[box(-60,60,-570,YL,ZL-7.2,215),xc(7.2,-60,60,YL,ZL),xc(16.0,-13.5,13.5,YL,ZL)]
    hub=hub.cut([R3(q,k)for q in c])
hub=solid(hub);put('Base_Hub',hub,'W',mass=hub.Volume*2.68e-6,note=P['Base_Hub']['note']+'; round 16: each tongue has a cam pocket on top instead of eight threads, one lever per leg')
def ang(n):
    c=shp(n).CenterOfGravity;return round(math.degrees(math.atan2(c.y+330,c.x))-(-90))%360
for i in(1,2,3):
    k={0:0,120:1,240:2}[ang('Base_Leg_%d'%i)];l=R3(shp('Base_Leg_%d'%i),-k)
    l=l.fuse([xc(4.6,s*40,s*46,y,z) if s>0 else xc(4.6,-46,-40,y,z)for s in(-1,1)for y,z in((-480,138),(-480,178),(-540,136),(-540,172))]).removeSplitter()
    l=l.cut([xc(7.05,-47,-38,YL,ZL),xc(7.05,38,47,YL,ZL)]);l=solid(l)
    put('Base_Leg_%d'%i,R3(l,k),'W',mass=P['Base_Leg_%d'%i]['mass'],note='slides 95 mm over the tongue of the hub; held by one lever: the cam on its shaft pulls the leg against the hub')
    lob=at(sect(16,-165,-115,26,0),M((-13,YL,ZL),(1,0,0),(0,1,0)))       # pointing down: angle -90 = -z
    s=fuse([xc(6.95,-49,59.6,YL,ZL),xc(9,-52,-46.2,YL,ZL),lob]);n='Base_LegLatch_'
    put(n+'Shaft_%d'%i,R3(solid(s),k),'W','steel','Scr_Leg_%d_1'%i,'latch shaft of the leg, 14 mm, 17-4PH, with a hardened cam 26 mm wide',asm='Base')
    b,g=lever(130,18,9,13,11,7.05);b=b.cut(Part.makeCylinder(3.1,40,V(24,0,-10)));LM=M((48.3,YL,ZL),(1,0,0),(0,-1,0));T=lambda q:R3(at(q,LM),k)
    put(n+'Lever_%d'%i,T(b),'W','wire_red','Scr_Leg_%d_1'%i,'red lever: lies along the leg when locked, lift it 40 deg to release, then draw the leg off',asm='Base');put(n+'Grip_%d'%i,T(g),'W','rubber_grip','Scr_Leg_%d_1'%i,'soft grip',asm='Base',mass=.03)
    c=Part.makeCylinder(3,15,V(24,0,-4.5)).fuse(Part.makeCylinder(5.2,4,V(24,0,10.4))).removeSplitter();put(n+'Catch_%d'%i,T(c),'W','alu_black','Scr_Leg_%d_1'%i,'sprung catch: pull out to free the lever',asm='Base')
    l=l.cut(at(Part.makeCylinder(3.1,8,V(24,0,-6.5)),LM));put('Base_Leg_%d'%i,R3(solid(l),k),'W',mass=P['Base_Leg_%d'%i]['mass'],note=META['Base_Leg_%d'%i]['note'])
    rem+=['Scr_Leg_%d_%d'%(i,j)for j in range(1,9)]
# ---- cage: four levers; the pair at the sides goes, the locating pins stay
rem+=[n for n in P if (n.startswith(('Cage_Clamp_','Cage_Pad_','Cage_Switch_'))and '_1_' in n)or n in('Scr_CageSwitch_1_L','Scr_CageSwitch_1_R')]
# ---- rear cover in two halves, joint through the middle of the eyepiece window
YS=63.0
c=shp('Rear_Cover');big=box(-600,600,YS,400,900,1300);up=c.common(big);lo=c.cut(big);print('cover',len(up.Solids),[round(q.Volume)for q in up.Solids],len(lo.Solids),[round(q.Volume)for q in lo.Solids])
NOT=[box(75,85.5,62,82,1043,1055),box(-85.5,-75,62,82,1043,1055)];up=up.cut(NOT)      # passage for the eyepiece heater leads at the widest eye spacing
nt=P['Rear_Cover']['note'];put('Rear_Cover_Upper',up,'T',None,'Rear_Cover','upper half of the rear cover: two knobs; lifts up and back, clear of the eyepieces and the focus levers',mass=P['Rear_Cover']['mass']*up.Volume/c.Volume);put('Rear_Cover',lo,'T',note='lower half of the rear cover: four knobs; comes off down and back. '+nt)
for n in('Rear_Cover_Trim_Window','Rear_Cover_Gasket'):
    q=shp(n);u=q.common(big);u=u.cut(NOT) if 'Trim' in n else u;l=q.cut(big);put(n+'_Upper',u,'T',None,n);put(n,l,'T')
D={}
for i in(1,2,3):
    k={0:0,120:1,240:2}[ang('Base_Leg_%d'%i)];a=math.radians(120*k);o=R3(Part.Vertex(0,YL,ZL),k).Point;D['Base_LegLatch_%d'%i]=dict(o=list(o),d=[math.cos(a),math.sin(a),0],a=-40,f='W',out=[math.cos(a-math.pi/2),math.sin(a-math.pi/2),0])
json.dump(D,open(OUT+'latch_leg.js','w'))
save('base',rem)
