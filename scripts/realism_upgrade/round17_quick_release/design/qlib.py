"""Round 16 quick release: helpers. Frames: T = telescope upright (x, y=h up at alt 0, z=1500+t front); W = world."""
import FreeCAD as A,Part,json,math,os
V=A.Vector;P=json.load(open('/root/w/parts.json'));OUT='/root/w/qr/';os.makedirs(OUT,exist_ok=True);META={}
def shp(n):
    s=Part.Shape();s.importBrep('/root/w/brep/'+n+'.brep');m=A.Matrix(*P[n]['g'])
    if P[n]['cont']=='OTA_Origin': m=A.Matrix();m.move(V(0,-11.1,1500-240.7))
    s.transformShape(m,True);return s
def xc(r,x0,x1,y=0,z=1500):return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
def cone(r0,r1,x0,x1,y,z):return Part.makeCone(r0,r1,x1-x0,V(x0,y,z),V(1,0,0))
def box(x0,x1,y0,y1,z0,z1):return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def poly(pts,d):
    p=[V(*q)for q in pts];return Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(*d))
def loft(a,b):
    """solid between two parallel polygons with the same number of corners"""
    w=[Part.makePolygon([V(*q)for q in l]+[V(*l[0])])for l in(a,b)];return Part.makeLoft(w,True,True)
def mir(s):return s.mirror(V(0,0,0),V(1,0,0))
def fuse(l):
    s=l[0].multiFuse(l[1:]) if len(l)>1 else l[0]
    try:s=s.removeSplitter()
    except Exception:pass
    return s
def solid(s):
    S=s.Solids;return S[0] if len(S)==1 else s
DEN=dict(alu_black=2.7,alu_natural=2.7,paint_white=2.68,steel=7.8,rubber=1.2,delrin_black=1.42,wire_red=2.7,brass=8.4,bronze=8.8,paint_graphite=7.85,gold_pin=8.9,copper_anod=2.7,alu_black_matte=2.7,cable_pur=2.0,braid_sleeve=1.8,chrome=7.8,magnet_nickel=7.5)
def put(n,s,frame,mat=None,like=None,note=None,mass=None,std=None,asm=None,both=False):
    if both:
        put(n+'_L',s,frame,mat,(like+'_L') if like and like+'_L' in P else like,note,mass,std,asm);put(n+'_R',mir(s),frame,mat,(like+'_R') if like and like+'_R' in P else like,note,mass,std,asm);return
    src=P.get(like or n) or {}
    mat=mat or src['mat']
    if mass is None:
        if n in P and P[n]['mass']:mass=P[n]['mass']*s.Volume/shp(n).Volume
        else:mass=s.Volume*1e-6*DEN[mat.split(',')[0]]
    ok=s.isValid();s.exportBrep(OUT+n+'.brep')
    META[n]=dict(frame=frame,mat=mat,like=like or (n if n in P else None),note=note if note is not None else src.get('note',''),mass=round(mass,5),std=std if std is not None else ('' if like else src.get('std','')),asm=asm or src.get('asm',''))
    print('put',n,'valid' if ok else 'INVALID',len(s.Solids),'kg',round(mass,3),[round(v,1)for v in(s.BoundBox.XMin,s.BoundBox.XMax,s.BoundBox.YMin,s.BoundBox.YMax,s.BoundBox.ZMin,s.BoundBox.ZMax)],flush=True)
def save(mod,remove=()):
    json.dump(dict(parts=META,remove=sorted(set(remove))),open(OUT+mod+'.json','w'),indent=1)
def rnd(s,r,f=lambda e:True):
    try:
        E=[e for e in s.Edges if f(e)];q=s.makeFillet(r,E);return q if q.isValid() and q.Volume>0 else s
    except Exception:return s
def lever(L=112,w=17,th=9,hub=13,hh=11,bore=5.5):
    """flat lever in the XY plane, hub on the origin (z 0..hh), pointing +x; returns (lever, grip)"""
    b=Part.makeCylinder(hub,hh).fuse(poly([(0,-w*.62,0),(L*.42,-w*.36,0),(L*.42,w*.36,0),(0,w*.62,0)],(0,0,th))).fuse(box(L*.35,L-w/2,-w*.36,w*.36,0,th)).fuse(Part.makeCylinder(w*.36,th,V(L-w/2,0,0)))
    g=box(L*.45,L-w/2,-w/2,w/2,-1.5,th+1.5).fuse(Part.makeCylinder(w/2,th+3,V(L-w/2,0,-1.5))).removeSplitter();g=rnd(g,2.5)
    b=b.cut(Part.makeCylinder(bore,40,V(0,0,-5))).removeSplitter();return b.cut(g),g
def M(o,zd,xd):
    z=V(*zd);z.normalize();x=V(*xd);x=x-z*x.dot(z);x.normalize();y=z.cross(x)
    return A.Matrix(x.x,y.x,z.x,o[0],x.y,y.y,z.y,o[1],x.z,y.z,z.z,o[2],0,0,0,1)
def at(s,m):s=s.copy();s.transformShape(m,True);return s
def sector(r,a0,a1,h):
    """angle range in degrees about +x, in XY plane, height h"""
    return Part.makeCylinder(r,h,V(),V(0,0,1),a1-a0).rotate(V(),V(0,0,1),a0) or None
def sect(r,a0,a1,h,z=0):
    c=Part.makeCylinder(r,h,V(0,0,z),V(0,0,1),a1-a0);c.rotate(V(),V(0,0,1),a0);return c
