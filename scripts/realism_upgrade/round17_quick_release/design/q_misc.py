import sys;sys.path.insert(0,'/root/w/scripts')
from qlib import *
import cablelib as cl,numpy as np
rem=[]
rv=lambda pts:Part.Face(Part.makePolygon([V(r,0,z)for r,z in pts]+[V(pts[0][0],0,pts[0][1])])).revolve(V(),V(0,0,1),360)
X,Y=133.0,-407.0;T=lambda s:(lambda q:(q.translate(V(X,Y,0)),q)[1])(s.copy())
inl=rv([(0,258.0),(14,258.0),(14,238),(12.9,238),(12.9,252),(0,252)]).fuse([box(-2.3,2.3,-1,1,241,252.5),box(5,6.2,-3,3,241,252.5),box(-6.2,-5,-3,3,241,252.5)]).removeSplitter()
put('Pwr_MainsInlet',T(inl),'W','alu_black_matte','Pwr_Inlet','locking mains inlet under the power supply: the mains cable twists off here and stays with the battery, so nothing has to be coiled up on the pier',mass=.03,std='Neutrik powerCON TRUE1 TOP inlet NAC3MPX-TOP or equal: 2 + earth, 16 A 250 V, breaks under load, IP65 mated')
pl=rv([(0,240.5),(12.4,240.5),(12.4,214),(12.7,212),(12.7,186),(10.5,178),(7.5,170),(5.0,160),(0,160)]).cut([rv([(0,238.6),(10.8,238.6),(10.8,241),(0,241)])]+[Part.makeCylinder(1.0,24,V(13.2*math.cos(a),13.2*math.sin(a),187.5))for a in np.arange(0,6.28,.3927)])
put('Pwr_MainsPlug',T(pl),'W','alu_black_matte','Pwr_Plug','locking mains plug on the cable: press the tab, turn and pull',mass=.06,std='Neutrik powerCON TRUE1 TOP cable connector NAC3FX-W-TOP or equal')
put('Pwr_MainsPlug_Tab',T(box(12.0,14.6,-4,4,216,232)),'W','copper_anod','Pwr_Plug','release tab of the mains plug',mass=.002,std='')
m=json.load(open('/root/w/mains.json'));c=shp('Cbl_Mains');zc=100.0
rest=c.cut(box(90,150,-430,-370,zc,300));i=max(k for k in range(40) if m[k][2]>zc)
q=[m[j]for j in range(i,i+3)]
P_=np.array([(X,Y,164.),(X,Y,150.),(X,Y,140.),(X-1.5,Y+.8,126.)]+[tuple(m[i-1]),tuple(m[i]),tuple(m[i+1])]);P_=cl.resample(P_,2.);P_=cl.gentle_smooth(P_,6,3);t=cl.tube_solid(P_,3.6).cut(box(90,150,-430,-370,50,zc));t=t.cut(box(90,150,-430,-370,162,300))
s=rest.fuse(t);s=solid(s) if len(s.Solids)==1 else Part.makeCompound(s.Solids);put('Cbl_Mains',s,'W',mass=P['Cbl_Mains']['mass'],note='mains cable, 3-core with earth, 4.5 m: locking plug at the telescope, grounded plug at the battery',std='H07RN-F 3G1.5 or equal, 4.5 m, with NAC3FX-W-TOP and moulded NEMA 5-15P plug; drawn shorter than supplied; PVC-free sheath to be confirmed by the supplier')
# earth pin: the plug's own axes from its blades
B=shp('Power_Mains_Plug_Blades').Solids;c0=(B[0].CenterOfGravity+B[1].CenterOfGravity)*.5;w=B[1].CenterOfGravity-B[0].CenterOfGravity;w.z=0;w.normalize()
pb=shp('Power_Mains_Plug').Solids[0].CenterOfGravity;ax=c0-pb;ax.z=0;ax=ax-w*ax.dot(w);ax.normalize();print('dir',ax,w)
gc=c0+V(0,0,-11.9);g=Part.makeCylinder(2.4,20.5,gc-ax*9.6,ax).fuse(Part.makeSphere(2.4,gc+ax*10.9)).removeSplitter()
bb=shp('Power_Mains_Plug').BoundBox;print('plug z',bb.ZMin,bb.ZMax,'pin z',gc.z)
put('Power_Mains_Plug_EarthPin',g,'W','brass','Power_Mains_Plug_Blades','round earth pin: grounded plug, NEMA 5-15P',mass=.004)
put('Power_Mains_Plug',shp('Power_Mains_Plug'),'W',note='moulded grounded mains plug (NEMA 5-15P) of the mains cable, with strain relief; pushed home in the outlet')
# dust caps of the 24 mm pair, in their seats in the tray while the eyepieces are in the focusers
dp=17.6;am=-27+dp/2+2*(dp+20)
for s_,n in((-1,'A'),(1,'B')):
    a=math.radians(am+s_*dp/2);c=rv([(0,528.7),(24.0,528.7),(24.5,528.2),(24.5,518.6),(23.4,518.6),(23.4,527.4),(0,527.4)]);c.translate(V(177*math.cos(a),177*math.sin(a)-330,0));put('Tray_Eyepiece_24mm_%s_DustCap'%n,c,'W','rubber','Tray_Eyepiece_32mm_%s_DustCap'%n,'dust cap of the 24 mm pair; rests in its seat while the pair is in the focusers',mass=.005)
rem+=[n for n in P if n.startswith('Wsh_') and n[4:].startswith(('Scr_Leg_','Scr_ArmToBeam','Scr_BearingCap'))]
save('misc',rem)
