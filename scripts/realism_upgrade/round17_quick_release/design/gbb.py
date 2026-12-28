# global bounding boxes from breps (tube upright? tube parts given in their own OTA frame moved to global at rot 0)
import FreeCAD as A,Part,json,sys
P=json.load(open('/root/w/parts.json'));O={}
print({(p['cont'],tuple(round(v,3) for v in p['g'])) for p in P.values()})
for n,p in P.items():
    s=Part.Shape();s.importBrep('/root/w/brep/'+n+'.brep')
    m=A.Matrix(*p['g'])
    if p['cont'] in('OTA_Origin','OTA'): m=A.Matrix();m.move(A.Vector(0,-11.1,1500-240.7))
    s=Part.Shape();s.importBrep('/root/w/brep/'+n+'.brep');B=s.BoundBox;b=B.transformed(m) if B.isValid() else None
    if not b: print('empty',n);continue
    try:c=s.CenterOfGravity if s.Solids else b.Center
    except Exception:c=s.BoundBox.Center
    c=m.multVec(c)
    O[n]=dict(bb=[round(v,2)for v in(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)],c=[c.x,c.y,c.z],vol=s.Volume)
json.dump(O,open('/root/w/gbb.json','w'))
