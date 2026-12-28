import bpy,json,sys,hashlib,numpy as np
R={}
def mod(m):
    d={}
    for p in m.bl_rna.properties:
        if p.identifier in("rna_type","execution_time","is_active"): continue
        try:
            v=getattr(m,p.identifier); d[p.identifier]=getattr(v,"name",None) if hasattr(v,"name") else (list(v) if hasattr(v,"__len__") and not isinstance(v,str) else v)
        except Exception: pass
    return str(sorted(d.items()))
for o in bpy.data.objects:
    r=dict(type=o.type,mw=[round(x,6) for q in o.matrix_world for x in q],loc=[round(x,6) for x in o.location],parent=o.parent.name if o.parent else None,coll=sorted(c.name for c in o.users_collection),hide=[o.hide_render,o.hide_viewport,o.hide_get()],
      mods=[(m.name,m.type,mod(m)) for m in o.modifiers],drv=sorted((d.data_path,d.array_index,d.driver.expression,[t.id.name if t.id else None for v in d.driver.variables for t in v.targets]) for d in (o.animation_data.drivers if o.animation_data else [])),
      act=o.animation_data.action.name if o.animation_data and o.animation_data.action else None)
    if o.type=='MESH':
        me=o.data; n=len(me.vertices); a=np.empty(n*3,np.float32); me.vertices.foreach_get("co",a); mi=np.empty(len(me.polygons),int); me.polygons.foreach_get("material_index",mi); ar=np.empty(len(me.polygons)); me.polygons.foreach_get("area",ar)
        w=np.c_[a.reshape(-1,3),np.ones(n)]@np.array(o.matrix_world).T
        uv=None
        if me.uv_layers.active:
            u=np.empty(len(me.loops)*2,np.float32); me.uv_layers.active.data.foreach_get("uv",u); uv=hashlib.md5(u.tobytes()).hexdigest()
        r.update(nv=n,geo=hashlib.md5(a.tobytes()).hexdigest(),mats=[m.name if m else None for m in me.materials],used={int(i):round(float(ar[mi==i].sum()),7) for i in np.unique(mi)},uv=uv,uvn=[l.name for l in me.uv_layers],bb=[round(float(x),5) for x in [*w[:,:3].min(0),*w[:,:3].max(0)]] if n else None)
    R[o.name]=r
R["__scene"]={s.name:[s.camera.name if s.camera else None,s.world.name if s.world else None,len(s.objects)] for s in bpy.data.scenes}
json.dump(R,open(sys.argv[-1],"w"))
