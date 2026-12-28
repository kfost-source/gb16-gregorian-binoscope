"""lift-out paths with latches open; prints any overlap that is bigger than in place"""
import sys;sys.path.insert(0,'/root/w/scripts');from ovl import *
import re
def tube_set():
    keep='^(Alt_|Trunnion_(Shaft|Spacer|StopDog)|Pad_StopDog|Scr_(Alt|Spindle|TrunnionStop)|Cbl_Tube_Twist|Dowel_Alt|Wsh_Scr_Alt)'
    return {n for n,o in ob.items() if o[2]=='T' and not re.search(keep,n)}
def arm_set(S):
    o=P;xs=1 if S=='L' else -1;r=set()
    for n,q in ob.items():
        c=(q[0].min(0)+q[0].max(0))/2
        if n.startswith(('Fork_ArmSocket','Cbl_Beam','Fork_BeamPlug','Ctl_','Base','Pier','Fork_CrossBeam','Scr_Weather')):continue
        if c[0]*xs>478 and n not in TS and (q[2]=='T' or c[2]>850):r.add(n)
    return r
TS=tube_set()
k=sys.argv[1] if len(sys.argv)>1 else ''
if k=='tube':
    open_latches('TubeLatch')
    for h in(.5,3,8,15,30,60,100,160,260):
        for r in run(0,shift=(TS,(0,0,h)),tol=3):print('tube +%g'%h,r)
if k=='arm':
    open_latches('ArmLatch')
    for n in TS:ob.pop(n)
    for S in'LR':
        A_=arm_set(S);print(S,len(A_),'odd:',[n for n in A_ if not n.startswith(('Alt_','Fork_','Scr_','Pad_','Trunnion','Cbl_','Dowel','Wsh','Ins','Sw_','Lbl'))])
        for h in(.5,3,8,15,30,60,90,150):
            for r in run(0,shift=(A_,(0,0,h)),tol=3):print(S,'+%g'%h,r)
if k=='leg':
    open_latches('LegLatch')
    for i in(1,2,3):
        d=LAT['Base_LegLatch_%d'%i]['out'];A_={n for n in ob if re.match(r'(Base_Leg|Base_Caster|Base_Levelling|Scr_LegEnd|Base_LegBumper|Scr_Caster|Scr_Foot)',n) and re.search(r'_%d(_|$)'%i,n.replace('Scr_LegEndCap_','Scr_LegEndCap_'))}
        A_={n for n in A_ if ((lambda c:(c[0]*d[0]+(c[1]+330)*d[1])>.8*np.hypot(c[0],c[1]+330))((ob[n][0].min(0)+ob[n][0].max(0))/2))}
        for h in(.5,3,10,30,60,99,130):
            for r in run(0,shift=(A_,tuple(h*x for x in d)),tol=3):print('leg',i,h,r)
if k!='none':print(k,'done')
