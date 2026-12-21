import re,json
from gbx import *
from gbx import IDX
P=IDX["parts"]; C={k:App.Matrix(*v) for k,v in IDX["containers"].items()}; OI=C["OTA_Origin"].inverse()
def T(n): s=Part.Shape(); s.importBrep(W+"/ext4/"+n+".brep"); s.transformShape(OI.multiply(C[P[n]["cont"]]),True); return s
mvn=lambda n:re.match(r"(Focuser_(Drawtube|Clamp)|Eyepiece_)",n) and not re.search("Text|Mark|Scale|Screw|Lens",n)
car=lambda n:re.match(r"(Focuser_|Eyepiece_|Carriage_|M6_|IPD_CarriagePlate)",n) and not re.search("Text|Mark|Scale|Lens",n)
print("slides:",[ (n,P[n]["cont"]) for n in P if re.match("Carriage_|IPD_CarriagePlate|M6_",n)][:14])
S={}
for n in P:
    if P[n]["cont"] in("OTA_Origin",) or P[n]["cont"].startswith(("GB16_OTA","IPD")):
        if n.startswith("LightPath"): continue
        b=T(n)
        if b.BoundBox.ZMin<-60 and b.BoundBox.YMax>-150: S[n]=b
print(len(S)); ex=lambda n:S[n].BoundBox
mL=[n for n in S if mvn(n) and n.endswith("_L")]; cx={s:(ex("Focuser_Ring_"+s).XMin+ex("Focuser_Ring_"+s).XMax)/2 for s in "LR"}; print("eye axes x",cx,"IPD",abs(cx["L"]-cx["R"]))
def chk(A,Bn,dz,dx,lab):
    out=[]
    for n in A:
        a=S[n].translated(V(dx,0,dz)); 
        for k in Bn:
            if k==n or not a.BoundBox.intersect(S[k].BoundBox): continue
            v=a.common(S[k]).Volume; v0=S[n].common(S[k]).Volume if S[n].BoundBox.intersect(S[k].BoundBox) else 0
            if v>.5 and v>v0+.5: out.append((n,k,round(v,1),round(v0,1)))
    print(lab,out or "free",flush=True)
axd=None
f=S["Focuser_Drawtube_L"].Faces; 
c=max((q for q in f if q.Surface.TypeId=="Part::GeomCylinder"),key=lambda q:q.Area).Surface.Axis; b0=S["Eyepiece_EyeCup_L"].BoundBox.Center-S["Focuser_Base_L"].BoundBox.Center
c=c if c.dot(b0)>0 else c*-1; print("axis out",c)
for sd in "LR":
    A=[n for n in S if n.endswith("_"+sd) and (mvn(n) or re.match("Eyepiece_|Focuser_Clamp",n)) and not re.search("Text",n)]; B=[n for n in S if n not in A and not re.search("Text",n)]
    for tr in(-10,-5,5,10.5):
        out=[]
        for n in A:
            a=S[n].translated(c*tr)
            for k in B:
                if a.BoundBox.intersect(S[k].BoundBox):
                    v=a.common(S[k]).Volume
                    if v>.5: out.append((n,k,round(v,1)))
        print(sd,"travel",tr,out or "free",flush=True)
