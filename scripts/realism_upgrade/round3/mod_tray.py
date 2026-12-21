"""Accessory tray for the six supplied eyepiece pairs, and the five pairs that are not in the focusers."""
from r3lib import *
M=Module("tray"); LK="Pier_AccessoryTray"; C=V(0,-330,0); ZT=521.0; REC=2.5; RP=177.0
O=V(32.5,101.234744,-215.067191); A=V(0,1,-1); A.normalize(); IM=frame(O,A,V(1,0,0)).inverse()
barrel=place(shp("Eyepiece_Barrel_L"),IM)
# focal length: shoulder radius, body radius, body height, eye lens radius, eyecup radius, mass, description
EP={40:(20.0,22.0,56,15.0,22.5,.18,"Ploessl type, 43 deg apparent field, 27.0 mm field stop"),
    32:(16.8,18.5,44,12.5,19.5,.14,"Ploessl type, 52 deg apparent field, 27.0 mm field stop"),
    24:(20.5,23.0,47,13.5,23.5,.24,"68 deg apparent field, 27.0 mm field stop"),
    19:(18.6,20.5,50,12.0,21.0,.19,"68 deg apparent field, 22.5 mm field stop"),
    13:(21.0,23.3,66,14.0,23.5,.27,"82 deg apparent field, 18.6 mm field stop"),
    10:(21.8,24.0,80,15.0,24.0,.34,"72 deg apparent field, 12.6 mm field stop")}
def eyepiece(f):
    rb,r,H,rl,rc,m,desc=EP[f]; g0=9.6; g1=H*0.62; a0=g1+3.2
    body=revolve([(13.6,0),(rb,0),(r,3.0),(r,g0-.6),(r-1.0,g0),(r-1.0,g1),(r,g1+.6),(r,a0),(r-.35,a0),(r-.35,a0+1.8),(r,a0+1.8),(r,H-7),(r-2.0,H-1),(r-2.6,H),(rl+1.0,H),(rl,H-1.6),(rl,H-6),(13.6,H-8)])
    grip=revolve([(r-1.0,g0+.2),(r-.2,g0+.2),(r+.25,g0+.7),(r+.25,g1-.5),(r-.2,g1),(r-1.0,g1)])
    n=36 if f in(40,24,13) else 28; grip=scallop(grip,n,r+.75,.95,g0+2.2,g1-g0-4.2)
    acc=revolve([(r-.35,a0),(r+.12,a0),(r+.12,a0+1.8),(r-.35,a0+1.8)])
    if f==40: cup=[(r-2.4,H),(r-2.0,H-.95),(rc,H+3.5),(rc+.0,H+10),(rc-.5,H+10.6),(rc-1.4,H+10.2),(rc-1.8,H+4.5),(rl+1.6,H+.6),(rl+1.6,H)]
    elif f==32: cup=[(r-2.4,H),(r-2.0,H-.95),(rc,H+2.5),(rc,H+7.5),(rc-.5,H+8.1),(rc-1.3,H+7.7),(rc-1.6,H+3.5),(rl+1.4,H+.6),(rl+1.4,H)]
    else: cup=[(r-2.4,H),(r-2.0,H-.95),(rc-.3,H+1.5),(rc,H+6),(rc-.3,H+6.6),(rc-2.4,H+7.2),(rl+2.6,H+3.0),(rl+1.4,H+.6),(rl+1.4,H)]
    cup=revolve(cup)
    sag=3.0; R=(rl*rl+sag*sag)/(2*sag); lens=cyl(rl-.02,5.5,H-6).common(Part.makeSphere(R,V(0,0,H-.8-R)))
    fl=cyl(13.4,3.0,3.0).common(Part.makeSphere(40,V(0,0,3.6+36.4)))
    tx=cyl_text("%d mm"%f,3.6,r,-90,6.2)
    return {"Body":(body,"alu_black",m*.55,"eyepiece %d mm, %s, 1.25 inch barrel, body %.0f mm in diameter, at least %d mm of eye relief; one of a matched pair (docs/Eyepiece_Purchase_Spec.md)"%(f,desc,2*r,17 if f>=19 else 15)),
      "Grip":(grip,"rubber_grip",m*.04,None),"Barrel":(barrel,"chrome",m*.2,None),"Accent":(acc,"copper_anod",m*.01,None),"EyeCup":(cup,"rubber",m*.04,None),
      "EyeLens":(lens,"lens_coated",m*.1,None),"FieldLens":(fl,"lens_coated",m*.06,None),"Mark":(tx,"text_white",0,None)}
