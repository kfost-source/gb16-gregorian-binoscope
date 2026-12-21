import math, re
import FreeCAD as App, Part
V=App.Vector
SK=("Scr_","Wsh_","Nut_","Ins_","Lbl_","Cbl_","Dowel_","LightPath","Pin_","Tray_Eyepiece","BF_Scr")
SKR=re.compile(r"(_Text|_Mark$|_Mark_|Scale|Label|Logo|Grating|Gasket|Bellows|Gaiter|Weld|Wheel_\d|Tyre|Spring|Belt|Gear|Worm$|WormWheel|Pulley|Screw|Stud|Bolt|Rivet|Lens|Mirror|Coil|Wire|LED|Contacts|Ball|Antenna|PCB|Components|Modules|Connectors|Piping|Outlet|USB|EyeCup|Index)")
SKM=("mirror_coat","glass_ground","lens_coated","ray_glow","text_white","text_dark","text_copper","label_white","label_ink","label_silver","fabric_black","velcro","wire_enamel","flocking")
def want(n,p): return not(n.startswith(SK) or SKR.search(n) or p["props"].get("Material","").split(",")[0] in SKM)
def N(f,p):
    u,v=f.Surface.parameter(p); return f.normalAt(u,v)
def sharp(s,minlen=4.0,ang=60.0):
    """[(edge index in s.Edges, length, mid, [(point, outward)])] of convex edges sharper than `ang` between normals"""
    mp={}; idx={}
    for i,e in enumerate(s.Edges): idx.setdefault(e.hashCode(),i)
    for f in s.Faces:
        for e in f.Edges: mp.setdefault(e.hashCode(),[]).append((e,f))
    L=[]
    for h,l in mp.items():
        if len(l)!=2: continue
        e,f1=l[0]; f2=l[1][1]
        if e.Degenerated or e.Length<minlen: continue
        try:
            c=e.Curve
            if c.TypeId=="Part::GeomCircle" and c.Radius<6.1 and e.Length>math.pi*c.Radius: continue
            a,b=e.ParameterRange; pm=e.valueAt((a+b)/2); n1,n2=N(f1,pm),N(f2,pm)
            if math.degrees(n1.getAngle(n2))<ang: continue
            t=e.tangentAt((a+b)/2)
            if e.Orientation=="Reversed": t=t*-1
            if n1.cross(t).dot(n2)>-1e-3: continue
            k=max(3,min(9,int(e.Length/40)+2)); pts=[]
            for j in range(k):
                x=e.valueAt(a+(b-a)*(j+.5)/k); o=N(f1,x)+N(f2,x)
                if o.Length<.05: continue
                pts.append((x,o.normalize()))
            L.append((idx.get(h,-1),e.Length,pm,pts))
        except Exception: pass
    return L
