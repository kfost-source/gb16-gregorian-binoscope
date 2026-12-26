"""gaps.py: Joints_gaps_revN.csv from the measured gaps (gap_*.json) and, for joints not measured again, the gaps of the list before"""
import csv,json,glob
R="C:/GB16/"
g={}
for r in csv.DictReader(open(R+"cad/out/Joints_gaps_revN.csv",encoding="utf8")): g[(r["part"],r["held to"])]=(r["gap in the model (mm)"],r["method"])
C=json.load(open("cur.json")); inst=lambda n:[n] if n in C else [n+s for s in ("_L","_R") if n+s in C]
for f in glob.glob("gap_*.json"):
    for x,y,v,m in json.load(open(f)): g[(x,y)]=(v,m)
out=[];miss=[];big=[]
for j in csv.DictReader(open("new/Joints_revN.csv",encoding="utf8")):
    a,b=inst(j["part"]),inst(j["held to"])
    for x,y in (zip(a,b) if len(a)==len(b)==2 else [(x,y) for x in a for y in b]):
        v=g.get((x,y))
        if v is None: miss.append((x,y)); continue
        out.append((x,y,*v,j["kind"]))
        if float(v[0])>.25: big.append((x,y,v[0],j["kind"]))
w=csv.writer(open("new/Joints_gaps_revN.csv","w",encoding="utf8",newline="")); w.writerow(["part","held to","gap in the model (mm)","method","kind"]); w.writerows(out)
print(len(out),"missing",miss[:20]); n=("Switch","Sw_","Relief","Loop","Lock","CableClip"); print([b for b in big if any(k in b[0]+b[1] for k in n)])