# --- positions: six pairs round the tray, the bubble level keeps its place at +x
dp=17.6; order=[40,32,24,19,13,10]; mid=[-27.0+dp/2+k*(dp+20.0) for k in range(6)]   # clear of the drive cover when the column is fully lowered
tray=shp(LK)
tray=tray.fuse(cyl(207.0,5.0,516.0).cut(cyl(135.0,7,515)).translated(C)).removeSplitter()
cut=[]; pos={}
for f,am in zip(order,mid):
    rb,r=EP[f][:2]; pos[f]=[]
    for s in(-1,1):
        a=math.radians(am+s*dp/2); p=V(RP*math.cos(a),RP*math.sin(a),0)+C; pos[f].append((p,math.degrees(a)))
        rr=r+0.6; hole=revolve([(0,515),(17.2,515),(17.2,516.0),(16.5,516.7),(16.5,ZT-REC-.6),(17.1,ZT-REC),(rr,ZT-REC),(rr,ZT-.7),(rr+.7,ZT),(rr+.7,ZT+1),(0,ZT+1)]); cut.append(hole.translated(p))
tray=tray.cut(cut); print("tray",tray.isValid(),len(tray.Solids),tray.Volume)
M.put(LK,tray,mass=tray.Volume*2.7e-6,note="eyepiece tray: six pairs of seats, each pair sized to one supplied eyepiece pair (40, 32, 24, 19, 13, 10 mm): 33 mm hole for the 1.25 inch barrel, 2.5 mm deep recess %s mm for the body"%", ".join("%.1f"%(2*EP[f][1]+1.2) for f in order))
# felt rings in the recesses are left out; labels between the two seats of a pair
for f,am in zip(order,mid):
    pl,ink=sticker(24,8.5,2.0,[("%d mm"%f,4.6,0,0)],t=0.15); a=math.radians(am); p=V(202.0*math.cos(a),202.0*math.sin(a),ZT)+C
    m=mat_axes(tuple(p),(-math.sin(a),math.cos(a),0),(-math.cos(a),-math.sin(a),0),(0,0,1))
    M.put("Lbl_Tray_%d"%f,place(pl,m),like=LK,mat="label_white",mass=0,note='sticker "%d mm": seat of this eyepiece pair'%f); M.put("Lbl_Tray_%d_Text"%f,place(ink,m),like=LK,mat="label_ink",mass=0,note="printed text")
for f in order:
    if f==24: continue            # this pair is in the focusers
    e=eyepiece(f)
    for (p,ang),side in zip(pos[f],"AB"):
        T=mat_axes((p.x,p.y,ZT-REC),(-math.sin(math.radians(ang)),math.cos(math.radians(ang)),0),(-math.cos(math.radians(ang)),-math.sin(math.radians(ang)),0),(0,0,1))
        for k,(s,mat,ms,note) in e.items(): M.put("Tray_Eyepiece_%dmm_%s_%s"%(f,side,k),place(s,T),like=LK,mat=mat,mass=ms,note=note or "part of the %d mm eyepiece"%f,lin=0.03)
lv=shp("Pier_TrayLevel").translated(V(-165,-165,0)); M.put("Pier_TrayLevel",lv)      # from +x to the back of the tray
M.save()
