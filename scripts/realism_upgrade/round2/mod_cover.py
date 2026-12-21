"""Lightweight removable rear cover over the bulkhead: one formed 1.5 mm shell, six posts, six black plastic hand knobs."""
from r2lib import *
M=Module("cover"); LK="Housing_Bulkhead"; t=1.5; NOTE="rear cover: "
# local frame: x as the tube's x, y as the tube's y, w = -z (toward the observer)
MW=App.Matrix(1,0,0,0, 0,1,0,0, 0,0,-1,0, 0,0,0,1)
def P(s): return s.mirror(V(0,0,0),V(0,0,1))
def stad(R,w,h,hx=235.0):
    e=[Part.makeLine(V(-hx,-R,w),V(hx,-R,w)),Part.Arc(V(hx,-R,w),V(hx+R,0,w),V(hx,R,w)).toShape(),Part.makeLine(V(hx,R,w),V(-hx,R,w)),Part.Arc(V(-hx,R,w),V(-hx-R,0,w),V(-hx,-R,w)).toShape()]
    f=Part.Face(Part.Wire(e)); return f.extrude(V(0,0,h)) if h else f
def loft(x0,y0a,y0b,w0,x1,y1a,y1b,w1,r):
    def wr(x,a,b,w):
        q=rounded_rect_wire(2*x,b-a,r,w); q.translate(V(0,(a+b)/2,0)); return q
    return Part.makeLoft([wr(x0,y0a,y0b,w0),wr(x1,y1a,y1b,w1)],True,False)
W0,WP,WH,WC=90.0,150.0,246.0,270.5
def body(o,w0):
    """solid bounded by the skin, inset by o"""
    pan=stad(240.0-o,w0,WP-o-w0); pan=try_fillet(pan,14.0-o,edges_at(pan,WP-o),"pan")
    # hump over the bridge box; slopes extended down into the pan
    def lin(a,b,w): return a+(b-a)*(w-WP)/(WH-WP)
    wb=140.0; wt=WH-o
    hump=loft(lin(342,322,wb)-o,lin(-104,-96,wb)+o,lin(94,86,wb)-o,wb,lin(342,322,wt)-o,lin(-104,-96,wt)+o,lin(94,86,wt)-o,wt,16.0-o)
    hump=try_fillet(hump,12.0-o,edges_at(hump,wt),"hump")
    b=loft(132-o,-97.9+o,38.5-o,WH-12,113-o,-94.4+o,36.0-o,WC-o,10.0-o) 
    b=try_fillet(b,7.0-o,edges_at(b,WC-o),"bump")
    s=pan.fuse([hump]).removeSplitter()
    ed=[e for e in s.Edges if abs(e.BoundBox.ZMin-(WP-o))<1e-3 and e.BoundBox.ZLength<1e-3 and e.BoundBox.YMax<120 and e.BoundBox.YMin>-130 and abs(e.BoundBox.XMin)<360 and e.BoundBox.XMax<360]
    s=try_fillet(s,7.0+o,ed,"foot")
    return s.fuse(b).removeSplitter()
out=body(0.0,W0); inn=body(t,W0-1.0)
skin=out.cut(inn)
print("skin",skin.isValid(),len(skin.Solids),skin.Volume)
# --- window for the eyepieces, their focus rings, clamp levers and the eye-spacing scale
WX,WY0,WY1=79.0,42.0,106.0
def win(g):
    f=Part.Face(rounded_rect_wire(2*(WX+g),WY1-WY0+2*g,12.0+g,100.0)); f.translate(V(0,(WY0+WY1)/2,0)); return f.extrude(V(0,0,200))
skin=skin.cut(win(0))
# --- finger opening for the eye-spacing knob, under the hump
FX,FW0,FW1=31.0,166.0,226.0
def fin(g):
    f=Part.Face(rounded_rect_wire(2*(FX+g),FW1-FW0+2*g,14.0+g)); s=f.extrude(V(0,0,60)); return place(s,mat_axes((0,-75,(FW0+FW1)/2),(1,0,0),(0,0,1),(0,-1,0)))
