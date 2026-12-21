"""balance of the tube about the altitude axis: every part that carries a mass, new model against the model before the rear cover (2nd round base)"""
import json,os,sys
from gbx import *
A=json.load(open(W+"/../w2/ext/index.json"))["parts"]; Bx=json.load(open(W+"/%s/index.json"%os.environ["GB_EXT"])); B=Bx["parts"]; C=Bx["containers"]
I=App.Matrix(*C["OTA_Origin"]).inverse(); OT=[c for c in C if c not in("GB16_Mount","AZ_Axis","Observing_Chair","Power_Station")]
def com(d,n,cont):
    s=Part.Shape(); s.importBrep(d+"/"+n+".brep"); v=sum(q.Volume for q in s.Solids) or 1; c=sum((q.CenterOfMass*(q.Volume/v) for q in s.Solids),V()); return I.multiply(App.Matrix(*C[cont])).multVec(c)
z=y=m=0; rows=[]
for n in set(A)|set(B):
    a,b=A.get(n),B.get(n); 
    if (a or b)["cont"] not in OT: continue
    ma=float(a["props"].get("Mass_kg") or 0) if a else 0; mb=float(b["props"].get("Mass_kg") or 0) if b else 0
    if ma==0 and mb==0: continue
    if a and b and abs(ma-mb)<1e-9 and all(abs(p-q)<.01 for p,q in zip(a["bb"],b["bb"])): continue
    dz=dy=0
    if ma: c=com(W+"/../w2/ext",n,a["cont"]); dz-=ma*(c.z-240.7)/1e3; dy-=ma*(c.y-15.4)/1e3
    if mb: c=com(W+"/"+os.environ["GB_EXT"],n,b["cont"]); dz+=mb*(c.z-240.7)/1e3; dy+=mb*(c.y-15.4)/1e3
    z+=dz;y+=dy;m+=mb-ma; rows.append((dz,n,round(mb-ma,4),round(dy,4)))
print("change since before round 2: mass %.3f kg, dz %.4f kg.m, dy %.4f kg.m = %.2f N.m"%(m,z,y,9.81*math.hypot(z,y)))
for r in sorted(rows,key=lambda r:-abs(r[0]))[:14]: print("  ",r)
