"""Portable 2,048 Wh lithium iron phosphate power station on two wheels, and the longer mains cable plugged into it."""
from r3lib import *
import numpy as np, cablelib as cl
M=Module("power"); CN="Power_Station"; an=math.radians(-15); CP=App.Matrix(math.cos(an),-math.sin(an),0,1190.0, math.sin(an),math.cos(an),0,-760.0, 0,0,1,0, 0,0,0,1); M.container(CN,CP)
def put(n,s,mat,mass=0,note=None,**k): M.put("Power_"+n,s,cont=CN,group=CN,mat=mat,mass=mass,note=note or "portable power station",**k)
X,Y,Z0,Z1=215.0,130.0,34.0,318.0; ZP=208.0
F=lambda u,v,w=0.0: mat_axes((-u,Y+w,ZP+v),(-1,0,0),(0,0,1),(0,1,0))        # front panel: u to the right, v up, w out
def onF(s,u=0,v=0,w=0): return place(s,F(u,v,w))
body=rbox(2*X,2*Y,Z1-Z0,34.0,Z0); body=try_fillet(body,18.0,edges_at(body,Z1),"body top"); body=try_fillet(body,12.0,edges_at(body,Z0),"body bottom")
body=body.cut(onF(rbox(394,160,10,16.0,-3.0)))
WX,WR,WW=-182.0,55.0,28.0
well=[Part.makeCylinder(WR+6,WW+6,V(WX,sy*Y-(WW+6 if sy>0 else 0),WR),V(0,1,0)) for sy in(-1,1)]; body=body.cut(well)
RT=76.0
body=body.cut([Part.makeCylinder(8.4,330,V(X-300,sy*RT,Z1-30),V(1,0,0)) for sy in(-1,1)]+[rbox(16,2*RT+46,34,7.0,Z1-47,X-6,0)])
vents=[]
for sx in(-1,1):
    for k in range(9):
        q=rbox(5.0,120,30,2.4); vents.append(place(q,mat_axes((sx*X,0,135+k*12),(0,0,1),(0,1,0),(sx,0,0))).translated(V(-sx*7,0,0)))
