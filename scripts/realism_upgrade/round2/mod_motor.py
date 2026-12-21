"""NEMA 23 stepper motors modelled as real ones: cast end bells, laminated stator, tie screws, shaft, rating plate, lead outlet."""
from r2lib import *
M=Module("motor")
# local frame: z = shaft direction, z=0 the flange's mounting face, body to z=-113
S=56.4
def sq(w,r,z0,h): return Part.Face(rounded_rect_wire(w,w,r,z0)).extrude(V(0,0,h))
HC=23.57
def oct_(w,c,z0,h):
    a=w/2; p=[(a,-a+c),(a,a-c),(a-c,a),(-a+c,a),(-a,a-c),(-a,-a+c),(-a+c,-a),(a-c,-a)]
    return poly_face(p,z0).extrude(V(0,0,h))
fl=sq(57.2,4.0,-5,5); fl=try_fillet(fl,0.8,edges_at(fl,-5),"flange")
bell=sq(56.0,4.5,-23,18.01)
bell=bell.cut([Part.makeCylinder(6.5,16,V(sx*HC,sy*HC,-21),V(0,0,1)) for sx in(-1,1) for sy in(-1,1)])
for sx in(-1,1):
    for sy in(-1,1):   # clear the corner completely behind the flange, as the casting does
        bell=bell.cut(Part.makeBox(7,7,16,V(sx*HC-(0 if sx>0 else 7),sy*HC-(0 if sy>0 else 7),-21)))
front=fuse([fl,bell,cyl(19.05,1.6)])
front=front.cut([Part.makeCylinder(2.75,8,V(sx*HC,sy*HC,-6),V(0,0,1)) for sx in(-1,1) for sy in(-1,1)]+[cyl(5.2,30,-25)])
front=front.cut(revolve([(9.5,0.7),(12.5,0.7),(12.5,2),(9.5,2)]))
# laminated stator: 0.5 mm sheets drawn as 1 mm ribs
slabs=[oct_(S,5.2,-95,72)]
groove=[]
core=oct_(S-0.55,5.05,-95.5,73)
ring=oct_(S+4,5,-95,72).cut(core)
g=[]
for k in range(48):
    z=-94.2+k*1.5
    g.append(oct_(S+4,5,z,0.5).cut(oct_(S-0.55,5.05,z-0.1,0.7)))
stator=slabs[0].cut(g+[cyl(4.1,80,-98)])
# four weld seams / rivet flutes down the middle of the sides are left plain; a parting groove either end comes from the bells
rear=sq(56.0,4.5,-113,18)
rear=try_fillet(rear,2.2,edges_at(rear,-113),"rear")
rear=rear.cut([Part.makeCylinder(4.2,3.4,V(sx*21.6,sy*21.6,-113.1),V(0,0,1)) for sx in(-1,1) for sy in(-1,1)])
rear=rear.cut([Part.makeCylinder(1.7,15,V(sx*21.6,sy*21.6,-110),V(0,0,1)) for sx in(-1,1) for sy in(-1,1)])
rear=rear.cut(revolve([(0,-113.1),(11.2,-113.1),(10.4,-111.6),(0,-111.6)]))
rear=rear.cut(revolve([(15.0,-113.1),(16.2,-113.1),(16.2,-112.4),(15.0,-112.4)]))
rear=rear.cut(cyl(4.1,30,-111.05))
capd=revolve([(0,-111.6),(7.8,-111.6),(7.8,-112.2),(7.2,-112.6),(0,-112.6)])
tie=[]
for sx in(-1,1):
    for sy in(-1,1):
        h=Part.makeCylinder(3.5,2.6,V(sx*21.6,sy*21.6,-112.3),V(0,0,1)); h=h.makeFillet(0.7,edges_at(h,-112.3))
        h=h.fuse(Part.makeCylinder(1.65,14,V(sx*21.6,sy*21.6,-109.8),V(0,0,1)))
        x=[Part.makeBox(4.0,0.8,1.3,V(-2,-0.4,0)),Part.makeBox(0.8,4.0,1.3,V(-0.4,-2,0))]
        for b in x: b.translate(V(sx*21.6,sy*21.6,-112.4))
        tie.append(h.cut(x).removeSplitter())