skin=skin.cut(fin(0))
# --- vents over the four fans
vents=[]; RV=45.0
for sx in(-1,1):
    for sy in(-1,1):
        for k in range(-5,6):
            y=k*8.2; hw=math.sqrt(max(RV*RV-y*y,0))
            if hw<8: continue
            parts=[(-hw,-2.2),(2.2,hw)]
            for a,b in parts:
                if b-a<7: continue
                f=Part.Face(rounded_rect_wire(b-a,5.0,2.45)); f.translate(V(sx*235+(a+b)/2,sy*158+y,140)); vents.append(f.extrude(V(0,0,20)))
skin=skin.cut(vents)
print("vent area per fan cm2",round(sum(v.Volume for v in vents)/20/4/100,1))
POS=[(-126,206),(126,206),(-139,-158),(139,-158),(-410,0),(410,0)]
skin=skin.cut([Part.makeCylinder(3.4,20,V(x,y,140),V(0,0,1)) for x,y in POS])
print("skin final",skin.isValid(),len(skin.Solids),round(skin.Volume))
if len(skin.Solids)>1:
    skin=max(skin.Solids,key=lambda s:s.Volume)
m=skin.Volume*1.07e-6; print("cover mass kg",round(m,2))
M.put("Rear_Cover",P(skin),like=LK,mat="paint_white",note="lightweight rear cover, one piece, 1.5 mm ASA thermoformed, white outside; covers the bulkhead, cell knobs, fans, bridge box and back plate; window for both eyepieces, focus rings, clamp levers and the eye-spacing scale, finger opening for the eye-spacing knob, vents over the four fans; off by hand with six knobs",mass=m,lin=0.12,ang=8)
# --- black edge trim on the window and the finger opening: a 1.2 mm bead that grips the 1.5 mm edge
def rim(zone_out,zone_in,thick):
    band=zone_out.cut(zone_in)
    return band.common(body(-thick,W0).cut(body(t+thick,W0-5)))
for n,s in (("Window",rim(win(2.6),win(-1.2),1.0)),("Finger",rim(fin(2.6),fin(-1.2),1.0))):
    s=s.cut(skin); s=s.removeSplitter(); print(n,s.isValid(),len(s.Solids),round(s.Volume))
    M.put("Rear_Cover_Trim_%s"%n,P(s),like=LK,mat="rubber",note="push-on edge trim, black EPDM",mass=s.Volume*1.2e-6,lin=0.1)
gk=stad(240.0,88.05,1.9).cut(stad(237.2,88,3)); M.put("Rear_Cover_Gasket",P(gk),like=LK,mat="rubber",note="foam strip on the cover's edge: dust seal against the housing's rim",mass=gk.Volume*0.2e-6)
# --- posts and hand knobs
post=cyl(7.0,WP-t-88.0,88.0); post=post.makeChamfer(0.6,edges_at(post,WP-t)); post=post.fuse(cyl(2.5,9.0,79.0)).removeSplitter()
post=post.cut([cyl(2.55,16.0,WP-t-16.0),cyl(5.4,2.2,WP-t-2.2),Part.makeBox(2,20,7,V(5.5,-10,92)),Part.makeBox(2,20,7,V(-7.5,-10,92))])
kn=revolve([(0,151.0),(9.5,151.0),(9.5,152.6),(16.5,153.4),(17.5,154.6),(17.5,163.0),(15.5,165.2),(6,166.2),(0,166.2)])
kn=scallop(kn,5,21.0,7.5,152.7,20); 
flg=revolve([(3.3,150.05),(8.5,150.05),(8.5,151.0),(3.3,151.0)])
kn=fuse([kn,flg]).cut(cyl(2.5,10,150)).removeSplitter()
st=fuse([cyl(2.5,25.4,134.5),revolve([(0,146.5),(4.8,146.5),(4.8,148.3),(0,148.3)])]); st=st.makeChamfer(0.5,edges_at(st,134.5))
bh=shp("Housing_Bulkhead"); holes=[]
for i,(x,y) in enumerate(POS,1):
    tr=lambda s:P(s.translated(V(x,y,0)))
    M.put("Rear_Cover_Post_%d"%i,tr(post),like=LK,mat="alu_black",note="post, 14 mm, screwed into the bulkhead (M6, blind); stays on the telescope",mass=post.Volume*2.7e-6)
    M.put("Rear_Cover_Knob_%d"%i,tr(kn),like=LK,mat="delrin_black",note="black plastic five-lobe hand knob, 35 mm, M6; captive on the cover",mass=kn.Volume*1.2e-6)
    M.put("Rear_Cover_KnobStud_%d"%i,tr(st),like=LK,mat="steel",note="stainless M6 stud moulded into the knob, with a retaining ring so the knob cannot fall off",mass=st.Volume*7.9e-6)
    holes.append(Part.makeCylinder(2.5,10.0,V(x,y,-88.0),V(0,0,1)))
