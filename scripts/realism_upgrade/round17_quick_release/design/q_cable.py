import sys;sys.path.insert(0,'/root/w/scripts')
from qlib import *
import cablelib as cl,numpy as np
C=json.load(open('/root/w/cl.json'));rem=[]
def cab(n,pts,r,frame,like,note,mat=None,smooth=25,mass=None,asm=None,mirx=False):
    X=cl.resample(np.array(pts,float),1.5);X=cl.gentle_smooth(X,smooth,3);X=cl.resample(X,2.5);cs=cl.centre_curve(X);s=cl.tube_solid(X,r)
    if mirx:s=mir(s)
    ln=cs.length();put(n,s,frame,mat,like,note,mass=mass if mass is not None else ln*math.pi*r*r*1e-6*1.9,asm=asm);print('   length',round(ln),'rmin',round(cl.curve_rmin(cs),1))
Dy,Dz=-.529,-.849;q=math.hypot(Dy,Dz);Dy/=q;Dz/=q
def L(x,u):
    w=-3.4*min(1,max(0,(u-40)/20));return (x,u*Dy-w*Dz,1500+u*Dz+w*Dy)
cab('Cbl_Tube_Twist',[(497.8,-58,1500),(498.5,-61.5,1500),(505,-61.7,1500),(509.8,-59,1500),(510.7,-54,1500),(510.7,-40,1500),(510.7,-26,1500),(511.2,-16,1500),(514,-7,1500),(520,-1.5,1500),(528,0,1500),(540,0,1500),(619,0,1500)],2.9,'T','Cbl_Tube_Twist','tube lead on the fork side of the connector: 24 cores as a loose twisted bundle in a braided sleeve, through the hollow spindle; it takes the turn of the telescope (100 deg) between the cradle and the clip in the cover',mat='braid_sleeve')
cab('Cbl_Tube_Fork',[L(618,0),L(626,0),L(633,2),L(637,8),L(639,17),L(637,27),L(630,36),L(620,42),L(607,46),L(599,51),L(588,56),L(579,61),L(573.5,68),L(572.6,82),L(572.6,97),L(571,110),L(566,119),(558,-66,1391),(551,-74,1377)]+C['Cbl_Tube_Fork'][0][32:59][::-1],3.1,'W','Cbl_Tube_Fork','tube lead, fork side: from the clip through the closed cover and down inside the left arm to the connector in its foot',smooth=30)
# loom ends
top=C['Cbl_Tube_Fork'][0][32];print('tube lead ends at',top)
foot=[(498.4,-338,889.5),(499.5,-338,893),(504,-338,896.5),(513,-337.5,902),(524,-336,909),(533,-330,920),(538,-320,940),(541,-306,962),(544,-294,990)]
cab('Cbl_ArmLoom_L',foot+[(546,-281,1012),tuple(top)],4.0,'W','Cbl_Tube_Fork','left arm, last 0.15 m to the connector in the foot: tube lead, encoder lead and lock switch in one sleeve',mat='braid_sleeve',smooth=30)
e=C['Cbl_AltEncoder'][0];cab('Cbl_AltEncoder',e[:33]+[(538.5,-279,1010),(541,-289,997)],2.0,'W','Cbl_AltEncoder',P['Cbl_AltEncoder']['note'],smooth=4)
m=[(-x,y,z)for x,y,z in C['Cbl_AltMotor'][0]];k=[i for i,p in enumerate(m)if p[0]>530 and p[2]>1000][0]
cab('Cbl_AltMotor',foot+m[k:],2.6,'W','Cbl_AltMotor','motor lead of the altitude drive: inside the right arm, from the connector in its foot to the drive',smooth=20,mirx=True)
b=C['Cbl_Tube_Fork'][0]
bl=[(498.4,-338,860),(497,-338,859.5)]
def beam(p):return [(498.4,-338,860.5),(496.5,-338,862.2),(492,-338,863.2),(480,-338,863.4),(462,-336,863.4),(440,-325,863.4),(425,-312,863.2)]+p
cab('Cbl_Beam_L',beam([q for q in b[:17][::-1]]),3.2,'W','Cbl_Tube_Fork','left arm connector to the controller, inside the cross-beam',asm='Cables' if 0 else None,smooth=12)
mm=[(q[0],q[1],q[2]+(4.2 if -170<q[0]<170 else 0)) for q in m if q[0]<415];cab('Cbl_Beam_R',beam([mm[i] for i in range(len(mm)-1,-1,-1)]),2.6,'W','Cbl_AltMotor','right arm connector to the controller, inside the cross-beam',smooth=12,mirx=True)
cab('Cbl_Tube_Pigtail',[(456,0,1472.1),(464,0,1480),(472,0,1488),(480,0,1496),(487,-1,1500.5),(493,-5,1501),(496.8,-12,1500.3),(497.8,-19,1500),(497.8,-29.5,1500)],2.9,'T','Cbl_Tube_Twist','tube lead, last part on the tube: from the trunk inside the housing through the flange to the connector in the lug',mat='braid_sleeve',smooth=10)
save('cable',[])
