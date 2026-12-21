"""Quick-disconnect for the lead through the left trunnion: a push-pull circular connector on the altitude axis, outside the encoder cup."""
from r2lib import *
import cablelib as cl
M=Module("qd"); C0=V(0,330,710); D=V(0,-0.529,-0.849); D.normalize()     # D: down the arm
AXM=mat_axes(C0,D,V(1,0,0).cross(D),(1,0,0))                              # local: z = +x of the fork, x = down the arm
P=lambda s:place(s,AXM)
cup=shp("Alt_BearingCover_L"); GR=122.0
cup=cup.cut([P(cyl(11.1,8,616)),P(Part.makeCylinder(8.1,8,V(GR,0,573),V(0,0,1)))])
key=P(Part.makeBox(1.6,2.4,5.2,V(-12.4,-1.2,616.9)))
cup=cup.cut(key)
M.put("Alt_BearingCover_L",cup,note="cup over the end of the left trunnion: spigot holds the bearing, slotted boss carries the encoder stator; round 2: 22.2 mm keyed hole on the axis for the quick-disconnect of the tube lead and a gland hole in the tail for its fork-side lead")
# --- receptacle on the tube's lead, held in the cup by a knurled ring
rec=revolve([(3.6,613.7),(11.4,613.7),(11.4,617.4),(10.9,617.4),(10.9,628.0),(9.6,628.0),(9.6,637.0),(8.4,637.0),(8.4,625.0),(3.6,625.0)])
rec=rec.cut([revolve([(10.2,z),(11.2,z),(11.2,z+0.45),(10.6,z+0.45)]) for z in (622.2,623.2,624.2,625.2,626.2,627.2)])
rec=rec.fuse(Part.makeBox(1.6,2.0,3.6,V(-12.1,-1.0,617.3))).removeSplitter()
rec=rec.cut([Part.makeBox(1.6,2.2,6,V(-10.2,-1.1,631.5)),revolve([(9.0,631.4),(9.8,631.4),(9.8,632.6),(9.0,632.6)])])
M.put("Alt_QD_Receptacle",P(rec),like="Alt_BearingCover_L",mat="chrome",note="24-contact push-pull receptacle on the end of the tube's lead, on the altitude axis; outside diameter below the 24 mm bore, so the cup slides off over it once the ring is undone",mass=0.030)
ins=cyl(8.35,7.5,625.05)
pos=[(r*math.cos(2*math.pi*(k+.5*j)/n),r*math.sin(2*math.pi*(k+.5*j)/n)) for j,(r,n) in enumerate(((6.4,13),(3.9,8),(1.6,3))) for k in range(n)]
ins=ins.cut([Part.makeCylinder(0.46,12,V(x,y,624),V(0,0,1)) for x,y in pos])
M.put("Alt_QD_Insert",P(ins),like="Alt_BearingCover_L",mat="delrin_black",note="contact insert, 24 ways, keyed",mass=0.004)
M.put("Alt_QD_Contacts",P(Part.makeCompound([Part.makeCylinder(0.45,9.5,V(x,y,625.1),V(0,0,1)) for x,y in pos])),like="Alt_BearingCover_L",mat="brass",note="24 gold-plated contacts",mass=0.002)
nut=revolve([(10.95,621.55),(15.5,621.55),(16.0,622.05),(16.0,626.6),(15.4,627.2),(10.95,627.2)]); nut=scallop(nut,40,16.35,0.75,620,8)
M.put("Alt_QD_LockRing",P(nut),like="Alt_BearingCover_L",mat="alu_black",note="knurled ring, hand tight: holds the receptacle in the encoder cup; undone only when the cup comes off",mass=0.008)
# --- right-angle plug on the fork's lead
sl=revolve([(9.7,628.3),(12.0,628.3),(12.4,628.7),(12.4,632.3),(11.4,632.3),(11.4,641.7),(9.7,641.7)])
EL=652.5
body=revolve([(0,637.3),(8.3,637.3),(8.3,641.7),(12.4,641.7),(12.4,658.0),(9.4,662.5),(0,662.5)])
arm=Part.makeCylinder(9.6,19.0,V(0,0,EL),V(1,0,0))
body=fuse([sl,body,arm]); 
body=body.cut(Part.makeCylinder(3.6,30,V(6,0,EL),V(1,0,0)))
M.put("Alt_QD_Plug",P(body),like="Alt_BearingCover_L",mat="chrome",note="24-contact push-pull plug, right-angle, on the fork's lead: pull the orange ring and the tube's lead is free, no tools; rated for at least 5,000 matings, sealed when mated (part choice open)",mass=0.050)
ring=revolve([(11.5,632.5),(14.0,632.5),(14.5,633.0),(14.5,641.0),(14.0,641.5),(11.5,641.5)])
ring=ring.cut([revolve([(14.1,z),(15,z),(15,z+0.9),(14.1,z+0.9)]) for z in (634.4,636.5,638.6)]); ring=scallop(ring,30,14.95,0.7,632,10)
M.put("Alt_QD_ReleaseRing",P(ring),like="Alt_BearingCover_L",mat="copper_anod",note="pull ring of the plug: releases the latch",mass=0.006)
hx=lambda af,x0,h:Part.Face(Part.makePolygon([V(x0,af/math.sqrt(3)*math.cos(math.pi*k/3),EL+af/math.sqrt(3)*math.sin(math.pi*k/3)) for k in range(7)])).extrude(V(h,0,0))
col=hx(16.0,19.1,6.0).common(Part.makeCylinder(9.0,6,V(19.1,0,EL),V(1,0,0)))
col=fuse([col,Part.makeCone(7.6,4.9,8.0,V(25.1,0,EL),V(1,0,0))]).cut(Part.makeCylinder(3.56,40,V(10,0,EL),V(1,0,0)))
M.put("Alt_QD_PlugCollet",P(col),like="Alt_BearingCover_L",mat="alu_black",note="cable collet of the plug: strain relief",mass=0.006)
# --- gland in the tail of the cup, over the arm's 26 mm hole
g=Part.Face(Part.makePolygon([V(GR+10.4*math.cos(math.pi*k/3),10.4*math.sin(math.pi*k/3),579.05) for k in range(7)])).extrude(V(0,0,5)).common(Part.makeCylinder(9.8,5,V(GR,0,579.05),V(0,0,1)))
dome=revolve([(3.55,584.0),(8.4,584.0),(8.4,588.0),(7.4,592.0),(5.2,594.5),(3.55,594.5)]); dome.translate(V(GR,0,0))
g=fuse([g,dome,Part.makeCylinder(8.0,4.2,V(GR,0,574.9),V(0,0,1))]).cut(Part.makeCylinder(3.56,40,V(GR,0,570),V(0,0,1)))
M.put("Alt_QD_Gland",P(g),like="Alt_BearingCover_L",mat="delrin_black",note="M16 cable gland: the fork's lead enters the arm here",mass=0.008)
# --- the tube's own lead reaches the back of the receptacle
import numpy as np
def ring_path(n,k=400):
    f=[q for q in shp(n).Faces if type(q.Surface).__name__=="BSplineSurface"][0]; a,b,c,e=f.ParameterRange; R=[]
    for i in range(k+1):
        ps=[f.valueAt(a+(b-a)*i/k,c+(e-c)*j/12) for j in range(12)]; R.append([sum(getattr(p,q) for p in ps)/12 for q in "xyz"])
    return np.array(R)
