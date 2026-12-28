import sys,numpy as np
LN=["worm +","worm -","200 N on prong -Y","200 N on prong +Y","600 N down at motor"]
for n in sys.argv[1:]:
    R={};t=sec=None
    try: fh=open(n+"/m.dat")
    except OSError: print(n,"no result"); continue
    for l in fh:
        q=l.split()
        if "time" in l: t=round(float(q[-1])); sec="S" if "stress" in l else next(k for k in("BL","T0","T1") if k in q); continue
        if q and t and q[0].isdigit():
            if sec=="S": s=[float(v) for v in q[2:8]]; v=(.5*((s[0]-s[1])**2+(s[1]-s[2])**2+(s[2]-s[0])**2)+3*(s[3]**2+s[4]**2+s[5]**2))**.5
            else: v=sum(float(x)**2 for x in q[1:4])**.5
            R.setdefault((t,sec),[]).append(v)
    for t in sorted({k[0] for k in R}): print(n,LN[t-1],{k:round(max(R[(t,k)]),5) for k in("BL","T0","T1") if (t,k) in R},"stress 99.9%% %.1f max %.1f n %d"%(np.quantile(R[(t,"S")],.999),max(R[(t,"S")]),len(R[(t,"S")])) if (t,"S") in R else "")
