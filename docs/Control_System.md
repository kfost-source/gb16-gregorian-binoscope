# GB-16: control system (CAD revision G, controller board P1 (rev L hardware); electronics, firmware and controls updated to design revision M; see sections 13 and 14)

> **Design revision J (2026-12-15).** The Stage 3 electronics, firmware and controls changes are in the board script,
> the firmware settings and two new control-law modules. Section 12 lists them; the tables of section 4 and the wiring
> list are updated. Sections not touched by revision J still describe revision G/H.

> **Quick release (28 December 2026).** The leads of tube and arms now part by themselves when tube or arm is lifted out: a 26-contact connector at the tube and a 44-contact one at the foot of each arm (section 7). The safety loop runs through four cage clamps,
> both tube latches, the lock and these connectors (section 9). The docking anvil is fixed and its switch is gone; a link in the right arm's plug gives ANVIL_OK. Board, circuit and program are unchanged.

How the telescope finds and follows objects: the encoders, the drive electronics, the controller board and
its box, the power supply, the cabling through both axes, and the firmware. Section 11 lists what is
designed and checked, and what is not yet built or tested.

## Summary

- **Go-to and tracking** run on a mount computer (Teensy 4.1) with the open-source telescope firmware
  OnStepX in its alt-azimuth mode. It drives the two stepper motors through TMC5160 drivers at 256
  microsteps and serves a phone, tablet or computer over Wi-Fi (SkySafari, Stellarium, ASCOM, INDI) and
  the hand controller. By its documentation the hand controller alone carries about 14,000 objects
  (Messier, Caldwell, NGC, IC, bright stars); a planetarium app adds its own catalogues.
- **An absolute encoder on each axis itself**, beyond worm and clutch: Celera Motion IncOder Midi Ultra,
  100 mm, 20 bit. The mount knows where it points from the moment it is switched on, and a hand push or
  a slipped clutch does not lose the alignment. Both encoders are in the CAD model 1 : 1 from the maker's
  drawing; hole pattern and cable outlet are now as that drawing gives them (section 2).
- **The controller sits on the fork**, in a sealed die-cast box under the cross-beam. Only the 24 V
  supply and the four leads of the azimuth motor cross the azimuth axis, through a slip ring. The lead
  to the tube crosses the altitude axis inside the hollow left trunnion. No cable hangs anywhere.
- **The board is routed and passes KiCad's design-rule check** with no error, no warning and no
  unconnected pad: 120 parts, 103 nets, 2,413 track segments, 294 vias, four layers. Manufacturing
  files are written (section 4).
- **The driver for the encoders is written** and checked against a bit-level model of the encoder's
  frame, 19 of 19 checks. It is not run on hardware (section 9).
- **Power:** a sealed 24 V, 199 W mains adaptor on the pier (Mean Well OWA-200U-24), section 6.
- **Simulated performance** with the mount's geometry, these encoders and these drives: after a two-star
  alignment, with the instrument's own three error terms stored at the factory, 95 % of go-to targets
  land within 1.6 arcminutes of the centre of a 17.6-arcminute field, and every one inside the field.
  After a hand push of 8° the mount knows where it points to within half an arcminute, and one go-to
  brings the object back in 8.0 s at the 2°/s slew cap of revision M (6.7 s at the former 4°/s; section 8).
- **Not done:** no board has been built, and the firmware has not run on hardware; section 11.
- **Alignment without a finder (December 2026).** The telescope has no finder. The go-to is aligned by asking the observer
  which group of stars is in view, then refined with stars in the main eyepiece ([Star_Alignment.md](Star_Alignment.md); simulated only).
  In the current model the Remote Slew box holds the routed board with its modules, plugs and harness, and the weather probe
  sits in a louvred radiation shield (`docs/Current_Model_Changes.md`).

![The routed board, rendered by KiCad](../electronics/kicad/plots/board_oblique.png)

## 1. Architecture

| | Where | What |
|---|---|---|
| Mount computer | controller box | Teensy 4.1 with OnStepX: pointing model, go-to, tracking rates, step timing |
| Network and encoders | controller box | ESP32 module with the OnStep Smart Web Server: Wi-Fi, Bluetooth, web page; reads both axis encoders and passes the angles to the mount computer |
| Motor drivers | controller box | two SilentStepStick TMC5160 modules on sockets, set by the firmware over SPI |
| Altitude motor and encoder | right and left fork arm | cables inside the arms and the cross-beam |
| Azimuth encoder | inside the cross-beam, on the axis | stator on the fork, rotor on a fixed standpipe |
| Slip ring | in the standpipe, on the axis | 24 V supply and the azimuth motor |
| Azimuth motor, 24 V inlet | pier flange, under the drive cover | the only electrical parts on the mount that do not turn with the fork |
| Tube: fans, heaters, sensors | junction box on the rear of the bulkhead | fed by a lead through the left trunnion |
| Mains adaptor | bracket on the lifting column | everything on the telescope side of it is 24 V |
| Hand controller | cradle on the cross-beam | rev M (D-033): **wired** industrial handset on the handset port J13, no radio, no battery; the cradle charging contacts (J14) are not used. Up to rev L: wireless, charged in the cradle |

Why the controller is on the fork: the two encoders, the altitude motor, the handset and the tube's fans
and heaters all turn with the fork. With the electronics there too, the azimuth axis is crossed by seven
conductors: supply, return, a bonding lead and the four motor leads. Encoder signals never pass a sliding
contact.

Why 24 V: the drivers and regulators on the board are rated to 35 and 36 V, the lifting column is a
24 V unit, and at this gear ratio the motors reach the design slewing speed of 4°/s on 24 V with torque
to spare (section 8).

## 2. Encoders

**Chosen: Celera Motion (Zettlex) IncOder Midi Ultra INC-3H-100-201001-BIS3-AFL42.1.6-5-S**, the same
part on both axes. The code reads: screw-mount stator and rotor of the ultra-accuracy range, 100 mm,
20 bit, BiSS-C single turn, sealed low-profile outlet with leads (AFL42) 1.6 m long, 5 V, standard
finish. Every field is a code of the maker's ordering table; 1.6 m is a made-to-length variant of the
0.6 m standard lead, which the table allows.

| | |
|---|---|
| Principle | inductive, absolute over the full turn, no bearings and no contact between its two rings |
| Size | 100 mm outside; rotor bore 50.0 mm, stator bore 50.8 mm; 16.5 mm over both rings with their 1.10 ± 0.10 mm air gap |
| Resolution and accuracy | 20 bit (1.24″ per count); 40″ or better over the turn |
| Output and supply | BiSS-C on RS-422, clock 600 kHz to 2 MHz; 5 V (4.5 to 32 V), less than 100 mA |
| Environment | IP67, −45 to +85 °C |

Why this one: a telescope stands in dew. Optical and magnetic rings need a clean gap or a sealed
housing; the inductive encoder needs neither. Its two flat rings need no bearing and no coupling,
tolerate 0.1 mm of gap error, and its large bore lets the slip ring pass through the middle on the
azimuth axis, and the lead of the tube on the altitude axis. The 40″ of absolute error is slowly varying
round the circle, and the pointing model takes most of it out with the other mount errors.

### What the maker's documents settle, and what was wrong in revision F

The maker's product guide (Midi Ultra, revision 4.11.10, pages 7, 22 and 26) was read again for the two
points left open in revision F, and the model corrected:

| | Revision F | Maker's drawing | Revision G |
|---|---|---|---|
| Fixing screws | 4 × M2.5 on a 55.5 mm circle, drawn 45° from the zero position | 4 × M2.5 on 55.5 mm, the first 30° from the zero position | as the drawing |
| Dowels | two, 30° either side of the zero position | two 3 mm dowels on the same circle: one on the zero position, one opposite | as the drawing |
| Cable outlet | a block on the back of the stator opposite the zero position, cable leaving radially | a block 22 × 8 × 4 mm on the back of the stator, a quarter turn from the zero position, 39 mm from the axis; the leads leave it **along the axis**, away from the rotor | as the drawing |
| Lead | a sheathed cable of about 5 mm | AFL42 is six single PTFE-covered wires in three twisted pairs, no sheath, no screen, 0.6 m as standard, bending radius 10 mm | six wires in a braided sleeve, 1.6 m |

