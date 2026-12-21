import bpy,json,os,numpy as np
W=os.path.dirname(os.path.abspath(__file__)); F=json.load(open(W+"/cmp_fc.json")); B={}
for o in bpy.data.objects:
    if o.type=='MESH' and len(o.data.vertices):
        n=len(o.data.vertices); a=np.empty(n*3,np.float32); o.data.vertices.foreach_get("co",a)
        w=np.c_[a.reshape(-1,3),np.ones(n)]@np.array(o.matrix_world).T; w=w[:,:3]*1000
        B[o.name]=[*w.min(0),*w.max(0)]
miss=[n for n in F if n not in B]; extra=[n for n in B if n not in F]; bad=[]
for n in F:
    if n in B:
        e=max(abs(x-y) for x,y in zip(F[n][0],B[n]))
        if e>0.3: bad.append((round(e,2),n))
print("CMP fc",len(F),"bl meshes",len(B),"missing in blender",miss[:20],len(miss)); print("CMP extra",len(extra),extra[:60]); print("CMP bbox>0.3mm",len(bad),sorted(bad)[::-1][:25])
