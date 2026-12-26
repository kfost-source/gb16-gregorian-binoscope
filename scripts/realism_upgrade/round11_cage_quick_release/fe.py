import gmsh,sys,subprocess,os,numpy as np,math
case,load=sys.argv[1],sys.argv[2]; XA=235; d="fe_%s_%s"%(case,load); os.makedirs(d,exist_ok=True)
gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0); gmsh.option.setNumber("General.NumThreads",2); o=gmsh.model.occ
def cy(x,y,z0,z1,r): return (3,o.addCylinder(x,y,z0,0,0,z1-z0,r))
def ob(R,z0,z1):  # left half of the obround
    return o.fuse([cy(XA,0,z0,z1,R)],[(3,o.addBox(0,-R,z0,XA,2*R,z1-z0))])[0]
half=lambda s: o.intersect(s,[(3,o.addBox(0,-400,-10,700,800,1300))])[0]
shell=half(o.cut(ob(240,100,440),ob(237,99,441))[0]); plate=o.cut(half(ob(237,430,440)),[cy(XA,0,429,441,220.5)])[0]
import math as _m
VAR={"F":[(0,255),(_m.degrees(_m.atan2(255,-30)),_m.hypot(255,30)),(360-_m.degrees(_m.atan2(255,-30)),_m.hypot(255,30))],"A":[(0,255),(90,255),(270,255)],"B":[(0,255),(105,264),(255,264)],"C":[(0,255),(90,255),(270,255)],"D":[(0,255),(60,255),(120,264),(240,264),(300,255)]}
if case in VAR:
    TE=20 if case=="C" else 14; ZL=400 if case!="A" else 418
    fl=o.cut(o.fuse([cy(XA,0,440.5,452,236)],[cy(XA,0,452,474,228)])[0],[cy(XA,0,430,480,224)])[0]
    ears=[];pads=[];lugs=[]
    for a,r in VAR[case]:
        c,s_=math.cos(math.radians(a)),math.sin(math.radians(a)); b=(3,o.addBox(226,-24,440.5,r-226,48,TE)); o.rotate([b],0,0,0,0,0,1,math.radians(a)); o.translate([b],XA,0,0)
        x,y=XA+r*c,r*s_; ears+=[b,cy(x,y,440.5,440.5+TE,14)]; pads.append(cy(x,y,440,440.5,12))
        if a==0: lugs.append((3,o.addBox(465,-36,ZL,38.5,72,440-ZL)))
        elif 60<a<300 and a not in(60,300): lugs.append((3,o.addBox(x-23,235 if y>0 else -269,421,46,34,440-ZL)))
        else: q=(3,o.addBox(230,-28,ZL,38,56,440-ZL)); o.rotate([q],0,0,0,0,0,1,math.radians(a)); o.translate([q],XA,0,0); lugs.append(q)
    fl=o.cut(o.fuse(fl,ears)[0],[cy(XA,0,430,480,224)])[0]
    lug=o.cut(lugs,[(3,t[1]) for t in o.fuse([cy(XA,0,390,450,240)],[(3,o.addBox(-10,-240,390,XA+10,480,60))])[0]])[0]; al=shell+plate+fl+lug+pads
else:
    fl=o.cut(o.fuse([cy(XA,0,440,452,236)],[cy(XA,0,452,474,228)])[0],[cy(XA,0,430,480,224)])[0]; al=shell+plate+fl
