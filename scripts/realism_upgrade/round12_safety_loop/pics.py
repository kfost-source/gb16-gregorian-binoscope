"""blender -b out/bl.blend --python pics.py -- --shots s.json --out dir --samples n --res px
Pictures of the quick-release joint; a shot can pull the cage ("cage": metres along the tube) or the camera ("cam": metres sideways) off, or show the levers open."""
import json,os,sys
here=os.path.dirname(os.path.abspath(__file__)); src=open(os.path.join(here,"apply_bl.py")).read(); exec(src[:src.index("\nif SHOTS:")])
FRONT=json.load(open(os.path.join(here,"front.json"))); ota=bpy.data.objects["OTA_Origin"]; ax=(ota.matrix_world.to_3x3()@Vector((0,0,1))).normalized(); sx=(ota.matrix_world.to_3x3()@Vector((1,0,0))).normalized()
STAYCAM=("PSC_Shoe","Scr_PSC_Bracket","PSC_CableClip","PSC_Cbl_24V","PSC_QD_Joint","PSC_QD_Camera_Plug","PSC_Joint","Scr_PSC_Joint","PSC_Relief_Base","PSC_Relief_Cap","PSC_Relief_Sleeve","PSC_Relief_Boot","Scr_PSC_Relief")
CAM=[o.name for o in bpy.data.objects if o.name.startswith(("PSC_","Scr_PSC")) and not o.name.startswith(STAYCAM)]
os.makedirs(OUT,exist_ok=True); setup_render()
for shot in json.load(open(SHOTS)):
    mv=[]
    for key,names,d in(("cage",FRONT,ax),("cam",CAM,sx)):
        if shot.get(key):
            T=Matrix.Translation(d*shot[key])
            for n in names:
                o=bpy.data.objects.get(n)
                if o: mv.append((o,o.matrix_world.copy())); o.matrix_world=T@o.matrix_world
    bpy.context.view_layer.update(); shoot(shot)
    for o,m in mv: o.matrix_world=m
    bpy.context.view_layer.update()