M.put("Housing_Bulkhead",bh.cut(holes))
# --- the eye-spacing knob gets a longer grip, so fingers reach it through the opening
ext=cyl(12.0,26.4,0).cut(cyl(3.0,3.0,23.5)); ext=ext.makeChamfer(0.8,edges_at(ext,26.4)); ext=scallop(ext,24,12.35,0.75,1.5,30)
ext=ext.cut(cyl(1.55,40,-1))
KM=mat_axes((0,-64.0,-196.0),(1,0,0),(0,0,1),(0,-1,0))
M.put("IPD_Knob_Extension",place(ext,KM),like="IPD_Knob",mat="copper_anod",note="longer grip on the eye-spacing knob: brings it to the finger opening of the rear cover",mass=ext.Volume*2.7e-6)
sc=fuse([cyl(1.5,23.4,0.1),cyl(2.75,2.6,23.5)]).cut(Part.makeCylinder(1.2,1.6,V(0,0,24.6),V(0,0,1)))
M.put("Scr_IPD_KnobExtension",place(sc,KM),like="IPD_Knob",mat="steel",note="M3 x 25, into the knob",mass=0.0015)
# --- the two eyepiece heater leads run closer, so they stay inside the window and under the cover
import cablelib as cl, numpy as np
pts=[(57.5,126,-240),(62,125.5,-239),(68,121,-233),(71.5,111,-224),(73,98,-216),(75.5,86,-209),(82,77.5,-203),(92,73.5,-198),(101,72.5,-194),(107.5,69.5,-191),(110,62.5,-190),(110,54,-190)]
for sd in(1,-1):
    X=np.array([(sd*a,b,c) for a,b,c in pts],float); X=cl.refine_arcs(X,arc_ang=math.radians(70),max_chord=60,step=1.0)
    X,_=cl.relax(X,lambda X:np.full(len(X),9.0),1.0,dmax_fn=lambda X:np.full(len(X),2.5),iters=3000)
    X=cl.gentle_smooth(X,8,3)
    M.put("Cbl_EyepieceStrap_"+("L" if sd>0 else "R"),cl.tube_solid(X,1.5),note="heater lead: passes the cover's window beside the eyepiece, with slack for the full eye-spacing travel",ang=14)
# --- labels: how to open it, and the sun warning that the cover would otherwise hide
def lab(name,w,h,lines,x,y,wz):
    pl,ink=sticker(w,h,2.5,lines,0.25)
    L=mat_axes((x,y,-wz),(-1,0,0),(0,1,0),(0,0,-1))
    M.put(name,place(pl,L),like=LK,mat="label_white",note="label",mass=0.0); M.put(name+"_Text",place(ink,L),like=LK,mat="label_ink",note="label print",mass=0.0,lin=0.03)
for n,x in(("L",205),("R",-205)):
    lab("Lbl_Cover_Sun_Warning_"+n,92,40,[("Sun Warning",10.0,0,6.5,"c",FONT),("Never look at the Sun",6.0,0,-9.5,"c",FONT)],x,-5,WH)
lab("Lbl_Rear_Cover",104,22,[("Rear Cover",7.0,0,4.4,"c",FONT),("Loosen 6 black knobs by hand and lift off",4.1,0,-5.4,"c",FONT)],0,-196,WP)
M.save()
