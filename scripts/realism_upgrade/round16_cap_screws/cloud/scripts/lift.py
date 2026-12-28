"""tube lifted out of the fork, 260 mm: tube parts + bearings, seals, spring against what stays"""
import sys;sys.path.insert(0,'/root/work')
from path import *
gone=('Fork_BearingCap_','Scr_BearingCap_','Fork_CapShim_NONE','LightPath')+RL+RC+('Alt_QD','Scr_AltDrivePlate_1','Scr_AltDrivePlate_2','Fork_DockAnvil','Scr_DockAnvil','Pad_AltStop_R1','Cbl_Loop','Cbl_Tube_Twist','Alt_TwistClip')
WT=('Alt_Bearing_','Alt_Seal','Alt_PreloadSpring')
def h(a):
    alt,z=a; up=[n for n in MS if (MS[n][0] or n.startswith(WT)) and not n.startswith(gone)]; st=[n for n in MS if not MS[n][0] and not n.startswith(gone+WT)]
    out=[];U=np.eye(4);U[2,3]=z
    bs=[(n,)+aabb(n,I) for n in st]
    for n in up:
        M=U@P(n,alt);lo,hi=aabb(n,M);o=fcl.CollisionObject(bvh(n),tf(M))
        for k,l2,h2 in bs:
            if (lo>h2).any() or (hi<l2).any(): continue
            if fcl.collide(o,fcl.CollisionObject(bvh(k)),fcl.CollisionRequest(),fcl.CollisionResult()):
                try: v=round(ovl(n,M,k,I),2)
                except AssertionError: v='touch?'
                if v=='touch?' or v>0.5: out.append((n,k,v))
    return alt,z,out
if __name__=='__main__':
    with Pool(4) as p:
        for r in p.imap(h,[(a,z) for a in(0,1) for z in(2,5,10,20,35,50,70,100,140,180,220,260)]): print(r)
