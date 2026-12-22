import bpy, math, numpy as np
sc=bpy.context.scene; cx,cy=0.0,-0.33; D=0.116
mov=[]
for o in sc.objects:
    if o.type!='MESH' or not o.visible_get() or o.name.startswith(('Field_','Pier_DewHood','Tray_','Lbl_Tray')): continue
    zs=[(o.matrix_world@__import__('mathutils').Vector(c)).z for c in o.bound_box]
    if min(zs)>=0.6835 or o.name in ('Pier_TopFlange','Pier_LiftColumn_Inner','Pier_GaiterClamp_Top'): mov.append(o)
best=[]
for o in mov:
    M=np.array(o.matrix_world); co=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    W=co@M[:3,:3].T+M[:3,3]
    r=np.hypot(W[:,0]-cx,W[:,1]-cy); az=np.degrees(np.arctan2(W[:,1]-cy,W[:,0]-cx))
    sel=(r>0.138)&(r<0.218)
    if sel.any():
        k=np.argmin(W[sel,2]); best.append((W[sel,2][k]-D, o.name, round(r[sel][k],3), round(az[sel][k],1)))
best.sort(); 
for b in best[:12]: print("lowered bottom z=%.4f %s r=%s az=%s"%b)
print("----")
def under_azax(o):
    p=o
    while p:
        if p.name=='AZ_Axis': return True
        p=p.parent
    return False
rows=[]
for o in mov:
    M=np.array(o.matrix_world); co=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',co); co=co.reshape(-1,3)
    W=co@M[:3,:3].T+M[:3,3]
    r=np.hypot(W[:,0]-cx,W[:,1]-cy); az=np.degrees(np.arctan2(W[:,1]-cy,W[:,0]-cx))
    rot=under_azax(o)
    inh = np.ones(len(r),bool) if rot else ((az>=-47)&(az<=180))|(az<=-161)
    for r0,r1 in ((0.148,0.150),(0.150,0.152),(0.152,0.155),(0.155,0.22)):
        s=(r>=r0)&(r<r1)&inh
        if s.any(): rows.append((r0,W[s,2].min()-D,o.name,rot))
for r0 in (0.148,0.150,0.152,0.155):
    rr=sorted([x for x in rows if x[0]==r0],key=lambda x:x[1])[:4]
    print(r0,[(round(z,4),n,rot) for _,z,n,rot in rr])
