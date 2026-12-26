# effect on the images when the front cage (both secondaries as one body) moves on the housing
import sys,os; sys.argv=[sys.argv[0],"verification"]; sys.path.insert(0,"scripts")
src=open("scripts/rt_bridge_joint.py",encoding="utf-8").read().split("def look(")
pre=src[0].split("PIVOT =")[0]; exec(pre)
PIVOT=np.array([0.,0.,440.])
def channel(side,Rm=None,t=None):
    ch=Channel(side,refocus=FOC0)
    if Rm is not None or t is not None:
        Rm=np.eye(3) if Rm is None else Rm; t=np.zeros(3) if t is None else np.asarray(t,float)
        s=ch.mirrors[1]; s.origin=PIVOT+Rm@(s.origin-PIVOT)+t; s.R=Rm@s.R
    return ch
exec("def look("+src[1].split("base = {")[0])
print([getattr(m,"origin",None) for m in Channel(1,refocus=FOC0).mirrors[:3]])
B={(s,fe):look(channel(s),fe) for s in(1,-1) for fe in(10.,40.)}
for nm,L,R in [("shift y 10um both",dict(t=[0,.01,0]),)*2+() if 0 else ("shift y 10 um, both",dict(t=[0,.01,0]),dict(t=[0,.01,0])),("shift x 10 um both",dict(t=[.01,0,0]),dict(t=[.01,0,0])),("roll z 1 arcsec",dict(Rm=rot_axis([0,0,1],ARCSEC)),)*2+() if 0 else ("roll z 1 arcsec",dict(Rm=rot_axis([0,0,1],ARCSEC)),dict(Rm=rot_axis([0,0,1],ARCSEC))),("pitch x 1 arcsec both",dict(Rm=rot_axis([1,0,0],ARCSEC)),dict(Rm=rot_axis([1,0,0],ARCSEC))),("yaw y 1 arcsec both",dict(Rm=rot_axis([0,1,0],ARCSEC)),dict(Rm=rot_axis([0,1,0],ARCSEC))),("left only pitch 1 arcsec",dict(Rm=rot_axis([1,0,0],ARCSEC)),{}),("z 10 um both",dict(t=[0,0,.01]),dict(t=[0,0,.01])),("shift y 100 um both",dict(t=[0,.1,0]),dict(t=[0,.1,0]))]:
    l=look(channel(1,**L),10.); r=look(channel(-1,**R),10.); bl,br=B[1,10.],B[-1,10.]
    dl=np.array([l["X"]-bl["X"],l["Y"]-bl["Y"]]); dr=np.array([r["X"]-br["X"],r["Y"]-br["Y"]])
    print(f"{nm:28s} apart h {dl[0]-dr[0]:+.2f} v {dl[1]-dr[1]:+.2f} arcmin at eye 528x; common {np.hypot(*((dl+dr)/2))/528*60:.2f} arcsec on sky; focus {l['focus']-bl['focus']:+.3f}; strehl {l['strehl']:.3f}/{r['strehl']:.3f} base {bl['strehl']:.3f}")
