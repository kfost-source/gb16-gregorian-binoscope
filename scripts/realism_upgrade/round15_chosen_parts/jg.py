import csv,json,sys
R=r"C:/GB16/cad/out/"; S=r"C:/GB16/work/w23/"
ch=set(json.load(open(S+"mods/parts15/meta.json"))["parts"]); J=list(csv.DictReader(open(R+"Joints_revN.csv",encoding="utf-8")))
hit=lambda n: n in ch or n+"_L" in ch
if sys.argv[1]=="skip":
    sk=[i for i,j in enumerate(J) if not(hit(j["part"]) or hit(j["held to"]))]; json.dump(sk,open(S+"skip.json","w")); print(len(J),len(J)-len(sk))
else:
    M=[r for k in range(3) for r in json.load(open(S+"jg_%d.json"%k))]; G={(r[0],r[1]):r for r in M}
    raw=open(R+"Joints_gaps_revN.csv",encoding="utf-8",newline="").read(); nl="\r\n" if "\r\n" in raw else "\n"; old=list(csv.reader(raw.splitlines())); kind={}
    P=set(json.load(open(S+"lf_new.json"))); out=[old[0]]; done=set(); 
    for r in old[1:]:
        if r[0] not in P or r[1] not in P: continue
        k=(r[0],r[1])
        if k in G: 
            q=G[k]; done.add(k); 
            if str(q[2])!=r[2]: print("gap",k,r[2],"->",q[2],q[3])
            r=[r[0],r[1],q[2],q[3],r[4]]
        elif r[0] in ch or r[1] in ch: print("dropped",r); continue
        out.append(r)
    inst=lambda n:[n] if n in P else [n+s for s in("_L","_R") if n+s in P]
    KD={}
    for j in J:
        for a in inst(j["part"]):
            for b in inst(j["held to"]): KD[a,b]=j["kind"]
    for k,q in G.items():
        if k not in done: out.append([k[0],k[1],q[2],q[3],KD.get(k,"")]); print("new",k,q[2:],KD.get(k)) if "Tray" not in k[0] else None
    csv.writer(open(R+"Joints_gaps_revN.csv","w",encoding="utf-8",newline=""),lineterminator=nl).writerows(out); print(len(old),len(out),"over 0.6:",[r for r in out[1:] if (r[0] in ch or r[1] in ch) and float(r[2])>.4])
