"""Realistic helical focusers (rotating nut, keyed drawtube, twist-lock eyepiece clamp) inside the same envelope and optical path."""
from r3lib import *
M=Module("focus"); O=V(32.5,101.234744,-215.067191); D=6.4
A=V(0,1,-1); A.normalize(); MF=frame(O,A,V(1,0,0)); IM=MF.inverse()
def loc(n): return place(shp(n),IM)
def tube(ro,ri,z0,z1): return cyl(ro,z1-z0,z0).cut(cyl(ri,z1-z0+2,z0-1))
P={}
# base: keep the flange with its four M3 holes and two dowel holes, add the bearing stub
fl=revolve([(18.1,-35.5),(25.0,-35.5),(25.0,-31.1),(24.4,-30.5),(18.1,-30.5)])
fl=fl.cut([cyl(1.25,7,-36.5).translated(V(x*15.91,y*15.91,0)) for x in(-1,1) for y in(-1,1)]+[cyl(1.5,4,-36.5).translated(V(x*22.5,0,0)) for x in(-1,1)])
base=fl.fuse(tube(21.5,18.6,-30.6,-26.0)).removeSplitter()
base=base.cut(revolve([(21.0,-28.6),(22,-28.6),(22,-27.6),(21.0,-27.6)]))
key=Part.makeBox(3.0,1.2,18.0,V(-1.5,16.8,-35.5)).fuse(Part.makeBox(3.0,4.2,3.0,V(-1.5,16.8,-35.5))).removeSplitter()
base=base.cut(Part.makeBox(3.04,5,3.02,V(-1.52,17,-35.5)))
P["Focuser_Base"]=(base,"alu_black",.0215,"helical focuser: 50 mm flange on the turret face, located by two 3 mm dowels and four M3 screws as before; bearing for the focus ring")
P["Focuser_Key"]=(key,"steel",.0006,"guide key: runs in the slot of the drawtube, so the eyepiece moves straight in and out and does not turn")
P["Focuser_RetainingRing"]=(revolve([(21.02,-28.5),(22.0,-28.5),(22.0,-27.7),(21.02,-27.7)]),"steel",.0004,"snap ring: holds the focus ring on its bearing")
# focus ring = rotating nut
ring=revolve([(21.6,-30.0),(25.5,-30.0),(26.0,-29.5),(26.0,-21.1),(25.4,-20.5),(22.4,-20.5),(22.4,-16.6),(22.0,-16.2),(18.1,-16.2),(18.1,-25.8),(21.6,-25.8)])
ring=ring.cut(revolve([(21.5,-28.6),(22.1,-28.6),(22.1,-27.6),(21.5,-27.6)]))
ring=scallop(ring,60,26.55,0.95,-26.4,10)
P["Focuser_Ring"]=(ring,"copper_anod",.0235,"focus ring, one piece with the rotating nut: multi-start thread, 4 mm per turn, 20.5 mm of travel (10.0 in, 10.5 out); fine grip flutes, scale in 0.1 mm steps")
tk=[]
for k in range(40):
    h=2.2 if k%10==0 else (1.5 if k%5==0 else 0.9)
    b=Part.makeBox(0.22,1.0,h,V(-0.11,-26.5,-29.4)); b.rotate(V(),V(0,0,1),9*k); tk.append(b.common(tube(26.05,25.98,-31,-20)))
P["Focuser_Ring_Scale"]=(comp(tk),"text_white",0,"engraved scale of the focus ring: 40 marks, 0.1 mm of focus each")
dot=Part.makeCylinder(0.7,1.2,V(0,-24.1,-32.4),V(0,-1,0)).common(tube(25.05,24.95,-36,-30)); P["Focuser_Index"]=(dot,"text_white",0,"index mark of the focus scale on the fixed flange")
# drawtube: bore, V-seat, length unchanged; new collar with a shoulder flange, key slot and window for the clamp shoe
dt=revolve([(15.9,-31.0),(18.0,-31.0),(18.0,-5.0),(22.0,-5.0),(22.0,-1.2),(23.5,-1.2),(23.5,-0.4),(23.1,0.0),(15.9,0.0)])
seat=cyl(16.6,11,-10.0)
for sx in(-1,1):
    h=Part.makeBox(10,60,14,V(15.85,-30,-11)); h.rotate(V(),V(0,0,1),90-45*sx); seat=seat.cut(h)
