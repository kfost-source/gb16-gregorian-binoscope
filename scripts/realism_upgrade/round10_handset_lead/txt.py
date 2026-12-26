import bpy
t=bpy.data.texts["README_GB16"]; s=t.as_string(); 
import re
for l in s.splitlines():
    if any(k in l for k in("2,1","camera","Camera","N.m","gland")): print("TX",l)
n=s.replace("2,142","2,144"); print("TX replaced",s.count("2,142")); t.clear(); t.write(n)
bpy.ops.wm.save_as_mainfile(filepath=__import__("os").environ["GBW"]+"/out/final.blend",compress=True)
