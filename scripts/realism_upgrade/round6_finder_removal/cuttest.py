import bpy
c=bpy.data.objects["CUTAWAY_CONTROL"]
def counts():
    dg=bpy.context.evaluated_depsgraph_get(); out={}
    for n in ("Housing_Shell","Housing_Bulkhead","Cbl_Tube_Trunk"):
        o=bpy.data.objects.get(n)
        if o: out[n]=(len(o.data.polygons), len(o.evaluated_get(dg).data.polygons))
    return out
for v in (0,1):
    c["cutaway"]=v; c.update_tag(); bpy.context.view_layer.update(); print("CUT",v,counts())
