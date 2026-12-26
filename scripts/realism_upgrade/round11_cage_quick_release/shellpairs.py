# the shell against every changed part near it, one process per slice, on the piece of shell around the part (a box 3 mm larger), which is quick
from gbx import *
import time
k,n=map(int,os.environ["GB_SHARD"].split("/")); N={}
for q in("cage","cam"):
    j=json.load(open("mods/%s/meta.json"%q))
    for a,d in j["parts"].items():
        if d["cont"]=="OTA_Origin": s=Part.Shape(); s.importBrep("mods/%s/%s.brep"%(q,a)); N[a]=s
S=N.pop("Housing_Shell"); L=sorted(a for a in N if N[a].BoundBox.intersect(S.BoundBox)); c=0
for a in L[k::n]:
    t=time.time(); s=N[a]; b=s.BoundBox
    if max(b.XLength,b.YLength,b.ZLength)<150:
        B=Part.makeBox(b.XLength+6,b.YLength+6,b.ZLength+6,V(b.XMin-3,b.YMin-3,b.ZMin-3)); v=S.common(B).common(s).Volume
    else: v=S.common(s).Volume
    c+=1
    if v>.05 or time.time()-t>15: print("SHELL",a,round(v,2),"mm3",round(time.time()-t),"s",flush=True)
print("SHELL slice",k,"finished",c,"of",len(L),"parts",flush=True)
