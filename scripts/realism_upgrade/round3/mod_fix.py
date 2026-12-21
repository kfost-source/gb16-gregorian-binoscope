"""Clean-up after the clash check (chair controls moved to the back of the carriage, fits of the chair and the power station)."""
from r3lib import *
M=Module("fix"); SEAT=520.0; TH=math.radians(15); B=V(0,70,58); d=V(0,-math.sin(TH),math.cos(TH)); nf=V(0,math.cos(TH),math.sin(TH)); MM=mat_axes(tuple(B),(1,0,0),tuple(nf),tuple(d)); at=lambda z:(z-B.z)/math.cos(TH); SC=at(SEAT-88)
def cylx(r,x0,x1,y,z): return Part.makeCylinder(r,x1-x0,V(x0,y,z),V(1,0,0))
P=IDX["parts"]
def keep(n,s,**k): 
    print("  ",n,s.isValid(),len(s.Solids)); M.put(n,s,**k)
LM=860.0; mast=rbox(90,45,LM,7.0)
g=[Part.makeBox(8.2,8,LM+2,V(x-4.1,sy*22.5-(8 if sy>0 else 0),-1)) for x in(-22.5,22.5) for sy in(-1,1)]+[Part.makeBox(8,8.2,LM+2,V(sx*45-(8 if sx>0 else 0),-4.1,-1)) for sx in(-1,1)]
mast=mast.cut(g).cut([rbox(33,25,LM+2,3,-1,x,0) for x in(-19.5,19.5)]).cut([Part.makeCylinder(4.2,12,V(0,-12,SC-30+k*25.0),V(0,-1,0)) for k in range(-5,9)])
mast=place(mast,MM).cut(cylx(20.05,-90,90,70,46)); mast=max(mast.Solids,key=lambda s:s.Volume); keep("Chair_Mast",mast,mass=mast.Volume*2.7e-6)
ft=shp("Chair_MastFoot").cut(place(rbox(90.2,45.2,LM,7.1,0),MM)); ft=max(ft.Solids,key=lambda s:s.Volume); keep("Chair_MastFoot",ft)
back=lambda z: mat_axes((0,-37.0,z),(1,0,0),(0,0,-1),(0,-1,0))       # out of the back of the sleeve
hub=revolve([(0,0),(15,0),(17,2),(17,12),(15,15),(0,15)]); D=V(1,0,.22).normalize(); lev=Part.makeCone(8.5,7.0,105,V(0,0,8),D).fuse(Part.makeSphere(9.5,V(0,0,8)+D*105)).removeSplitter()
keep("Chair_ClampLever",place(place(fuse([hub,lev]),back(SC+26)),MM),note="cam lever at the back of the carriage, reached from the side: clamps the carriage without play, worked with gloves")
kn=scallop(revolve([(4.1,14),(13,14),(15,16),(15,30),(12,34),(0,34),(0,18.0),(4.1,18.0)]),6,18.5,5.0,13,30); keep("Chair_IndexKnob",place(place(kn,back(SC-30)),MM))
bd=fuse([revolve([(0,0),(11,0),(11,9),(8,9),(8,13.9),(4,13.9),(4,17.9),(0,17.9)]),cyl(4.0,22,-22)]); keep("Chair_IndexBody",place(place(bd,back(SC-30)),MM))
hole=place(place(cyl(4.05,25,-22),back(SC-30)),MM); keep("Chair_Carriage",shp("Chair_Carriage").cut(hole)); keep("Chair_CarriageLiner",shp("Chair_CarriageLiner").cut(hole))
zf=SEAT-88.0; c=cylx(10,-280.5,280.5,110,zf).cut([Part.makeCylinder(12.52,900,V(sx*78,-200,zf),V(0,1,0)) for sx in(-1,1)]); keep("Chair_SeatCross_1",c)
for n,x,y in(("L1",272,440),("L2",225,-440),("R1",-272,440),("R2",-225,-440)):
    st=fuse([cyl(5,12,20.0),revolve([(0,20.5),(11,20.5),(11,24.5),(0,24.5)])]).translated(V(x,y,0)).cut(shp("Chair_Runner_"+n[0])); st=st.cut(Part.makeCylinder(17,60,V(x,y-30,46),V(0,1,0))); keep("Chair_FootStud_"+n,max(st.Solids,key=lambda s:s.Volume))
def raw(n): q=Part.Shape(); q.importBrep(W+"/mods/chair/"+n+".brep"); return q
keep("Chair_Strut",raw("Chair_Strut")); keep("Chair_StrutEnd_Top",raw("Chair_StrutEnd_Top")); keep("Chair_StrutEnd_Bottom",raw("Chair_StrutEnd_Bottom"))
dd=d*(at(727)-at(640)); print("strut shift",dd); keep("Chair_StrutBracket_Top",shp("Chair_StrutBracket_Top").translated(dd).cut([raw("Chair_Strut"),raw("Chair_StrutEnd_Top")]))
M.meta["parts"]["Chair_Carriage"]["props"]["Note"]="seat carriage, slides on the mast; seat height 400 to 710 mm in 24 mm steps (covers the 418 to 693 mm of the ergonomics study)"
b=shp("Power_Body"); b=b.cut([Part.makeCylinder(6.05,14,V(-182,s*(130-2-28-(0 if s>0 else 0)) - (14 if s>0 else 0)+(0),55),V(0,1,0)) for s in(1,-1)])
ax=[shp("Power_Axle_Front"),shp("Power_Axle_Rear")]; b=b.cut(ax).cut(shp("Power_PanelTrim")); b=max(b.Solids,key=lambda s:s.Volume); keep("Power_Body",b)
pl=shp("Power_Mains_Plug").cut([shp("Power_Outlet_4"),shp("Power_Mains_Plug_Blades")]); pl=pl.cut(to_local(shp("Cbl_Mains"),"Power_Station")); keep("Power_Mains_Plug",max(pl.Solids,key=lambda s:s.Volume))
M.save()
