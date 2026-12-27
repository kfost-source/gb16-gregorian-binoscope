"""Round 14 re-made Tube_L and Tube_R without their surface map and without the flocking inside, so the carbon showed plain black.
blender -b in.blend --python fix_tube_look.py -- <older model with the material> out.blend    Shapes are not touched."""
import bpy,math,sys
# the material went with its last user: taken from the last model that had it (second argument)
if 'flocking' not in bpy.data.materials:
    with bpy.data.libraries.load(sys.argv[-2]) as (a,b): b.materials=['flocking']
for n in('Tube_L','Tube_R'):
    m=bpy.data.objects[n].data; assert not m.uv_layers and [x.name for x in m.materials]==['cf_gloss','cut_face']
    xs=[v.co.x for v in m.vertices]; ys=[v.co.y for v in m.vertices]; cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    m.materials[1]=bpy.data.materials['flocking']
    uv=m.uv_layers.new(name='UVMap').data; inside=0
    for p in m.polygons:
        x,y=p.center.x-cx,p.center.y-cy; r=math.hypot(x,y); a0=math.atan2(y,x)
        if (p.normal.x*x+p.normal.y*y)/r<-.9 and r<.2205: p.material_index=1; inside+=1
        for li in p.loop_indices:
            v=m.vertices[m.loops[li].vertex_index].co; a=math.atan2(v.y-cy,v.x-cx)
            a+=2*math.pi*round((a0-a)/(2*math.pi)); uv[li].uv=(a*.224,v.z)
    print('FIX',n,len(m.polygons),'faces, inside',inside)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
