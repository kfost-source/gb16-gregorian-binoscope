import bpy,json,re
FC=json.load(open('/root/w/bom/new.json'))
bpy.ops.wm.open_mainfile(filepath='/root/w/out/GB16_Binocular_Telescope.blend')
n=0;d=[]
for k in ('Sw_CageClamp_1_L','Sw_CageClamp_1_R'): bpy.data.objects.remove(bpy.data.objects[k],do_unlink=True)
for k,p in FC.items():
    o=bpy.data.objects.get(k)
    if o is None: print('missing',k);continue
    for key,prop in (('standard_part','StandardPart'),('asm','Assembly'),('note','Note')):
        v=(p.get(prop) or '').strip();w=o.get(key,'')
        if v!=(w or ''):
            if key!='standard_part' and not v: continue
            d.append((k,key,str(w)[:50],v[:50]));n+=1
            if v:o[key]=v
            elif key in o:del o[key]
json.dump(d,open('/root/w/bom/bldiff.json','w'),indent=0);print('changed props',n)
t=bpy.data.texts['README_GB16'];s=t.as_string()
def cut(a,b,new):
    global s
    i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
def sub(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
cut('QUICK-RELEASE CARBON CAGE','CUTAWAY VIEW','''TAKING IT APART (design of 28 December 2026: 9 steps, 11 hand levers, no tools; calculated only, nothing built or tested)
  1 Eyepieces into the tray on the pier.   2 Tube level, red altitude lock (Alt_ServiceLock) in.
  3 Mains cable off at the pier (Pwr_MainsPlug, a locking plug).
  4 Carbon cage, 22 kg: four cam levers (Cage_Clamp_Lever_2/3), then straight forward. Two pins (Cage_LocatorPin_*) bring it
    back to the same place; the heater contacts and the camera's power connector part by themselves.
  5 Mirror housing, 71 kg: one red lever on each fork arm (Alt_TubeLatch_*), then straight up. Its tapered steel lugs (Tube_Lug_*)
    sit in cradles (Alt_Receiver_*) that turn in the arms and stay there. Use a lift.
  6, 7 Fork arms, 16 and 25 kg: one red lever each (Fork_ArmLatch_*), which turns two linked latches; then up.
  8 Legs, 13 kg each: a block under the hub first, then one red lever each (Base_LegLatch_*).   9 Pier unit, 87 kg: use a lift.
  BEFORE the cage comes off: lock in, a quarter turn clockwise until it clicks, then turn the tube nose-up by hand until it rests on
  the pin. Without the cage the tube is heavy at the back. The motors do not hold it.
  The handles sit where the complete tube balances; without the cage the housing's weight is 0.15 m behind them, so its back must be held up as well.
  The altitude drive and the encoder stay in the arms, closed all round; each arm has two bearings.
  Connectors that mate by themselves: 26 contacts at the tube (Tube_QD_*, Alt_QD_*), 44 at the foot of each arm (Fork_ArmPlug_*, Fork_ArmSocket_*).

SAFETY LOOP
  Both motors are off unless the four cage clamps are closed (Sw_CageClamp_*), both tube latches are home (Sw_TubeLatch_*), the red lock is
  pulled right out (Sw_AltLock) and the tube and arm connectors are mated. One 12 V wire runs through all of them, so a broken wire also stops
  the motors. The altitude motor also needs the right arm's connector (signal ANVIL_OK). They stay off until Resume is pressed. Designed only; the program has been tested on a PC, not on a telescope.
  The camera's cable has a bend-relief boot at its plug and a clamp on the carbon tube (PSC_Relief_*).

''')
sub('Tube with trunnions and the tube side of the altitude drive 100.3 kg; complete instrument 259.1 kg','Tube with cage 93.2 kg, 102.3 kg with the cradles, spindles and clutch that turn with it; complete instrument 262.2 kg')
sub('out of balance 0.57 N.m','out of balance 0.83 N.m');sub('the same 2,221 telescope','the same 2,195 telescope')
sub('removable rear cover with six hand knobs','rear cover in two halves with six hand knobs');sub('ODU push-pull tube connector on the altitude axis','self-mating connectors at the tube and the arms')
sub('(40 / 32 / 15 / 10 mm eyepieces'if 0 else 'paired seats for the 40 / 32 / 15 / 10 mm eyepieces','paired seats for the 40 / 32 / 15 / 10 mm eyepieces')
t.clear();t.write(s)
for q in re.findall(r'.*(?:ODU|six cam|2,2\d\d).*',s):print('left:',q)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath='/root/w/out2/GB16_Binocular_Telescope.blend',compress=True,copy=True)
