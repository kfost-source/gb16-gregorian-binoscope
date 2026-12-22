import bpy
W="C:/GB16/work/w7/"
t=bpy.data.texts["README_GB16"]; t.clear(); t.write(open(W+"README_GB16_new.txt",encoding="utf-8").read())
k=bpy.data.objects["GB16_OTA"]; k["ota_mass_kg"]=98.71
n=sum(1 for o in bpy.data.objects if o.type=="MESH" and not o.name.startswith("Field_") and o.users_collection and not any(c.name in("Field_Night",) for c in o.users_collection))
print("MESHCOUNT",n)
bpy.ops.wm.save_as_mainfile(filepath=W+"GB16_nofinder.blend",compress=True)
