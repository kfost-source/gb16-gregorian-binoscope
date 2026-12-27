"""Foot knobs back onto their rods. Round 14 wrote their meshes in the flat-floor position with the night scene's foot offset taken out, but the
objects still carry that offset, so the knobs floated 133, 59 and 35 mm above the rods.   blender -b in.blend --python fix_knobs.py -- out.blend"""
import bpy,sys
for i in (1,2,3):
    o=bpy.data.objects["Base_LevellingFoot_Knob_%d"%i]; z=[v.co.z for v in o.data.vertices]; assert min(z)>.42,(o.name,min(z))
    o.data.transform(o.matrix_world); o.data.update(); z=[v.co.z for v in o.data.vertices]; assert abs(min(z)-.4)<.001 and abs(max(z)-.424)<.001,z
    r=bpy.data.objects["Base_LevellingFoot_Rod_%d"%i]; assert max(abs(a-b) for p,q in zip(o.matrix_world,r.matrix_world) for a,b in zip(p,q))<1e-6
    print("KNOB",o.name,"local z",round(min(z),4),round(max(z),4),"offset",round(o.matrix_world.translation.z,4))
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
