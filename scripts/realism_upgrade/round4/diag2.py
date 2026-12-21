import FreeCAD as App, Part, json, os
W=os.path.dirname(os.path.abspath(__file__)); E=W+"/ext5"
BD=json.load(open(W+"/kboard.json")); P=BD["parts"]
def G(n):
    s=Part.Shape(); s.importBrep(E+"/"+n+".brep"); return s
def ref_at(p):
    bx,by=p.x-212.75,p.y+60.25; best=None
    for q in P:
        x0,y0,x1,y1=q["box"]; d=max(x0-bx,bx-x1,0)**2+max(y0-by,by-y1,0)**2
        if best is None or d<best[0]: best=(d,q["ref"])
    return best[1]
shells={n:G(n) for n in ["Ctl_Parts_ModulePCB","Ctl_Parts_Black","Ctl_Parts_Metal","Ctl_Parts_Gold","Ctl_Parts_Headers","Ctl_Parts_CapSleeves","Ctl_Parts_CapTops","Ctl_Parts_Ceramic"]}
pts={}
for n,s in shells.items():
    L=[]
    for f in s.Faces:
        try: L.append((f.BoundBox.Center if f.Area<0.5 else f.valueAt(*[(a+b)/2 for a,b in zip(f.ParameterRange[::2],f.ParameterRange[1::2])])))
        except Exception: pass
        L+= [v.Point for v in f.Vertexes]
    pts[n]=L
for a in ["Ctl_Plugs","Ctl_Mod_Sockets","Ctl_Leads","Ctl_Harness","Ctl_Mod_Board_ESP32","Ctl_Mod_Boards_Green","Ctl_Mod_Heatsinks","Ctl_Lead_Cores_1","Ctl_Lead_Cores_2","Ctl_Lead_Cores_3","Ctl_Lead_Cores_4","Ctl_Antenna_Coax","Ctl_Plug_J9","Ctl_Harness_Ties"]:
    A=G(a)
    for i,s in enumerate(A.Solids):
        bb=s.BoundBox; bb.enlarge(-0.15) if bb.XLength>1 else None
        for n,L in pts.items():
            hit=[p for p in L if bb.isInside(p) and s.isInside(p,0.05,False)]
            if len(hit)>2:
                c=App.Vector(sum(p.x for p in hit)/len(hit),sum(p.y for p in hit)/len(hit),sum(p.z for p in hit)/len(hit))
                print(a,i,"|",n,len(hit),"pts near",ref_at(c),[round(v,1) for v in c],"depth z",round(min(p.z for p in hit),1),round(max(p.z for p in hit),1))
