"""blender -b out/bl.blend --python txt.py -- out/final.blend  : read-me text inside the .blend for round 11"""
import bpy,sys
OUT=sys.argv[sys.argv.index("--")+1]; t=bpy.data.texts["README_GB16"]; s=t.as_string()
ob=[o for o in bpy.data.objects if o.type=='MESH' and "mass_kg" in o]; print("TX with mass",len(ob))
def R(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
import json,os
K=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"kg.json")))
R("2,144",K["parts"]); R("altitude drive 98.7 kg; complete instrument 258.6 kg","altitude drive %s kg; complete instrument %s kg"%(K["tube"],K["all"])); R("out of balance 0.16 N.m","out of balance %s N.m"%K["nm"])
R("  observer which group of stars is in view is the backup (docs/Star_Alignment.md in the deliverables).\n","""  observer which group of stars is in view is the backup (docs/Star_Alignment.md in the deliverables).
  The camera software is written but tested in simulation only (firmware/sky_camera/, docs/Sky_Camera.md).

QUICK-RELEASE CARBON CAGE
  The two carbon tubes with the front bridge, both secondary mirrors and the camera come off the white housing as one
  piece, without tools: six cam levers (Cage_Clamp_*), two locating pins (Cage_LocatorPin_*) that bring the cage back to
  the same place, spring contacts for the secondary heaters (Cage_Contact_*) and a camera power connector mounted on both
  sides of the joint (PSC_Joint_*, PSC_QD_Joint_*). The camera alone lifts off with one hand knob (PSC_Knob) and one plug.
  Push the red altitude lock (Alt_ServiceLock) in with the tube level BEFORE the cage comes off: without the cage the tube
  is heavy at the back and would swing. Pull it out again before slewing.
""")
s=s.replace("bridges, balance bars,","bridges, quick-release cage joint, balance bar,")
t.clear(); t.write(s); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True); print("TX saved")
