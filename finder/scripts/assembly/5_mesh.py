# freecadcmd: meshes of the rebuilt parts for Blender. Env GBW.
import os,json,numpy as np,Part
W=os.environ["GBW"]; plan=json.load(open(W+"/plan.json")); os.makedirs(W+"/npz",exist_ok=True)
for n in plan["special"]:
    s=Part.Shape(); s.read(os.path.join(W,"brep","final_"+n+".brep")); v,t=s.tessellate(0.03 if "Shell" not in n else 0.04)
    np.savez(os.path.join(W,"npz",n+".npz"),v=np.array([tuple(p) for p in v]),t=np.array(t)); print(n,len(v),len(t))
