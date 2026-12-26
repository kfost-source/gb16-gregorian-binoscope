# changed and new parts only: mesh box in Blender against the exact box of the same shape in FreeCAD (cmp_new.json)
import bpy,json,os,numpy as np
W=os.path.dirname(os.path.abspath(__file__)); F=json.load(open(W+"/cmp_new.json")); w=[]
for n,b in F.items():
    o=bpy.data.objects[n]; k=len(o.data.vertices); a=np.empty(k*3,np.float32); o.data.vertices.foreach_get("co",a); v=(np.c_[a.reshape(-1,3),np.ones(k)]@np.array(o.matrix_world).T)[:,:3]*1000
    w.append((round(float(max(abs(x-y) for x,y in zip(b,[*v.min(0),*v.max(0)]))),3),n))
print("CMPNEW",len(w),sorted(w)[::-1][:6])
