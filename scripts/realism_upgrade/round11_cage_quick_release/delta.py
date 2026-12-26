from gbx import *
m={"parts":{},"remove":[]}
for q in("cage","cam"):
    j=json.load(open("mods/%s/meta.json"%q)); [j["parts"][k].update(mod=q) for k in j["parts"]]; m["parts"].update(j["parts"]); m["remove"]+=j["remove"]
D=[0,V(),0.0]; tab={}; inst=0
EX=("Alt_Drive","Alt_Encoder")
def acc(sgn,s,w,asm,n):
    if not s.Solids or not w: return
    vv=sum(x.Volume for x in s.Solids); c=sum((x.CenterOfMass*x.Volume for x in s.Solids),V())*(1/vv); D[0]+=sgn*w; D[1]+=c*(sgn*w)
    k=tab.setdefault(n.rstrip("0123456789_LR") ,[0,0,0]); k[0]+=sgn*w; k[1]+=sgn*w*(c.y-11.1); k[2]+=sgn*w*(c.z-240.7)
for n,d in m["parts"].items():
    old=IDX["parts"].get(n)
    dm=(d["props"].get("Mass_kg") or 0)-((old or {}).get("props",{}).get("Mass_kg") or 0); inst+=dm
    if d["cont"]!="OTA_Origin": continue
    s=Part.Shape(); s.importBrep("mods/"+d["mod"]+"/"+n+".brep"); acc(1,s,d["props"].get("Mass_kg") or 0,"",n)
    if old: acc(-1,shp(n),old["props"].get("Mass_kg") or 0,"",n)
for n in m["remove"]: acc(-1,shp(n),IDX["parts"][n]["props"]["Mass_kg"],"",n); inst-=IDX["parts"][n]["props"]["Mass_kg"]
m0=93.88; S=V(0,-.08*m0,-.15*m0)+D[1]-V(0,11.1,240.7)*D[0]; print("DELTA tube kg",round(D[0],3),"all",round(inst,3),"moments y,z kg.mm",round(S.y,1),round(S.z,1),"Nm",round(9.81e-3*math.hypot(S.y,S.z),3))
for k,v in [] and sorted(tab.items(),key=lambda q:-abs(q[1][2])): print("   ",k,[round(x,3 if i==0 else 1) for i,x in enumerate(v)])
