import bpy,json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/root/w/repo/model/GB16_Binocular_Telescope.blend')
o=bpy.data.objects['GB16_OTA'];print('OTA',o.matrix_world,o.rotation_euler[:],o.parent and o.parent.name)
az=bpy.data.objects['AZ_Axis'];print('AZ',az.matrix_world, az.parent)
o.rotation_euler[0]=0;bpy.context.view_layer.update()
L=[]
for x in bpy.data.objects:
    if x.type!='MESH':
        if x.type=='EMPTY': print('EMPTY',x.name,x.parent and x.parent.name,x.matrix_world.translation[:])
        continue
    b=[x.matrix_world@Vector(c) for c in x.bound_box]
    ch=[];p=x.parent
    while p: ch.append(p.name);p=p.parent
    L.append(dict(n=x.name,c=[c.name for c in x.users_collection],p=ch,lo=[round(min(v[i] for v in b)*1000,1) for i in range(3)],hi=[round(max(v[i] for v in b)*1000,1) for i in range(3)],m=[s.material.name if s.material else None for s in x.material_slots],nv=len(x.data.vertices),mod=[m.type for m in x.modifiers],cp={k:str(v)[:200] for k,v in x.items()}))
json.dump(L,open('/root/w/inv.json','w'))
print(len(L));import collections;print(collections.Counter(c for x in L for c in x['c']))
