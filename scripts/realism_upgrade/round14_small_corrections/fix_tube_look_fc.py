# colours of the carbon tubes back into the round 14 FreeCAD model: per face, from the model before it
import FreeCAD as App, FreeCADGui as Gui, Part, os, traceback
W=os.environ["GBW"]; log=open(W+"/fix_fc.log","w")
def P(*a): log.write(" ".join(map(str,a))+"\n"); log.flush()
def carry_look(old, app, new):
    """Colours per face for a re-made part: each new face takes the colour of the nearest old face that looks the same way (see apply_bl.py)."""
    def nrm(f, p):
        u, v = f.Surface.parameter(p); return f.normalAt(u, v)
    out = []
    for f in new.Faces:
        a, b, c, d = f.ParameterRange; pts = [f.valueAt(a + (b - a) * i, c + (d - c) * j) for i in (.5, .37, .63) for j in (.5, .21, .79)]
        p = next((q for q in pts if f.isInside(q, 1e-3, True)), pts[0]); n = nrm(f, p); v = Part.Vertex(p); best = None
        for i, g in enumerate(old.Faces):
            t, pq, _ = g.distToShape(v); s = t + (0 if nrm(g, pq[0][0]).dot(n) > .8 else 50)
            if best is None or s < best[0]: best = (s, i)
        out.append(app[best[1]])
    return out
try:
    a=App.openDocument(W+"/old.FCStd"); L={}
    for n in ("Tube_L","Tube_R"): o=a.getObject(n); L[n]=(o.Shape.copy(),list(o.ViewObject.ShapeAppearance)); P(n,[(round(f.CenterOfMass.x),round(f.CenterOfMass.y),round(f.CenterOfMass.z),round(getattr(f.Surface,"Radius",0),1),[round(c,3) for c in m.DiffuseColor[:3]]) for f,m in zip(o.Shape.Faces,o.ViewObject.ShapeAppearance)])
    App.closeDocument(a.Name); d=App.openDocument(W+"/cur.FCStd")
    for n in L:
        o=d.getObject(n); r=carry_look(L[n][0],L[n][1],o.Shape); o.ViewObject.ShapeAppearance=r
        P("NEW",n,[(round(f.BoundBox.ZMin),round(f.BoundBox.ZMax),type(f.Surface).__name__,round(getattr(f.Surface,"Radius",0),1),[round(c,3) for c in m.DiffuseColor[:3]]) for f,m in zip(o.Shape.Faces,o.ViewObject.ShapeAppearance)])
    d.saveAs(W+"/fc_fixed.FCStd"); P("saved")
except Exception: P("ERR",traceback.format_exc())
log.close(); os._exit(0)
