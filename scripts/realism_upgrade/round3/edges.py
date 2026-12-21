import json, os, time
import FreeCAD as App, Part
W=os.path.dirname(os.path.abspath(__file__)); import sys; sys.path.insert(0,W); from edgelib import *
EX=os.environ.get("GB_EXT","ext1"); OUT=os.environ.get("GB_OUT","edges1"); K,NK=map(int,os.environ.get("GB_SHARD","0/1").split("/"))
b=sharp(Part.makeBox(10,10,10)); c=sharp(Part.makeBox(30,30,10).cut(Part.makeBox(10,10,20,V(10,10,-1)))); d=sharp(Part.makeBox(30,30,10).cut(Part.makeBox(30,10,5,V(0,10,5)))); print("self-test: box 12 =",len(b),"; frame 20 =",len(c),"; step",len(d))
IDX=json.load(open(W+"/%s/index.json"%EX)); res={}; t0=time.time(); n=0
for i,(name,p) in enumerate(sorted(IDX["parts"].items())):
    if i%NK!=K or not want(name,p): continue
    s=Part.Shape(); s.importBrep(W+"/%s/%s.brep"%(EX,name))
    if not s.Solids: continue
    if len(s.Edges)>5000: print("big",name,len(s.Edges)); continue
    M=App.Matrix(*IDX["containers"][p["cont"]]); L=[]
    for k,ln,m,pts in sharp(s):
        q=[]
        for x,o in pts:
            X=M.multVec(x); O=M.multVec(x+o)-X; q.append([X.x,X.y,X.z,O.x,O.y,O.z])
        L.append({"i":k,"len":round(ln,1),"mid":[m.x,m.y,m.z],"pts":q})
    if L: res[name]=L
    n+=1
json.dump(res,open(W+"/%s_%d.json"%(OUT,K),"w")); print("parts",n,"with",len(res),"edges",sum(len(v) for v in res.values()),round(time.time()-t0),"s")
