"""Altitude drive plate held by 9 screws (as drawn) or 7 (without the two in the bearing cap). CalculiX, linear, mm N MPa.
Screws: seat under the head held in X, wall of the clearance hole held in Y Z.  Back face against the arm is NOT used as support (on the safe side).
usage: plate_fe.py 9|7 plate.step"""
import gmsh,sys,subprocess,os,numpy as np
N=int(sys.argv[1]); name="p%d"%N; os.makedirs(name,exist_ok=True)
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); gmsh.model.occ.importShapes(sys.argv[2]); gmsh.model.occ.synchronize()
bb=gmsh.model.getBoundingBox(-1,-1); assert abs(bb[3]-bb[0]-10)<.1,bb; X0=-577.0
for k,v in {"MeshSizeMax":5,"MeshSizeMin":1,"ElementOrder":2,"SecondOrderLinear":1,"MeshSizeFromCurvature":14}.items(): gmsh.option.setNumber("Mesh."+k,v)
gmsh.model.mesh.generate(3); nt,xyz,_=gmsh.model.mesh.getNodes(); P=np.array(xyz).reshape(-1,3); I=dict(zip(nt.tolist(),range(len(nt)))); T=np.array(nt)
el=[]
for t,e,n in zip(*gmsh.model.mesh.getElements(3)):
    if t==11: el+=list(zip(e.tolist(),np.array(n).reshape(-1,10)[:,[0,1,2,3,4,5,6,7,9,8]].tolist()))
gmsh.finalize()
r=lambda c:np.hypot(P[:,1]-c[0],P[:,2]-c[1])
M5=[(-48.5,28),(48.5,28),(48.5,-28),(0,-56),(-48.5,-28)]; M6=[(-28.35,-159.05),(-130.22,-95.62),(-57.42,-205.74),(-159.29,-142.31)]
if N==7: M5=M5[2:]
fx=np.zeros(len(P),bool); 
for c in M5: fx|=(r(c)<5.02)&(P[:,0]<-567.01)&(P[:,0]>=-571.52)
for c in M6: fx|=(r(c)<6.8)&(P[:,0]>-576.9)
blk=np.zeros(len(P),bool)
for c in[(-43.73,-119.43),(-94.67,-87.72),(-147.45,-164.93)]: blk|=(r(c)<7)&(P[:,0]<X0+.01)
tip=[(P[:,2]>78)&(P[:,1]*s>0)&(P[:,0]<X0+.01) for s in(-1,1)]
D=np.array([.849,-.528]); Q=np.array([-.528,-.849])   # along the worm, away from the axis
mesh=np.array([-604.0,*(Q*84.0)])
def cl(sel,F,at):                       # force F at point at, spread over the selected nodes with the right moment
    J=np.where(sel)[0]; p=P[J]; c=p.mean(0); R=p-c; m=np.cross(at-c,F); A=sum(np.dot(q,q)*np.eye(3)-np.outer(q,q) for q in R); w=np.linalg.solve(A,m)
    return [(T[j],F/len(J)+np.cross(w,q)) for j,q in zip(J,R)]
ft=35000/84.0; L=[]
for s in(1,-1): L.append(("worm %+d"%s,cl(blk,np.array([0.35*ft*s,*(s*ft*D+.37*ft*Q)]),mesh)))
for k in(0,1): L.append(("200 N pull on prong %d"%k,cl(tip[k],np.array([-200.,0,0]),P[tip[k]].mean(0))))
L.append(("60 kg on the motor cover, 200 mm down",cl(blk,np.array([0,0,-600.]),np.array([-620.,-100,-130]))))
with open(name+"/m.inp","w") as w:
    w.write("*NODE,NSET=NALL\n"+"".join("%d,%.6f,%.6f,%.6f\n"%(a,*p) for a,p in zip(T,P))+"*ELEMENT,TYPE=C3D10,ELSET=E\n"+"".join(",".join(map(str,[e]+c))+"\n" for e,c in el))
    for k,s in(("FX",fx),("BL",blk),("T0",tip[0]),("T1",tip[1])): w.write("*NSET,NSET=%s\n"%k+"".join("%d,\n"%n for n in T[s]))
    w.write("*MATERIAL,NAME=A\n*ELASTIC\n69000,.33\n*SOLID SECTION,ELSET=E,MATERIAL=A\n*BOUNDARY\nFX,1,3\n")
    for n,q in L:
        w.write("*STEP\n*STATIC\n*CLOAD,OP=NEW\n"+"".join("%d,%d,%.6g\n"%(a,i+1,f[i]) for a,f in q for i in range(3)))
        w.write("".join("*NODE PRINT,NSET=%s\nU\n"%k for k in("BL","T0","T1"))+"*EL PRINT,ELSET=E\nS\n*END STEP\n")
os.environ["OMP_NUM_THREADS"]="4"; subprocess.run([r"C:/Programs/FreeCAD 26.3/bin/ccx.exe","-i","m"],cwd=name,stdout=open(name+"/log","w"))
R={};t=sec=None
for l in open(name+"/m.dat"):
    q=l.split()
    if "time" in l: t=float(q[-1]); sec="S" if "stress" in l else [k for k in("BL","T0","T1") if k in l.split()][0]; continue
    if q and t: R.setdefault((round(t),sec),[]).append([float(v) for v in q])
print(name,"nodes",len(P),"fixed",fx.sum(),"tips",tip[0].sum(),tip[1].sum())
for i,(n,_) in enumerate(L):
    g=lambda k:np.array(R[(i+1,k)]); s=g("S")[:,2:8]; vm=np.sqrt(.5*((s[:,0]-s[:,1])**2+(s[:,1]-s[:,2])**2+(s[:,2]-s[:,0])**2)+3*(s[:,3:]**2).sum(1))
    print("%-38s block moves %.4f mm, prong tips %.4f %.4f mm, 99.9%% stress %.0f MPa"%(n,np.linalg.norm(g("BL")[:,1:4],axis=1).max(),np.linalg.norm(g("T0")[:,1:4],axis=1).max(),np.linalg.norm(g("T1")[:,1:4],axis=1).max(),np.quantile(vm,.999)))
