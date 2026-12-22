# blender -b model.blend --python rmfinder_bl.py : takes the binocular finder out, moves the altitude axis back to y = 11.1 mm. Saves a copy.
import bpy, bmesh, os, json, math
import numpy as np
from mathutils import Matrix
W="C:/GB16/work/w7/"; D="C:/GB16/"
O=bpy.data.objects; ota=O["OTA_Origin"]; DY=-0.0043
def vol(me):
    bm=bmesh.new(); bm.from_mesh(me); v=abs(bm.calc_volume())*1e9; bm.free(); return v
def bbox(o):
    a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",a); a=a.reshape(-1,3)
    M=np.array(o.matrix_basis); a=(np.c_[a,np.ones(len(a))]@M.T)[:,:3]*1000; return list(a.min(0))+list(a.max(0))
sh=json.load(open(W+"shift43.json"))+["Alt_ClutchKnob","Cbl_Tube_Twist"]
for n in sh:
    o=O[n]; assert o.parent==ota,n; o.location.y+=DY
print("shifted",len(sh))
names=["Trunnion_Flange_L","Trunnion_Flange_R","Trunnion_Saddle_L","Trunnion_Saddle_R","Tube_CableDuct"]
PRE=D+"Backup Files/Superseded models/Before binocular finder/GB16_Binocular_Telescope.blend"
with bpy.data.libraries.load(PRE,link=False) as (src,dst):
    dst.objects=[n for n in names if n in src.objects]
for po in dst.objects:
    n=po.name.split(".")[0]; o=O[n]; old=o.data; me=po.data.copy(); me.name=n+"_pre"
    me.materials.clear()
    for m in old.materials: me.materials.append(m)
    print("pre",n,"loc",[round(x,5) for x in po.location],"cur loc",[round(x,5) for x in o.location],"vol",round(vol(old)),"->",round(vol(me)))
    o.data=me; bpy.data.meshes.remove(old); me.name=n; bpy.data.objects.remove(po,do_unlink=True)
    if "mesh_volume_mm3" in o: o["mesh_volume_mm3"]=float(vol(me))
    if "mesh_bbox_mm" in o: o["mesh_bbox_mm"]=bbox(o)
mass=dict(Trunnion_Flange_L=0.86804,Trunnion_Flange_R=0.86804,Trunnion_Saddle_L=0.54702,Trunnion_Saddle_R=0.54702)
for n,m in mass.items(): O[n]["mass_kg"]=m
from mathutils.bvhtree import BVHTree
for n in ("Cbl_Tube_Trunk","Housing_Bulkhead"):
    o=O[n]; old=o.data; z=np.load(W+n+".npz"); v=z["v"]/1000; t=z["t"]
    inv=np.array((o.matrix_parent_inverse@o.matrix_basis).inverted()); v=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
    me=bpy.data.meshes.new(n+"_new"); me.from_pydata(v.tolist(),[],t.tolist()); me.polygons.foreach_set("use_smooth",[True]*len(t)); me.update()
    for m in old.materials: me.materials.append(m)
    if len(old.materials)>1:
        bv=BVHTree.FromPolygons([x.co for x in old.vertices],[tuple(p.vertices) for p in old.polygons]); ps=old.polygons
        for p in me.polygons:
            c=[(q[3]+(0 if ps[q[2]].normal.dot(p.normal)>.6 else 1),q[2]) for q in bv.find_nearest_range(p.center,.0045)] or [(0,bv.find_nearest(p.center)[2])]
            p.material_index=ps[min(c)[1]].material_index
    me.set_sharp_from_angle(angle=math.radians(30)); print("final",n,len(old.materials),round(vol(old)),"->",round(vol(me)))
    o.data=me; bpy.data.meshes.remove(old); me.name=n
    if "mesh_volume_mm3" in o: o["mesh_volume_mm3"]=float(vol(me))
    if "mesh_bbox_mm" in o: o["mesh_bbox_mm"]=bbox(o)
o=O["Housing_Shell"]; old=o.data; z=np.load(W+"Housing_Shell.npz"); v=z["v"]/1000; t=z["t"]
inv=np.array((o.matrix_parent_inverse@o.matrix_basis).inverted()); v=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
me=bpy.data.meshes.new("Housing_Shell_new"); me.from_pydata(v.tolist(),[],t.tolist()); me.polygons.foreach_set("use_smooth",[True]*len(t)); me.update()
for m in old.materials: me.materials.append(m)
me.set_sharp_from_angle(angle=math.radians(30)); print("shell vol",round(vol(old)),"->",round(vol(me)))
o.data=me; bpy.data.meshes.remove(old); me.name="Housing_Shell"; o["mesh_volume_mm3"]=float(vol(me)); o["mass_kg"]=10.32739
if "mesh_bbox_mm" in o: o["mesh_bbox_mm"]=bbox(o)
# finder out
gone=set()
for cn in ("GB16_Binocular_Finder","Finder_Binocular","Finder_Mount"):
    c=bpy.data.collections.get(cn)
    if c: gone|=set(c.all_objects)
gone|={x for x in O if x.name.startswith(("BF_","Finder_RivetNut","Binocular_Finder"))}
rm=sum(float(x.get("mass_kg",0)) for x in gone); print("removing",len(gone),"objects, mass",round(rm,3))
for x in list(gone): bpy.data.objects.remove(x,do_unlink=True)
for cn in ("Finder_Binocular","Finder_Mount","GB16_Binocular_Finder"):
    c=bpy.data.collections.get(cn)
    if c: bpy.data.collections.remove(c)
left=[x.name for x in O if "inder" in x.name]+[c.name for c in bpy.data.collections if "inder" in c.name]; print("left",left)
k=O["GB16_OTA"]; k["ota_mass_kg"]=float(k["ota_mass_kg"])-rm+(10.32739-10.32550)+2*(0.86804-0.878527)+2*(0.54702-0.54019)
ota.location.y-=DY
bpy.ops.outliner.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=W+"GB16_nofinder.blend",copy=True,compress=True)
print("saved meshes",len([x for x in O if x.type=="MESH"]),"ota",[round(x*1000,3) for x in ota.location],"ota mass",k["ota_mass_kg"])
