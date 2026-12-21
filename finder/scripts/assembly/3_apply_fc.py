# freecad.exe (offscreen): moves the trunnions and puts the binocular finder into a copy of the FreeCAD model.  Env GBW, IN, OUT.
import FreeCAD as App, FreeCADGui as Gui, Part, os, json, traceback, re
W=os.environ["GBW"]; HERE=os.path.dirname(os.path.abspath(__file__)); V=App.Vector
log=open(os.path.join(W,"apply_fc.log"),"w")
def P(*a): log.write(" ".join(map(str,a))+"\n"); log.flush()
try:
    exec(open(os.path.join(HERE,"fc_mat.py")).read())
    C=eval(re.search(r"^C = (\{.*?\n?.*?\})\nTR",open(os.path.join(HERE,"..","color_fc.py")).read(),re.S|re.M).group(1))
    for k,c in C.items():
        if k not in MAT: MAT[k]=(c,.5,.55 if k.startswith("glass") else 0.0,.4)
    plan=json.load(open(W+"/plan.json")); mass=json.load(open(W+"/mass.json")); meta=json.load(open(os.path.join(HERE,"..","..","out","parts.json")))
    doc=App.openDocument(os.environ["IN"]); ota=doc.getObject("OTA_Origin")
    for n in plan["shift"]:
        o=doc.getObject(n); pl=o.Placement; o.Placement=App.Placement(pl.Base+V(0,plan["dy"],0),pl.Rotation)
    for n in plan["special"]:
        o=doc.getObject(n); old=o.Shape.copy(); app=list(o.ViewObject.ShapeAppearance)
        s=Part.Shape(); s.read(os.path.join(W,"brep","final_"+n+".brep")); o.Placement=App.Placement(); o.Shape=s
        if n in mass and n!="Cbl_Tube_Trunk": o.Mass_kg=round(mass[n][0]/1000,5)
        if len(app)>1:
            lst=[]
            for f in s.Faces:
                u0,u1,v0,v1=f.ParameterRange; p=None
                for a in(.5,.3,.7,.13,.87):
                    for b in(.5,.3,.7,.13,.87):
                        q=f.valueAt(u0+(u1-u0)*a,v0+(v1-v0)*b)
                        if p is None and f.isInside(q,.01,True): p,nn=q,f.normalAt(u0+(u1-u0)*a,v0+(v1-v0)*b)
                if p is None: p,nn=f.CenterOfMass,None
                c=[]
                for i,g in enumerate(old.Faces):
                    if g.BoundBox.isInside(p) or g.BoundBox.getIntersectionPoint is None or True:
                        bb=g.BoundBox; dd=max(bb.XMin-p.x,p.x-bb.XMax,bb.YMin-p.y,p.y-bb.YMax,bb.ZMin-p.z,p.z-bb.ZMax,0)
                        if dd>6: continue
                        r=g.distToShape(Part.Vertex(p)); q=r[1][0][0]
                        pen=0
                        if nn is not None:
                            try:
                                uv=g.Surface.parameter(q); pen=0 if g.normalAt(*uv).dot(nn)>.6 else 20
                            except Exception: pen=20
                        c.append((r[0]+pen,i))
                lst.append(app[min(c)[1]] if c else app[0])
            o.ViewObject.ShapeAppearance=lst; P("faces",n,len(lst),"was",len(app))
    shaft=doc.getObject("Housing_Shell"); shaft.Mass_kg=round(shaft.Mass_kg-4*3.14159*3.5**2*3*2.68e-6,5)
    pl=ota.Placement; ota.Placement=App.Placement(V(pl.Base.x,pl.Base.y-plan["dy"],pl.Base.z),pl.Rotation)
    P("moved",len(plan["shift"]),"rebuilt",len(plan["special"]),"OTA_Origin",ota.Placement)
    gone=[o.Name for o in doc.Objects if (o.Name.startswith("Finder_") and not o.Name.startswith("Finder_RivetNut")) or o.Name.startswith("Scr_Finder") or o.Name.startswith("Lbl_L18")]
    for n in gone: doc.removeObject(n)
    P("removed",len(gone),gone)
    IPD=meta["ipd"]
    vs=doc.addObject("App::VarSet","Finder_Settings"); vs.addProperty("App::PropertyFloatConstraint","IPD_mm","Eye spacing","Finder eye spacing in mm, 54 to 76"); vs.IPD_mm=(IPD["nominal"],IPD["min"],IPD["max"],.5)
    top=doc.addObject("App::Part","Binocular_Finder"); ota.addObject(top)
    cont={}
    for k,nm in((""  ,"Finder_Mount"),("L","Slide_Left"),("R","Slide_Right"),("P","IPD_Drive")):
        cont[k]=doc.addObject("App::Part",nm); top.addObject(cont[k])
    cont["L"].setExpression(".Placement.Base.x","(Finder_Settings.IPD_mm - %g) / 2 * 1 mm"%IPD["nominal"])
    cont["R"].setExpression(".Placement.Base.x","-(Finder_Settings.IPD_mm - %g) / 2 * 1 mm"%IPD["nominal"])
    cont["P"].Placement=App.Placement(V(0,IPD["pinion_y"],0),App.Rotation(V(0,0,1),0))
    cont["P"].setExpression(".Placement.Rotation.Angle","-(Finder_Settings.IPD_mm - %g) / 2 / %g * 180 / pi * 1 deg"%(IPD["nominal"],IPD["pinion_r"]))
    fd=App.openDocument(os.path.join(HERE,"..","..","GB16_Binocular_Finder.FCStd"),True)
    for p in meta["parts"]:
        o=doc.addObject("Part::Feature",p["name"]); o.Label=p["name"]; o.Shape=fd.getObject(p["name"]).Shape.copy(); cont[p["side"]].addObject(o)
        for q,v in(("Material",p["material"]),("Assembly","Finder"),("Note",p["description"])): o.addProperty("App::PropertyString",q,"GB16"); setattr(o,q,v)
        o.addProperty("App::PropertyFloat","Mass_kg","GB16"); o.Mass_kg=p["mass_g"]/1000
        o.ViewObject.ShapeAppearance=[material(p["material"])]; c=MAT[p["material"]][0]; k=.35 if max(c)>.25 else 2.2
        o.ViewObject.LineColor=tuple(min(1,max(.02,x*k+(0 if k<1 else .06))) for x in c); o.ViewObject.LineWidth=1
        if o.Name!=p["name"]: P("NAME",p["name"],o.Name)
    App.closeDocument(fd.Name); App.setActiveDocument(doc.Name)
    for o in doc.Objects:
        if o.TypeId in("App::Origin","App::Line","App::Plane","App::Point"): o.ViewObject.Visibility=False
    doc.recompute(); P("errors",[o.Name for o in doc.Objects if "Invalid" in o.State]); doc.saveAs(os.environ["OUT"]); P("saved",len(doc.Objects))
except Exception: P(traceback.format_exc())
log.close(); os._exit(0)
