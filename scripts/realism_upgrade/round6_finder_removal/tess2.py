import Part, numpy as np, math, MeshPart
W="C:/GB16/work/w7/"
for n,lin in (("Cbl_Tube_Trunk",0.05),("Housing_Bulkhead",0.2)):
    s=Part.Shape(); s.read(W+"brep/final_"+n+".brep")
    m=MeshPart.meshFromShape(Shape=s,LinearDeflection=lin,AngularDeflection=math.radians(10),Relative=False); p,f=m.Topology
    np.savez(W+n+".npz",v=np.array([(q.x,q.y,q.z) for q in p]),t=np.array(f,dtype=np.int32)); print("tess",n,len(f))
