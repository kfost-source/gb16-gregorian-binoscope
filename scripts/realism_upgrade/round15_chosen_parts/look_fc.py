import FreeCAD as App,FreeCADGui as Gui,json,os,traceback,hashlib
try:
    for k,f in(("old","in.FCStd"),("new","out/fc.FCStd")):
        d=App.openDocument(os.environ["GBW"]+"/"+f); R={}
        for o in d.Objects:
            r=dict(type=o.TypeId,label=o.Label,inl=sorted(q.Name for q in o.InList),pl=str(o.Placement) if hasattr(o,"Placement") else None)
            if o.TypeId=="Part::Feature":
                s=o.Shape; b=s.BoundBox; vo=o.ViewObject; ap=list(vo.ShapeAppearance)
                r.update(nf=len(s.Faces),vol=round(s.Volume,3),bb=[round(x,3) for x in(b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax)],valid=s.isValid(),na=len(ap),col=hashlib.md5(str([(tuple(round(c,3) for c in a.DiffuseColor),round(a.Transparency,3),round(a.Shininess,3)) for a in ap]).encode()).hexdigest(),ncol=len({tuple(round(c,3) for c in a.DiffuseColor) for a in ap}),first=[round(c,3) for c in ap[0].DiffuseColor],vis=vo.Visibility,tr=vo.Transparency,line=[round(c,3) for c in vo.LineColor],
                  props={p:str(getattr(o,p)) for p in("Material","Assembly","Mass_kg","Note","StandardPart") if hasattr(o,p)})
            R[o.Name]=r
        json.dump(R,open(os.environ["GBW"]+"/lf_%s.json"%k,"w")); App.closeDocument(d.Name)
except Exception: open(os.environ["GBW"]+"/lf.err","w").write(traceback.format_exc())
os._exit(0)
