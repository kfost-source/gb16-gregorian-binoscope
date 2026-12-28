import sys;sys.path.insert(0,'/root/work')
from col import *
# all coordinates relative to the altitude axis: x across, y, z up
print('Right side x-extents')
for n in MS:
    if MS[n][1][:,0].max()<0 and re.match('Alt_(Drive(Hub|Plate|Cover)|Clutch|W)|Scr_AltHub|Trunnion_(Sp|Sh|Fl)|Dowel_Alt|Fork_Bear|Alt_Bear|Lift',n):
        v=MS[n][1]; print(n,'x',v[:,0].min().round(2),v[:,0].max().round(2),'rmax',np.hypot(v[:,1],v[:,2]).max().round(2),'rmin',np.hypot(v[:,1],v[:,2]).min().round(2))
# ray from screw axis outward
for s in (1,2):
    v=MS[f'Scr_AltDrivePlate_{s}'][1]; print(s,v.min(0),v.max(0))
    c=[(v[:,1].min()+v[:,1].max())/2,(v[:,2].min()+v[:,2].max())/2]
    for alt in range(0,91,5):
        best=[]
        for n in MS:
            if n.startswith('Scr_AltDrivePlate') or MS[n][1][:,0].min()>-570: continue
            b=fcl.CollisionObject(bvh(n),tf(P(n,alt)))
            L=30;cyl=fcl.Cylinder(4.25,L);T=np.eye(4);T[:3,:3]=[[0,0,1],[0,1,0],[-1,0,0]];T[:3,3]=[-576.6-L/2,*c]
            r=fcl.CollisionResult()
            if fcl.collide(fcl.CollisionObject(cyl,tf(T)),b,fcl.CollisionRequest(),r):
                lo,hi=0,L
                for _ in range(12):
                    m=(lo+hi)/2;T[0,3]=-576.6-m/2
                    if fcl.collide(fcl.CollisionObject(fcl.Cylinder(4.25,m),tf(T)),b,fcl.CollisionRequest(),fcl.CollisionResult()): hi=m
                    else: lo=m
                best.append((round(lo,2),n))
        if alt%15==0: print(s,alt,sorted(best)[:4])
