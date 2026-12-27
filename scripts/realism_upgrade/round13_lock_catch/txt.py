"""blender -b out/bl.blend --python txt.py -- out/final.blend : read-me inside the .blend for round 13"""
import bpy,sys,os
OUT=sys.argv[sys.argv.index("--")+1]; t=bpy.data.texts["README_GB16"]; s=t.as_string()
i=s.find("Alt_ServiceLock"); print("TX",s[max(0,i-500):i+900]); print("TX 2,239:",s.count("2,239"))
if OUT!="-":
    def R(a,b):
        global s
        assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
    exec(open("txt_edit.py").read()); t.clear(); t.write(s); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True); print("TX saved")
