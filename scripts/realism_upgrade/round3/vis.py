"""which sharp edges can be seen/touched from outside: rays from just off each edge sample to infinity"""
import bpy, json, sys, os, glob, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; pref,out=a[0],a[1]
skip=("LightPath","Floor","floor","Backdrop","Cyc","Studio")
V=[];T=[];n=0
dg=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or any(s in o.name for s in skip): continue
    if max(o.dimensions)>6: print("skip big",o.name); continue
    m=o.data; v=np.empty(len(m.vertices)*3); m.vertices.foreach_get("co",v); v=np.c_[v.reshape(-1,3),np.ones(len(m.vertices))]@np.array(o.matrix_world).T
    m.calc_loop_triangles(); t=np.empty(len(m.loop_triangles)*3,dtype=np.int64); m.loop_triangles.foreach_get("vertices",t)
    V.append(v[:,:3]);T.append(t.reshape(-1,3)+n);n+=len(v)
V=np.concatenate(V);T=np.concatenate(T); print("tris",len(T))
bvh=BVHTree.FromPolygons(V.tolist(),T.tolist(),all_triangles=True); print("bvh")
g=(1+5**.5)/2; D=[]
for i in range(60):
    z=1-2*(i+.5)/60; r=math.sqrt(1-z*z); p=2*math.pi*i/g; D.append(Vector((r*math.cos(p),r*math.sin(p),z)))
res={}; ne=nv=0
for f in sorted(glob.glob(pref+"_*.json")):
    for name,L in json.load(open(f)).items():
        for e in L:
            ne+=1; hit=0
            for x,y,z,ox,oy,oz in e["pts"]:
                o=Vector((ox,oy,oz)); p=Vector((x,y,z))*0.001+o*0.0008; c=0
                for d in D:
                    if d.dot(o)<0.15: continue
                    if d.z<-0.02 and p.z/(-d.z)<4 and p.z<0.02: continue
                    if bvh.ray_cast(p,d,8.0)[0] is None: c+=1
                    if c>=3: break
                if c>=3: hit+=1
            if hit: nv+=1; e["vis"]=hit/len(e["pts"]); res.setdefault(name,[]).append({k:e[k] for k in("i","len","mid","vis")})
json.dump(res,open(out,"w")); print("edges",ne,"visible",nv,"parts",len(res))
