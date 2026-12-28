S={}
N={}
for s in 'LR':
    for k,L in zip(range(1,9),(40,35,30,35,35,30,35,40)): S[f'Scr_Trunnion_{k}_{s}']=f'ISO 10642 - M8 x {L} - A2-70'
    for k in range(1,5):
        S[f'Scr_TubeLug_{k}_{s}']='ISO 4762 - M8 x 25 - 12.9'; N[f'Scr_TubeLug_{k}_{s}']='M8 x 25 class 12.9, shortened to 23 mm; holds the lug to the flange; stays on the tube'
    for k in range(1,7): S[f'Scr_Spindle_{k}_{s}']='ISO 10642 - M6 x 12 - 10.9'
    for k in range(1,6): S[f'Scr_ArmLatchPlate_{s}{k}']='ISO 10642 - M4 x 10 - A2-70'
    S['Alt_Seal_'+s]='V-ring seal for a 68 mm shaft (V-70A), nitrile'
    S['Fork_ArmPlug_Shell_'+s]='D-sub, high density, 44 pins, solder cup, machined contacts, IP67: NorComp 780-M44-103L001 or equal; float mounting to be settled with the maker; cover when apart: NorComp 967-025-CAP or equal'
    S['Fork_ArmSocket_Shell_'+s]='D-sub, high density, 44 sockets, solder cup, machined contacts, IP67: NorComp 780-M44-203L001 or equal; float mounting to be settled with the maker; cover when apart: NorComp 967-025-CAP or equal'
S['Scr_TrunnionStopDog_3_L']='ISO 4762 - M4 x 25 - 12.9'
for k in (1,2): S[f'Scr_AltDrivePlate_{k}']='ISO 4762 - M5 x 16 - A2-70'
S['Tube_QD_Shell']='D-sub, high density, 26 pins, solder cup, machined contacts, IP67: NorComp 780-M26-103L001 or equal; float mounting to be settled with the maker; cover when apart: NorComp 967-015-CAP or equal'
S['Alt_QD_Receptacle']='D-sub, high density, 26 sockets, solder cup, machined contacts, IP67: NorComp 780-M26-203L001 or equal; float mounting to be settled with the maker; cover when apart: NorComp 967-015-CAP or equal'
S['Pwr_MainsInlet']='Neutrik powerCON TRUE1 TOP inlet NAC3MPX-TOP: 2 + earth, 16 A 250 V (UL: 20 A), may be parted under load; IP65 with the sealing cover SCNAC-MPX'
S['Pwr_MainsPlug']='Neutrik powerCON TRUE1 TOP cable connector NAC3FX-W-TOP'

for s in 'LR':
    N['Fork_ArmLatch_Shaft_'+s]='latch shaft of the fork arm, 17-4PH: its cam turns out of the dovetail under a hardened ledge of the beam and pulls the foot down with about 2.5 kN (5 kN together with the rear one); past centre, so it cannot open by itself'
# the side clamps went with the four-lever cage: their two switches must go as well
DROP=['Sw_CageClamp_1_L','Sw_CageClamp_1_R']
for s in 'LR':
    N['Cage_Lug_'+s]='6061-T6 lug bonded and screwed to the side of the housing; carries the locating pin; face machined flush with the front plate. The slot and pocket of the former side clamp stay empty (the cage has four clamps, at the top and bottom lugs)'
    for k in (2,3): N[f'Cage_Pad_{k}_{s}']='seating pad, stainless 1.4301, 24 x 3 mm, in the ear; the two pads of a tube are lapped flat together after bonding'
    N['Tube_RearFlange_'+s]="6061-T6, bonded to the carbon tube: bore 448.6 mm on the tube's 448 mm outside, 33 mm long, 0.3 mm glue line; two ears carry the quick-release clamps of the cage, the third the seat of the locating pin; the ring stands 0.5 mm off the housing and the tube's end 1 mm, only the two pads and the pin touch"
    N['Tube_'+s]="clear-coated outside, flocked inside; its rear end is trimmed 1 mm clear of the housing's front plate, so that only the clamp pads and the locating pin touch"
    N['Fork_ArmSocket_Contacts_'+s]='44 sockets'
N['Cbl_Loop_L']='safety loop, left half, 1.7 m: one 0.25 mm2 wire in a 2.4 mm sheath, 12 V through a 1 kohm resistor in the tube junction box, through the two clamp switches of this side one after the other, joined to the other half at the top. A broken wire, a short to the frame or an open connector stops the motors like an open clamp'
N['Cbl_Loop_R']=N['Cbl_Loop_L'].replace('left half','right half')
N['Fork_ArmPlug_Shell_R']='connector in the foot of the arm, mates by itself when the arm drops in: altitude motor (contacts in parallel), safety loop, and a link between two pins that gives the control board its ANVIL_OK signal (J20 pins 1 and 2), so the altitude motor only runs with this arm in place'
N['Fork_ArmSocket_Shell_R']='connector in the end of the cross-beam, float mounted: altitude motor (contacts in parallel), safety loop and the ANVIL_OK link to J20 pins 1 and 2'
N['Cbl_Beam_R']='right arm connector to the controller, inside the cross-beam: altitude motor to J4, ANVIL_OK link to J20, safety loop'
N['Fork_StopGuard_R']='rev L (P5-SAF-9): lower half-ring guard of the altitude stop slot, 2 mm 5052, edges broken; band r 94-96 across the slot, lip to r 80; 2 mm from the flange rim and from the dog; port for the fixed stop at -5 deg'
for k in (1,2): N[f'Scr_DockAnvil_R{k}']='holds the fixed stop at -5 deg; wire thread insert DIN 8140 in the arm'
N['Lbl_L17']='sticker "Docking Anvil": white polyester vinyl with clear laminate, 0.12 mm, rounded corners, stuck to Fork_Arm_R and following its surface; names the stop at -5 deg, which is fixed since the quick release (28 December 2026) and no longer fitted by hand'
N['Tube_QD_Pins']='26 pins; the one of the safety loop is shorter, so the drives are off before any other contact opens'