body=body.cut(vents)
ACs=[(72,34),(130,34),(72,-34),(130,-34)]
body=body.cut([onF(rbox(41,41,30,8.0,-26),u,v) for u,v in ACs]+[onF(cyl(16.2,40,-34),-32,-36)])
put("Body",body,"abs_dark",20.5,"portable power station: 2,048 Wh lithium iron phosphate cells, 2,400 W pure sine inverter, 430 x 260 x 318 mm, about 22 kg [EST], sized like current 2 kWh units; case drawn as one block")
panel=rbox(393.4,159.4,2.6,15.7,-2.95); panel=panel.cut([rbox(41,41,30,8,-26,u,v) for u,v in ACs]+[cyl(16.2,40,-34).translated(V(-32,-36,0)),rbox(134,68,10,6,-5,-112,36)]+[rbox(9.6,3.8,10,1.85,-5,u,-36) for u in(-172,-150,-128)]+[rbox(13.4,5.8,10,.6,-5,u,-36) for u in(-104,-80)])
put("FrontPanel",onF(panel),"powder_black",.15,"front panel")
o=rbox(398,164,.9,18.0,-.45); o=o.cut(rbox(394.2,160.2,5,16.1,-2)); put("PanelTrim",onF(o),"copper_anod",.01,"trim line")
put("Display",onF(rbox(133.4,67.4,3.0,5.7,-2.9),-112,36),"screen_glass",.05,"display: charge, hours left, power in and out")
ink=[text_at("100",25,-14,10).extrude(V(0,0,.05)),text_at("%",11,24,4).extrude(V(0,0,.05)),text_at("37 h left",7.5,-20,-17,font=FONT_R).extrude(V(0,0,.05)),text_at("AC 36 W",7.5,34,-17,font=FONT_R).extrude(V(0,0,.05))]
bt=rbox(15,30,.05,2.5,0,51,8).cut(rbox(12,27,1,1.6,-.3,51,8)); ink+=[bt,rbox(6,2.4,.05,.8,0,51,24.7)]+[rbox(9.5,4.2,.05,.8,0,51,-2.5+k*5.3) for k in range(5)]
put("Display_Text",onF(comp(ink),-112,36,.12),"lcd_glow",0,"display digits")
face=rbox(40.4,40.4,22.0,7.7,-22.0)
slots=[rbox(2.4,8.6,19,.4,-18,-6.35,4.5),rbox(2.4,7.2,19,.4,-18,6.35,4.5),cyl(2.6,19,-18).translated(V(0,-7.4,0)),]
rec=revolve([(15.0,-1.6),(16.6,1),(0,1),(0,-1.6)]); face=face.cut(slots+[rec])
for k,(u,v) in enumerate(ACs,1): put("Outlet_%d"%k,onF(face,u,v,0.6),"plastic_grey",.03,"AC outlet, 120 V, NEMA 5-15R, takes the two-blade plug of the telescope's adaptor")
put("DCSocket",onF(revolve([(10.6,-30),(16.0,-30),(16.0,0.2),(15.0,1.6),(11.6,1.6),(10.6,.6)]),-32,-36),"steel",.03,"12 V, 10 A vehicle socket")
put("DCSocket_Contact",onF(fuse([cyl(10.55,2.0,-30),cyl(2.6,5,-28.5)]),-32,-36),"brass",.01,"socket contact")
usb=[onF(rbox(9.4,3.6,2.4,1.7,-2.9,u,-36).cut(rbox(8.2,2.5,5,1.2,-2.2,u,-36))) for u in(-172,-150,-128)]+[onF(rbox(13.2,5.6,2.4,.5,-2.9,u,-36).cut(rbox(12.0,4.5,5,.4,-2.2,u,-36))) for u in(-104,-80)]
put("USB",comp(usb),"steel",.02,"three USB-C and two USB-A sockets for phones, cameras and other accessories")
def button(r): return revolve([(0,-2.9),(r,-2.9),(r,1.2),(r-1.0,2.2),(0,1.9)])
for nm,u,v in(("Main",-20,42),("DC",18,-36),("AC",171,34)): put("Button_"+nm,onF(button(8.5).translated(V(0,0,2.7)),u,v,-.0),"alu_black",.01,"push button"); put("ButtonLED_"+nm,onF(revolve([(9.0,-.35),(10.2,-.35),(10.2,.1),(9.0,.1)]),u,v),"led_green",0,"lit when on")
lab=[text_at(t,5.0,u,v,"c").extrude(V(0,0,.06)) for t,u,v in(("USB-C",-150,-52),("USB-A",-92,-52),("12 V",-32,-61),("POWER",-20,24),("DC",18,-54),("AC",171,16),("120 V AC  2400 W",101,64),("LiFePO4  2048 Wh",-112,-70))]
put("Panel_Text",onF(comp(lab),0,0,-.35),"text_white",0,"printed panel text")
# wheels at one end, feet and pull handle at the other: tilt it and roll it like a suitcase
for sy,s_ in((1,"Front"),(-1,"Rear")):
    c=V(WX,sy*(Y-2-WW/2),WR); W_=mat_axes(tuple(c),(1,0,0),(0,0,1),(0,-1,0)) if sy<0 else mat_axes(tuple(c),(-1,0,0),(0,0,1),(0,1,0))
    ty=revolve([(39,-13),(50,-13),(54,-9),(55,-4),(55,4),(54,9),(50,13),(39,13)]); ty=ty.cut([place(rbox(3,40,4,.8),mat_axes((55*math.cos(a),55*math.sin(a),0),(-math.sin(a),math.cos(a),0),(0,0,1),(math.cos(a),math.sin(a),0))).translated(V(-2*math.cos(a),-2*math.sin(a),0)) for a in [2*math.pi*k/24 for k in range(24)]])
    put("Tyre_"+s_,place(ty,W_),"rubber_tyre",.18,"solid rubber tyre, 110 mm")
    rim=revolve([(6.1,-12),(12,-12),(12,-3),(34,-3),(34,-11),(38.95,-11),(38.95,11),(34,11),(34,3),(12,3),(12,12.5),(6.1,12.5)]); rim=rim.cut([cyl(7.0,30,-15).translated(V(23*math.cos(a),23*math.sin(a),0)) for a in [2*math.pi*k/6 for k in range(6)]]); put("Rim_"+s_,place(rim,W_),"abs_light",.15,"wheel rim")
    put("Axle_"+s_,place(fuse([cyl(6,38,-24),revolve([(0,13),(10,13),(9,15.2),(0,15.2)])]),W_),"steel",.05,"axle")
    ft=revolve([(0,0),(19,0),(21,2),(21,10),(17,36),(0,36)]); ft=ft.translated(V(170,sy*88,0)).cut(body); ft=max(ft.Solids,key=lambda s:s.Volume); put("Foot_"+s_,ft,"rubber",.05,"rubber foot, keeps the case off wet ground")
    put("PullHandle_Tube_"+s_,cyl(8.0,318,0).transformed(mat_axes((X-298,sy*RT,Z1-30),(0,1,0),(0,0,1),(1,0,0))).cut(cyl(6.6,400,0).transformed(mat_axes((X-320,sy*RT,Z1-30),(0,1,0),(0,0,1),(1,0,0)))),"alu_natural",.12,"telescopic tube of the pull handle, stowed; pulls out 450 mm")
