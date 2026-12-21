import FreeCAD as App, Part, json, os, math
W=os.path.dirname(os.path.abspath(__file__)); W4=W+"/../w4"
T = App.Matrix(1, 0, 0, 152.75, 0, -1, 0, -100.25, 0, 0, -1, 42.9, 0, 0, 0, 1)
BD=json.load(open(os.environ["GB_BOARD_JSON"])); P={q["ref"]:q for q in BD["parts"]}
H={}
for g in ["tin","alu","black","traco","mlcc","term","capblue","modpcb","gold"]:
    s=Part.Shape(); s.importBrep(W4+"/grp/%s.brep"%g); s.transformShape(T,True)
    for f in s.Faces:
        b=f.BoundBox
        for x in range(int(b.XMin//5),int(b.XMax//5)+1):
            for y in range(int(b.YMin//5),int(b.YMax//5)+1):
                k=(x,y); H[k]=min(H.get(k,99),b.ZMin)
print("min Z (lid side) per 5mm cell; columns x 210..375, rows y -60..60  (value = height above board 41.3)")
for y in range(-13,12):
    print("%4d "%(y*5)+"".join(("%3d"%round(41.3-H[(x,y)])) if (x,y) in H else "  ." for x in range(42,75)))
for r in ["MOD1","MOD2","DRV1","J1","J3","J4","J9","J12","J15","J2"]:
    q=P[r]; print(r,q["value"],q["footprint"],q["rot"],[round(v,1) for v in q["box"]],q.get("height"))
