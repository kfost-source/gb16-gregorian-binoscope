import csv,re
R=r"C:/GB16/cad/out/"
p=R+"BOM_revN.csv"; s=open(p,encoding="utf-8",newline="").read()
def sub(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
sub("24 mm, 220x, 68 deg apparent field assumed, field stop 27.0 mm; matched pair: focal lengths within 0.2 %, barrel diameters within 0.004 mm, optical axis centred within 0.005 mm, 1.25 in barrel, body <= 48 mm over its whole height (docs/Eyepiece_Purchase_Spec.md) [HUMAN product choice, OI-033]",
    "Tele Vue Panoptic 24 mm, 220x, 68 deg apparent field, field stop 27.0 mm; pair to be matched by test (docs/Eyepiece_Purchase_Spec.md); body 48.3 mm, 0.3 mm over the 48 mm limit, and eye relief 15 mm against 17 mm: accepted by the owner's choice of 27 December 2026")
sub("one of the six pairs supplied","one of the five pairs supplied (40, 32, 24, 15, 10 mm)")
open(p,"w",encoding="utf-8",newline="").write(s)
p=R+"Joints_revN.csv"; L=open(p,encoding="utf-8",newline="").read(); nl="\r\n" if "\r\n" in L else "\n"; L=L.split(nl); out=[]
new={'seated,"Alt_QD_LockRing","Alt_BearingCover_L",""':'seated,"Alt_QD_LockRing","Alt_BearingCover_L","on the collar, 6.5 N.m"',
 'fitted,"Alt_QD_Receptacle","Alt_BearingCover_L","in the encoder cup"':'fitted,"Alt_QD_Receptacle","Alt_BearingCover_L","from inside, in the 20.1 mm cut-out of the 4 mm panel, 18.1 mm across the flats"',
 'thread,"Alt_QD_LockRing","Alt_QD_Receptacle","hand tight, holds the receptacle in the cup"':'thread,"Alt_QD_LockRing","Alt_QD_Receptacle","M20 x 1, 6.5 N.m, holds the receptacle in the cup"',
 'fitted,"Alt_QD_Plug","Alt_QD_Receptacle","push-pull latch; pull the release ring to part it"':'fitted,"Alt_QD_Plug","Alt_QD_Receptacle","push-pull latch; pull the grooved sleeve straight out to part it"',
 'slide,"Alt_QD_ReleaseRing","Alt_QD_Plug","pull ring"':None,
 'clamped,"Alt_QD_PlugCollet","Alt_QD_Plug","cable collet"':'fitted,"Alt_QD_PlugCollet","Alt_QD_Plug","bend relief pushed over the groove of the plug\'s back nut"',
 'clamped,"Cbl_Tube_Fork","Alt_QD_PlugCollet","strain relief"':'fitted,"Cbl_Tube_Fork","Alt_QD_PlugCollet","bend relief"\0clamped,"Cbl_Tube_Fork","Alt_QD_Plug","collet inside the plug"',
 'clamped,"Cbl_Tube_Twist","Alt_QD_Receptacle","wires crimped into the contacts"':'clamped,"Cbl_Tube_Twist","Alt_TwistClip","the wires fan out to the solder cups behind the clip"\0bonded,"Cbl_Tube_Twist","Alt_QD_Contacts","24 wires soldered; the last 5 mm are not drawn"',
 'bought,"Alt_QD_Insert","Alt_QD_Receptacle","contact insert, keyed"':'bought,"Alt_QD_Insert","Alt_QD_Receptacle","contact insert, coding 1"'}
seen=set()
for l in L:
    if l in new:
        seen.add(l)
        if new[l]: out+=new[l].split("\0")
    elif "Tray_Eyepiece_13mm" in l or "Lbl_Tray_13" in l: continue
    else: out.append(l.replace("Tray_Eyepiece_19mm","Tray_Eyepiece_15mm").replace("Lbl_Tray_19","Lbl_Tray_15"))
print("not found",set(new)-seen,"dup",len(out)-len(set(out)),len(L),len(set(L)),len(out))
# the twist clip already holds the twist lead: keep one row
i=[k for k,l in enumerate(out) if l.startswith('clamped,"Cbl_Tube_Twist","Alt_TwistClip"')]
for k in i: del out[k]
open(p,"w",encoding="utf-8",newline="").write(nl.join(out)); print("joints",len([l for l in out if l])-1)
