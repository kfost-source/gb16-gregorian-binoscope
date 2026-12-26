"""blender -b out/bl.blend --python txt.py -- out/final.blend  : read-me text inside the .blend for round 12"""
import bpy,sys,json,os
OUT=sys.argv[sys.argv.index("--")+1]; t=bpy.data.texts["README_GB16"]; s=t.as_string(); K=json.load(open("kg.json"))
def R(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
R("2,193","2,239"); R("altitude drive %s kg; complete instrument %s kg"%(K["tube0"],K["all0"]),"altitude drive %s kg; complete instrument %s kg"%(K["tube"],K["all"])); R("out of balance %s N.m"%K["nm0"],"out of balance %s N.m"%K["nm"])
R("  is heavy at the back and would swing. Pull it out again before slewing.\n","""  is heavy at the back and would swing. Pull it out again before slewing.

SAFETY LOOP
  Both motors are off unless all six cage clamps are closed (a small switch in each lug, Sw_CageClamp_*) and the red lock is
  pulled right out (Sw_AltLock in Alt_Lock_SwitchBlock). One 12 V wire runs through all seven switches (Cbl_Loop_*,
  Cbl_LockSwitch), so a broken wire or a pulled plug also stops the motors. They stay off until Resume is pressed.
  The motors do not hold the bare tube: only the cage or the red lock does. Designed and tested on a PC only.
  The camera's cable has a bend-relief boot at its plug and a clamp on the carbon tube (PSC_Relief_*), so a pull on it does
  not reach the plug.
""")
t.clear(); t.write(s); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True); print("TX saved")
