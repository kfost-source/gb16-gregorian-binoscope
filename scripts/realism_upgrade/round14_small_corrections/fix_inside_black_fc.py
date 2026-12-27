# Black insides of Housing_Shell and Bridge_Box back in the FreeCAD model: their faces had changed in earlier rounds, the list of face colours had not,
# so FreeCAD (and the STEP file) showed them white all over. Colours come from the last model where faces and colours agreed.
import FreeCAD as App, FreeCADGui as Gui, Part, os, traceback
W=os.environ["GBW"]; log=open(W+"/fix_in.log","w")
def P(*a): log.write(" ".join(map(str,a))+"\n"); log.flush()
def pt(f):
    a,b,c,d=f.ParameterRange
    for i in (.5,.37,.63,.12,.88,.05,.95):
        for j in (.5,.21,.79,.07,.93):
            p=f.valueAt(a+(b-a)*i,c+(d-c)*j)
            if f.isInside(p,1e-4,True): return p
    return f.Vertexes[0].Point
try:
    src={}
    for fn,n in (("shell_src","Housing_Shell"),("box_src","Bridge_Box")):
        d=App.openDocument(W+"/"+fn+".FCStd"); o=d.getObject(n); ap=list(o.ViewObject.ShapeAppearance); fs=o.Shape.Faces; assert len(ap)==len(fs)
        dk=[i for i,m in enumerate(ap) if max(m.DiffuseColor[:3])<.1]; src[n]=([fs[i].copy() for i in dk],ap[dk[0]],next(m for m in ap if max(m.DiffuseColor[:3])>.5)); P(n,"old faces",len(fs),"black",len(dk),"area",round(sum(fs[i].Area for i in dk)),"box",o.Shape.BoundBox); App.closeDocument(d.Name)
    d=App.openDocument(W+"/cur2.FCStd")
    for n,(dk,bl,wh) in src.items():
        o=d.getObject(n); bb=[(f.BoundBox,f) for f in dk]; out=[]; k=0; ar=0
        for f in o.Shape.Faces:
            p=pt(f); v=None; hit=False
            for b,g in bb:
                if b.XMin-.05<p.x<b.XMax+.05 and b.YMin-.05<p.y<b.YMax+.05 and b.ZMin-.05<p.z<b.ZMax+.05:
                    v=v or Part.Vertex(p)
                    if g.distToShape(v)[0]<.02: hit=True; break
            out.append(bl if hit else wh); k+=hit; ar+=f.Area if hit else 0
        o.ViewObject.ShapeAppearance=out; P(n,"new faces",len(out),"black",k,"area",round(ar),"stored",len(o.ViewObject.ShapeAppearance),"box",o.Shape.BoundBox)
    bad=[(o.Name,len(o.ViewObject.ShapeAppearance),len(o.Shape.Faces)) for o in d.Objects if o.TypeId=="Part::Feature" and len(o.ViewObject.ShapeAppearance) not in (1,len(o.Shape.Faces))]; P("colour lists that do not fit:",bad)
    d.saveAs(W+"/fc_fixed2.FCStd"); P("saved")
except Exception: P("ERR",traceback.format_exc())
log.close(); os._exit(0)
