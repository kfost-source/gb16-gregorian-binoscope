# centre lines of swept cables (global/world, OTA upright) by section centroids of B-spline faces
import FreeCAD as A,Part,json,numpy as np
P=json.load(open('/root/w/parts.json'));R={}
for n in P:
    if not n.startswith('Cbl_') or n[:9]=='Cbl_Mains' : continue
    if not any(k in n for k in('Alt','Tube_','Lock','Anvil','Mains','PowerInlet','Loop')):continue
    s=Part.Shape();s.importBrep('/root/w/brep/'+n+'.brep');m=A.Matrix(*P[n]['g'])
    if P[n]['cont']=='OTA_Origin': m=A.Matrix();m.move(A.Vector(0,-11.1,1500-240.7))
    s.transformShape(m,True);L=[]
    for f in s.Faces:
        if type(f.Surface).__name__!='BSplineSurface' or f.Area<300:continue
        a,b,c,e=f.ParameterRange;q=[]
        for i in range(61):
            ps=[f.valueAt(a+(b-a)*i/60,c+(e-c)*j/8) for j in range(8)];q.append([round(sum(getattr(p,k) for p in ps)/8,1) for k in 'xyz'])
        L.append(q)
    R[n]=L;print(n,len(L),[(l[0],l[15],l[30],l[45],l[-1]) for l in L])
json.dump(R,open('/root/w/cl.json','w'))