The axial outlet is the one that mattered: in revision F the stator lay flat on its seat with 0.5 mm
above the block, which left no room for leads that come straight out of it. Both mounts are changed:

- **Azimuth.** The seat under the stator is 18 mm thick instead of 8, with a slot 15 mm deep: 4 mm for
  the block and 11 mm for the leads to turn outward at their 10 mm radius. Rotor, hub, standpipe and
  slip ring stand 10 mm higher; they still clear the hatch by 21 mm.
- **Altitude.** The cup over the left trunnion is 11 mm deeper, so that there are 16 mm behind the
  stator. The stator stands on a slotted boss, and the leads drop through a pocket into the tail of the
  cup and from there into the arm.

**No CAD model of this part exists to check against.** The maker's download list holds two models for
the 100 mm size, the plain rotor and the external-mount stator; neither is the screw-mount format used
here, and none has the cable outlet. Its drawing is marked not to scale. It leaves one thing open: the
hand of the rotor's screw pattern (the rotor is drawn in hidden lines, seen through the stator). So
that this cannot stop an assembly, every seat is tapped for both hands: eight M2.5 holes, four used.
A model of this exact part should be asked of the maker with the first order.

**Altitude.** The rotor sits on a small hub on the end of the left trunnion, the stator in the cup that
closes the left bearing head. The rotor is turned so that the four screws that hold the hub fall midway
between its own screw holes and clear of its dowels.

**Azimuth.** The encoder is on the axis, inside the cross-beam. A standpipe, bolted to the pier flange,
comes up through the drive tube. A hub on its top carries the rotor, which therefore stands still. The
stator lies on its seat on the floor of the beam and turns with the fork. Shims under the hub set the
air gap. A 108 mm hatch in the top of the beam gives access.

![Azimuth encoder and slip ring on the standpipe](../cad/out/views/38_azimuth_encoder_and_slip_ring.png)

## 3. Drive electronics

- **Motors:** plain NEMA 23 steppers, 3.0 N·m holding torque, 4.2 A, 113 mm long, without an encoder
  of their own: the axis encoders see the sky side of worm and clutch, which a motor encoder cannot.
- **Drivers:** Analog Devices (Trinamic) TMC5160 on Watterott SilentStepStick modules (order no.
  201899-001), 10 to 35 V, up to 3 A r.m.s. They plug into sockets, so a driver can be changed in the
  field. The firmware sets the current over SPI: 2.0 A for slewing, 1.0 A for tracking, which needs far
  less torque and then runs cooler and quieter.
- **Steps:** 256 microsteps while tracking (0.050″ a step in azimuth, 0.077″ in altitude); the firmware
  changes to 16 microsteps for slewing, so that 4°/s is 18,000 steps a second instead of 290,000.
- **The azimuth motor is driven through the slip ring.** Its four leads each use two 2 A rings in
  parallel, so each ring carries 1.0 A r.m.s.

## 4. Controller board P1 (`electronics/`)

A 160 × 120 mm four-layer carrier for plug-in modules.

![Block diagram of the controller board](../electronics/out/GB16_Controller_P1_block.png)

| Block | Parts | Notes |
|---|---|---|
| Supply input | J1, fuse F1 (8 A), bidirectional suppressor at the fused inlet (rev J), Q1 and Q2 back to back, zener, 2 × 470 µF, suppressor | Q1 blocks a reversed supply. Q2 is the power switch: the push-button on the box only pulls the two gates low, so it carries milliamperes. The gate network turns the transistors on over a few milliseconds and limits the inrush |
| Regulators | U1, U2 (5 V) and U3, U4, U8 (12 V) switching modules, U5 linear (C grade, −40 °C, rev J) | 5 V logic, 5 V handset charger, 12 V fans, 12 V dew heaters, 12 V accessory (rev J), 3.3 V |
| Mount computer | MOD1 Teensy 4.1 | on sockets; fed from the 5 V rail through a diode so that its USB port and the board never feed each other |
| Wi-Fi and encoders | MOD2 ESP32-DevKitC-32UE, U6 and U7 RS-422 transceivers | two BiSS-C ports with termination, surge protection and a resettable fuse in each encoder supply |
| Encoder links | eight 0 Ω positions, four fitted | fitted: the ESP32 reads the encoders. Moved to the open positions: the Teensy reads them (section 9) |
| Motor drivers | DRV1 azimuth, DRV2 altitude; DRV3, DRV4 fine stage x, y (rev J) | pull-ups keep all four disabled while the computer starts; DRV3/DRV4 run the TMC5160's own positioning mode with a home switch each |
| Outputs | Q3 to Q8 | six switched 12 V outputs with freewheel diodes: fans, two M2 heaters, two eyepiece heater straps (rev J), accessory |
| Other ports | GPS header, pressure and temperature sensor (probe outside the box from rev J), one-wire bus for mirror and structure temperature sensors, wired handset, cradle charging, Program button (rev J) | CAN and the three spare inputs removed in rev J; every accessible line has a suppressor |
| Operator | red ring light of the power switch (rev J), buzzer | the ring is off while the computer is in reset (rev J), switched and dimmed by the firmware's status pin |

Supply rails, with every load on at once (design revision L; Stage 4 fan regulator 2 A and fine-stage 0.25 A per driver included):

