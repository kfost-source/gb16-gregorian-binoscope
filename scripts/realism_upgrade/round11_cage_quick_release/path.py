# taking the cage off: every part in front of the joint, clamp bolts turned a quarter and pulled back, moved up then forward; against everything that stays
from gbx import *
N={};rem=[]
for q in("cage","cam"):
    j=json.load(open("mods/%s/meta.json"%q)); rem+=j["remove"]
    for a,d in j["parts"].items():
        if d["cont"]=="OTA_Origin": s=Part.Shape(); s.importBrep("mods/%s/%s.brep"%(q,a)); N[a]=s
for a,p in IDX["parts"].items():
    if p["cont"]=="OTA_Origin" and a not in N and a not in rem and not a.startswith("LightPath"): N[a]=shp(a)
STAY=("PSC_Joint_Block","Scr_PSC_Joint_Block","Cage_Lug","Cage_LocatorPin","Cage_Contact_Housing","Cage_Contact_Pins","Scr_Cage","PSC_Gland","PSC_QD_Joint_Socket","Scr_FrontPlate","Baffle","Scr_Baffle","M1_","Balance_Weight_Rear")
F={a:s for a,s in N.items() if s.BoundBox.ZMax>439.9 and not a.startswith(STAY) and not a.startswith("Housing") and a not in("PSC_Cbl_24V","Cbl_Heater_Wall_L","Cbl_Heater_Wall_R")}
S={a:s for a,s in N.items() if a not in F and s.BoundBox.ZMax>380}
print("moving",len(F),"staying",len(S)); print("lowest moving",sorted((round(s.BoundBox.ZMin,1),a) for a,s in F.items())[:8])
XA=235; ang={"1":(490,0),"2":(205,255),"3":(205,-255)}
for a in list(F):
    if a.startswith("Cage_Clamp_"):
        k,t=a.split("_")[-2:]; c=V(*ang[k],0); c.x*=1 if t=="L" else -1
        s=F[a].copy()
        if "Bolt" in a: s.rotate(c,V(0,0,1),90)
        if "Spring" not in a: s.translate(V(0,0,15.8))
        F[a]=s
FL=[(a,s) for a,s in F.items() if s.BoundBox.ZMin<520]; print("checked moving parts",len(FL)); bad={}
for dy,dz in((0,0),(.4,0),(.4,1),(.4,3),(.4,6),(.4,9),(.4,12),(.4,20),(.4,40),(0.4,80)):
    for a,s in FL:
        q=s.translated(V(0,dy,dz))
        for b,u in S.items():
            if q.BoundBox.intersect(u.BoundBox):
                v=q.common(u).Volume
                if v>.05: bad.setdefault((a,b),[]).append((dy,dz,round(v,2)))
print("PATH hits",bad)
json.dump(sorted(F),open("front.json","w"))
