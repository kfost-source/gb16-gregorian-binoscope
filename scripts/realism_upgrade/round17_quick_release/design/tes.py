import FreeCAD as A,Part,MeshPart,json,os,numpy as np,math
P=json.load(open('/root/w/parts.json'));k,K=map(int,os.environ['S'].split('/'))
for i,n in enumerate(sorted(P)):
    if i%K!=k:continue
    s=Part.Shape();s.importBrep('/root/w/brep/'+n+'.brep');m=A.Matrix(*P[n]['g'])
    if P[n]['cont']=='OTA_Origin': m=A.Matrix();m.move(A.Vector(0,-11.1,1500-240.7))
    try:
        d=s.BoundBox.DiagonalLength;q=MeshPart.meshFromShape(Shape=s,LinearDeflection=min(.3,max(.02,d*.001)),AngularDeflection=math.radians(18),Relative=False)
        a=np.array(m.A).reshape(4,4);p,f=q.Topology;v=np.array([(x.x,x.y,x.z,1)for x in p])@a.T
        np.savez('/root/w/tes/'+n+'.npz',v=v[:,:3].astype('f4'),t=np.array(f,'i4'))
    except Exception as e:print('FAIL',n,e)