fl_=o.cut(al,[(3,o.addBox(-10,-300,440.0,10.5,600,60))])[0]; al=o.fuse(fl_[:1],fl_[1:])[0]
tube=o.cut([cy(XA,0,440.6,968,224)],[cy(XA,0,440,969,220)])[0]
o.fragment(al,tube); o.removeAllDuplicates(); o.synchronize()
vols=gmsh.model.getEntities(3); T=[v[1] for v in vols if gmsh.model.getBoundingBox(*v)[5]>900]; A=[v[1] for v in vols if v[1] not in T]; assert len(T)==1,(vols)
gmsh.option.setNumber("Mesh.MeshSizeMax",24); gmsh.option.setNumber("Mesh.MeshSizeMin",3); gmsh.option.setNumber("Mesh.ElementOrder",2); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature",0); gmsh.option.setNumber("Mesh.Algorithm3D",10); gmsh.option.setNumber("Mesh.SecondOrderLinear",1)
f=gmsh.model.mesh.field; f.add("Box",1); [f.setNumber(1,k,v) for k,v in dict(VIn=8,VOut=24,XMin=-10,XMax=600,YMin=-300,YMax=300,ZMin=415,ZMax=476).items()]; f.setAsBackgroundMesh(1)
gmsh.model.mesh.generate(3); nt,xyz,_=gmsh.model.mesh.getNodes(); X=np.array(xyz).reshape(-1,3); id2=dict(zip(nt,range(len(nt))))
def el(vs):
    q=[]
    for v in vs:
        t,e,n=gmsh.model.mesh.getElements(3,v)
        for a,b,c in zip(t,e,n):
            if a==11: q.append((b,np.array(c).reshape(-1,10)[:,[0,1,2,3,4,5,6,7,9,8]]))
    return q
EA,ET=el(A),el(T); used=set(int(x) for q in EA+ET for x in q[1].ravel())
with open(d+"/m.inp","w") as F:
    F.write("*NODE,NSET=NALL\n"); [F.write("%d,%.6f,%.6f,%.6f\n"%(n,*X[id2[n]])) for n in sorted(used)]
    for nm,Q in(("EA",EA),("ET",ET)):
        F.write("*ELEMENT,TYPE=C3D10,ELSET=%s\n"%nm)
        for e,c in Q:
            for i,n in zip(e,c): F.write(",".join(map(str,[i,*n]))+"\n")
    def ns(nm,I): F.write("*NSET,NSET=%s\n"%nm); [F.write("%d,\n"%n) for n in I]
    U=np.array(sorted(used)); XU=X[[id2[n] for n in U]]
    fix=U[XU[:,2]<100.01]; sym=U[abs(XU[:,0])<1e-4]; end=U[XU[:,2]>967.99]; ns("FIX",fix); ns("SYM",sym); ns("END",end)
    F.write("*MATERIAL,NAME=AL\n*ELASTIC\n69000,.33\n*MATERIAL,NAME=CF\n*ELASTIC\n21000,.3\n*SOLID SECTION,ELSET=EA,MATERIAL=AL\n*SOLID SECTION,ELSET=ET,MATERIAL=CF\n*BOUNDARY\nFIX,1,3\n")
    F.write("SYM,1,1\n" if load=="y" else "SYM,2,3\n")
    F.write("*STEP\n*STATIC\n*CLOAD\nEND,%d,%.8f\n*NODE PRINT,NSET=END\nU\n*END STEP\n"%(2 if load=="y" else 1,-105.0/len(end)))
E_=dict(zip(end.tolist(),X[[id2[n] for n in end]])); gmsh.finalize()
os.environ["OMP_NUM_THREADS"]="4"; subprocess.run([r"C:/Programs/FreeCAD 26.3/bin/ccx.exe","-i","m"],cwd=d,stdout=open(d+"/log","w"))
R=[l.split() for l in open(d+"/m.dat") if len(l.split())==4 and l.split()[0].isdigit()]; u=np.array([[float(v) for v in r[1:]] for r in R]); p=np.array([E_[int(r[0])] for r in R]); k=1 if load=="y" else 0
c=np.polyfit(p[:,k],u[:,2],1)[0]; print(case,load,"nodes",len(used),"mean sag um",round(u[:,k].mean()*1000,2),"tilt arcsec",round(abs(c)*206265,2),"other axis um",round(u[:,1-k].mean()*1000,2))
