import bpy, bmesh, sys
save = "--save" in sys.argv
def open_edges(me):
    bm=bmesh.new(); bm.from_mesh(me); n=sum(1 for e in bm.edges if not e.is_manifold); bm.free(); return n
res=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    cm=[m for m in o.modifiers if m.type=='BOOLEAN']
    if not cm: continue
    n=open_edges(o.data)
    if n==0: continue
    res.append((o.name,n,[(m.name,m.solver,getattr(m,'use_hole_tolerant',None)) for m in cm]))
for r in res: print("OPEN",r)
if save:
    for name in ("Housing_Shell","Cbl_Tube_Trunk","Housing_Bulkhead"):
        o=bpy.data.objects.get(name)
        if not o: continue
        me=o.data; before=open_edges(me)
        bm=bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(me); bm.free(); me.update()
        after=open_edges(me)
        for m in o.modifiers:
            if m.type=='BOOLEAN' and after>0: m.use_hole_tolerant=True
        print("FIX",name,before,"->",after,[ (m.name,m.use_hole_tolerant) for m in o.modifiers if m.type=='BOOLEAN'])
    bpy.ops.wm.save_mainfile(filepath=sys.argv[sys.argv.index("--save")+1])
