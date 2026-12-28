import sys,os;sys.path.insert(0,'/root/work')
from path import *
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from verify import RT
old=pickle.load(open('/root/work/mesh.pkl','rb'));new=pickle.load(open('/root/work/mesh_new.pkl','rb'))
def sec(ax,v,t,o,n,ij,**k):
    s=trimesh.Trimesh(v,t).section(plane_origin=o,plane_normal=n)
    if s is None: return
    for d in s.discrete: ax.plot(d[:,ij[0]],d[:,ij[1]],**k)
fig,ax=plt.subplots(1,3,figsize=(17,6.6),dpi=110)
a=ax[0]
_,v,t,_x=old['Alt_DrivePlate'];sec(a,v,t,[-572,0,0],[1,0,0],(1,2),color='#c0392b',lw=1.6)
_,v,t,_x=new['Alt_DrivePlate'];sec(a,v,t,[-572,0,0],[1,0,0],(1,2),color='#222',lw=1.6)
for k,(y,z) in {1:(-48.5,28),2:(48.5,28)}.items(): a.plot(y,z,'x',color='#c0392b',ms=12,mew=2.5)
for k,(y,z) in {3:(48.5,-28),4:(0,-56),5:(-48.5,-28),6:(-28.35,-159),7:(-130.2,-95.6),8:(-57.4,-205.7),9:(-159.3,-142.3)}.items(): a.plot(y,z,'o',color='#1e8449',ms=8)
a.text(-185,60,'red: two screws and\ntwo prongs left out',color='#c0392b');a.text(20,-190,'green: the 7 screws\nthat stay',color='#1e8449');a.set_title('Altitude drive plate (seen along the axis)')
for a,s,T in((ax[1],'R','Right cap'),(ax[2],'L','Left cap')):
    M=new;sg=1 if s=='L' else -1
    for n,c in((f'Lift_Handle_Grip_{s}','#d35400'),('Alt_DrivePlate','#222'),('Alt_DriveHub','#2471a3'),('Alt_WormWheel','#b7950b'),(f'Alt_Bearing_{s}','#7d3c98'),(f'Trunnion_Flange_{s}','#7f8c8d'),(f'Trunnion_Shaft_{s}','#7f8c8d'),('Alt_EncoderHub','#2471a3'),('Alt_Enc_Rotor','#b7950b'),(f'Fork_Arm_{s}','#aaa')):
        if n.startswith(('Alt_Enc',)) and s=='R' or n in('Alt_DrivePlate','Alt_DriveHub','Alt_WormWheel') and s=='L': continue
        tb,v,t,_x=M[n];v=v@P(n,1)[:3,:3].T if tb else v; v=v*[sg,1,1]
        sec(a,v,t,[0,3,0],[0,1,0],(0,2),color=c,lw=1.3)
    _,v,t,_x=M[f'Fork_BearingCap_{s}'];R=RT[s];cm=plt.cm.viridis(np.linspace(0,.85,len(R)))
    for q,c in zip(R,cm):
        m=pose(sg,*q);w=(v@m[:3,:3].T+m[:3,3])*[sg,1,1];sec(a,w,t,[0,3,0],[0,1,0],(0,2),color=c,lw=1,alpha=.9)
    a.set_title(f'{T}: way out (cut through the axis, tube level)');a.set_xlabel('mm from the middle of the telescope');a.set_xlim(455,700);a.set_ylim(-20,205);a.text(458,165,'handle grip',color='#d35400')
for a in ax: a.set_aspect('equal');a.grid(alpha=.2)
plt.tight_layout();plt.savefig('/root/work/out/bearing_cap_fix.png')