gr=rbox(26,2*RT+40,30,11.0,0); gr=try_fillet(gr,9.0,edges_at(gr,30)+edges_at(gr,0),"grip"); gr=gr.translated(V(X+13,0,Z1-45)).cut([Part.makeCylinder(8.02,22,V(X-2,sy*RT,Z1-30),V(1,0,0)) for sy in(-1,1)]); put("PullHandle_Grip",gr,"rubber_grip",.15,"grip of the pull handle")
h=bent([(-105,0,Z1-6),(-92,0,Z1+34),(92,0,Z1+34),(105,0,Z1-6)],24,11.0); h=h.cut(body); h=max(h.Solids,key=lambda s:s.Volume); put("CarryHandle",h,"rubber_grip",.2,"carrying handle")
pl,ik=sticker(86,18,3.0,[("Power Station",8.0,0,0)]); T=mat_axes((-40,-Y,200),(1,0,0),(0,0,1),(0,-1,0)); put("Label",place(pl,T),"label_white",0,'sticker "Power Station"'); put("Label_Text",place(ik,T),"label_ink",0,"printed text")
# --- the telescope's plug in the lower right outlet
u0,v0=130,-34+4.5; PF=lambda s: onF(s,u0,v0,0.6)
plug=Part.makeLoft([rounded_rect_wire(27,20,6.0,-1.5),rounded_rect_wire(27.5,20.5,6.2,8.0),rounded_rect_wire(23,17,7.0,20.0),rounded_rect_wire(14,13,6.2,31.0)],True,False)
rel=fuse([cyl(4.9,34,28)]+[revolve([(0,z),(6.2-.25*k,z+.5),(6.2-.25*k,z+2.4),(0,z+2.9)]) for k,z in enumerate((31.5,36,40.5,45,49.5,54))]); pb=fuse([plug,rel]).cut(cyl(3.6,30,45)); put("Mains_Plug",PF(pb),"rubber",.03,"moulded two-blade mains plug (NEMA 1-15P, double insulated) of the telescope's adaptor, with strain relief; pushed home in the outlet")
bl=[rbox(1.5,7.9,17.5,.35,-15.8,-6.35,0),rbox(1.5,6.3,17.5,.35,-15.8,6.35,0)]; put("Mains_Plug_Blades",PF(comp(bl)),"brass",.01,"plug blades, inside the outlet")
# --- cable: adaptor -> floor -> neat coil -> plug
R=3.6; end=CP.multVec(F(u0,v0,0.6).multVec(V(0,0,48))); n=CP.multVec(F(u0,v0,0.6).multVec(V(0,0,148)))-end; n.normalize()
E=np.array(tuple(end)); N=np.array(tuple(n))
zf=R+.05
P=[(115.15,-396.5,270),(115.15,-396.5,256),(119.5,-399,234),(126.4,-403,208),(127.2,-403.4,185),(126.9,-403.25,120),(126.9,-403.25,62),(131,-405.3,28),(150,-415,8.5),(182,-433,zf),(230,-456,zf),(330,-502,zf),(460,-558,zf),(600,-596,zf),(690,-590,zf)]
cc=np.array([740.0,-470.0]); rc=112.0; turns=4; ph0=-math.pi/2-.38; pts=[]
for k in range(int(turns*36)+1):
    a=ph0+2*math.pi*k/36; t=k/36; pts.append((cc[0]+(rc+2.0*math.sin(3*a+t))*math.cos(a),cc[1]+(rc+2.0*math.cos(2*a))*math.sin(a),zf+t*7.9))
