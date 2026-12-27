"""blender -b out/final.blend --python pics2.py -- --out dir --samples n --res px : the red lock open, pushed in, locked, and with block and arm cut away"""
import sys,os,math,json
here=os.path.dirname(os.path.abspath(__file__)); src=open(os.path.join(here,"apply_bl.py")).read(); exec(src[:src.index("\nif SHOTS:")])
g=math.radians(15.6); LY,LZ=.08*math.sin(g),1.5-.08*math.cos(g); G0=bpy.data.objects["GB16_Mount"]
A0=bpy.data.objects["Fork_Arm_L"]; 
pin=[bpy.data.objects[n] for n in("Alt_ServiceLock","Alt_ServiceLock_Mark")]; m0=[o.matrix_world.copy() for o in pin]
bpy.context.view_layer.update(); bb=[pin[0].matrix_world@Vector(c) for c in pin[0].bound_box]; cy=sum(v.y for v in bb)/8; cz=sum(v.z for v in bb)/8; print("PIN centre",cy,cz,"expected",LY,LZ)
os.makedirs(OUT,exist_ok=True); setup_render()
HB=["Field_*","Chair_*","Power_*","Cbl_Tube_Fork"]; base=dict(focus=["Alt_Lock_SwitchBlock"],lens=80,fill=10)
def pose(dx,rot):
    T=Matrix.Translation((-dx/1000,0,0))@Matrix.Translation((0,cy,cz))@Matrix.Rotation(math.radians(rot),4,'X')@Matrix.Translation((0,-cy,-cz))
    for o,m in zip(pin,m0): o.matrix_world=T@m
    bpy.context.view_layer.update()
for nm,dx,rot in(("1_open",0,0),("2_locked",22,-90)):
    pose(dx,rot); shoot(dict(base,name=nm,dir=[1,.75,.12],margin=2.6,shift=(.012,0,.006),hide=HB))
    shoot(dict(base,name=nm+"_inside",dir=[.62,1,.35],margin=1.75,shift=(.006,0,.006),hide=HB+["Cbl_*","Fork_Handset*","PSC_*","Fork_LockLeadGrommet","Tube_*","Alt_QD_*","Cage_*","Fork_AltStop*","Scr_*Stop*","Ins_Scr*","Fork_StopGuard*","Alt_Lock_SwitchBlock","Fork_Arm_L","Alt_BearingCover_L","Scr_AltCover*"]))
