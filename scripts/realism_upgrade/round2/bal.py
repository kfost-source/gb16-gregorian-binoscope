from gbx import *
import json
B=IDX["parts"]; dz=dy=dm=0; rows=[]
def com(s):
    v=sum(q.Volume for q in s.Solids); return sum((q.CenterOfMass*(q.Volume/v) for q in s.Solids),V())
for md in ("tmd","cover","qd"):
    for n,p in json.load(open(W+"/mods/%s/meta.json"%md))["parts"].items():
        if p["cont"]!="OTA_Origin" or n in("Front_Bridge","Housing_Bulkhead"): continue
        s=Part.Shape(); s.importBrep(W+"/mods/%s/%s.brep"%(md,n)); m=float(p["props"].get("Mass_kg") or 0); c=com(s); a=m*(c.z-240.7)/1e3; b=m*(c.y-15.4)/1e3; mm=m
        if n in B: m0=float(B[n]["props"].get("Mass_kg") or 0); c=com(shp(n)); a-=m0*(c.z-240.7)/1e3; b-=m0*(c.y-15.4)/1e3; mm-=m0
        dz+=a; dy+=b; dm+=mm; rows.append((a,n,mm))
print("sum kg.m",round(dz,3),round(dy,3),"N.m",round(dz*9.81,2),"kg",round(dm,2),sorted(rows)[:4], "cover system kg",round(sum(m for a,n,m in rows if "Cover" in n),2))
# lift handles against the inlays through the swing (radius test in the altitude frame)
