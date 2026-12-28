import csv,re
R=r"C:/GB16/cad/out/"; S=r"C:/GB16/work/w23/bom/out/"
raw=open(R+"BOM_revN.csv","rb").read(); nl="\r\n" if b"\r\n" in raw else "\n"; bom=raw.startswith(b"\xef\xbb\xbf")
rd=lambda p:list(csv.reader(open(p,encoding="utf-8-sig",newline="")))
a=rd(R+"BOM_revN.csv"); b=rd(S+"BOM_revN.csv"); h=a[0]
hit=re.compile(r"^(Alt_QD_|Lbl_Tube_Quick|Alt_BearingCover_L$|Alt_TwistClip|Cbl_Tube_(Fork|Twist)|IPD_GuideBlock|Eyepiece|Lbl_Tray|Pier_AccessoryTray)")
N={(r[0],r[1]):r for r in b[1:]}; O={(r[0],r[1]) for r in a[1:]}; out=[h]; log=[]
for r in a[1:]:
    k=(r[0],r[1])
    if not hit.match(r[1]): out.append(r); continue
    if k in N:
        if r!=N[k]: log.append(("chg",k,r[2:4],N[k][2:4]))
        out.append(N[k])
    else: log.append(("del",k))
for k,r in N.items():
    if k not in O:
        log.append(("NEW",k)); i=max((j for j,q in enumerate(out) if q[0]==k[0] and q[1]<k[1]),default=len(out)-1); out.insert(i+1,r)
for r in out:
    if r[1]=="Eyepiece 24 mm": r[5]="Tele Vue Panoptic 24 mm (EPO-24.0), 68 degrees apparent field, 1.25 inch barrel, 27.0 mm field stop, eye relief 15 mm, body 48.3 mm; bought as a pair to be matched by test: focal lengths within 0.2 %, barrel diameters within 0.004 mm, optical axis within 0.005 mm of the barrel axis, shoulder face square to the barrel. The maker guarantees none of these"
w=csv.writer(open(R+"BOM_revN.csv","w",encoding="utf-8-sig" if bom else "utf-8",newline=""),lineterminator=nl); w.writerows(out)
print(*log,sep="\n"); print(len(a),len(out),sum(float(r[7] or 0) for r in out[1:])/1000,sum(float(r[7] or 0) for r in b[1:])/1000)
print(*[r for r in out if "Eyepiece" in r[1] or "eyepiece" in r[5]][:30],sep="\n")
