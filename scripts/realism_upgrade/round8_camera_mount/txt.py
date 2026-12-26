import bpy
t=bpy.data.texts["README_GB16"]; s=t.as_string(); 
import re
for l in s.splitlines():
    if any(k in l for k in("2,1","camera","Camera","N.m","gland")): print("TX",l)
n=s.replace("2,101","2,142").replace("2,136","2,142"); print("TX replaced",s.count("2,101"),s.count("0.36 N.m")); n=n.replace("out of balance 0.36 N.m","out of balance 0.16 N.m"); t.clear(); t.write(n)
bpy.ops.wm.save_as_mainfile(filepath=__import__("os").environ["GBW"]+"/out/final.blend",compress=True)
