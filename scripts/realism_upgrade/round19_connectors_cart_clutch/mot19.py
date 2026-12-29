exec(open('/root/w/scripts/chk19.py').read().split("SK=os.environ")[0].replace("new in M","new in M"))
from FreeCAD import Vector as V
def test(tag,A_,B_,vec,steps,pre=None):
    out={}
    for d in steps:
        for a in A_:
            s=sh(a).copy();s.translate(V(*[d*q for q in vec])+(pre or V()))
            for b in B_:
                if s.BoundBox.intersect(sh(b).BoundBox):
                    v=s.common(sh(b)).Volume
                    if v>.3 and v>out.get((a,b),(0,0))[0]:out[a,b]=(round(v,1),d)
    print(tag,out,flush=True)
tube=['Tube_Lug_L','Tube_QD_Shell','Tube_QD_Insert','Tube_QD_Pins','Scr_TubeQD_1','Scr_TubeQD_2','Trunnion_Flange_L']
fk=['Alt_Receiver_L','Alt_QD_Receptacle','Alt_QD_Insert','Alt_QD_Plate','Alt_QD_GuidePin_1','Alt_QD_GuidePin_2','Alt_QD_Keeper','Scr_QDKeeper_1','Scr_QDKeeper_2','Trunnion_StopDog_L','Alt_ReceiverPad_1_L','Alt_ReceiverPad_2_L','Scr_AltQD_1','Scr_AltQD_2','Pad_StopDog_1_L','Pad_StopDog_2_L']
test('tube up',tube,fk,(0,1,0),(0,.5,1,2,4,6,8,12,20,40,80))
arm=['Fork_Arm_L','Fork_ArmPlug_Shell_L','Fork_ArmPlug_Insert_L','Scr_ArmPlug_L1','Scr_ArmPlug_L2','Fork_ArmPlug_Pins_L']
bm=['Fork_CrossBeam','Fork_ArmSocket_Shell_L','Fork_ArmSocket_Insert_L','Scr_ArmSocket_L1','Scr_ArmSocket_L2']
test('arm up',arm,bm,(0,0,1),(0,1,2,4,6,8,12,20))
pg=['Alt_QD_Receptacle','Alt_QD_Insert','Alt_QD_Plate','Alt_QD_GuidePin_1','Alt_QD_GuidePin_2','Scr_AltQD_1','Scr_AltQD_2']
st=['Alt_Receiver_L','Trunnion_StopDog_L','Alt_QD_Keeper','Scr_TrunnionStopDog_1_L','Scr_TrunnionStopDog_2_L']
for x in(-1.2,1.2):
    for z in(-1.2,1.2):test('float %s %s'%(x,z),pg,st,(1,0,0),(x,),V(0,0,z))
for x in(-1,1):test('arm socket float %d'%x,['Fork_ArmSocket_Shell_L','Fork_ArmSocket_Insert_L'],['Fork_CrossBeam'],(0,0,0),(1,),V(x*.95,x*.95,0))
for x in(-1,1):test('arm plug float %d'%x,['Fork_ArmPlug_Shell_L','Fork_ArmPlug_Insert_L'],['Fork_Arm_L'],(0,0,0),(1,),V(x*.95,x*.95,0))
