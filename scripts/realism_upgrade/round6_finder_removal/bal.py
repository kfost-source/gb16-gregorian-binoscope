import json, numpy as np
C=json.load(open("cur.json"))["parts"]; sh=set(json.load(open("shift43.json")))|{"Alt_ClutchKnob"}
def cg(drop_finder, dy):
    M=0; S=np.zeros(3)
    for n,v in C.items():
        if not v["ota"] or not v["m"]: continue
        if drop_finder and (n.startswith("BF_") or n.startswith("Finder_")): continue
        c=np.array(v["c"]); 
        if n in sh: c[1]+=dy
        M+=v["m"]; S+=v["m"]*c
    return M,S/M
for lab,df,dy,ax in (("now (finder, axis 15.4)",0,0,15.4),("no finder, axis 15.4",1,0,15.4),("no finder, axis 11.1",1,-4.3,11.1)):
    M,c=cg(df,dy); dyc=c[1]-ax; dzc=c[2]-240.7
    print(lab,"M %.3f kg  CG y %.2f z %.2f  offset y %+.2f z %+.2f mm  max torque %.2f N.m"%(M,c[1],c[2],dyc,dzc,M*9.81*np.hypot(dyc,dzc)/1000))
