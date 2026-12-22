# freecad.exe (offscreen): takes the binocular finder out of the FreeCAD model and moves the altitude axis back to y = 11.1 mm in the tube frame.
import FreeCAD as App, FreeCADGui as Gui, Part, os, json, traceback
W="C:/GB16/work/w7/"; D="C:/GB16/"
log=open(W+"rmfinder_fc.log","w")
def P(*a): log.write(" ".join(map(str,a))+"\n"); log.flush()
V=App.Vector; DY=-4.3
def recolour(o,s):
    old=o.Shape.copy(); app=list(o.ViewObject.ShapeAppearance)
    o.Placement=App.Placement(); o.Shape=s
    P("app",o.Name,len(app),"faces",len(old.Faces))
    if len(app)<=1: return
    lst=[]
    for f in s.Faces:
        u0,u1,v0,v1=f.ParameterRange; p=None; nn=None
        for a in(.5,.3,.7,.13,.87):
            for b in(.5,.3,.7,.13,.87):
                q=f.valueAt(u0+(u1-u0)*a,v0+(v1-v0)*b)
                if p is None and f.isInside(q,.01,True): p,nn=q,f.normalAt(u0+(u1-u0)*a,v0+(v1-v0)*b)
        if p is None: p=f.CenterOfMass
        c=[]
        for i,g in enumerate(old.Faces):
            bb=g.BoundBox; dd=max(bb.XMin-p.x,p.x-bb.XMax,bb.YMin-p.y,p.y-bb.YMax,bb.ZMin-p.z,p.z-bb.ZMax,0)
            if dd>6: continue
            r=g.distToShape(Part.Vertex(p)); q=r[1][0][0]; pen=0
            if nn is not None:
                try: uv=g.Surface.parameter(q); pen=0 if g.normalAt(*uv).dot(nn)>.6 else 20
                except Exception: pen=20
            c.append((r[0]+pen,i))
        k=min(c)[1] if c else 0; lst.append(app[k] if k<len(app) else app[0])
    o.ViewObject.ShapeAppearance=lst; P("faces",o.Name,len(lst),"was",len(app),"colours old",sorted({tuple(round(x,2) for x in m.DiffuseColor[:3]) for m in app}),"new",sorted({tuple(round(x,2) for x in m.DiffuseColor[:3]) for m in lst}))
try:
    doc=App.openDocument(D+"model/GB16_Binocular_Telescope.FCStd"); ota=doc.getObject("OTA_Origin")
    sh=json.load(open(W+"shift43.json"))+["Alt_ClutchKnob","Cbl_Tube_Twist"]
    for n in sh:
        o=doc.getObject(n); pl=o.Placement; o.Placement=App.Placement(pl.Base+V(0,DY,0),pl.Rotation)
    P("shifted",len(sh))
    def rd(n): s=Part.Shape(); s.read(W+"brep/"+n+".brep"); return s
    pre=App.openDocument(D+"Backup Files/Superseded models/Before binocular finder/GB16_Binocular_Telescope.FCStd",True)
    for n in("Trunnion_Flange_L","Trunnion_Flange_R","Trunnion_Saddle_L","Trunnion_Saddle_R","Tube_CableDuct"):
        o=doc.getObject(n); recolour(o,rd("pre_"+n)); o.Mass_kg=pre.getObject(n).Mass_kg; P("from pre",n,o.Mass_kg)
    App.closeDocument(pre.Name); App.setActiveDocument(doc.Name)
    for n in ("Cbl_Tube_Trunk","Housing_Bulkhead"):
        o=doc.getObject(n); recolour(o,rd("final_"+n)); P("final",n)
    o=doc.getObject("Housing_Shell"); s=rd("final_Housing_Shell"); dv=s.Volume-o.Shape.Volume; recolour(o,s); o.Mass_kg=round(o.Mass_kg+dv*2.68e-6,5); P("shell dv",dv,"mass",o.Mass_kg)
    root=doc.getObject("Binocular_Finder")
    gone=[x for x in doc.Objects if x.Name.startswith("BF_") or x.Name.startswith("Finder_RivetNut")]
    names=[x.Name for x in gone]
    for x in gone: doc.removeObject(x.Name)
    for c in ("IPD_Drive","Slide_Left","Slide_Right","Finder_Mount","Binocular_Finder"):
        x=doc.getObject(c)
        if x:
            for k in list(x.Group): doc.removeObject(k.Name)
            doc.removeObject(c)
    for x in list(doc.Objects):
        if x.Name.startswith("Finder_Settings"): doc.removeObject(x.Name)
    g=doc.getObject("Asm_tube_Finder")
    if g and not g.Group: doc.removeObject("Asm_tube_Finder")
    left=[x.Name for x in doc.Objects if "inder" in x.Name or "inder" in x.Label]
    P("removed",len(names),"left with finder in the name:",left)
    pl=ota.Placement; ota.Placement=App.Placement(V(pl.Base.x,pl.Base.y-DY,pl.Base.z),pl.Rotation); P("OTA_Origin",ota.Placement)
    doc.recompute(); P("errors",[x.Name for x in doc.Objects if "Invalid" in x.State])
    doc.saveAs(W+"GB16_nofinder.FCStd"); P("saved",len(doc.Objects),"solids",len([x for x in doc.Objects if x.TypeId=="Part::Feature"]))
except Exception: P(traceback.format_exc())
log.close(); os._exit(0)
