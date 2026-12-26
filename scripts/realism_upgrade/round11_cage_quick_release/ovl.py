from gbx import *
import itertools,time
k,n=map(int,os.environ["GB_SHARD"].split("/"))
N={}; rem=[]
for q in("cage","cam"):
    j=json.load(open("mods/%s/meta.json"%q)); rem+=j["remove"]
    for a,d in j["parts"].items():
        s=Part.Shape(); s.importBrep("mods/%s/%s.brep"%(q,a)); N[a]=to_global(s,d["cont"])
T={a:None for a,p in IDX["parts"].items() if a not in N and a not in rem and not a.startswith("LightPath") and p["cont"] not in("Observing_Chair","Power_Station")}
def g(a):
    if a in N: return N[a]
    if T[a] is None: T[a]=to_global(shp(a),cont_of(a))
    return T[a]
inv=G("OTA_Origin").inverse()
names=list(N); allp=names+list(T); pairs=[]
bbs={}
def bb(a):
    if a not in bbs:
        if a in N: bbs[a]=N[a].BoundBox
        else:
            b=IDX["parts"][a]["bb"]; q=App.BoundBox(b[0],b[2],b[4],b[1],b[3],b[5]); bbs[a]=q.transformed(G(cont_of(a)))
    return bbs[a]
for i,a in enumerate(names):
    if i%n!=k: continue
    for b in allp:
        if b==a or (b in N and names.index(b)<i): continue
        if a in ("Housing_Shell",) and b not in N: continue      # the shell only lost material (holes): it cannot newly touch an unchanged part, and those pairs take very long
        if not bb(a).intersect(bb(b)): continue
        t0=time.time()
        try: v=g(a).common(g(b)).Volume
        except Exception as e: v=-1
        if time.time()-t0>15: print('SLOW',round(time.time()-t0),a,'|',b,flush=True)
        if v>.05 or v<0:
            o=0
            if a in IDX["parts"] and b in IDX["parts"]:
                try: o=to_global(shp(a),cont_of(a)).common(to_global(shp(b),cont_of(b))).Volume
                except Exception: o=-1
            if abs(v-o)>.05: print("OV",round(v,2),"was",round(o,2),a,"|",b)

print("OVL shard",k,"finished:",len([1 for i in range(len(names)) if i%n==k]),"parts",flush=True)
