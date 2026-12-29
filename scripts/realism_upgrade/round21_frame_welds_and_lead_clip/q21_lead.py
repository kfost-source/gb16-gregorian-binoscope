"""Round 21, tube lead: a second clip in the mouth of the left spindle, and the lead brought onto the axis in front of it. Adds to mods/r21. Frame of OTA_Origin; the altitude axis lies at y 11.1, z 240.7."""
import FreeCAD as A,Part,json,math,numpy as np,MeshPart
V=A.Vector;D='/root/w/r16/mods/r21/';Y,Z=11.1,240.7;J=json.load(open(D+'meta.json'));P=J['parts'];d=A.openDocument('/root/w/out7/GB16_Binocular_Telescope.FCStd')
def put(n,s,grp,like,**pr):
    s.exportBrep(D+n+'.brep');q=MeshPart.meshFromShape(Shape=s,LinearDeflection=.08,AngularDeflection=math.radians(10),Relative=False);p,t=q.Topology
    np.savez(D+n+'.npz',v=np.array([(x.x,x.y,x.z)for x in p],'f4'),t=np.array(t,'i4'));P[n]=dict(cont=grp,group=grp,props=pr,like=like,new=d.getObject(n) is None)
    b=s.BoundBox;print('put',n,s.isValid(),len(s.Solids),round(s.Volume,1),pr['Mass_kg'],[round(z,1)for z in(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)])
o=d.Cbl_Tube_Twist;c=o.Shape;print('OTA',d.OTA_Origin.Placement,o.Note)
def ctr(s,n,k):
    w=s.slice(n,k);f=[Part.Face(q)for q in w];f=max(f,key=lambda q:q.Area);return f.CenterOfMass,f.Area
# direction of the way in, from the section at x = 512
q=ctr(c,V(1,0,0),511.5)[0];u=V(0,q.y-Y,q.z-Z).normalize();ax=V(0,Y,Z)
k=ax.dot(u)+24;c0,a0=ctr(c,u,k);c1,_=ctr(c,u,k+3);t=(c0-c1).normalize();print('start',c0-ax,'dir',t,'area',a0)
half=Part.makeBox(300,300,300,V(-150,-150,0));half.Placement=A.Placement(c0,A.Rotation(V(0,0,1),t));old=c.cut(half);old=max(old.Solids,key=lambda s:s.Volume)
R=10;x1=521.;pts=c0;L=(c0-ax).dot(u)
A1=V(x1-R,0,0)+ax+u*(R);e=u*-1
side=A1+u*6
bs=Part.BSplineCurve();bs.interpolate(Points=[c0,(c0+side)*.5,side],InitialTangent=t*8,FinalTangent=e*8)
arc=Part.Arc(A1,V(x1-R,0,0)+ax+(u*(R)-0*u)+V(R*math.sin(math.pi/4),0,0)-u*(R*(math.sin(math.pi/4)))+V(0,0,0) if False else V(x1-R*math.cos(math.pi/4)+0,0,0)+ax+u*(R*(1-math.sin(math.pi/4))),V(x1,0,0)+ax)
W=Part.Wire([bs.toShape(),Part.makeLine(side,A1),arc.toShape(),Part.makeLine(V(x1,0,0)+ax,V(619,0,0)+ax)])
sw=W.makePipeShell([Part.Wire(Part.makeCircle(2.9,c0,t))],True,False,2);sw=Part.Solid(sw) if sw.ShapeType!='Solid' else sw
new=old.fuse(sw).removeSplitter();new=max(new.Solids,key=lambda s:s.Volume)
print('lead',round(c.Volume),round(new.Volume),len(new.Solids),new.isValid())
put('Cbl_Tube_Twist',new,'OTA_Origin','Cbl_Tube_Twist',Mass_kg=round(o.Mass_kg*new.Volume/c.Volume,5),Material=o.Material,Assembly=o.Assembly,Note='tube lead on the fork side of the connector: 26 single 24 AWG ETFE wires (two of them carry 24 V to the camera computer) as a loose twisted bundle through the hollow spindle; it takes the turn of the telescope (100 deg) over the 84 mm between the clip in the spindle and the clip in the cover. A loose plastic sleeve between the clips; the metal screen ends at the clip in the cover. Clamp the wires untwisted with the tube at 45 deg, with 2 to 3 mm of slack, and do not tie them between the clips')
cy=lambda r,a,b:Part.makeCylinder(r,b-a,V(a,0,0)+ax,V(1,0,0))
k=cy(19,521.5,528.);k=k.makeChamfer(.5,[e for e in k.Edges if len(e.Vertexes)==1 and abs(e.Curve.Radius-19)<.01] if True else [])
k=k.cut(cy(2.9,520,531)).cut(Part.makeCone(5.4,2.9,2.5,V(521.5,0,0)+ax,V(1,0,0)))
s=Part.makeBox(12,19.5,1.5,V(520,0,-.75));s.Placement=A.Placement(ax,A.Rotation(V(1,0,0),90))
k=k.cut(s);k=max(k.Solids,key=lambda s:s.Volume)
put('Alt_TwistClip_Inner',k,'OTA_Origin','Alt_QD_Plate',Mass_kg=round(k.Volume*1.14e-6,5),Material='delrin_black',Assembly='Alt_Encoder',Note='holds the tube lead at the cradle end and turns with the cradle, so that the twist does not reach the crimps and the rear seal of the connector; the wires go in one by one through the slot, and pressing it into the spindle closes it on the lead',StandardPart='Split bush PA6, 38 / 5.8 mm x 6.5 mm, slot 1.5 mm, with a cone on the connector side, pressed into the 38 mm bore of the left spindle (machined)')
o=d.Alt_TwistClip;nt=o.Note;a='grommet in the trunnion flange to this clip = 125.5 mm is a controlled dimension on the drawing (twist rate at the stops follows from it, R7.3): unchanged by the new connector.';assert a in nt,nt
put('Alt_TwistClip',o.Shape.copy(),'AZ_Axis','Alt_TwistClip',Mass_kg=o.Mass_kg,Material=o.Material,Assembly=o.Assembly,Note=nt.replace(a,'the 84 mm from the clip in the spindle to this one take the twist (100 deg).')+'; the metal screen of the lead ends here',StandardPart=o.StandardPart)
json.dump(J,open(D+'meta.json','w'),indent=1)
B=new.BoundBox;kb=k.BoundBox
for q in ():
    if q.TypeId!='Part::Feature' or q.Name in('Cbl_Tube_Twist',):continue
    g=q.getParentGeoFeatureGroup()
    if g is None:continue
    s=q.Shape
    if g.Name=='AZ_Axis':s=s.copy();s.translate(V(0,11.1,240.7-1500))
    elif g.Name!='OTA_Origin':continue
    b=s.BoundBox
    if b.intersect(B):
        v=s.common(new).Volume;w=s.common(k).Volume if b.intersect(kb) else 0;v0=s.common(c).Volume
        if max(v,w)>.02:print('OVERLAP',q.Name,'lead',round(v,2),'(before',round(v0,2),') clip',round(w,2))
print('clip/lead',round(k.common(new).Volume,2),'lead to shaft',round(new.distToShape(d.Trunnion_Shaft_L.Shape)[0],2))