R=cl.resample(ring_path("Cbl_Tube_Twist"),2.0)
R=R if R[-1][0]>R[0][0] else R[::-1]
R=np.vstack([R[:-1],[[x,15.4,240.7] for x in np.arange(609.5,625.1,2.2)]])
M.put("Cbl_Tube_Twist",cl.tube_solid(R,3.5),ang=14)
# --- the fork's lead: old route up the arm, then out through the gland to the plug
R=ring_path("Cbl_Tube_Fork"); L=lambda u,z,y=0:np.array(AXM.multVec(V(u,y,z)))
ss=lambda q:np.clip(q,0,1)**2*(3-2*np.clip(q,0,1)); R[:,0]+=8.5*ss((R[:,2]-160)/45)*ss((392-R[:,2])/52)   # clear of the encoder's lead in the arm
aa=R@np.array([0,.529,.849]); cut=np.argmax(aa>540.0) if (aa>540).any() else len(R)-1
R=R[:cut]
way=[L(176,546.0,-1.5),L(150,546.5,-2.5),L(GR+7,551.0,-2.8),L(GR-.5,564.0,-1.3),L(GR,580.0),L(GR,600.0),L(GR-1,622.0),L(GR-12,644.0),L(GR-36,EL),L(60,EL),L(33,EL),L(20,EL)]
pts=[np.array(R[-1])]+way
seg=cl.refine_arcs(pts,arc_ang=math.radians(60),max_chord=60,step=1.5)
X,it=cl.relax(np.vstack([seg]),lambda X:np.full(len(X),24.0),1.5,dmax_fn=lambda X:np.where((X[:,0]<600),2.2,16.0),iters=4000)
X=np.vstack([cl.resample(R,1.5*2)[:-1],X])
X=cl.gentle_smooth(cl.resample(X,2.5),6,3)
cs=cl.centre_curve(X); print("fork lead length",round(cs.length()),"rmin new part",round(cl.curve_rmin(cl.centre_curve(X[-90:])),1))
s=cl.tube_solid(X,3.4)
M.put("Cbl_Tube_Fork",s,note="fork side of the tube lead: up the left arm, out through the gland in the cup's tail to the quick-disconnect plug on the altitude axis",ang=14)
for n in("Tube_Conn_Plug","Tube_Conn_Socket","Cbl_Tube_Tail"): M.remove(n)
# --- small label on the cup
pl,ink=sticker(58,15,2.0,[("Tube Cable",5.0,0,2.9,"c",FONT),("Pull orange ring to release",3.3,0,-3.4,"c",FONT)],0.25)
LM=mat_axes((621.5,330,710+35),(0,1,0),(0,0,1),(1,0,0))
M.put("Lbl_Tube_Quick_Disconnect",place(pl,LM),like="Alt_BearingCover_L",mat="label_white",note="label",mass=0.0)
M.put("Lbl_Tube_Quick_Disconnect_Text",place(ink,LM),like="Alt_BearingCover_L",mat="label_ink",note="label print",mass=0.0,lin=0.02)
M.save()
