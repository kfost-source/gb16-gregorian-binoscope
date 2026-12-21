"""Shared helpers of the third round."""
from r2lib import *
def cyl_text(line,size,R,ang_deg,z,h=0.05,font=FONT,flip=False):
    """raised ink on an outside cylinder R (axis z), centred at angle ang (deg), letters upright along +z"""
    tf=text_at(line,size,0,0,"c",font); w=tf.BoundBox.XLength
    a=math.radians(ang_deg); rad=V(math.cos(a),math.sin(a),0); up=V(0,0,-1 if flip else 1); x=up.cross(rad)
    M=mat_axes((0,0,z),tuple(x),tuple(up),tuple(rad)); s=place(tf.extrude(V(0,0,R+5)),M)
    sh=cyl(R+h,200,z-100).cut(cyl(R-0.02,202,z-101)); s=s.common(sh)
    return s
def comp(l): return Part.makeCompound([s for c in l for s in c.Solids])
def rbox(w,d,h,r,z0=0.0,x=0,y=0):
    f=Part.Face(rounded_rect_wire(w,d,r)); f.translate(V(x,y,z0)); return f.extrude(V(0,0,h))
def bent_wire(pts,r):
    pts=[V(*p) for p in pts]; E=[]; cur=pts[0]
    for i in range(1,len(pts)-1):
        a=(pts[i-1]-pts[i]).normalize(); b=(pts[i+1]-pts[i]).normalize(); th=a.getAngle(b)
        if abs(th-math.pi)<1e-6: continue
        t=r/math.tan(th/2); p1=pts[i]+a*t; p2=pts[i]+b*t; bis=(a+b).normalize(); c=pts[i]+bis*(r/math.sin(th/2)); m=c-bis*r
        if (p1-cur).Length>1e-6: E.append(Part.makeLine(cur,p1))
        E.append(Part.Arc(p1,m,p2).toShape()); cur=p2
    E.append(Part.makeLine(cur,pts[-1])); return Part.Wire(E)
def bent(pts,r,ro,ri=None):
    w=bent_wire(pts,r); p0=V(*pts[0]); d=(V(*pts[1])-p0).normalize()
    def sw(q):
        return w.makePipeShell([Part.Wire([Part.makeCircle(q,p0,d)])],True,False)
    s=sw(ro)
    if s.Volume<0: s.reverse()
    if ri:
        i=sw(ri)
        if i.Volume<0: i.reverse()
        s=s.cut(i)
    return s
def fil(s,r,pred,tag=""):
    return try_fillet(s,r,[e for e in s.Edges if pred(e)],tag)
def convex_edges(s): return s.Edges
def try_steps(s,edges_fn,rs,tag=""):
    for r in rs:
        try:
            q=s.makeFillet(r,edges_fn(s))
            if q.isValid() and q.Volume>0 and len(q.Solids)==len(s.Solids): return q
        except Exception: pass
    print("no fillet",tag); return s
