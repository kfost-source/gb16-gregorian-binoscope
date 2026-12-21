# blender -b model.blend --python 6_apply_bl.py : same changes as 3_apply_fc.py, saved as a copy. Env GBW, OUT.
import bpy,bmesh,os,sys,json,math
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
W=os.environ["GBW"]; HERE=os.path.dirname(os.path.abspath(__file__)); plan=json.load(open(W+"/plan.json")); mass=json.load(open(W+"/mass.json"))
O=bpy.data.objects; DY=plan["dy"]/1000; ota=O["OTA_Origin"]
def stats(o):
    bm=bmesh.new(); bm.from_mesh(o.data); vol=abs(bm.calc_volume())*1e9; bm.free()
    a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",a); a=a.reshape(-1,3)*1000
    return vol,a.min(0),a.max(0)
def props(o):
    if "mesh_volume_mm3" in o: o["mesh_volume_mm3"]=float(stats(o)[0])
    if "mesh_bbox_mm" in o:
        cs=[o.matrix_world@v.co*1000 for v in o.data.vertices]; old=list(o["mesh_bbox_mm"]); lo=[min(c[i] for c in cs) for i in range(3)]; hi=[max(c[i] for c in cs) for i in range(3)]
        inter=[x for i in range(3) for x in(lo[i],hi[i])]; flat=lo+hi
        o["mesh_bbox_mm"]=min((inter,flat),key=lambda q:sum(abs(a-b) for a,b in zip(q,old)))
for n in plan["shift"]:
    o=O[n]; assert o.parent==ota; o.location.y+=DY
for n in plan["special"]:
    o=O[n]; old=o.data; z=np.load(os.path.join(W,"npz",n+".npz")); v=z["v"]/1000; t=z["t"]
    inv=np.array((o.matrix_parent_inverse@o.matrix_basis).inverted()); v=(np.c_[v,np.ones(len(v))]@inv.T)[:,:3]
    me=bpy.data.meshes.new(n+"_new"); me.from_pydata(v.tolist(),[],t.tolist()); me.polygons.foreach_set("use_smooth",[True]*len(t)); me.update()
    for m in old.materials: me.materials.append(m)
    if len(old.materials)>1:
        bv=BVHTree.FromPolygons([x.co for x in old.vertices],[tuple(p.vertices) for p in old.polygons]); ps=old.polygons; cnt={}
        for p in me.polygons:
            c=[(q[3]+(0 if ps[q[2]].normal.dot(p.normal)>.6 else 1),q[2]) for q in bv.find_nearest_range(p.center,.0045)] or [(0,bv.find_nearest(p.center)[2])]
            p.material_index=ps[min(c)[1]].material_index; cnt[p.material_index]=cnt.get(p.material_index,0)+p.area
        oc={}
        for p in ps: oc[p.material_index]=oc.get(p.material_index,0)+p.area
        print(n,"area by material new",cnt,"old",oc)
    me.set_sharp_from_angle(angle=math.radians(30)); o.data=me; bpy.data.meshes.remove(old); me.name=n
    if n!="Cbl_Tube_Trunk" and "mass_kg" in o: o["mass_kg"]=type(o["mass_kg"])(round(mass[n][0]/1000-(4*math.pi*3.5**2*3*2.68e-6 if n=="Housing_Shell" else 0),5))
ota.location.y-=DY
gone=[o for o in O if (o.name.startswith("Finder_") and not o.name.startswith("Finder_RivetNut")) or o.name.startswith("Scr_Finder") or o.name.startswith("Lbl_L18")]
rm=sum(float(o.get("mass_kg",0)) for o in gone); print("removed",len(gone),rm); 
for o in gone: bpy.data.objects.remove(o,do_unlink=True)
with bpy.data.libraries.load(os.path.join(HERE,"..","..","GB16_Binocular_Finder.blend"),link=False) as(s,d): d.collections=["GB16_Binocular_Finder"]
col=d.collections[0]; par=next(c for c in bpy.data.collections if ota.name in c.objects); par.children.link(col)
root=O["Binocular_Finder"]; root.parent=ota; root.matrix_parent_inverse=Matrix.Identity(4); root.matrix_basis=Matrix.Identity(4)
import re
for o in col.all_objects:
    o.name=re.sub(r"\.\d{3}$","",o.name) if re.sub(r"\.\d{3}$","",o.name) not in O else o.name
bad=[o.name for o in col.all_objects if re.search(r"\.\d{3}$",o.name)]
bpy.context.view_layer.update()
for n in plan["shift"]+plan["special"]: props(O[n])
root["total_mass_kg"]=float(root.get("mass_kg",0)) or 1.634
if "mass_kg" in root: del root["mass_kg"]     # the parts carry the mass; do not count it twice
add=sum(float(o.get("mass_kg",0)) for o in col.all_objects); k=O["GB16_OTA"]; print("finder mass",add,"objects",len(col.all_objects),"name clash",bad)
k["ota_mass_kg"]=float(k["ota_mass_kg"])-rm+add
bpy.ops.outliner.orphans_purge(do_recursive=True) if False else None
sc=bpy.context.scene
bpy.ops.wm.save_as_mainfile(filepath=os.environ["OUT"],copy=True,compress=True)
print("saved",len([o for o in O if o.type=='MESH']),"meshes; ota",[round(x*1000,3) for x in ota.location],"axis floor",(ota.matrix_world@Vector((0,.0154,.2407)))*1000)
