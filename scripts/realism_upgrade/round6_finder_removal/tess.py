import sys; sys.path.insert(0,"C:/GB16/work/w3")
import Part, numpy as np, math, MeshPart
s=Part.Shape(); s.read("C:/GB16/work/w7/brep/final_Housing_Shell.brep")
m=MeshPart.meshFromShape(Shape=s,LinearDeflection=0.2,AngularDeflection=math.radians(10),Relative=False); p,f=m.Topology
np.savez("C:/GB16/work/w7/Housing_Shell.npz",v=np.array([(q.x,q.y,q.z) for q in p]),t=np.array(f,dtype=np.int32))
print("tess",len(p),len(f))
