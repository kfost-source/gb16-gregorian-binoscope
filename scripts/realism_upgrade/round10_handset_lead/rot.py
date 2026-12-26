import bpy,json,numpy as np,os
F=json.load(open("five.json"))
az=bpy.data.objects["AZ_Axis"]; print("CMP az",[round(v*1000) for v in az.matrix_world.translation])
def w(o): n=len(o.data.vertices); a=np.empty(n*3); o.data.vertices.foreach_get("co",a); m=np.array(o.matrix_world); return (a.reshape(-1,3)@m[:3,:3].T+m[:3,3])*1000
for n,b in F.items(): v=w(bpy.data.objects[n]); print("CMP five",n,round(max(abs(np.r_[v.min(0),v.max(0)]-np.array(b))),3), "faces",len(bpy.data.objects[n].data.polygons),[m.name for m in bpy.data.objects[n].data.materials])
c=az.matrix_world.translation*1000; r=lambda v: np.hypot(v[:,0]-c.x,v[:,1]-c.y)
v=np.vstack([w(bpy.data.objects[n]) for n in("Cbl_HandsetCoil","Cbl_HandsetCoil_Plug")]); print("CMP coil r",r(v).min().round(),r(v).max().round(),"z",v[:,2].min().round(1),v[:,2].max().round(1))
for o in bpy.data.objects:
    if o.type!="MESH" or not len(o.data.vertices): continue
    p=o
    while p and p!=az: p=p.parent
    if p: continue
    q=w(o); k=(q[:,2]>705)&(q[:,2]<890)
    if k.any() and r(q[k]).max()>r(v).min()-5 and r(q[k]).min()<r(v).max()+5: print("CMP near",o.name,r(q[k]).min().round(),r(q[k]).max().round(),q[k][:,2].min().round(),q[k][:,2].max().round())