dt=dt.cut(seat).cut([Part.makeBox(3.2,2.0,24.5,V(-1.6,16.7,-31.5)),Part.makeBox(5.2,8,3.2,V(-2.6,-22.5,-4.7))])
P["Focuser_Drawtube"]=(dt,"alu_black",.0236,"drawtube: does not turn (keyed); bore, V-seat, shoulder position and length as before, so the light path is unchanged")
P["Focuser_ClampRetainer"]=(tube(22.7,18.02,-5.85,-5.12),"steel",.0035,"retaining nut under the clamp ring")
# clamp shoe on the barrel
shoe=Part.makeBox(5.0,6.4,3.0,V(-2.5,-22.2,-4.6)).common(cyl(21.98,10,-8)).cut(cyl(15.87,10,-8)); shoe=try_fillet(shoe,0.4,[e for e in shoe.Edges if e.BoundBox.ZLength>2.9],"shoe")
P["Focuser_ClampPlunger"]=(shoe,"steel",.0006,"hardened clamp shoe: pushed onto the eyepiece barrel by the cam in the clamp ring, holds the barrel in the V-seat without marking it")
# clamp ring
cr=revolve([(22.05,-1.3),(24.4,-1.3),(25.0,-1.9),(25.0,-9.4),(24.4,-10.0),(22.9,-10.0),(22.9,-5.1),(22.05,-5.1)])
cam=cyl(14.0,3.4,-4.8); a=math.radians(-90-18); cam.translate(V(9.0*math.cos(a),9.0*math.sin(a),0)); cr=cr.cut(cam)
cut=[]
for k in range(24):
    an=360/24*k
    if min(an%360,360-an%360)<50: continue
    c=cyl(2.3,20,-15); c.translate(V(0,-26.75,0)); c.rotate(V(),V(0,0,1),an); cut.append(c)
cr=cr.cut(cut).cut(Part.makeCylinder(1.6,4,V(0,-22.4,-5.7),V(0,-1,0)))
P["Focuser_ClampRing"]=(cr,"alu_black",.0125,"twist-lock eyepiece clamp, the style of the click-type clamps on current focusers and binoviewers: about 20 degrees of turn opens or locks the eyepiece; cam inside, locked position drawn")
rad=mat_axes((0,0,-5.7),(1,0,0),(0,0,1),(0,-1,0))
stem=fuse([cyl(1.55,2.4,22.7),revolve([(0,25.02),(3.4,25.02),(3.4,26.2),(2.2,27.2),(1.9,34),(1.9,39.0),(0,39.0)])])
P["Focuser_ClampLever"]=(place(stem,rad),"steel",.0035,"lever of the clamp ring, 46 mm from the eyepiece axis: 20 mm clear of the focus ring for a gloved hand (REQ-ME-011 rule kept)")
kn=revolve([(1.92,33.0),(3.0,33.0),(3.5,33.6),(4.3,43.5),(3.9,45.6),(2.4,47.2),(0,47.8),(0,39.05),(1.92,39.05)])
P["Focuser_ClampLever_Tip"]=(place(kn,rad),"rubber_grip",.0025,"soft tip of the clamp lever")
tx=[cyl_text("LOCK",2.6,25.0,-90+30,-5.6,flip=True),cyl_text("OPEN",2.6,25.0,-90-30,-5.6,flip=True)]
P["Focuser_ClampRing_Text"]=(comp(tx),"text_white",0,"engraved LOCK and OPEN")
P["Eyepiece_Mark"]=(cyl_text("24 mm",3.8,23.0,-90,6.0,flip=True),"text_white",0,"focal length on the eyepiece body")
sol={k:v[0] for k,v in P.items()}
def moved(s,dz): return s.translated(V(0,0,dz))
MOV=["Focuser_Drawtube","Focuser_ClampRetainer","Focuser_ClampPlunger","Focuser_ClampRing","Focuser_ClampLever","Focuser_ClampLever_Tip"]; FIX=["Focuser_Base","Focuser_Key","Focuser_RetainingRing","Focuser_Ring"]
bar=loc("Eyepiece_Barrel_L"); 
for dz in (-10.0,-5,0,5,10.5):
    r=[(a,b,round(moved(sol[a],dz).common(sol[b]).Volume,2)) for a in MOV for b in FIX]+[("Barrel",b,round(moved(bar,dz).common(sol[b]).Volume,2)) for b in FIX]
    print("travel",dz,[q for q in r if q[2]>.01] or "free")
for i,a in enumerate(MOV):
    for b in MOV[i+1:]+["Barrel"]:
        v=sol[a].common(bar if b=="Barrel" else sol[b]).Volume
        if v>.01: print("  inside",a,b,round(v,2))
for a in FIX:
    for b in FIX:
        if a<b and sol[a].common(sol[b]).Volume>.01: print("  fixed",a,b,round(sol[a].common(sol[b]).Volume,2))
print("drawtube bore zone",dt.common(cyl(15.89,40,-35)).Volume,"envelope",[round(v,2) for v in (dt.BoundBox.ZMin,dt.BoundBox.ZMax)])
for side,dx in (("L",0),("R",-65.0)):
    for n,(s,mat,mass,note) in P.items():
        like=("Eyepiece_Body_" if n=="Eyepiece_Mark" else "Focuser_Ring_")+side
        M.put("%s_%s"%(n,side),place(s,MF).translated(V(dx,0,0)),like=like if n+"_"+side not in IDX["parts"] else None,mat=mat,mass=mass,note=note,lin=0.02)
M.save()
