"""The four glue rings of round 14 get the section view (Cutaway modifier, drivers, cut_face) of the flange next to them.
blender -b in.blend --python fix_glue_section.py -- out.blend"""
import bpy,sys
def copy_modifiers(src, dst):
    """Modifiers of src with their settings and drivers on dst: a new part opens up in the section view like its neighbours (the glue rings, round 14)."""
    for m in src.modifiers:
        if dst.modifiers.get(m.name): continue
        q = dst.modifiers.new(m.name, m.type)
        for p in m.bl_rna.properties:
            if p.identifier in ("name", "type", "rna_type") or p.is_readonly: continue
            try: setattr(q, p.identifier, getattr(m, p.identifier))
            except Exception: pass
    if src.animation_data:
        for f in src.animation_data.drivers:
            if not f.data_path.startswith("modifiers["): continue
            if not dst.animation_data: dst.animation_data_create()
            if any(g.data_path == f.data_path and g.array_index == f.array_index for g in dst.animation_data.drivers): continue
            dst.animation_data.drivers.from_existing(src_driver=f)
src=bpy.data.objects["Tube_RearFlange_L"]
print("SRC",[(m.name,m.type,m.show_viewport,m.show_render) for m in src.modifiers],[(f.data_path,f.driver.expression) for f in (src.animation_data.drivers if src.animation_data else [])],[m.name for m in src.data.materials])
for n in ("RearFlange_L","RearFlange_R","FrontRing_L","FrontRing_R"):
    o=bpy.data.objects["Tube_Glue_"+n]; assert not o.modifiers and [m.name for m in o.data.materials]==["flat_black"]; copy_modifiers(src,o); o.data.materials.append(bpy.data.materials["cut_face"])
    print("GLUE",o.name,[(m.name,m.type,m.operation,m.object and m.object.name,m.solver) for m in o.modifiers if m.type=="BOOLEAN"],[(f.data_path,f.driver.expression,[t.id.name for v in f.driver.variables for t in v.targets]) for f in o.animation_data.drivers],[m.name for m in o.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
