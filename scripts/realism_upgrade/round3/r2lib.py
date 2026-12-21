"""Shared helpers of the second realism round: rounded solids, text, stickers, knobs."""
from gbx import *
from gbx import IDX
FONT=r"C:/Windows/Fonts/segoeuib.ttf"; FONT_R=r"C:/Windows/Fonts/segoeui.ttf"
def text_faces(line,size,font=FONT):
    ws=Part.makeWireString(line,font,size,0.0)
    return Part.makeCompound([Part.makeFace(ch,"Part::FaceMakerBullseye") for ch in ws if ch])
def text_at(line,size,x,y,align="c",font=FONT):
    tf=text_faces(line,size,font); bb=tf.BoundBox
    tf.translate(V({"c":-bb.Center.x,"l":-bb.XMin,"r":-bb.XMax}[align]+x,y-size*0.36,0)); return tf
def sticker(w,h,r,lines,t=0.25,border=True):
    """lines: (text,size,x,y,align,font). Returns (plate, ink) lying on z=0, facing +z."""
    plate=Part.Face(rounded_rect_wire(w,h,r)).extrude(V(0,0,t))
    ink=[text_at(*l).extrude(V(0,0,0.06)) for l in lines]
    if border:
        o=Part.Face(rounded_rect_wire(w-2.0,h-2.0,max(r-1,.5))); i=Part.Face(rounded_rect_wire(w-2.8,h-2.8,max(r-1.4,.4)))
        ink.append(o.cut(i).extrude(V(0,0,0.06)))
    ink=Part.makeCompound([s for c in ink for s in c.Solids]); ink.translate(V(0,0,t)); return plate,ink
def mat_axes(o,x,y,z):
    x,y,z=V(x),V(y),V(z); [v.normalize() for v in (x,y,z)]
    return App.Matrix(x.x,y.x,z.x,o[0],x.y,y.y,z.y,o[1],x.z,y.z,z.z,o[2],0,0,0,1)
def cone(r1,r2,h,z0): return Part.makeCone(r1,r2,h,V(0,0,z0),V(0,0,1))
def scallop(s,n,r_at,r_cut,z0,h,phase=0):
    cs=[]
    for k in range(n):
        a=2*math.pi*(k+phase)/n; cs.append(Part.makeCylinder(r_cut,h,V(r_at*math.cos(a),r_at*math.sin(a),z0),V(0,0,1)))
    return s.cut(cs)
def edges_at(s,z,tol=1e-4): return [e for e in s.Edges if e.BoundBox.ZLength<tol and abs(e.BoundBox.ZMin-z)<tol]
def try_fillet(s,r,ed,tag=""):
    try:
        q=s.makeFillet(r,ed)
        if q.isValid() and q.Volume>0: return q
    except Exception as e: print("fillet",tag,r,e)
    print("fillet skipped",tag); return s