| Rail | Source | Loads | Margin |
|---|---|---|---|
| 24 V (fused 8 A) | 8.0 A | 5.77 A | 28 % |
| 5 V logic | 1.5 A | 1.08 A | 28 % |
| 5 V handset (rev M: no battery to charge; allocation kept, board unchanged) | 1.5 A | 1.10 A | 27 % |
| 12 V fans (TSR 2-24120, Stage 4) | 2.0 A | 0.88 A | 56 % |
| 12 V dew heaters (2 × 2 W M2, 2 × 1.5 W eyepiece) | 1.0 A | 0.59 A | 41 % |
| 12 V accessory (rev J) | 1.0 A | 1.00 A (the user's limit) | 0 % |
| 3.3 V (rev L: + 0.33 mA anvil-switch pull-up) | 0.8 A | 0.160 A | 80 % |

Revision M: the board is not re-spun (rev L hardware, OI-072), so every rail allocation is unchanged [CALC,
`dvp/stage6/revM/elec/scripts/power_budget_revM.py`]. The wired handset (D-033) has no battery: the 1.1 A charging load on the
5 V handset rail (5.5 W) is no longer drawn, though it stays in the allocation. The 24 V budget of the one mains cord is in section 6.

Revision L allocation: 5.77 A at 24 V, 138.5 W, against the 199 W adaptor: margin 30.4 % [CALC, unchanged from Stage 4;
`dvp/stage5/revL/elec/scripts/power_budget_revL.py`]. The rev L additions draw 0.33 mA (pull-up, switch closed); test pads,
J20 and coding parts draw nothing.

Revision J, allocation method (every regulator at its rating): 5.07 A at 24 V, 122 W, against the 199 W adaptor.
Bottom-up worst case (both axes slewing, fine stage moving, heaters at 100 %, accessory 1 A): 79.0 W at 20 °C; tracking
with heaters at 100 % and no accessory: 29.9 W (`dvp/stage3/integration/revJ_elec/power_budget_revJ.json`).

### Changes to the circuit and placement in this revision

- **The two driver modules are turned half a turn**, so that their motor row faces the motor connectors
  on the board edge and no motor track crosses a row of pins. The motor connectors J3 and J4 now carry
  the phases in the order of the driver's pins: 1B, 1A, 2A, 2B. **This changes the wiring list.**
- **Encoder links** added (above).
- **Parts changed** after the check of order numbers (section 11): the 470 µF capacitors are 12.5 mm
  in diameter, not 10; the 12 V regulators are Traco TSR 1-24120, because the Murata type is no longer
  recommended for new designs; the encoder fuses are a 0.5 A type of under 0.75 Ω, so that the encoder
  keeps its 4.5 V; buzzer, Schottky diode and fuse have current order numbers.
- Every part with through-hole pins sits on the routing grid, an eighth of the 2.54 mm pin pitch.

### Routing

![Routing: both outer layers, vias, and the 24 V island of the power plane](../electronics/out/GB16_Controller_P1_routing.png)

| | |
|---|---|
| Layers | component side: tracks; ground plane; power plane (3.3 V, with a 24 V island under the regulators); solder side: tracks. 35 µm copper on all four |
| Footprints | KiCad's standard library for 116 of the 120 parts; the four module sockets (three kinds) are in a library of the project |
| Power path | 24 V from the terminal through fuse and both transistors is laid by hand, 2.0 to 2.4 mm wide, and goes down into the 24 V island through seven 0.6 mm vias |
| Other tracks | motors 1.0 mm; supplies 0.6 mm; ground and 3.3 V stubs 0.4 mm to a via into their plane; signals 0.25 mm; clearance 0.2 mm; vias 0.8 / 0.4 mm |
| Result | 2,413 track segments, 7.8 m; 294 vias; every connection made |

The tracks were not drawn by hand. `electronics/gb16_router.py` is a maze router written for this
board: a grid of 0.3175 mm, eight directions, two layers, with a preferred direction on each. When a
connection finds no way, the tracks in its way are taken up, it is laid, and they are routed again
(nine times on this board). It takes 40 seconds. Its result is then given to KiCad, which is the judge.

### KiCad's design-rule check

Run with `kicad-cli pcb drc` of KiCad 10.0.9 on the finished board, all severities:

| | |
|---|---|
| Errors | 0 |
| Warnings | 0 |
| Unconnected pads | 0 |
| Footprint errors | 0 |
| Rules | clearance 0.2 mm, track 0.2 mm, via 0.6 mm with 0.3 mm hole and 0.13 mm ring, hole to copper 0.25 mm, copper to edge 0.4 mm, at least two spokes on every plane connection |

The check also compares every footprint with its library copy. Before routing, each library footprint
was laid over the footprint the circuit script had drawn: all 120 agree in pin order, and their pads lie
within 0.23 mm (the library's SOIC pads are longer). That comparison is `electronics/kicad/footprint_check.txt`.

Two things the check found on the way, both fixed: the reservoir capacitors of the drivers overlapped
the courtyard of the driver sockets by 0.2 mm, and a row of designators lay on neighbouring outlines.

What the check does not cover: there is no KiCad schematic, so KiCad cannot compare the board with a
circuit diagram. The netlist comes from the circuit script, which has its own rule check (unconnected
pins, two outputs on one net, undriven inputs, voltage ratings, the current budget of each rail):
120 parts, 103 nets, no finding. Signal integrity and heat were not simulated.

### Files

| File | What it is |
|---|---|
| `electronics/kicad/GB16_Controller_P1.kicad_pcb`, `.kicad_pro` | the routed board as a KiCad 10 project, with its rules and net classes |
| `electronics/kicad/fab/` | Gerber files for the four copper layers, masks, paste, silkscreen and outline; drill files with maps; placement file; IPC-D-356 netlist for the bare-board test |
| `electronics/kicad/GB16_Controller_P1.step` | the board with its parts as a 3D model |
| `electronics/kicad/plots/` | each copper layer and the assembly side as PDF; two rendered pictures |
| `electronics/kicad/drc.rpt` | the report of the design-rule check |
| `electronics/out/GB16_Controller_P1_drawings.pdf` | six sheets: block diagram, board layout, every connector pin, every module pin, rails and build notes, routing |
| `electronics/out/GB16_Controller_P1_BOM.csv` | parts list |
| `electronics/out/GB16_Controller_P1_netlist.csv`, `.net` | the netlist, as a table and in KiCad's format |

`electronics/make_board.ps1` runs the whole chain: circuit script, KiCad project, router, design-rule
check, manufacturing files.

## 5. Enclosure and its place on the mount

- **Box:** Hammond 1550Z124F, die-cast aluminium with a flanged base, IP68, 223 × 147 × 55 mm.
- **Place:** under the cross-beam on the observer's left, lid down. It turns with the fork and stays
  inside the outline of the beam.
- **Sealing:** the box sits on a 1.5 mm gasket that covers its whole flange. The cable port, a 22 mm
  hole through the floor of the box and the floor of the beam, is inside that gasket: the cables go
  straight up into the beam and no cable gland is needed.
- **Board:** on four 10 mm standoffs under the floor of the box. Every plug goes in from below, toward
  the open lid.
- **On the observer's side:** the power switch with its ring light (EAO 82-6151.2114 from rev J: red ring; was .2154, white; stainless, 24 V
  ring, 33.5 mm deep behind the wall), an M12 service socket wired as USB (binder 86 0232 0002 00005),
  and an M12 accessory socket (binder 86 0232 0002 00008) that carries the spare switched 12 V output
  and the CAN bus. **On the outboard end:** the Wi-Fi antenna. **On the inboard end:** a
  pressure-equalising vent (Gore PMF100320 with nut M10510-009).
- The socket that revision F called "tube" is this accessory socket now: the lead of the tube leaves
  the box through the cable port with the others (section 7).
- **Heat:** about 8 W while tracking. A closed aluminium box of this size runs roughly 10 K above the
  air around it at that power, which is an estimate to be measured on the prototype.

![Controller box with the lid off, seen from below](../cad/out/views/40_controller_open.png)

## 6. Power supply

**Chosen: Mean Well OWA-200U-24** for 100 to 240 V mains, and its sister **OWA-200E-24** for 230 V
countries.

| | |
|---|---|
| Output | 24 V, 8.3 A, 199 W; ±4 %; ripple 150 mV |
| Load here | 98 W at most, 31 W while tracking: half its rating |
| Sealing | potted, no fan, body IP67 |
| Safety | class II (no earth needed); OWA-200U: UL 62368-1; OWA-200E: EN 61558-1 and -2-16, EN 60335-1 |
| Temperature | −40 to +70 °C; full power to 40 °C. Below −25 °C the U type must be on 230 V |
| Size | 195 × 68 × 39.5 mm, 1.32 kg; two lugs with 4.5 mm holes, 185 × 58 mm apart |
| Leads | mains 1.5 m with moulded plug; 24 V lead 1.0 m |
| Warranty | 5 years |

Why this one. The telescope is used outdoors at night, in dew, by private owners. With a finished and
approved adaptor, everything on the telescope side is 24 V, and the instrument itself needs no mains
approval. Of the sealed, fanless adaptors found, this is the only family with approvals for consumer
equipment; the sealed supplies sold for lighting are approved as lamp drivers and come with bare leads.
Its 199 W is twice the largest load, which leaves room for whatever is later hung on the accessory
socket. Up to revision L the lifting column kept its own supply and control box. From rev M (D-036) the lifting column runs
on a 24 V controller fed from this adaptor through a load-priority switch (column ≤ 5.0 A, only while the instrument draws
≤ 2.5 A and no slew runs): one mains cord.

**Power budget of the one mains cord (rev M, D-036)** [CALC, `dvp/stage6/revM/elec/scripts/power_budget_revM.py`]. The
fixed-side load-priority switch (at the adaptor bracket) measures the instrument branch and closes the column branch only
while the instrument draws ≤ 2.5 A and COLUMN_INHIBIT is released; the column controller limits itself to ≤ 5.0 A [HUMAN
H-037 part]. The adaptor gives 199 W / 24 V = 8.29 A.

| Case | 24 V current | Power | Adaptor margin |
|---|---|---|---|
| Instrument alone, every regulator at its rating (as rev L) | 5.77 A | 138.5 W | 30.4 % |
| Column running: instrument at the 2.5 A permit limit + column at its 5.0 A limit | 7.50 A | 180.0 W | **9.5 %** |
| For comparison, no priority switch: 5.77 A + 5.0 A | 10.77 A | 258.5 W | −29.9 % (overload) |

The column itself is estimated at 3.2–5.4 A [EST, decisions P6-DEC-2]. Stopping the column is the safe state. COLUMN_INHIBIT:
the firmware releases it only while no slew runs or waits in its 2 s warning (`gb16_column_permit`); the board P1 rev L has no
free routed pin, so `GB16_COLUMN_INHIBIT_PIN -1` until the next board (OI-072). Until then the priority switch alone protects
the adaptor, and the manual says not to run the column while the mount slews. The adaptor is to be an industrial grade
≥ 199 W 24 V type (D-033) [HUMAN part, H-034 FIT data].

What it lacks, plainly:

- **Two part numbers, not one.** The U type has North American approval and plug; the E type has the
  European ones and runs on 180 to 264 V only. No version with a British plug was found: for the UK
  the unsealed Mean Well GST160A24 (one type for all three markets, IEC inlet) is the fallback until
  the maker confirms one.
- **Only the body is sealed.** The mains plug is not; it belongs in a dry socket or a weatherproof
  box, as with any outdoor appliance.
- **Its own 24 V plug is not used.** The lead is cut and fitted with an M12 power plug (Phoenix Contact
  1418052) for the inlet under the pier flange (Phoenix Contact 1424136): pins 1 and 4 are +24 V, pins
  2 and 3 are 0 V, two conductors each. Cutting the plug off is a change to an approved part; the
  cleaner way for production is to order the adaptor from the maker with this plug, which it offers
  from a minimum quantity.
- Above its rating it switches off and retries, where a laboratory supply would limit the current. The
  board's soft start is there for this; it is to be tried with the real drivers at −20 °C.

**On the instrument.** The adaptor is screwed to a bracket on the fixed part of the lifting column,
below the accessory tray. Its 24 V lead rises outside the tray to the inlet, with a loop that takes the
400 mm travel of the column; its mains lead goes to the inlet box on the column (since 28 December 2026), where the mains cable plugs in. Because the
adaptor is class II, there is no earth: the conductor through the third power ring of the slip ring
bonds fork and pier to each other and, at the board, to 0 V.

Running from a battery instead (24 V lithium iron phosphate, up to 29 V on charge) is within the
ratings of the board. A battery can deliver hundreds of amperes, so its lead needs a fuse of 10 A at
the battery.

![The mains adaptor on the lifting column, with its lead to the inlet](../cad/out/views/47_supply_on_the_pier.png)

## 7. Cabling

### Through the azimuth axis

**Slip ring:** Moog SRA-73587-A capsule, 4 rings of 10 A and 24 of 2 A, gold contacts, 22 mm body,
610 mm leads. Its flange is screwed to the top of the hub on the standpipe, so the body stands still
and hangs inside the standpipe. Its rotating stub points up into the beam; a pin under the hatch turns
it through a small clamped arm, so the leads never carry the turning force.

| Ring | Use | Load |
|---|---|---|
| 10 A no. 1 | +24 V | up to 4.1 A |
| 10 A no. 2 | 0 V | up to 4.1 A |
| 10 A no. 3 | bonding lead between fork and pier | |
| 10 A no. 4 | spare | |
| 2 A, eight rings | azimuth motor: four leads, two rings each | 1.0 A r.m.s. a ring |
| 2 A, one ring | COLUMN_INHIBIT (rev M, D-036), controller to the load-priority switch; ring named in `dvp/stage6/revM/cad/README.md`; driven from the next board (OI-072) | signal |
| 2 A, fifteen rings | spare | |

**Fixed side.** The fixed leads go down the standpipe into a turned pot that sits in the bore of the
pier flange. From the pot a 12 mm bore, drilled through the middle of the 20 mm flange, leads 220 mm
forward and comes up inside the cover of the azimuth drive. There a terminal strip joins them to the
azimuth motor and to the 24 V inlet.

### On the fork

![Cable runs, with the structure hidden](../cad/out/views/41_cable_route.png)

Everything meets at the cable port over the controller box:

| Lead | Route | Length, about |
|---|---|---|
| Slip-ring leads (supply and azimuth motor) | from the stub of the slip ring over the encoder, down to the floor of the beam, along it to the port | 0.45 m |
| Azimuth encoder | out of the slot of its seat, along the floor of the beam | 0.4 m |
| Altitude encoder | through the pocket of the cup into its tail, into the left arm, down the hollow arm, through a cored passage in its foot and the end plate of the beam, along the beam | 1.4 m |
| Tube | the same way as the altitude encoder, to a plug inside the left arm | 1.3 m |
| Altitude motor | round the encoder, along the beam, through the passage in the right foot, up the right arm, out through skin and drive plate under the drive cover | 1.9 m |
| Handset cradle (up to rev L; not fitted from rev M, wired handset) | along the beam to a 7 mm hole behind the cradle | 0.8 m |

The cross-beam is the cable duct. No cable is exposed between the controller and the motors, the
encoders or the tube. The six leads pass the 22 mm port side by side; they fill 39 % of it.

The leads are drawn to their real diameter. Solid parts are checked against each other for
interference; leads were not, until this revision. A check added now measures every lead against every
solid part, and its first run found eight leads cutting through metal: a corner of the encoder seat,
the front plate of the housing, a fan screw, the plug of the tube lead and others. All were re-routed,
and the check runs with every full check of the model.

### Connectors at tube and arms (current model, 28 December 2026)

All three pairs are Glenair HiPer-D (`docs/Current_Model_Changes.md`, section 1.10): 280-018P2H26MTGN with 280-019S2H26MTN at the tube, 280-018P3H44MTGN with 280-019S3H44MTN at each arm (section 1.14).

| Pair | Where | Carries |
|---|---|---|
| 26 contacts, `Tube_QD_*` on the tube, `Alt_QD_*` in the left cradle | joins when the tube drops into the cradles | the tube lead: J11 (8), J16 (3), J17 and J18 (12), safety loop (1), 24 V for the camera's computer (2): 26 single wires of 24 AWG. The loop's contact is shorter than the others, so the motors are off before anything else opens |
| 44 contacts, left arm foot | joins when the arm drops into the cross-beam | tube lead, altitude encoder (J6), lock switch, safety loop on two short contacts |
| 44 contacts, right arm foot | the same | altitude motor (J4) with several contacts in parallel per lead, safety loop on two short contacts, and a **link between two contacts that joins J20 pin 1 (ANVIL_OK) to pin 2 (GND)** |

The tube lead still crosses on the altitude axis, now inside the closed left head, and twists about 100° over the 84 mm between its two clips. Pin numbers are not assigned yet. The 24 V for the plate-solving camera's computer comes from J1 through a 2 A fuse in the lead and uses the last two contacts at the tube, so none is spare there.
**Open:** the voltage drop and current of those two wires with the real computer. Without the link in the right arm's plug the program reports "Right arm not seated: altitude locked" and does not move the
altitude axis: with this design the message means that the right arm is not seated. Mains: a locking powerCON TRUE1 TOP inlet at the pier replaces the fixed lead.

The next section describes the lead up to round 16.

### To the tube, through the left trunnion

Revision F had a socket on the box and no cable. A cable from that socket would have hung between fork
and tube and changed its length with the altitude. The lead now crosses on the altitude axis, where
nothing changes length:

1. It leaves the box through the cable port and goes up inside the left arm with the encoder leads.
2. Inside the arm, below the cable hole, it ends in an M8 socket (Phoenix Contact 1404187, eight poles,
   1.5 A a contact, IP67).
3. The mating plug (cut from Phoenix Contact 1404178) continues as **eight single wires in a loose
   braided sleeve**. They come out of the arm through the 16 mm hole, run up the tail of the encoder
   cup, through its pocket, and in through a slot in the boss that carries the stator.
4. From the boss they run straight along the axis: through the bores of stator and rotor, through a
   14 mm hole in the hub, and through the 38 mm bore of the trunnion. Over these 126 mm they twist 45°
   either way as the tube goes from the horizon to the zenith. Single wires in a loose sleeve take this
   without strain; a sheathed, screened cable would not, which is why the sheath ends at the plug.
5. A hole slanting rearward takes them through the trunnion flange, the shell and the saddle plate,
   with a grommet. Inside, the sheathed lead runs in a black duct on the wall of the housing, 24 mm
   outside the light, through the bulkhead and round its rear to the junction box.

To lift the tube out of the fork there is one joint to undo: with the cup off, the plug is pulled out
through the hole of the arm and unscrewed. It stays with the tube and passes the 24 mm hole of the cup.

![The lead of the tube at the altitude axis, with fork, cup and housing hidden](../cad/out/views/45_tube_lead_at_the_altitude_axis.png)

### Inside the tube

A junction box (Hammond 1590BBK, 112 × 60 × 31 mm) sits on the rear of the bulkhead under the bridge
box. From it:

| To | Lead | Route |
|---|---|---|
| Four fans | 2 × 0.25 mm² each | on the rear of the bulkhead; to the upper two round the end of the bridge box |
| Temperature sensor on the back of each primary (DS18B20) | 3 × 0.14 mm² | through a 5 mm hole in the bulkhead |
| Film heater on the back of each secondary, 2 W (72 Ω at 12 V, rev J P3-DET-2/P3-ELE-1) | 2 × 0.25 mm² | through the bulkhead, along the wall of housing and tube at 218 mm radius or more (the mirror is 203 mm), then as two enamelled wires on the rear edge of one spider vane, and down past the tilt stage through a 4 mm hole in the back plate of the cell |

The heater sits on the back of the secondary inside the ring of its three pads. On the vane the lead
is two 0.45 mm wires side by side on the edge that faces the primary: 0.9 mm wide on a 1.2 mm vane, so
they lie in its shadow. A flat strip on the face of the vane was tried first; the ray check of the
Blender model showed it stopping light, and it was changed.

![Wiring on the rear of the tube: junction box, fan leads, the lead from the trunnion](../cad/out/views/43_tube_wiring_rear.png)

### Wiring list

`J` numbers are connectors of the board.

| From | To | Conductors |
|---|---|---|
| Adaptor, 24 V lead | M12 plug at the inlet: pins 1 and 4 +24 V, pins 2 and 3 0 V | 4 × 1.3 mm² |
| 24 V inlet | terminal strip, then slip ring 10 A no. 1 and no. 2 | the inlet's 1.3 mm² leads |
| Pier flange bonding stud | slip ring 10 A no. 3, then the beam's bonding stud | 1 × 1.5 mm² |
| Slip ring 10 A no. 1, no. 2 (fork side) | J1 pins 1, 2 | the capsule's 0.82 mm² leads |
| Azimuth motor, 4 leads | terminal strip, then 2 A rings in pairs, then J3: pin 1 phase 1B, 2 phase 1A, 3 phase 2A, 4 phase 2B | motor leads 0.5 mm²; capsule leads 2 × 0.13 mm² each |
| J4 pins 1 to 4 (1B, 1A, 2A, 2B) | altitude motor, through the right arm's connector | 4 × 0.75 mm², screened, PUR |
| J5 pins 1 to 6 | azimuth encoder: red +5 V, black of that pair 0 V, blue and its black clock, green and its black data | the encoder's own leads |
| J20 pins 1, 2 | link in the right arm's plug (ANVIL_OK to GND); up to round 16 the switch of the docking anvil |
| J6 pins 1 to 6 | altitude encoder, through the left arm's connector | the encoder's own leads |
| J2 pins 1 to 4 | power switch: contact, ring light | 4 × 0.25 mm² |
| J11 pins 1 to 8 | tube: 12 V fans, fan return, 12 V heaters, M2 heater 1 return, M2 heater 2 return, 3.3 V, one-wire bus, 0 V | 8 × 0.14 mm² |
| J16 pins 1, 2, 4 | eyepiece heater straps: 12 V for both, return left, return right | 3 × 0.14 mm², through the tube lead [harness: CAD workstream] |
| Tube lead, conductor formerly J16 pin 3 | safety loop back from the tube, through the red lock's switch in the left fork arm, to **J20 pin 3** (section 9). J16 pin 3 stays empty | 0.14 mm², then 2 × 0.25 mm² in the arm |
| J17, J18 pins 1 to 6 (rev J) | fine-stage x, y actuators: phases 1B, 1A, 2A, 2B, home switch, 0 V | 12 conductors through the tube lead [harness: CAD workstream; trunnion hole and torsion, P3-FW-9] |
| J12 | M12 accessory socket: switched 12 V, 1 A (own regulator from rev J) | 2 × 0.25 mm² |
| J15 pins 1, 2 (rev J) | recessed Program push-button on the box wall | 2 × 0.25 mm² |
| J19 pins 1, 2 (rev J) | Teensy Program and GND pads, inside the box | 2 × 0.14 mm², 100 mm |
| J9 (rev J) | BME280 probe outside the box, shaded from the sky | 4 × 0.14 mm², screened |
| J14 pins 1, 2 | handset cradle (up to rev L; not used from rev M) | 2 × 0.5 mm² |
| J13 pins 1–6 (rev M) | wired industrial handset, "handset port": 1 +3.3 V (fused), 2 GND, 3 W, 4 S, 5 N, 6 E (ST4 lines) | handset lead [HUMAN part] |
| Teensy USB | M12 service socket | USB lead, 0.3 m |
| ESP32 antenna socket | antenna bulkhead | U.FL lead, 150 mm |

The encoder's yellow and white pairs (zero set, and unused) are insulated singly and not connected.
The maker does not say which wire of a pair is the positive one; if no frame is read, the two wires of
that pair are swapped in the plug.

Voltage drop at 4.1 A through inlet, slip ring and leads is about 0.5 V. The two thin leads in parallel
add about 0.16 Ω to each motor phase of 0.82 Ω; at slewing speed the limit is the motor's inductance,
and the loss of torque is about 5 %. The heater current of 0.8 A returns on one 0.14 mm² conductor of
the tube lead: 0.2 V dropped over its 2.3 m.

## 8. Go-to and tracking: what the simulation shows (`controls/`)

`controls/gb16_pointing.py` is a pointing kernel written for this mount: time, precession, nutation,
aberration, refraction, and a seven-term model of an alt-azimuth mount. It is checked against the
worked examples of Meeus's *Astronomical Algorithms* and against itself: `controls/test_pointing.py`,
36 checks, all pass. It is a design tool, not the firmware. `controls/gb16_sim.py` runs it against a
model of the hardware.

**Go-to accuracy**, 40 simulated mounts with random build and set-up errors, 60 targets each, alignment
stars centred to 30″. Error in arcminutes; the field of the 40 mm eyepieces is 17.6′ across.

| Alignment | r.m.s. | 95 % within | Worst | Inside the field |
|---|---|---|---|---|
| 2 stars, instrument terms not yet measured | 1.47 | 2.77 | 5.12 | 100 % |
| 3 stars, instrument terms not yet measured | 0.97 | 1.85 | 3.43 | 100 % |
| 1 star, instrument terms from the factory | 13.09 | 26.44 | 43.95 | 48.5 % |
| 2 stars, instrument terms from the factory | 0.95 | 1.61 | 3.41 | 100 % |
| 3 stars, instrument terms from the factory | 0.69 | 1.21 | 1.67 | 100 % |

![Where go-to targets land](../controls/out/goto_accuracy.png)

**Two ways of using the encoders.** Reading the firmware's source for the driver showed that the two
ways the board allows do different things, and revision F's text described only the second:

| | A. As the board is fitted: the ESP32 reads the encoders | B. Links moved: the Teensy reads them and closes the loop |
|---|---|---|
| What the firmware does | corrects the mount's coordinates whenever they differ from the encoders by more than a threshold | drives the motors so that the encoders read what they should |
| Position known at switch-on | yes | yes |
| After a hand push or a slipped clutch | knows where it points; one go-to brings the object back | turns back by itself |
| Tracking | the worm's periodic error stays in the image | the worm's error is taken out |
| Status | the firmware's established way with encoders | in the firmware, for servo-type axes; not tried here; has to be tuned so that it does not hunt |

**Tracking** for 30 minutes, with a worm error of ±10″ a turn. Drift from where the object was centred,
in arcseconds, r.m.s. / peak:

| Object, altitude | A: worm alone | B: loop on the encoder (20 s) | Shake faster than 10 s, both |
|---|---|---|---|
| M42, 30° | 11.7 / 21.2 | 8.3 / 11.9 | 0.47 |
| M81, 59° | 11.8 / 16.6 | 3.1 / 4.9 | 0.51 |
| M51, 37° | 9.5 / 14.4 | 5.6 / 9.9 | 0.47 |
| Regulus, 54° | 9.8 / 15.4 | 3.8 / 7.8 | 0.47 |
| Capella, 55° | 9.8 / 20.2 | 3.7 / 5.9 | 0.46 |

In a 1056-arcsecond field, 20″ of slow drift is not visible; the shake of half an arcsecond is the
microstepping of the motors and is below what the eye resolves at 132×. In way A the coordinates are
corrected about 21 times in the half hour and stay within 32″ of where the tube points; that figure is
the encoder's own error before the pointing model. For long exposures a camera would need guiding in
either way.

![Tracking drift: worm alone, and with a loop on the axis encoder](../controls/out/tracking.png)

**Pushed by hand** while tracking, 8° in 2 s:

- **A:** the mount knows where it points to within 28″ a quarter of a second after the push; the tube
  stays where it was pushed; a go-to brings the object back within 5″ in 8.0 s at the rev M slew cap of 2°/s (6.7 s at 4°/s).
- **B:** the drive turns back while the hand still pushes; the object is back within 5″ 6.1 s after
  the hand lets go (4.9 s at 4°/s); the largest error during the push is 4.48° (2.54° at 4°/s) [SIM].

![Recovery after a push, both ways](../controls/out/push_recovery.png)

**Near the zenith** an alt-azimuth mount must spin in azimuth. At the 2°/s cap (rev M, D-031) the drive keeps up to within
5.5 arcminutes of the zenith (2.8 at the former 4°/s); inside that circle an object is caught again after it has passed [SIM].

**Slew cap and go-to times (rev M, D-031).** Every slew, on both axes and from every source (handset, app, web page,
computer), is limited to 2.0°/s in the firmware (`GB16_SLEW_RATE_MAX_DEGS`); the default was already 2.0°/s, but up to rev L
the user could choose up to 4°/s. Go-to times with the simulation's 4°/s² and both axes moving together, start and target
anywhere above 15° [CALC on ASSUME, `dvp/stage6/revM/elec/scripts/goto_times.py`]: mean 46.5 s, median 45.3 s, 95 % within
86.1 s, 180° in azimuth 90.5 s (at 4°/s: 24.0, 23.4, 43.8 and 46.0 s). Go-to accuracy and tracking are unchanged (the
simulation gives identical figures).

**Drive sizing on 24 V** (`Backup Files/CAD revisions/rev G/drive_sizing_revG.txt`): at the 2.0 A the board sets, the motors
give 1.00 N·m usable from rest up to about 250 rev/min; above that the 24 V supply limits the current.
Slewing at the 2°/s cap (D-031) needs 110 and 170 rev/min, where 1.00 N·m is usable on both: 3.3 times what slips the
altitude clutch (35 N·m) and 5.8 times the azimuth clutch (31 N·m, D-030) [CALC, decisions P6-DEC-1 drive sizing copy; the
CAD integrator re-runs `cad/gb16_drive_sizing.py` at rev M]. Up to rev L, at 4°/s: 220 and 340 rev/min, 1.00 and 0.65 N·m
usable, 3.8 times the azimuth clutch (4.7 at the former 25 N·m).

## 9. Firmware (`firmware/`)

- **OnStepX** on the Teensy 4.1, mount type alt-azimuth with unlimited azimuth, TMC5160 over SPI.
- **OnStep Smart Web Server** on the ESP32: Wi-Fi, web page, and the axis encoders.
- **Handset**: from rev M (D-033) a wired industrial handset on J13 (the four ST4 lines and 3.3 V; an OnStep Smart Hand
  Controller also talks over these lines); up to rev L the Smart Hand Controller over Wi-Fi.

Neither program knew the IncOder. What was written:

| File | What it is |
|---|---|
| `firmware/incoder/IncOder.h`, `IncOder.cpp` | the driver, a sub-class of the firmware's own BiSS-C reader: a 22-bit position field with no turn counter, both status bits active-low, and the check sum for a 24-bit message |
| `firmware/apply_incoder.py` | puts the driver into a checked-out copy of both programs and makes the seven small changes that register the new encoder type; stops without writing if a later version has moved a line it expects |
| `firmware/config/` | the settings of both programs for this board, these gears and these encoders |
| `firmware/test/biss_model.py` | a bit-level model of the encoder's frame from the maker's guide, and the driver's logic ported line for line |
| `firmware/GPL_COMPLIANCE.md` | what the licence asks when the firmware ships in a product |

The encoder's frame, from the maker's guide: Ack for 12 clock cycles, Start, CDS, 22 position bits
(the 20-bit encoder sets the last two to zero), an error bit, a warning bit, and a 6-bit check sum with
the polynomial 0x43, sent inverted. The clock must be 600 kHz to 2 MHz; the firmware's default is
4 MHz, so the driver refuses to compile unless the clock is set to 1 MHz.

What was checked: the driver's check-sum table and routine against a bit-by-bit check sum, and that
against the firmware's existing routine for a 26-bit encoder; 50,000 frames from the model encoder read
back; every single wrong bit, every pair and every burst up to six bits caught; the error bit and a
dead line reported; the scale. 19 of 19. The installing script: 18 of 18 on stand-ins that hold the
firmware's lines as they stood on 14 December 2026 (OnStepX 10.30b, Smart Web Server 2.11d).

The driver compiles (27 December 2026). The installing script was run on the real sources of both programs that day and
found every line it changes. Not done: nothing
has read a real encoder. Since 26 December 2026 the mount computer reads the encoders through its own code
(`firmware/gb16/gb16_hw.c`) instead, and that program builds for the Teensy.

**Licence.** Both programs are GPL-3.0-or-later, and the driver, being derived from one of theirs, is
too. Shipping them in a product means, for every instrument: the licence text; the complete source of
exactly what is loaded, on a medium in the box or by a written offer valid three years; and the means
for the owner to load a changed build, which the two USB ports give as long as no lock is set.
`firmware/GPL_COMPLIANCE.md` sets this out. It is an engineer's reading, to be confirmed by counsel.

### Motor stops after revision M (December 2026, tested on a PC only)

The star-alignment work found that the released rev M stall detector switched the motors off when the azimuth reading
passed between 360° and 0°, and could miss a blocked first slew after power-up. Both are corrected in `firmware/gb16/`,
with four related faults (a push by hand left in the detector's total, the tracking correction refused after a 2°/s
slew, the correction still trimming a stopped axis, and a rare
false stop at the end of a fast move). The limits are unchanged; from 250″/s a move now counts as a slew. The behaviour the
observer sees is now:

- **Resume after an obstruction.** When the stall detector trips, the motors stay off and every go-to is refused until
  the observer presses **"The way is clear: motors on"** on the alignment page (command `:XAR#`). Pressing it moves
  nothing: the telescope stays where it is until the next go-to. It is refused while an encoder does not answer. Before,
  only switching the telescope off and on cleared a trip. It needs `GB16_STAR_ALIGN ON`, or a handset key wired to the
  same function.
- **Encoder failure.** If an axis encoder gives no good reading for 0.1 s, a go-to or a sweep stops with the motors
  still holding, and new go-tos are refused until the encoder answers again. Tracking goes on without the encoder
  correction, as before.
- **Safety loop (26 December 2026).** Both motors are off unless all cage clamps (four since 28 December) and both tube latches are closed, tube and arm connectors are joined and the red altitude lock is pulled right out. See below.
- **Stop.** A Stop button is always at the top of the alignment page; it ends a go-to, a sweep and tracking.

This is tested on a PC only (`firmware/test/test_motor_faults.py`, the released and corrected code side by side). The
functions that read the encoders and switch the motors were written on 26 December 2026, and the program builds for the Teensy. The board
tests to run before the motors are powered are at the end of `firmware/README.md`; the alignment page is described in
`docs/Star_Alignment.md`.

### Safety loop: cage clamps and red lock (December 2026, tested on a PC only)

**Never tested on real hardware**, although the functions that switch the real drivers are now written ([STATUS.md](STATUS.md#safety-read-this-before-using-the-design)).

12 V from the tube's heater supply goes through a 1 kΩ resistor in the tube junction box, the two clamp switches on the left, the two on the right (three each up to round 16), the switches of both tube latches,
the tube connector, the lock switch in the left fork arm, the connectors of both arms, and into J20 pin 3. On the board it feeds a 2.2 kΩ load (3.9 mA through the contacts) and holds a transistor on.

| State | Board | Program (Teensy pin 11, read every 10 ms) |
|---|---|---|
| all closed | drivers may be enabled | motors on, if closed within 3 s of power-up; otherwise after Resume |
| any switch open, tube or arm lifted, wire broken, shorted to the frame or unplugged, no 12 V | two OR gates (U9, U10) hold both drivers' enable inputs off, whatever the program does | after 20 ms: motors off and latched, go-to and Resume refused, message on the page |
| closed again | drivers may be enabled | stays off until Resume; nothing moves until the next go-to |

With the enable input off, the TMC5160 drivers switch their outputs off. The worm drives lock themselves, so the tube stays where it is as long as the cage is on.
More than 3° from level, or with the angle unknown, the buzzer sounds without a pause while the loop is open. It is a single channel, not a certified safety function. Test it at every
assembly: open each clamp and each tube latch in turn and push the lock in.

## 10. Casters

Unchanged from revision F: Blickle LH-ALTH 100K-3-FI (order no. 634170), wheel 100 × 40 mm with a
polyurethane tread, total lock, 350 kg each, on pads welded under the legs.

## 11. What is checked, and what is not done

Checked by computation or by the program named:

| | Result |
|---|---|
| Board, KiCad 10 design-rule check | 0 errors, 0 warnings, 0 unconnected pads, 0 footprint errors |
| Board, footprints against KiCad's library | 120 of 120 agree in pin order; pads within 0.23 mm |
| Circuit rule check | 120 parts, 103 nets, no finding; with the safety loop (26 December 2026) 191 parts, 126 nets, no finding, and KiCad's design-rule check again 0 errors, 0 unconnected |
| Encoder driver, against a model of the frame | 19 of 19 |
| Firmware installing script, on stand-ins | 18 of 18 |
| Pointing kernel | 36 of 36 checks against published examples |
| Simulation of go-to, tracking, recovery | section 8 |
| CAD model, revision G | 1,446 solids, no interference at any eye spacing or altitude; nothing in the light path; 487 kinds of screw joint and 2,156 joints without a finding; the tube still lifts out of the fork; the Blender model matches it part for part |
| Leads in the CAD model | each of the 26 leads measured against every solid part: none passes through one |
| Encoders in the model | hole pattern, dowels and outlet as the maker's drawing; air gaps 1.10 mm; leads have their 10 mm bending radius in both mounts |

Order numbers. Every number in the parts lists was looked up on its maker's site or a distributor's
page on 14 December 2026. 44 board and mechanical numbers were checked in the first pass and 40
confirmed; the others, and what the second pass found, are corrected in the files:

| Was | Finding | Now |
|---|---|---|
| Fuse 0034.3125 | that number is the 6.3 A fuse | Schurter 0001.2513 (SPT 5 × 20, 8 A time-lag, rated for DC) |
| Capacitor EEU-FR1H471 on a 10 mm footprint | the part is 12.5 mm in diameter | 12.5 mm footprint |
| Regulator OKI-78SR-12/1.0-W36-C | not recommended for new designs | Traco TSR 1-24120; same pins: RECOM R-78K12-1.0 |
| Buzzer CEM-1205C | discontinued | CEM-1205-IC, same size and pins |
| Diode B5819W, "Diodes Inc." | not a Diodes Inc. number | 1N5819HW-7-F |
| Zener BZT52C12, transistor 2N7002 | incomplete order codes | BZT52C12-7-F; 2N7002,215 |
| Encoder fuse MF-NSMF020-2 | up to 3.5 Ω: too much drop for the encoder | MF-NSMF050/16X-2 |
| Inlet "Binder 76 0239 …" | not a real number | Phoenix Contact 1424136, with plug 1418052 |
| Power switch "E-Switch PVHC7" | that series is IP65 only | EAO 82-6151.2154 (33.5 mm deep: the model is changed) |
| Fan "80 mm, PWM" | no 80 mm PWM fan found that is rated to −20 °C at this current | Sanyo Denki 9RA0812S40011, 0.12 A, −20 °C, switched by the board |

Confirmed as written: all twelve Phoenix Contact headers and plugs, the fuse holder (pins 22.5 mm
apart), both transceivers and the regulator with their pin orders, the suppressors, the power
transistor, the modules, the box, the slip ring, the casters, the two binder sockets and the vent.

Not done:

- **No board has been built**, and nothing has been measured. The routing is automatic and correct by
  rule; a board designer should look over the power path and the placement before an order.
- **The firmware has not run on hardware** (section 9). Both programs have been built, for the Teensy and the ESP32, but not loaded on a board.
- **Which way to use the encoders** (section 8) is to be decided on the first instrument. The board is
  fitted for way A and takes way B by moving four links.
- **The encoder's rotor pattern hand and a CAD model of the exact part** are to be had from the maker
  (section 2). The seats fit either hand.
- **The secondary-mirror heater** is not a catalogue part in a round 50 mm, 12 V form; it is made to
  order by film-heater makers. The nearest catalogue part found is rectangular and gives 3.7 W.
- **Fans.** The board switches the fans' return lead. Whether these fans run at reduced speed when
  that lead is pulsed is to be tried; if not, they run at full speed, 31 dB(A).
- **A British version of the adaptor** (section 6).
- **Slip ring:** the maker's sheet gives no life or sealing figure. It sits inside the closed beam and
  turns a few times a night, far below its 250 rev/min rating.
- **Electromagnetic compatibility, heat in the closed box, and behaviour in the cold** need a prototype.
- **GPS** is a header on the board; a planetarium app or the handset sets time and place without it.

## 12. Design revision J: electronics, firmware and controls (Stage 3)

Implemented on 2026-12-15 from the accepted Stage 3 proposals (`dvp/stage3/integration/proposals_register.csv`);
record, before → after and evidence classes in `dvp/stage3/integration/revJ_elec/README.md`.

| Change | What | Files |
|---|---|---|
| P3-ELE-1 + P3-DET-2 | M2 heaters 2 × 2 W in closed loop: each M2 has a DS18B20 on the one-wire bus and is held at max(ambient, dew point + 1 K); the BME280 probe moves outside the box; two eyepiece heater straps (2 × 1.5 W) on two new switched outputs (J16, Teensy pins 9 and 22) | `electronics/gb16_controller.py`, `firmware/config/OnStepX.Config.gb16.h`, `controls/gb16_dew.py` |
| P3-ELE-2 | red ring switch EAO 82-6151.2114; status light off in reset; PWM dimming; LED-free GPS and BME280 boards | board script; firmware |
| P3-ELE-3 | a suppressor on every user- or service-accessible line, the inlet protected while off, a resettable fuse in the 3.3 V that leaves the board | board script (suppressor order codes [HUMAN]) |
| P3-ELE-4 | 3.3 V regulator LD1117S33CTR (C grade, −40 to +125 °C, ST DocID2572 Rev 38) | board script |
| P3-ELE-6 | CAN port and the three spare inputs removed | board script, firmware |
| P3-ELE-7 | own 1 A regulator for the 12 V accessory socket | board script |
| P3-ELE-9 | conformal coat (build note) | board script |
| P3-FW-1 | stall/slip detector (20 ms encoder poll, both drivers off on a trip) | firmware settings (fork code to write) |
| P3-FW-3 | 3-star alignment offered first | firmware settings |
| P3-FW-4 | Program button on the box (J15 → J19 → Teensy Program pad) | board script |
| P3-FW-5 | signed OTA with rollback; partition table with two OTA slots | `firmware/config/SmartWebServer.Config.gb16.h`, `partitions_gb16.csv` |
| P3-FW-6 | per-unit credentials from a factory NVS, no defaults, no open access point; command ports unchanged pending D-FM-2 | SWS settings, `firmware/fixture/gen_unit_credentials.py` |
| P3-FW-7 | worm backlash ≤ 30″ and PE ≤ ±10″ for the gear RFQ [ASSUME targets]; per-unit compensation from the factory record | firmware settings |
| P3-FW-9 | altitude soft limits 0–90° inside the hard stops at −5°/95° | firmware settings |
| P3-TUB-3 | fine correction stage under the right eyepiece carriage: two drivers (DRV3, DRV4, J17, J18), four structure DS18B20 on the one-wire bus, a table altitude × temperature → x/y with a factory calibration | board script, firmware settings, `controls/gb16_finestage.py`, `firmware/README.md` |

Not in revision J by decision: the encoder loop on the Teensy (P3-FW-2, D-FM-3), the 2°/s slew cap (P3-FW-8b, D-FM-4),
command-port authentication (D-FM-2), the Teensy's 0 °C rating (D-ELE-A).

## 13. Design revision L: electronics, firmware and controls (Stage 5)

Implemented on 2026-12-16; record, before → after and evidence classes in `dvp/stage5/revL/elec/README.md`
(interface with the CAD integrator: `dvp/stage5/revL/INTERFACE_revL.md`).

| Change | What | Files |
|---|---|---|
| D-029 | docking-anvil interlock: microswitch `Sw_AnvilPresent` on the right fork-arm anvil seat, lead `Cbl_AnvilSwitch` along the right-arm lead route to the new board connector **J20** (MCV 1,5/3, pin 1 ANVIL_OK, pin 2 GND, pin 3 free) → Teensy pin 2; 10 kΩ pull-up, 1 kΩ + 100 nF, 3.3 V suppressor; active low, fail-safe. Firmware: debounced 50 ms, altitude axis held (go-to, park, tracking, handset) while not fitted, azimuth free, message "Right arm not seated: altitude locked" | board script, `firmware/gb16/gb16_safety.c`, glue, config |
| P5-PRD-2 | coding profiles/keys on the same-family plugs: wrong mates 30 → 0 [CALC]; J20 is the only 3-way header | board script (BOM, part notes) |
| P5-PRD-3 | twelve test pads TP1–TP12 (ten rails, two grounds), 1.5 mm, component side, 2.54 mm grid | board script, `kicad_board.py` |
| P5-SAF-17 | common-mode choke footprints: **not placed** (board at router capacity); next board revision | — |
| P5-SAF-3 | Sun exclusion 15° (target, path, 1 Hz stop), J2000 → JNow before the check, no time → go-to refused | `gb16_sun.c`, `gb16_safety.c`, glue, config |
| P5-ENV-5 / P5-SAF-3b | park: altitude 0°, azimuth toward the celestial pole (rev M: 1°, section 14) | `gb16_safety.c`, config |
| P5-SAF-8 | 2 s buzzer before a slew started from an app, web page or computer | `gb16_safety.c`, glue |
| P4-INT-61 | ring at the lowest step by night, off allowed | `gb16_safety.c`, config |
| P5-SAF-15b / P4-INT-62 | fine-stage drivers enabled only during a move; `GB16_FS_IHOLD_MA 0` | `gb16_safety.c`, glue, config |
| D-030 | azimuth clutch 31 N·m: motor factor on slipping it at 4°/s 4.7 → 3.8 [CALC] | config, board note, section 8 |

Board: 178 parts, 121 nets, 4571 track segments, 12830 mm, 578 vias, all connections made, KiCad DRC 0 errors / 0 warnings /
0 unconnected [SIM]. The router needs seed 1 for this placement (seed 3 fails; `electronics/gb16_router.py` default changed
to 1; trials in `dvp/stage5/revL/elec/out/route_seed_trials.txt`). Firmware host tests: 49 pass (`dvp/stage5/revL/elec/fw_tests`); not compiled for a target (H-FM-1).

## 14. Design revision M: electronics, firmware and controls (Stage 6)

Implemented on 2026-12-17; record, before → after and evidence classes in `dvp/stage6/revM/elec/README.md` (interface with
the CAD integrator: `dvp/stage6/revM/INTERFACE_revM.md`). **The controller board is not re-spun:** it stays P1 rev L hardware
(OI-072); KiCad DRC of the unchanged board 0 errors / 0 warnings / 0 unconnected [SIM].

| Change | What | Before → after |
|---|---|---|
| D-031 / P6-DEC-1 | slew cap 2.0°/s in the firmware, both axes, every source (`GB16_SLEW_RATE_MAX_DEGS`) | user maximum 4.0 → 2.0°/s [CALC]; zenith blind spot 2.8 → 5.5′; push recovery A 6.7 → 8.0 s, B 4.9 → 6.1 s [SIM]; go-to accuracy and tracking unchanged [SIM]; mean go-to 24.0 → 46.5 s against a user who chose 4°/s, unchanged against the 2°/s default [CALC on ASSUME] |
| D-036 / P6-DEC-2 | one mains cord: 24 V column (≤ 5.0 A) through the load-priority switch (instrument ≤ 2.5 A); firmware column permit `gb16_column_permit`; COLUMN_INHIBIT on one 2 A slip ring; `GB16_COLUMN_INHIBIT_PIN -1` until the next board | mains cords 2 → 1; worst adaptor load 7.50 A, margin 9.5 % [CALC] (section 6) |
| D-033 / P6-DEC-3 | wired industrial handset on J13 ("handset port"): pin 1 +3.3 V (resettable fuse), 2 GND, 3 W, 4 S, 5 N, 6 E (ST4, 220 Ω and suppressor on each line); Phoenix Contact MC 1,5/6-G-3,81 header (1803468), plug MC 1,5/6-ST-3,81 (1803617), coding position 3; no radio, no battery; cradle J14 unused; industrial adaptor ≥ 199 W [HUMAN parts] | handset radio and lithium cell 1 → 0; charging load 5.5 W no longer drawn |
| P6-DEC-6 / OI-073 | fine-stage TMC5160 on a software SPI (pins 13/41/34, CS 30/31) instead of the hardware SPI object | pin conflicts 1 → 0 (pin 12 = altitude encoder) [CALC] |
| P6-DEC-6 | park "just above the horizon (1°)", azimuth toward the celestial pole | park altitude 0 → 1°, margin to the 0° limit 0 → 1°; smallest Sun angle at day park changes by ≤ 0.17° up to 60° latitude [CALC] |
| P6-CX-6 | event log: flash partition `evlog` (0x3E0000, 64 kB) in the unused gap before `coredump`, 32-byte records, power-cut safe, JSON download from the page `/log.htm` on request only | persistent events after power-off 0 → 1921–2048 records [CALC]; OTA slots unchanged |

Firmware host tests: 70 pass (`dvp/stage6/revM/elec/fw_tests`); not compiled for a target (H-FM-1); nothing tested on hardware.
