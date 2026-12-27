# blender -b model.blend --python 4a_sweep_bl.py : part pairs whose surfaces cross, tube against mount over the altitude travel, and changed tube parts against the tube.
# Env GBW, TAG (old/new). Writes sweep_TAG.json
import bpy,os,json,math,time
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
W=os.environ["GBW"]; plan=json.load(open(W+"/plan.json")); SH=set(plan["shift"]); ota=bpy.data.objects["OTA_Origin"]; inv=ota.matrix_world.inverted(); t0=time.time()
def tr(o,M):
    n=len(o.data.vertices); a=np.empty(n*3); o.data.vertices.foreach_get("co",a); m=np.array(M@o.matrix_world); return a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def tris(o):
    o.data.calc_loop_triangles(); t=np.empty(len(o.data.loop_triangles)*3,int); o.data.loop_triangles.foreach_get("vertices",t); return t.reshape(-1,3)
T={};M={}
for o in bpy.data.objects:
    if o.type!='MESH' or o.name.startswith(("LightPath","CUTAWAY","Studio","Backdrop")) or not o.data.polygons or o.hide_render: continue
    p=o; 
    while p and p!=ota: p=p.parent
    if p: T[o.name]=(tr(o,inv),tris(o))
    else:
        q=o
        while q and q.name!="GB16_Mount": q=q.parent
        if q: M[o.name]=(tr(o,Matrix()),tris(o))
print(len(T),len(M))
mb={k:(v.min(0),v.max(0)) for k,(v,_) in M.items()}; mt={}
def tree(v,t): return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def hit(a,b): return bool((a[0]<=b[1]).all() and (b[0]<=a[1]).all())
R={}; c=ota.matrix_world@Vector((0,-ota.location.y,-ota.location.z)); m0=np.array(ota.matrix_world)
for alt in range(-5,96,5):
    q=np.array(Matrix.Translation(c)@Matrix.Rotation(math.radians(38-alt),4,'X')@Matrix.Translation(-c)@ota.matrix_world)
    for a,(v,t) in T.items():
        if a in SH: continue
        w=v@q[:3,:3].T+q[:3,3]; bb=(w.min(0),w.max(0)); tt=None
        for b in M:
            if hit(bb,mb[b]):
                tt=tt or tree(w,t); mt.setdefault(b,None) or mt.__setitem__(b,tree(*M[b]))
                n=len(tt.overlap(mt[b]))
                if n: R.setdefault(a+" | "+b,{})[alt]=n
    if alt in(0,90): print(alt,"sky",(q[:3,:3]@np.array([0,0,1])).round(3),round(time.time()-t0))
chg=[n for n in T if n.startswith(("PSC","Scr_PSC","Cage","Scr_Cage","Balance","Alt_Service","Cbl_Heater","Tube_","Rear_Cover","IPD_","Scr_IPD"))]
tb={k:(v.min(0),v.max(0)) for k,(v,_) in T.items()}; cache={}; I={}
g=lambda n:cache.setdefault(n,None) or cache.__setitem__(n,tree(*T[n])) or cache[n]
for a in chg:
    for b in T:
        if a==b or (a in SH and b in SH) or (b in chg and b<a and not(b in SH)) : continue
        if hit(tb[a],tb[b]):
            n=len(g(a).overlap(g(b)))
            if n: I[" | ".join(sorted((a,b)))]=n
json.dump(dict(sweep=R,tube=I),open(W+"/sweep_%s.json"%os.environ["TAG"],"w")); print("done",len(R),len(I),round(time.time()-t0))