shaft=cyl(4.0,133.0,-111.0); shaft=shaft.makeChamfer(0.4,edges_at(shaft,22.0))
label_lines=[("STEPPER MOTOR",3.6,-24,7.6,"l",FONT),("NEMA 23   2-phase   1.8\u00b0/step",2.45,-24,2.6,"l",FONT),("3.0 N\u00b7m   4.2 A   0.8 \u03a9   3.6 mH",2.45,-24,-1.4,"l",FONT),("57 \u00d7 57 \u00d7 113 mm   1.8 kg",2.45,-24,-5.4,"l",FONT)]
plate,ink=sticker(54,25,1.6,label_lines,0.2)
def motor(pre,o,zdir,lead_dir,lead_off,cable_r,lab_n,lab_x):
    """lead_dir: outward normal of the side with the lead; lead_off: offset along lab-free tangent (vector)"""
    z=V(zdir); z.normalize(); y=V(lead_dir); y.normalize(); x=y.cross(z)
    Mx=mat_axes(o,x,y,z)
    inv=App.Matrix(Mx).inverse(); lo=inv.multVec(V(*o)+V(*lead_off)); lx=lo.x
    # lead outlet in the rear bell: a moulded boss with the lead's bush
    zc=-106.0
    hole=Part.makeCylinder(cable_r+2.6,14,V(lx,15,zc),V(0,1,0))
    r2=rear.cut(hole)
    g=Part.makeCylinder(cable_r+2.5,13,V(lx,15.5,zc),V(0,1,0)); 
    g=g.fuse(Part.makeCone(cable_r+3.6,cable_r+2.2,2.6,V(lx,28.0,zc),V(0,1,0)))
    g=g.cut(Part.makeCylinder(cable_r+0.05,30,V(lx,10,zc),V(0,1,0))).removeSplitter()
    P=lambda s:place(s,Mx)
    base=pre+"_Motor"; mm=1.8
    M.put(base,P(front),mat="alu_natural",note="NEMA 23 two-phase stepper, 1.8 deg, 3.0 N.m, 4.2 A, 57 x 57 x 113 mm (23HS45 class): die-cast front end bell with 38.1 mm pilot; the other Motor_ parts are the same bought unit",mass=0.16)
    M.put(base+"_Stator",P(stator),like=base,mat="alu_black_matte",note="laminated stator stack, black",mass=1.30,lin=0.15)
    M.put(base+"_RearBell",P(r2.fuse(capd).removeSplitter()),like=base,mat="alu_natural",note="die-cast rear end bell with bearing cap",mass=0.15)
    M.put(base+"_TieScrews",P(Part.makeCompound(tie)),like=base,mat="steel",note="four M4 through screws that clamp the end bells on the stator",mass=0.04)
    M.put(base+"_Shaft",P(shaft),like=base,mat="steel",note="8 mm shaft, runs through the motor",mass=0.12)
    M.put(base+"_LeadBush",P(g),like=base,mat="delrin_black",note="lead outlet: strain-relief bush in the rear end bell",mass=0.03)
    n=V(lab_n); n.normalize(); lx_=V(lab_x); lx_.normalize(); ly=n.cross(lx_)
    c=V(*o)+z*(-59.0)+n*(S/2)
    ML=mat_axes(c,lx_,ly,n)
    M.put(base+"_RatingLabel",place(plate,ML),like=base,mat="label_silver",note="rating plate",mass=0.0)
    M.put(base+"_RatingText",place(ink,ML),like=base,mat="label_ink",note="rating plate print",mass=0.0,lin=0.02)
f=shp("Alt_Drive_Motor"); q=max((k for k in f.Faces if type(k.Surface).__name__=="Cylinder" and abs(k.Surface.Radius-4)<1e-6),key=lambda k:k.Area)
zd=V(q.Surface.Axis); zd=zd if zd.y<0 else zd*-1
fc=max((k for k in f.Faces if type(k.Surface).__name__=="Plane" and k.normalAt(0,0).dot(zd)>0.999),key=lambda k:k.Area)
o=V(-607.0,q.Surface.Center.y,q.Surface.Center.z); o=o+zd*((fc.CenterOfMass-o).dot(zd))
ld=V(1,0,0).cross(zd); ld=ld if ld.z<0 else ld*-1
print("alt motor o",o,"axis",zd,"lead dir",ld)
motor("Alt_Drive",tuple(o),zd,ld,(6,0,0),3.5,(-1,0,0),zd)
aq=max((k for k in shp("Az_Drive_Motor").Faces if type(k.Surface).__name__=="Cylinder" and abs(k.Surface.Radius-4)<1e-6),key=lambda k:k.Area).Surface.Center
motor("Az_Drive",(40.0,aq.y,aq.z),(1,0,0),(0,-1,0),(0,0,-10),3.0,(0,0,1),(1,0,0))
M.save()
