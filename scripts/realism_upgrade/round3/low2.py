import json,re
from gbx import *
from gbx import IDX
P=IDX["parts"]; C={k:App.Matrix(*v) for k,v in IDX["containers"].items()}; DN=116.0; Y0=-330.0
def G(n): s=Part.Shape(); s.importBrep(W+"/ext4/"+n+".brep"); s.transformShape(C[P[n]["cont"]],True); return s
tray=[n for n in P if n.startswith(("Pier_AccessoryTray","Tray_","Pier_TrayLevel","Pier_TrayClamp"))]; T={n:G(n) for n in tray}
top=max(s.BoundBox.ZMax for s in T.values()); print("tray group top z",round(top,1))
pt={n:tessellate(s,.5)[0] for n,s in T.items()}; rng={n:(np.hypot(v[:,0],v[:,1]-Y0).min(),np.hypot(v[:,0],v[:,1]-Y0).max(),v[:,2].max()) for n,v in pt.items()}
rows=[]; hits=[]
for n in P:
    if P[n]["cont"] in("Observing_Chair","Power_Station") or n in tray or n.startswith(("LightPath","Cbl_Mains")): continue
    rot=P[n]["cont"]!="GB16_Mount"; s=G(n); b=s.BoundBox
    if b.ZMin-DN>top+30 or b.ZMin<560: continue
    v=tessellate(s,.5)[0].copy(); v[:,2]-=DN; r=np.hypot(v[:,0],v[:,1]-Y0)
    if rot:
        for t,(a,c,z) in rng.items():
            k=(r>a-2)&(r<c+2)
            if k.any(): rows.append((round(v[k,2].min()-z,1),n,t,"any azimuth"))
    else:
        q=s.translated(V(0,0,-DN))
        for t,u in T.items():
            if q.BoundBox.intersect(u.BoundBox):
                c=q.common(u).Volume
                if c>.5: hits.append((n,t,round(c,1)))
                elif t.startswith("Tray_"): rows.append((round(q.distToShape(u)[0],1),n,t,"fixed, gap"))
print("hits, not turning:",hits)
for x in sorted(rows)[:16]: print("  ",x)
print("mount parts taken as moving down:",sorted({re.sub(r"_\d+$","",n) for n in P if P[n]["cont"]=="GB16_Mount" and not n.startswith("Tray") and G(n).BoundBox.ZMin>=560}))
