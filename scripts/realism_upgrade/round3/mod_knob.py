"""Rear cover knobs again: the first rounding left a bad solid."""
from gbx import *
from edgelib import *
M=Module("knob")
for n in ["Rear_Cover_Knob_%d"%k for k in range(1,7)]:
    s0=Part.Shape(); s0.importBrep(W+"/ext1/"+n+".brep"); s=s0; done=0
    for r in (.8,.5,.35,.25):
        for i in range(40):
            L=[e for e in sharp(s,minlen=1.0) if e[1]>1]; hit=False
            for e in L:
                try: q=s.makeFillet(r,[s.Edges[e[0]]])
                except Exception: continue
                if q.isValid() and len(q.Solids)==1 and 0<s.Volume-q.Volume<100: s=q; hit=True; done+=1; break
            if not hit: break
    print(n,"edges rounded",done,"left",[(round(e[1],1)) for e in sharp(s)],s.isValid(),round(s0.Volume-s.Volume,1)); M.put(n,s)
M.save()