P+=pts
P+=[(cc[0]+150,cc[1]-88,zf+27),(cc[0]+215,cc[1]-66,zf+8),(cc[0]+275,cc[1]-50,zf)]
P+=[tuple(E*np.array([1,1,0])+np.array([N[0]*190-120,N[1]*190+20,zf])),tuple(np.array([E[0]+N[0]*170-20,E[1]+N[1]*170,zf+4])),tuple(E+N*118+np.array([0,0,-88])),tuple(E+N*62+np.array([0,0,-14])),tuple(E+N*20),tuple(E)]
P=np.array(P,float); D=[]
for i in range(len(P)-1):
    p0=P[i-1] if i else 2*P[0]-P[1]; p3=P[i+2] if i+2<len(P) else 2*P[-1]-P[-2]
    D+=cl.catmull(p0,P[i],P[i+1],p3,max(2,int(np.linalg.norm(P[i+1]-P[i])/6)))
D.append(P[-1]); D=np.array(D); D=cl.resample(D,8.0); D=cl.gentle_smooth(D,6,2); D[:,2]=np.maximum(D[:,2],zf)
bs=cl.centre_curve(D); L=bs.length(); print("cable length m",round(L/1000,2),"min bend radius",round(cl.curve_rmin(bs,4,6),1)); s=cl.tube_solid(D,R,M=10)
print("cable",s.isValid(),round(s.Volume),round(s.Volume/(math.pi*R*R)/1000,2),s.BoundBox.ZMin)
M.put("Cbl_Mains",s,mass=L/1000*.078,note="mains lead of the adaptor, %.1f m (was 1.5 m), 2 x 0.75 mm2, rubber sheath for outdoor use, moulded plug in the power station; the slack is coiled and tied; to be ordered in this length with the adaptor or made up with an approved outdoor extension"%(L/1000),lin=.15,ang=18)
for k,a in enumerate((ph0+math.pi*.75,ph0+math.pi*1.6),1):
    zc=zf+(turns/2-.3)*7.9; q=rounded_rect_wire(17,turns*7.9+17,7.5); q2=rounded_rect_wire(14.6,turns*7.9+14.6,6.5); b=Part.Face(q).cut(Part.Face(q2)).extrude(V(0,0,16)).translated(V(0,0,-8))
    b=place(b,mat_axes((cc[0]+rc*math.cos(a),cc[1]+rc*math.sin(a),zc+3.5),(math.cos(a),math.sin(a),0),(0,0,1),(math.sin(a),-math.cos(a),0))); b=b.common(Part.makeBox(4000,4000,200,V(-1000,-2000,0.02))); M.put("Cbl_Mains_Tie_%d"%k,b,like="Cbl_Mains",mat="velcro",mass=.003,note="hook-and-loop cable tie")
print("tie clash",[round(s.common(Part.read(M.dir+"/Cbl_Mains_Tie_%d.brep"%k)).Volume,1) for k in(1,2)])
M.save()
