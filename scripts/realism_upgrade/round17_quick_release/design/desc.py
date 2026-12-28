import FreeCAD as A,Part,json,os,re
P=json.load(open('/root/w/parts.json'))
for n in os.environ['N'].split(','):
    s=Part.Shape();s.importBrep('/root/w/brep/'+n+'.brep');p=P[n];m=A.Matrix(*p['g'])
    if p['cont']=='OTA_Origin': m=A.Matrix();m.move(A.Vector(0,-11.1,1500-240.7))
    s.transformShape(m,True);print('==',n,len(s.Faces),s.isValid(),round(s.Volume),p['note'][:300])
    Q=eval(os.environ.get('Q','(-1e9,1e9)*3'))
    for q in s.Faces:
        b=q.BoundBox
        if not(b.XMax>=Q[0] and b.XMin<=Q[1] and b.YMax>=Q[2] and b.YMin<=Q[3] and b.ZMax>=Q[4] and b.ZMin<=Q[5]):continue
        S=q.Surface;t=type(S).__name__
        if q.Area<float(os.environ.get('A','60')):continue
        print(t[:6],('r%.1f ax%s'%(S.Radius,[round(x,2)for x in S.Axis]) if t=='Cylinder' else [round(x,2)for x in S.Axis] if t=='Plane' else ''),[round(x,1)for x in(b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax)],round(q.Area))
