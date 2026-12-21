import FreeCAD as App, Part, os, itertools, json
W=os.path.dirname(os.path.abspath(__file__)); D=W+"/mods/probe"
S={}
for f in os.listdir(D):
    if f.endswith(".brep"): s=Part.Shape(); s.importBrep(D+"/"+f); S[f[:-5]]=s
E=W+"/ext5"; I=json.load(open(E+"/index.json"))["parts"]
for n in ["Fork_CrossBeam","Ctl_Box","Ctl_Antenna","Ctl_Conn_Antenna","Ctl_Gland_Weather","Fork_Arm_L","Ctl_Lid"]:
    s=Part.Shape(); s.importBrep(E+"/"+n+".brep"); S[n]=s; print(n,I[n]["cont"])
for a,b in itertools.combinations(sorted(S),2):
    if not S[a].BoundBox.intersect(S[b].BoundBox): continue
    v=S[a].common(S[b]).Volume
    if v>0.3: print(a,"|",b,round(v,1))
pr=[k for k in S if "Weather" in k]; oth=["Fork_Arm_L","Ctl_Antenna","Ctl_Box"]
for k in oth: print("gap",k,round(min(S[k].distToShape(S[p])[0] for p in pr),1))
