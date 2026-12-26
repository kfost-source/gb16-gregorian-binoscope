"""
gb16_controller.py -- the GB-16 motion controller board, revision P1 (prototype).

A carrier board for plug-in modules, laid out so that the open-source OnStepX telescope firmware runs on it with a pin map
that follows its MaxPCB4 reference design for the two mount axes:

  MOD1  GB16-MCU1                  the mount computer: pointing, tracking, step generation (OnStepX, Teensy 4.1 target);
                                   Stage 4 D-014 (P4-ELE-1): industrial i.MX RT1062 (MIMXRT1062CVJ5B, Tj -40..105 C) on a
                                   module with the Teensy 4.1 outline and edge pin-out, so the board and OnStepX are unchanged
  MOD2  ESP32-DevKitC-32UE         Wi-Fi and Bluetooth, web interface, and the two axis encoders (OnStep Smart Web Server)
  DRV1  SilentStepStick TMC5160    azimuth motor   (OnStepX axis 1), configured over SPI
  DRV2  SilentStepStick TMC5160    altitude motor  (OnStepX axis 2)
  DRV3  SilentStepStick TMC5160    fine correction stage x, right eyepiece carriage (P3-TUB-3), SPI positioning mode
  DRV4  SilentStepStick TMC5160    fine correction stage y

and on the board itself: 24 V input with fuse, reverse-polarity protection and soft switching; 5 V, 3.3 V and 12 V rails
(a separate 12 V regulator for the accessory socket); two BiSS-C encoder ports (RS-422); GPS and weather-sensor ports;
six switched 12 V outputs (fans, two secondary-mirror heaters, two eyepiece heater straps, accessory); handset port;
status light and buzzer; the Teensy's Program line brought out to a button on the box; a transient suppressor on every
connector line a user or service technician can touch.

Design revision J (Stage 3 changes, 2026-12-15; board name kept as P1 so that every downstream script still finds it):
P3-ELE-1/P3-DET-2 closed-loop heaters and two eyepiece heater outputs, P3-ELE-2 red ring and light off at reset,
P3-ELE-3 protection, P3-ELE-4 C-grade 3.3 V regulator, P3-ELE-6 CAN and spare inputs removed, P3-ELE-7 accessory
regulator, P3-ELE-9 conformal coat, P3-FW-4 Program button, P3-TUB-3 fine-stage drivers.  Record:
dvp/stage3/integration/revJ_elec/README.md.

Design revision L (Stage 5, 2026-12-16; record dvp/stage5/revL/elec/README.md): D-029 docking-anvil interlock input ANVIL_OK
(J20 pin 1, active low, pull-up, Teensy pin 2); P5-PRD-2 coding of same-family plugs (BOM and notes, no copper change);
P5-PRD-3 twelve test pads TP1..TP12 on the supply rails and ground; P5-SAF-17 common-mode choke footprints: see the record.

    python gb16_controller.py [out_dir]

writes, to out_dir (default: this folder's 'out'):
    GB16_Controller_P1_BOM.csv            parts list
    GB16_Controller_P1_netlist.csv        every net with its pins
    GB16_Controller_P1.net                the netlist in KiCad's format
    GB16_Controller_P1_board.json         parts, places and nets: read by kicad_board.py (the KiCad project), by the CAD model and by the drawings
    GB16_Controller_P1_checks.txt         result of the rule checks

The pin assignments of the modules are from their makers' documents: Teensy 4.1 card (PJRC), ESP32-DevKitC V4 user guide
and dimension drawing (Espressif), SilentStepStick TMC5160 v1.5 pinout (Watterott), OnStepX Pins.MaxPCB4.h and
SmartWebServer Pins.Esp32.h.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbkit as K

NAME = "GB16_Controller_P1"
DESIGN_REV = "L"                                    # design revision of the instrument this board belongs to
W, H = 160.0, 120.0
B = K.Board(NAME, (W, H), layers=4)
_n = {"F": 1, "Q": 1}                               # F1 and Q1 are the main fuse and the power switch
GROUP = {}                                          # small parts by function block, for the placement


def new(prefix, group=None):
    _n[prefix] = _n.get(prefix, 0) + 1
    ref = f"{prefix}{_n[prefix]}"
    if group:
        GROUP.setdefault(group, []).append(ref)
    return ref


# ------------------------------------------------------------------------------------------------ footprints
FP_TEENSY = K.dual_row("Teensy41_socket", 24, 15.24, 12.5)
FP_ESP = K.dual_row("ESP32_DevKitC_V4_socket", 19, 25.40, 13.5, over=(8.5, 3.9))
FP_STICK = K.dual_row("StepStick_socket", 8, 12.70, 22.0)
# pluggable connectors: top-entry headers (the plug goes in from above); heights are with the plug in place
FP_T2, FP_T4 = (K.terminal(n, depth=8.6, height=26.0) for n in (2, 4))
FP_P2, FP_P4, FP_P6, FP_P8 = (K.terminal(n, pitch=3.81, depth=7.3, height=21.5, drill=1.1, pad=2.0) for n in (2, 4, 6, 8))
FP_P3 = K.terminal(3, pitch=3.81, depth=7.3, height=21.5, drill=1.1, pad=2.0)   # rev L: J20, the only 3-way header (no wrong mate possible)
FP_TP = K.custom("TestPoint_Pad_D1.5", [(1, 0.0, 0.0, "circle", (1.5, 1.5), 0.0, True)], (-1.0, -1.0, 1.0, 1.0), 0.1)   # rev L P5-PRD-3
FP_H4, FP_H5 = K.header(1, 4), K.header(1, 5)
FP_SIP3 = K.sip(3, "SIP-3_OKI-78SR", 10.4, 7.6, 16.5)
FP_TSR = K.sip(3, "SIP-3_TSR-1", 11.7, 7.6, 10.2)
FP_SOIC8 = K.soic(8)
FP_SOT23 = K.sot23(3)
FP_SOT235 = K.sot23(5)
FP_SOT223 = K.custom("SOT-223", [(1, 0.0, 0.0, "rect", (1.0, 2.0), 0.0, True), (2, 2.3, 0.0, "rect", (1.0, 2.0), 0.0, True),
                                 (3, 4.6, 0.0, "rect", (1.0, 2.0), 0.0, True), (4, 2.3, 6.2, "rect", (3.3, 2.0), 0.0, True)], (-1.0, 1.3, 5.6, 4.9), 1.7)
FP_DPAK = K.custom("TO-252_DPAK", [(1, 0.0, 0.0, "rect", (1.2, 2.2), 0.0, True), (3, 4.58, 0.0, "rect", (1.2, 2.2), 0.0, True),
                                   (2, 2.29, 6.4, "rect", (6.4, 5.8), 0.0, True)], (-1.0, 2.6, 5.6, 9.4), 2.4)
FP_FUSE = K.custom("Fuseholder_5x20_PCB", [(1, 0.0, 0.0, "circle", (2.6, 2.6), 1.3), (2, 22.6, 0.0, "circle", (2.6, 2.6), 1.3)], (-2.5, -4.8, 25.1, 4.8), 12.5)
FP_C10 = K.radial(12.5, 5.0, 20.0, pad=2.4, drill=1.2)    # EEU-FR1H471 is 12.5 mm in diameter
FP_C8 = K.radial(8.0, 3.5, 12.0)
FP_BUZ = K.radial(12.0, 7.6, 9.5, name="Buzzer_12mm_P7.6")
CHIP, C1210, C1206, SOD, SMA, SMC = K.chip("0805"), K.chip("1210"), K.chip("1206"), K.chip("SOD-123"), K.chip("SMA"), K.chip("SMC")


def res(value, sheet, group, note=""):
    return B.two(new("R", group), value, CHIP, sheet, note=note).ref


def cap(value, sheet, group, fp=CHIP, note=""):
    return B.two(new("C", group), value, fp, sheet, note=note).ref


def dio(value, fp, sheet, group, **kw):
    """A diode; wire it by its pin names K (cathode) and A (anode)."""
    return B.diode(new("D", group), value, fp, sheet, **kw).ref


# ------------------------------------------------------------------------------------------------ rails
B.rail("+24V", 24.0, 8.0)             # after the fuse (8 A) and the switch
B.rail("+5V", 5.0, 1.5)
B.rail("+5V_AUX", 5.0, 1.5)
B.rail("+12V_FAN", 12.0, 2.0)            # Stage 4 P4-ELE-2: TSR 2-24120 (2 A) for the rev J fans, 4 x 0.22 A
B.rail("+12V_AUX", 12.0, 1.0)
B.rail("+12V_ACC", 12.0, 1.0)            # rev J, P3-ELE-7: the accessory socket has its own regulator
B.rail("+3V3", 3.3, 0.8)
for n_, v_ in (("+24V_IN", 24.0), ("+24V_F", 24.0), ("GND", 0.0)):
    B.nets[n_] = dict(nodes=[], volts=v_)

# ================================================================================================ 1 POWER
S = "1 Power"
B.add("J1", "24 V in", FP_T2, {1: ("+24V", "pwr_out", 60), 2: ("0V", "pwr_out")}, sheet=S, mpn="1755736", maker="Phoenix Contact",
      note="MSTBVA 2,5/2-G-5,08 top-entry header; from the slip ring")
B.add("F1", "T 8 A", FP_FUSE, {1: ("1", "passive"), 2: ("2", "passive")}, sheet=S, mpn="0031.8201", maker="Schurter",
      note="5 x 20 mm fuse holder OGN, pins 22.5 mm apart; fuse 8 A time-lag")
QSW = new("Q")
for q, what in (("Q1", "blocks a reversed supply"), (QSW, "switches the board on and off")):
    B.add(q, "SUD50P06-15", FP_DPAK, {1: ("G", "in", 60), 2: ("D", "passive", 60), 3: ("S", "passive", 60)}, sheet=S, mpn="SUD50P06-15-GE3", maker="Vishay",
          note=f"P-channel 60 V, 15 mOhm; one of two back to back (sources joined, gates joined): {what}")
D_Z = dio("12 V zener", SOD, S, "power", mpn="BZT52C12-7-F", maker="Diodes Inc.", note="limits the gate voltage of the two transistors")
R_GS = res("100k", S, "power", "holds the two transistors off until the switch is closed")
R_G = res("22k", S, "power")
C_G = cap("100n 50V", S, "power", note="with the two resistors: the transistors turn on over a few milliseconds, which limits the inrush")
D_TVS = dio("SMCJ28A", SMC, S, None, mpn="SMCJ28A", maker="Littelfuse", note="transient suppressor on the 24 V rail")
CB1 = B.add(new("C"), "470u 50V", FP_C10, {1: ("+", "passive", 50), 2: ("-", "passive")}, sheet=S, mpn="EEU-FR1H471", maker="Panasonic").ref
CB2 = B.add(new("C"), "470u 50V", FP_C10, {1: ("+", "passive", 50), 2: ("-", "passive")}, sheet=S, mpn="EEU-FR1H471", maker="Panasonic").ref
B.add("J2", "power switch", FP_P4, {1: ("SW", "passive", 60), 2: ("GND", "passive"), 3: ("LED+", "passive", 30), 4: ("LED-", "passive", 30)}, sheet=S,
      mpn="1803442", maker="Phoenix Contact", note="MCV 1,5/4-G-3,81; to the sealed latching switch on the enclosure (EAO 82-6151.2114, red 24 V ring; "
                                                    "rev J P3-ELE-2, was the white .2154): closing SW to GND switches the board on")
B.net("+24V_IN", "J1.1", "F1.1")
B.net("+24V_F", "F1.2", "Q1.D")                  # drain toward the supply: reversed, its body diode blocks
B.net("+24V_MID", "Q1.S", f"{QSW}.S", f"{D_Z}.K", f"{R_GS}.1", f"{C_G}.1", volts=24.0)
B.net("+24V", f"{QSW}.D", f"{D_TVS}.K", f"{CB1}.+", f"{CB2}.+", "J2.LED+")        # switched off, the body diode of this one blocks
B.net("PWR_GATE", "Q1.G", f"{QSW}.G", f"{D_Z}.A", f"{R_GS}.2", f"{C_G}.2", f"{R_G}.1", volts=24.0)
B.net("PWR_SW", f"{R_G}.2", "J2.SW", volts=24.0)
B.net("GND", "J1.2", f"{D_TVS}.A", f"{CB1}.-", f"{CB2}.-", "J2.GND")
REG = {}
OKI = (FP_SIP3, "Murata", "OKI-78SR-5/1.5-W36-C", "7 to 36 V in")
TSR = (FP_TSR, "Traco Power", "TSR 1-24120", "15 to 36 V in; same pins: RECOM R-78K12-1.0")     # the Murata 12 V type is no longer recommended for new designs
# Stage 4 P4-ELE-2 (P4-ICD-1): the rev J fans (San Ace 9GA0812P4H001, P3-STR-31) draw 4 x 0.22 A = 0.88 A, 88 % of a 1 A TSR 1.
# The fan rail gets the 2 A TSR 2-24120: same pin-out 1 Vin / 2 GND / 3 Vout at 2.54 mm and the same KiCad pads; the body is
# 14.0 x 7.5 x 10.1 mm (Traco TSR 2 datasheet, 8 Oct 2026, read 2026-12-16) instead of 11.7 x 7.6 x 10.2 mm.
FP_TSR2 = K.sip(3, "SIP-3_TSR-1", 14.0, 7.5, 10.1)
TSR2 = (FP_TSR2, "Traco Power", "TSR 2-24120", "15 to 36 V in, 2 A, -40 to +85 C; pins as TSR 1")
for rail, val, (fp_, maker_, mpn, vin_), what in (("+5V", "5 V 1.5 A", OKI, "logic"), ("+5V_AUX", "5 V 1.5 A", OKI, "handset charger"),
                                                 ("+12V_FAN", "12 V 2 A", TSR2, "fans"), ("+12V_AUX", "12 V 1 A", TSR, "dew heaters (two M2, two eyepiece straps)")):
    u = new("U")
    REG[rail] = u
    B.add(u, val, fp_, {1: ("VIN", "pwr_in", 36), 2: ("GND", "pwr_in"), 3: ("VOUT", "pwr_out")}, sheet=S, mpn=mpn, maker=maker_,
          note=f"switching regulator module, {vin_}: {what}")
    ci, co = cap("10u 50V", S, "dcdc", C1210), cap("22u 25V", S, "dcdc", C1206)
    B.net("+24V", f"{u}.VIN", f"{ci}.1")
    B.net(rail, f"{u}.VOUT", f"{co}.1")
    B.net("GND", f"{u}.GND", f"{ci}.2", f"{co}.2")
U_LDO = new("U", "dcdc")
B.add(U_LDO, "LD1117S33", FP_SOT223, {1: ("GND", "pwr_in"), 2: ("VOUT", "pwr_out"), 3: ("VIN", "pwr_in", 15), 4: ("TAB", "passive")}, sheet=S,
      mpn="LD1117S33CTR", maker="STMicroelectronics",
      note="C version, junction -40 to +125 C (rev J P3-ELE-4; ST DocID2572 Rev 38 table 26 order code, read 2026-12-15); "
           "3.3 V for the drivers' logic, transceivers, GPS and sensors")
ci, co = cap("10u 25V", S, "dcdc", C1206), cap("10u 25V", S, "dcdc", C1206)
B.net("+5V", f"{U_LDO}.VIN", f"{ci}.1")
B.net("+3V3", f"{U_LDO}.VOUT", f"{U_LDO}.TAB", f"{co}.1")
B.net("GND", f"{U_LDO}.GND", f"{ci}.2", f"{co}.2")

# ================================================================================================ 2 MOUNT COMPUTER
S = "2 Mount computer"
T_LEFT = ["GND", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "3V3", "24", "25", "26", "27", "28", "29", "30", "31", "32"]
T_RIGHT = ["VIN", "GND_R", "3V3_R", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13", "GND_R2", "41", "40", "39", "38", "37", "36", "35", "34", "33"]
pins = {}
for i, n in enumerate(T_LEFT):
    pins[f"L{i + 1}"] = (n, "pwr_in" if n == "GND" else ("pwr_out" if n == "3V3" else "io"), None if n == "GND" else 3.6)
for i, n in enumerate(T_RIGHT):
    kind = "pwr_in" if n in ("VIN", "GND_R", "GND_R2") else ("pwr_out" if n == "3V3_R" else "io")
    pins[f"R{i + 1}"] = (n, kind, 5.5 if n == "VIN" else (None if n.startswith("GND") else 3.6))
B.add("MOD1", "GB16-MCU1 (RT1062 industrial)", FP_TEENSY, pins, sheet=S,
      mpn="GB16-MCU1 [HUMAN: custom module to be built; MIMXRT1062CVJ5B + PJRC MKL02Z32VFG4 bootloader chip + W25Q64JV..IM flash]",
      maker="GB-16 custom (Teensy 4.1 pin-compatible)",
      note="Stage 4 D-014 (P4-ELE-1): on two 1 x 24 socket strips, Teensy 4.1 outline and edge pin-out; processor MIMXRT1062CVJ5B "
           "(NXP IMXRT1060IEC Rev 4: Tj -40 to +105 C, 528 MHz max, 12 x 12 mm 0.8 mm MAPBGA196 like the DVJ6B), every module part rated "
           "-40 C or below; firmware built with F_CPU 528 MHz; 3.3 V logic, pins not 5 V tolerant; no VUSB-VIN link on the module. "
           "Prototype: a Teensy 4.1 (DEV-16996) fits the same sockets, with the box heater and start-up interlock (D-014 A)")
D_VIN = dio("1N5819HW", SOD, S, "dcdc", mpn="1N5819HW-7-F", maker="Diodes Inc.", note="Schottky 40 V 1 A; feeds the Teensy from the 5 V rail")
C_VIN = cap("10u 25V", S, "dcdc", C1206)
B.net("+5V", f"{D_VIN}.A")
B.net("TEENSY_VIN", f"{D_VIN}.K", "MOD1.VIN", f"{C_VIN}.1", volts=5.0)
B.net("GND", f"{C_VIN}.2")
B.net("GND", "MOD1.GND", "MOD1.GND_R", "MOD1.GND_R2")
B.nc("MOD1.3V3", "MOD1.3V3_R")                    # the Teensy's own 3.3 V is not used on the board
# rev L: pin 2 is ANVIL_OK (D-029); pin 11 is LOOP_OPEN from board P1 change 2 (safety loop, end of "5 Ports")

# ================================================================================================ 3 WI-FI AND ENCODERS
S = "3 Wi-Fi and encoders"
E_LEFT = ["3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27", "IO14", "IO12", "GND", "IO13", "D2", "D3", "CMD", "5V"]
E_RIGHT = ["GND_R", "IO23", "IO22", "TX0", "RX0", "IO21", "GND_R2", "IO19", "IO18", "IO5", "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "D1", "D0", "CLK"]
pins = {}
for i, n in enumerate(E_LEFT):
    pins[f"L{i + 1}"] = (n, "pwr_in" if n in ("GND", "5V") else ("pwr_out" if n == "3V3" else "io"), 5.5 if n == "5V" else (None if n == "GND" else 3.6))
for i, n in enumerate(E_RIGHT):
    pins[f"R{i + 1}"] = (n, "pwr_in" if n.startswith("GND") else "io", None if n.startswith("GND") else 3.6)
B.add("MOD2", "ESP32-DevKitC-32UE", FP_ESP, pins, sheet=S, mpn="ESP32-DevKitC-32UE", maker="Espressif",
      note="on two 1 x 19 socket strips; external antenna on its U.FL socket; runs the OnStep Smart Web Server")
B.net("+5V", "MOD2.5V")
B.net("GND", "MOD2.GND", "MOD2.GND_R", "MOD2.GND_R2")
B.nc(*[f"MOD2.{n}" for n in ("3V3", "EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27", "IO14", "IO12", "IO13", "D2", "D3", "CMD",
                             "TX0", "RX0", "IO17", "IO16", "IO4", "IO0", "IO2", "IO15", "D1", "D0", "CLK")])
# serial link, on the Smart Web Server's swapped pins, so that the ESP32's own USB port stays free for programming
B.net("ESP_RX", "MOD1.8", "MOD2.IO23")              # Teensy TX2 (pin 8) -> ESP32 GPIO23
B.net("ESP_TX", "MOD1.7", "MOD2.IO5")               # ESP32 GPIO5 -> Teensy RX2 (pin 7)
for name, ma, slo, jref, tma, tslo in (("AZ", "IO18", "IO19", "J5", "26", "27"), ("ALT", "IO22", "IO21", "J6", "32", "12")):
    g = f"enc_{name}"
    u = new("U", g)
    B.add(u, "SN65HVD30", FP_SOIC8, {1: ("VCC", "pwr_in", 3.6), 2: ("R", "out", 3.6), 3: ("D", "in", 3.6), 4: ("GND", "pwr_in"),
                                      5: ("Y", "out", 12), 6: ("Z", "out", 12), 7: ("B", "in", 12), 8: ("A", "in", 12)}, sheet=S,
          mpn="SN65HVD30DR", maker="Texas Instruments", note=f"RS-422 driver and receiver for the {name.lower()} encoder (BiSS-C: clock out, data in)")
    cd = cap("100n", S, g)
    rt = res("120R", S, g, "terminates the data pair")
    fz = B.two(new("F", g), "0.5 A", C1206, S, mpn="MF-NSMF050/16X-2", maker="Bourns",
               note="resettable fuse in the encoder's 5 V, 16 V type; 0.75 ohm at most, so the encoder keeps more than the 4.5 V it needs").ref
    cs = cap("10u 25V", S, g, C1206)
    for a, b_ in (("MA+", "MA-"), ("SLO+", "SLO-")):
        d = new("D", g)
        B.add(d, "SM712", FP_SOT23, {1: ("IO1", "passive", 12), 2: ("IO2", "passive", 12), 3: ("GND", "passive")}, sheet=S, mpn="SM712-02HTG",
              maker="Littelfuse", note="surge protection of one RS-422 pair")
        B.net(f"{name}_{a}", f"{d}.IO1")
        B.net(f"{name}_{b_}", f"{d}.IO2")
        B.net("GND", f"{d}.GND")
    B.add(jref, f"{name.lower()} encoder", FP_P6, {1: ("+5V", "pwr_out", 5.5), 2: ("GND", "pwr_out"), 3: ("MA+", "passive", 12), 4: ("MA-", "passive", 12),
                                                 5: ("SLO+", "passive", 12), 6: ("SLO-", "passive", 12)}, sheet=S, mpn="1803468", maker="Phoenix Contact",
          note="MCV 1,5/6-G-3,81; BiSS-C encoder: supply, clock pair, data pair")
    B.net("+3V3", f"{u}.VCC", f"{cd}.1")
    B.net("GND", f"{u}.GND", f"{cd}.2", f"{jref}.GND", f"{cs}.2")
    # who reads the encoder is chosen by two links: as built the ESP32 (Smart Web Server); moved over, the Teensy (OnStepX servo mode)
    B.net(f"{name}_MA_X", f"{u}.D")
    B.net(f"{name}_SLO_X", f"{u}.R")
    for sig, esp, tee in (("MA", ma, tma), ("SLO", slo, tslo)):
        ra = B.two(new("R", g), "0R, not fitted", CHIP, S, dnp=True,
                   note="link, left open from Stage 4 (D-017, P4-FW-1): the ESP32 no longer reads the encoder").ref
        rb = B.two(new("R", g), "0R", CHIP, S,
                   note="link, fitted from Stage 4 (D-017, P4-FW-1): the mount computer reads the encoder (BiSS-C) and closes the tracking loop").ref
        B.net(f"{name}_{sig}_X", f"{ra}.1", f"{rb}.1")
        B.net(f"{name}_{sig}", f"MOD2.{esp}", f"{ra}.2")
        B.net(f"{name}_{sig}_T", f"MOD1.{tee}", f"{rb}.2")
    B.net(f"{name}_MA+", f"{u}.Y", f"{jref}.MA+", volts=3.3)
    B.net(f"{name}_MA-", f"{u}.Z", f"{jref}.MA-", volts=3.3)
    B.net(f"{name}_SLO+", f"{u}.A", f"{jref}.SLO+", f"{rt}.1", volts=5.0)
    B.net(f"{name}_SLO-", f"{u}.B", f"{jref}.SLO-", f"{rt}.2", volts=5.0)
    B.net("+5V", f"{fz}.1")
    B.net(f"{name}_ENC_5V", f"{fz}.2", f"{jref}.+5V", f"{cs}.1", volts=5.0)

# ================================================================================================ 4 MOTOR DRIVERS
S = "4 Motor drivers"
S_LEFT = ["EN", "SDI", "SCK", "CS", "SDO", "DCO", "STEP", "DIR"]
S_RIGHT = ["VM", "GND", "M2B", "M2A", "M1A", "M1B", "VIO", "GND2"]
AXES = (("DRV1", "AZ", "J3", dict(EN="33", SDI="37", SCK="36", CS="35", STEP="38", DIR="39")),
        ("DRV2", "ALT", "J4", dict(EN="40", SDI="41", SCK="13", CS="14", STEP="15", DIR="16")))
DRV_CAP = {}
for ref, name, jref, tp in AXES:
    pins = {}
    for i, n in enumerate(S_LEFT):
        pins[f"L{i + 1}"] = (n, "io" if n == "SDO" else ("out" if n == "DCO" else "in"), 5.5)
    for i, n in enumerate(S_RIGHT):
        kind = "pwr_in" if n in ("VM", "GND", "GND2", "VIO") else "out"
        pins[f"R{i + 1}"] = (n, kind, 35 if n == "VM" or n.startswith("M") else (5.5 if n == "VIO" else None))
    B.add(ref, "SilentStepStick TMC5160", FP_STICK, pins, sheet=S, mpn="201899-001 (SilentStepStick TMC5160 10-35V V1.5)", maker="Watterott",
          note=f"{name.lower()} motor driver on two 1 x 8 socket strips; 10 to 35 V, up to 3 A r.m.s. with a heat sink and moving air; set here to 2.0 A")
    cv = B.add(new("C"), "100u 50V", FP_C8, {1: ("+", "passive", 50), 2: ("-", "passive")}, sheet=S, mpn="EEU-FR1H101", maker="Panasonic").ref
    DRV_CAP[ref] = cv
    B.add(jref, f"{name.lower()} motor", FP_T4, {1: ("M1B", "passive", 35), 2: ("M1A", "passive", 35), 3: ("M2A", "passive", 35), 4: ("M2B", "passive", 35)}, sheet=S,
          mpn="1755752", maker="Phoenix Contact", note="MSTBVA 2,5/4-G-5,08; the two motor phases, in the order of the driver's pins: 1B 1A 2A 2B")
    B.net("+24V", f"{ref}.VM", f"{cv}.+")
    B.net("GND", f"{ref}.GND", f"{ref}.GND2", f"{cv}.-")
    B.net("+3V3", f"{ref}.VIO")
    for sig in ("EN", "SDI", "SCK", "CS", "STEP", "DIR"):
        # board change 2: the enable line of each mount driver passes through the OR gate of the safety loop ({name}_ENN)
        B.net(f"{name}_{sig}", f"MOD1.{tp[sig]}", *([] if sig == "EN" else [f"{ref}.{sig}"]))
    B.net("TMC_SDO", f"{ref}.SDO")
    B.nc(f"{ref}.DCO")
    for ph in ("M1A", "M1B", "M2A", "M2B"):
        B.net(f"{name}_{ph}", f"{ref}.{ph}", f"{jref}.{ph}", volts=24.0)
    r = res("10k", S, "drv", "the driver stays disabled while the Teensy is in reset")
    B.net(f"{name}_EN", f"{r}.1")
    c_ = cap("100n", S, "drv")
    B.net("+3V3", f"{r}.2", f"{c_}.1")
    B.net("GND", f"{c_}.2")
B.net("TMC_SDO", "MOD1.34")
r = res("10k", S, "drv", "keeps the shared data-out line defined while no driver is selected")
B.net("TMC_SDO", f"{r}.1")
B.net("+3V3", f"{r}.2")

# ================================================================================================ 5 PORTS
S = "5 Ports"
# (rev J, P3-ELE-6) the CAN port (U8, J7) and the three spare limit/home inputs (J15 of P1) are removed: no customer need.
# Teensy pins 9, 21, 22, 30 and 31 are freed and reused below (eyepiece heaters, fine-stage drivers).
FP_P2_H = K.header(1, 2)


def tvs(net, value, note, fp=None):
    """rev J, P3-ELE-3: a transient suppressor from a connector line to ground.  The exact parts are to be chosen (no
    order code was confirmed from a maker's page): value states standoff class, the BOM line carries [HUMAN]."""
    d = dio(value, fp or SOD, S, "prot", note=note + " [HUMAN: select and confirm the order code]")
    B.net(net, f"{d}.K")
    B.net("GND", f"{d}.A")
    return d


T33 = "TVS 3.3 V uni [HUMAN part]"
T5 = "TVS 5 V uni [HUMAN part]"
T15 = "TVS 15 V uni [HUMAN part]"
T28 = "TVS 28 V uni [HUMAN part]"
# GPS (a module board with its own antenna socket) and weather sensor
B.add("J8", "GPS", FP_H5, {1: ("3V3", "pwr_out", 3.6), 2: ("GND", "pwr_out"), 3: ("TXD", "out", 3.6), 4: ("RXD", "in", 3.6), 5: ("PPS", "out", 3.6)}, sheet=S,
      note="1 x 5 header for a u-blox MAX-M10S module board: supply, serial, time pulse")
F_EXT = B.two(new("F", "misc"), "0.5 A", C1206, S, mpn="MF-NSMF050/16X-2", maker="Bourns",
              note="rev J P3-ELE-3f: resettable fuse in the 3.3 V that leaves the board (GPS, weather probe, tube lead, wired handset): "
                   "a short in a lead no longer pulls down the logic rail").ref
B.net("+3V3", f"{F_EXT}.1")
B.net("+3V3_EXT", f"{F_EXT}.2", "J8.3V3", volts=3.3)
B.net("GND", "J8.GND")
B.net("GPS_TX", "J8.TXD", "MOD1.0")
B.net("GPS_RX", "MOD1.1", "J8.RXD")
B.net("GPS_PPS", "J8.PPS", "MOD1.20")
B.add("J9", "weather sensor", FP_H4, {1: ("3V3", "pwr_out", 3.6), 2: ("GND", "pwr_out"), 3: ("SDA", "passive", 3.6), 4: ("SCL", "passive", 3.6)}, sheet=S,
      note="1 x 4 header for a BME280 probe (temperature, humidity, pressure: for refraction and dew point); rev J P3-ELE-1: "
           "the probe is mounted OUTSIDE the box, shaded from the sky, so that it reads ambient air, not the box's warm air")
ra, rb = res("4k7", S, "misc"), res("4k7", S, "misc")
B.net("+3V3", f"{ra}.1", f"{rb}.1")
B.net("+3V3_EXT", "J9.3V3")
B.net("GND", "J9.GND")
B.net("I2C_SDA", "MOD1.18", "J9.SDA", f"{ra}.2")
B.net("I2C_SCL", "MOD1.19", "J9.SCL", f"{rb}.2")
# switched 12 V outputs: tube fans, two secondary-mirror heaters, two eyepiece heater straps (rev J), the accessory output;
# mirror and structure temperature sensors on a one-wire bus
B.add("J11", "tube", FP_P8, {1: ("+12V_FAN", "pwr_out", 16), 2: ("FAN-", "passive", 30), 3: ("+12V_AUX", "pwr_out", 16), 4: ("DEW1-", "passive", 30),
                             5: ("DEW2-", "passive", 30), 6: ("3V3", "pwr_out", 3.6), 7: ("1W", "passive", 3.6), 8: ("GND", "pwr_out")}, sheet=S, mpn="1803484",
      maker="Phoenix Contact", note="MCV 1,5/8-G-3,81; to the tube: fans, M2 heaters (2 x 2 W, rev J), DS18B20 sensors on the one-wire bus "
                                    "(primary mirrors, one on the back of each M2 (P3-ELE-1), four on the structure for the fine stage (P3-TUB-3))")
B.add("J12", "accessory 12 V", FP_P2, {1: ("+12V_ACC", "pwr_out", 16), 2: ("OUT-", "passive", 30)}, sheet=S, mpn="1803426", maker="Phoenix Contact",
      note="switched 12 V, 1 A, on the M12 accessory socket; own regulator from rev J (P3-ELE-7)")
B.add("J16", "eyepiece heaters", FP_P4, {1: ("+12V_AUX", "pwr_out", 16), 2: ("DEW3-", "passive", 30), 3: ("+12V_AUX2", "pwr_out", 16), 4: ("DEW4-", "passive", 30)},
      sheet=S, mpn="1803442", maker="Phoenix Contact",
      note="MCV 1,5/4-G-3,81; rev J (P3-DET-2, OI-ELE-1): the two eyepiece heater straps, 1.5 W each at 12 V (96 ohm)")
for sig, pin, load, rail in (("FAN", "24", "J11.FAN-", "+12V_FAN"), ("DEW1", "25", "J11.DEW1-", "+12V_AUX"), ("DEW2", "28", "J11.DEW2-", "+12V_AUX"),
                             ("AUX4", "29", "J12.OUT-", "+12V_ACC"), ("DEW3", "9", "J16.DEW3-", "+12V_AUX"), ("DEW4", "22", "J16.DEW4-", "+12V_AUX")):
    q = new("Q", "out")
    B.add(q, "AO3400A", FP_SOT23, {1: ("G", "in", 12), 2: ("S", "passive"), 3: ("D", "passive", 30)}, sheet=S, mpn="AO3400A", maker="Alpha & Omega",
          note=f"low-side switch: {sig.lower()}")
    rg = res("100R", S, "out")
    rp = res("100k", S, "out", "output off while the Teensy is in reset")
    d = dio("SS14", SMA, S, "out", mpn="SS14", maker="onsemi", note="freewheel diode: cathode to the 12 V rail")
    B.net(f"{sig}_PWM", f"MOD1.{pin}", f"{rg}.1")
    B.net(f"{sig}_GATE", f"{rg}.2", f"{q}.G", f"{rp}.1", volts=3.3)
    B.net("GND", f"{q}.S", f"{rp}.2")
    B.net(f"{sig}_OUT", f"{q}.D", load, f"{d}.A", volts=12.0)
    B.net(rail, f"{d}.K")
    tvs(f"{sig}_OUT", T15, f"switched {sig.lower()} line on a lead; standoff at least 13.8 V, clamp below the 30 V of the AO3400A")
B.net("+12V_FAN", "J11.+12V_FAN")
B.net("+12V_AUX", "J11.+12V_AUX", "J16.+12V_AUX", "J16.+12V_AUX2")
B.net("+12V_ACC", "J12.+12V_ACC")
B.net("+3V3_EXT", "J11.3V3")
B.net("GND", "J11.GND")
for rail_ in ("+12V_FAN", "+12V_AUX", "+12V_ACC"):
    tvs(rail_, T15, f"{rail_} where it leaves the board")
r = res("4k7", S, "misc", "one-wire pull-up")
B.net("ONEWIRE", "MOD1.10", "J11.1W", f"{r}.1")
B.net("+3V3", f"{r}.2")
tvs("ONEWIRE", T33, "one-wire bus on the tube lead")
tvs("I2C_SDA", T33, "weather probe lead (outside the box from rev J)")
tvs("I2C_SCL", T33, "weather probe lead (outside the box from rev J)")
tvs("+3V3_EXT", T33, "3.3 V on the leads")
# status light (the ring of the power switch) and buzzer
qa, qb, qz = new("Q", "ui"), new("Q", "ui"), new("Q", "ui")
for q, what in ((qa, "status light, first stage"), (qb, "status light: on when the firmware pulls its status pin low, as OnStepX does"), (qz, "buzzer")):
    B.add(q, "2N7002", FP_SOT23, {1: ("G", "in", 20), 2: ("S", "passive"), 3: ("D", "passive", 60)}, sheet=S, mpn="2N7002,215", maker="Nexperia", note=what)
rpu, rled = res("10k", S, "ui"), res("100R", S, "ui", "in series with the 24 V light ring of the switch")
rpd = res("100k", S, "ui", "rev J P3-ELE-2: pulled up, so that with the Teensy in reset the light is off; the firmware dims it by PWM on pin 23")
B.net("STATUS_N", "MOD1.23", f"{qa}.G", f"{rpd}.1")
B.net("+3V3", f"{rpd}.2")
B.net("STATUS_INV", f"{qa}.D", f"{rpu}.1", f"{qb}.G", volts=3.3)
B.net("+3V3", f"{rpu}.2")
B.net("GND", f"{qa}.S", f"{qb}.S", f"{qz}.S")
B.net("LED_K", f"{qb}.D", f"{rled}.1", volts=24.0)
B.net("LED_RING-", f"{rled}.2", "J2.LED-", volts=24.0)
tvs("LED_RING-", T28, "light-ring line to the switch bezel")
tvs("PWR_SW", T28, "switch line to the switch bezel (sits near 24 V while open)")
B.add("BZ1", "buzzer 5 V", FP_BUZ, {1: ("+", "passive", 6), 2: ("-", "passive", 6)}, sheet=S, mpn="CEM-1205-IC", maker="Same Sky (CUI)",
      note="magnetic buzzer with its own drive circuit, 12 mm, pins 7.6 mm apart")
rg, rp = res("100R", S, "ui"), res("100k", S, "ui")
B.net("BUZZER", "MOD1.17", f"{rg}.1")
B.net("BUZZER_G", f"{rg}.2", f"{qz}.G", f"{rp}.1", volts=3.3)
B.net("GND", f"{rp}.2")
B.net("+5V", "BZ1.+")
B.net("BUZZER_K", "BZ1.-", f"{qz}.D", volts=5.0)
# hand controller: wired port (an OnStep Smart Hand Controller talks over the four ST4 lines) and the charging contacts of the cradle
B.add("J13", "handset (wired)", FP_P6, {1: ("3V3", "pwr_out", 3.6), 2: ("GND", "pwr_out"), 3: ("W", "passive", 3.6), 4: ("S", "passive", 3.6),
                                       5: ("N", "passive", 3.6), 6: ("E", "passive", 3.6)}, sheet=S, mpn="1803468", maker="Phoenix Contact",
      note="the four ST4 lines, with 3.3 V and ground (kept: whether the handset is wired or wireless is open [HUMAN], R6.1)")
for sig, pin in (("W", "3"), ("S", "4"), ("N", "5"), ("E", "6")):
    r = res("220R", S, "ui", "series protection")
    B.net(f"ST4_{sig}", f"MOD1.{pin}", f"{r}.1")
    B.net(f"ST4_{sig}_J", f"{r}.2", f"J13.{sig}", volts=3.3)
    tvs(f"ST4_{sig}_J", T33, "wired-handset line")
B.net("+3V3_EXT", "J13.3V3")
B.net("GND", "J13.GND")
B.add("J14", "cradle 5 V", FP_P2, {1: ("+5V", "pwr_out", 5.5), 2: ("GND", "pwr_out")}, sheet=S, mpn="1803426", maker="Phoenix Contact",
      note="charging contacts of the handset cradle")
fz = B.two(new("F", "misc"), "1.1 A", C1206, S, mpn="MF-NSMF110-2", maker="Bourns", note="resettable fuse").ref
B.net("+5V_AUX", f"{fz}.1")
B.net("CRADLE_5V", f"{fz}.2", "J14.+5V", volts=5.0)
B.net("GND", "J14.GND")
tvs("CRADLE_5V", T5, "bare charging contacts of the cradle")
# rev J, P3-FW-4: the Teensy's Program line to a recessed push-button on the box wall, beside the M12 service socket, so that a
# failed USB update can always be recovered with the lid closed.  The Program pin is not on the Teensy's two edge rows: a short
# two-wire lead joins J19 to the Teensy's Program and GND pads (pad location from the PJRC card [HUMAN H-FM-5]).
B.add("J15", "Program button", FP_P2, {1: ("PGM", "passive", 3.6), 2: ("GND", "pwr_out")}, sheet=S, mpn="1803426", maker="Phoenix Contact",
      note="MC 1,5/2-G-3,81; rev J P3-FW-4: to the recessed Program push-button on the box wall (IP67 button [HUMAN part])")
B.add("J19", "to Teensy Program pad", FP_P2_H, {1: ("PGM", "passive", 3.6), 2: ("GND", "pwr_out")}, sheet=S,
      note="1 x 2 header; lead to the Teensy 4.1 Program and GND pads [HUMAN H-FM-5: pad location]")
r = res("100R", S, "prot", "series resistor between the button lead and the Teensy's Program pin")
B.net("PGM_J", "J15.PGM", f"{r}.1", volts=3.3)
B.net("TEENSY_PGM", f"{r}.2", "J19.PGM", volts=3.3)
B.net("GND", "J15.GND", "J19.GND")
tvs("PGM_J", T33, "Program-button line (the user presses the button)")

# ================================================================================================ 6 FINE CORRECTION STAGE (rev J)
S = "6 Fine stage"
# P3-TUB-3 (D-012): a 2-axis fine stage under the right eyepiece carriage, driven from altitude and temperature.  The actuator
# is chosen by the CAD workstream; until that is known the board assumes two small two-phase steppers with a home switch each
# [ASSUME, to be reconciled].  The drivers are the same SilentStepStick TMC5160 module as the main axes, run in the chip's own
# positioning mode over SPI (target position written by the Teensy), because the Teensy has only seven free pins after
# P3-ELE-6: step and direction for two axes plus homes and the two heater outputs would need nine.  In that mode the STEP and
# DIR pins of the module are the chip's left and right reference-switch inputs (REFL/REFR) [HUMAN: confirm in the TMC5160
# data sheet and on the Watterott module, SD_MODE link to GND].  The SPI clock and data lines are shared with the altitude
# driver; each fine-stage driver has its own chip select; one enable line serves both.
FS = {}
for ref, ax, cs_pin in (("DRV3", "FSX", "30"), ("DRV4", "FSY", "31")):
    pins = {}
    for i, n in enumerate(S_LEFT):
        pins[f"L{i + 1}"] = (n, "io" if n == "SDO" else ("out" if n == "DCO" else "in"), 5.5)
    for i, n in enumerate(S_RIGHT):
        kind = "pwr_in" if n in ("VM", "GND", "GND2", "VIO") else "out"
        pins[f"R{i + 1}"] = (n, kind, 35 if n == "VM" or n.startswith("M") else (5.5 if n == "VIO" else None))
    B.add(ref, "SilentStepStick TMC5160", FP_STICK, pins, sheet=S, mpn="201899-001 (SilentStepStick TMC5160 10-35V V1.5)", maker="Watterott",
          note=f"fine-stage {ax[-1].lower()} driver (P3-TUB-3) on two 1 x 8 socket strips; SPI positioning mode (SD_MODE link to GND); "
               "current set over SPI to the actuator's rating [HUMAN: actuator]")
    cv = B.add(new("C"), "100u 50V", FP_C8, {1: ("+", "passive", 50), 2: ("-", "passive")}, sheet=S, mpn="EEU-FR1H101", maker="Panasonic").ref
    FS[ref] = cv
    jref = "J17" if ax == "FSX" else "J18"
    B.add(jref, f"fine stage {ax[-1].lower()}", FP_P6, {1: ("M1B", "passive", 35), 2: ("M1A", "passive", 35), 3: ("M2A", "passive", 35), 4: ("M2B", "passive", 35),
                                                       5: ("REF", "passive", 3.6), 6: ("GND", "pwr_out")}, sheet=S, mpn="1803468", maker="Phoenix Contact",
          note=f"MCV 1,5/6-G-3,81; rev J P3-TUB-3: fine-stage {ax[-1].lower()} actuator (two phases) and its home switch to GND, via the tube lead")
    B.net("+24V", f"{ref}.VM", f"{cv}.+")
    B.net("GND", f"{ref}.GND", f"{ref}.GND2", f"{cv}.-", f"{jref}.GND")
    B.net("+3V3", f"{ref}.VIO")
    B.net("FS_EN", f"{ref}.EN")
    B.net("ALT_SDI", f"{ref}.SDI")
    B.net("ALT_SCK", f"{ref}.SCK")
    B.net(f"{ax}_CS", f"MOD1.{cs_pin}", f"{ref}.CS")
    B.net("TMC_SDO", f"{ref}.SDO")
    B.nc(f"{ref}.DCO")
    for ph in ("M1A", "M1B", "M2A", "M2B"):
        B.net(f"{ax}_{ph}", f"{ref}.{ph}", f"{jref}.{ph}", volts=24.0)
    # home switch on REFL (the STEP pin in positioning mode): pull-up, series resistor and suppressor on the lead side
    rpu_, rs_, cf_ = res("10k", S, "fs"), res("1k", S, "fs"), cap("100n", S, "fs")
    B.net(f"{ax}_REFL", f"{ref}.STEP", f"{rpu_}.1", f"{rs_}.1", f"{cf_}.1", volts=3.3)
    B.net(f"{ax}_REF_J", f"{rs_}.2", f"{jref}.REF", volts=3.3)
    B.net("+3V3", f"{rpu_}.2")
    B.net("GND", f"{cf_}.2")
    tvs(f"{ax}_REF_J", T33, f"fine-stage {ax[-1].lower()} home-switch line on the tube lead")
    rr = res("10k", S, "fs", "REFR (the DIR pin in positioning mode) held inactive")
    B.net(f"{ax}_REFR", f"{ref}.DIR", f"{rr}.1", volts=3.3)
    B.net("+3V3", f"{rr}.2")
r = res("10k", S, "fs", "both fine-stage drivers stay disabled while the Teensy is in reset")
c_ = cap("100n", S, "fs")
B.net("FS_EN", "MOD1.21", f"{r}.1")
B.net("+3V3", f"{r}.2", f"{c_}.1")
B.net("GND", f"{c_}.2")

# ================================================================================================ 1 POWER, rev J additions
S = "1 Power"
# P3-ELE-7: a regulator of its own for the accessory socket (same module as the fan and heater regulators)
U_ACC = new("U")
B.add(U_ACC, "12 V 1 A", FP_TSR, {1: ("VIN", "pwr_in", 36), 2: ("GND", "pwr_in"), 3: ("VOUT", "pwr_out")}, sheet=S, mpn=TSR[2], maker=TSR[1],
      note=f"switching regulator module, {TSR[3]}: accessory socket (rev J, P3-ELE-7)")
ci, co = cap("10u 50V", S, "acc", C1210), cap("22u 25V", S, "acc", C1206)
B.net("+24V", f"{U_ACC}.VIN", f"{ci}.1")
B.net("+12V_ACC", f"{U_ACC}.VOUT", f"{co}.1")
B.net("GND", f"{U_ACC}.GND", f"{ci}.2", f"{co}.2")
REG["+12V_ACC"] = U_ACC
# P3-ELE-3a: the inlet is protected also while the board is switched off (D2 sits after the switch)
D_TVSIN = dio("TVS 28 V bidir. SMCJ28 family [HUMAN]", SMC, S, None,
              note="rev J P3-ELE-3a: bidirectional suppressor at the fused inlet, before the reverse-polarity FET (bidirectional, so a reversed "
                   "supply does not conduct through it); SMCJ28 family, bidirectional (CA) variant [HUMAN: confirm the order code]")
B.net("+24V_F", f"{D_TVSIN}.K")
B.net("GND", f"{D_TVSIN}.A")
# rev L P5-PRD-3: test pads for the bed-of-nails station (FX-16): every supply rail and two grounds, bare 1.5 mm pads on the
# component side on the 2.54 mm grid (the circuit and router keep surface pads on the top copper).
TP_NETS = ("+24V_IN", "+24V_F", "+24V", "+5V", "+5V_AUX", "+12V_FAN", "+12V_AUX", "+12V_ACC", "+3V3", "+3V3_EXT", "GND", "GND")
for n_, net_ in enumerate(TP_NETS):
    B.add(f"TP{n_ + 1}", "test point", FP_TP, {1: ("TP", "passive")}, sheet="1 Power", note=f"rev L P5-PRD-3: bare pad, {net_}; probe for station 1 (FX-16)")
    B.net(net_, f"TP{n_ + 1}.TP")

# ================================================================================================ 5 PORTS, rev L addition
S = "5 Ports"
# rev L, D-029: docking-anvil interlock (added last, so that no earlier reference designator changes).  A normally-open microswitch Sw_AnvilPresent on the right fork-arm anvil seat closes
# to GND when the -5 deg anvil is fitted; two-wire lead Cbl_AnvilSwitch along the right-arm lead route to J20.  ANVIL_OK is
# active low: pulled up on the board, so an open switch, a missing anvil, an unplugged or broken lead all read "not fitted"
# (fail-safe).  Same input circuit as the fine-stage home switches (Stage 3 practice, P3-ELE-3): 10k pull-up at the MCU pin,
# 1k series resistor and 100 nF to ground (1.1 ms), 3.3 V suppressor on the lead side.  Debounced in the firmware (gb16_safety.c).
B.add("J20", "anvil switch", FP_P3, {1: ("ANV", "passive", 3.6), 2: ("GND", "pwr_out"), 3: ("LOOP", "passive", 16)}, sheet=S,
      mpn="MCV 1,5/3-G-3,81 [HUMAN: Phoenix order no.]", maker="Phoenix Contact",
      note="rev L D-029: docking-anvil switch (Sw_AnvilPresent, normally open, closed = anvil fitted) on lead Cbl_AnvilSwitch; pin 1 switch, "
           "pin 2 GND, pin 3 return of the 12 V safety loop (board change 2); the only 3-way header on the board, so no other plug fits it (P5-PRD-2)")
R_ANV_PU, R_ANV_S, C_ANV = res("10k", S, "anvil", "ANVIL_OK pull-up: an open switch or lead reads 'anvil not fitted'"), \
    res("1k", S, "anvil", "series resistor, anvil-switch lead"), cap("100n", S, "anvil", note="with the 1k: 0.1 ms filter on the anvil-switch lead")
B.net("ANVIL_OK", "MOD1.2", f"{R_ANV_PU}.1", f"{R_ANV_S}.1", f"{C_ANV}.1", volts=3.3)
B.net("ANVIL_J", f"{R_ANV_S}.2", "J20.ANV", volts=3.3)
B.net("+3V3", f"{R_ANV_PU}.2")
B.net("GND", f"{C_ANV}.2", "J20.GND")
D_ANV = tvs("ANVIL_J", T33, "docking-anvil switch line on the right-arm lead (rev L, D-029)")
GROUP.setdefault("anvil", []).append(D_ANV)
GROUP["prot"].remove(D_ANV) if D_ANV in GROUP.get("prot", []) else None
# ================================================================================================ 4 MOTOR DRIVERS, board change 2
# Safety loop (26 December 2026): the mount motors run only while the cage is clamped and the red altitude lock is out.
# +12V_AUX leaves on J11.3, passes a 1 kohm resistor in the tube junction box, the six clamp switches (normally closed, forced open
# when a clamp lets go), the altitude axis on the former J16.3 conductor, the lock switch in the left arm, and comes back on J20.3.
# 2.2 kohm loads the loop with 3.7 mA (switch contacts need 1 mA); about 8 V there turns Q10 on and pulls LOOP_OPEN low.
# LOOP_OPEN high (switch open, wire broken, plug out, short to ground, no 12 V) drives both OR gates high: DRV_ENN of the azimuth and
# altitude drivers goes high whatever the mount computer or its program does.  The computer reads the same line on pin 11.
S = "4 Motor drivers"
R_LL = res("2k2", S, "loop", "load of the safety loop: 3.7 mA through the switch contacts")
R_LG, R_LD = res("10k", S, "loop", "gate resistor, safety loop"), res("22k", S, "loop", "gate to ground: an open loop switches the transistor off")
C_LG = cap("100n", S, "loop", note="with 10k and 22k: 0.7 ms filter")
Q_LP = new("Q", "loop")
B.add(Q_LP, "2N7002", FP_SOT23, {1: ("G", "in", 20), 2: ("S", "passive"), 3: ("D", "passive", 60)}, sheet=S, mpn="2N7002-7-F", maker="Diodes Inc.",
      note="on while the safety loop is closed; its drain LOOP_OPEN is low then")
R_LP = res("10k", S, "loop", "LOOP_OPEN pull-up: no loop current reads as open")
B.net("LOOP_J", "J20.LOOP", f"{R_LL}.1", f"{R_LG}.1", volts=12.0)
B.net("LOOP_G", f"{R_LG}.2", f"{R_LD}.1", f"{C_LG}.1", f"{Q_LP}.G", volts=8.0)
B.net("LOOP_OPEN", f"{Q_LP}.D", f"{R_LP}.1", "MOD1.11", volts=3.3)
B.net("+3V3", f"{R_LP}.2")
B.net("GND", f"{R_LL}.2", f"{R_LD}.2", f"{C_LG}.2", f"{Q_LP}.S")
D_LP = tvs("LOOP_J", T15, "return of the safety loop (board change 2)")
GROUP["loop"].append(D_LP)
GROUP["prot"].remove(D_LP) if D_LP in GROUP.get("prot", []) else None
for name, ref in (("AZ", "DRV1"), ("ALT", "DRV2")):
    u = new("U", "loop")
    B.add(u, "74LVC1G32", FP_SOT235, {1: ("A", "in", 5.5), 2: ("B", "in", 5.5), 3: ("GND", "pwr_in"), 4: ("Y", "out"), 5: ("VCC", "pwr_in", 5.5)}, sheet=S,
          mpn="SN74LVC1G32DBVR", maker="Texas Instruments", note=f"OR gate: the {name.lower()} motor driver is off when the computer says so OR the safety loop is open")
    r, c_ = res("10k", S, "loop", "keeps the driver off if the gate is missing"), cap("100n", S, "loop")
    B.net(f"{name}_EN", f"{u}.A")
    B.net("LOOP_OPEN", f"{u}.B")
    B.net(f"{name}_ENN", f"{u}.Y", f"{ref}.EN", f"{r}.1", volts=3.3)
    B.net("+3V3", f"{u}.VCC", f"{r}.2", f"{c_}.1")
    B.net("GND", f"{u}.GND", f"{c_}.2")
B.load("+3V3", 0.001, "safety loop: pull-ups and two gates")
# a connector pin that hands a supply on to a cable is not a source of that supply
for ref_, part_ in B.parts.items():
    if ref_.startswith("J") and ref_ != "J1":
        for pin_ in part_.pins.values():
            if pin_["kind"] == "pwr_out":
                pin_["kind"] = "passive"

# rev L P5-PRD-2: coding of the plugs of the same family and pole count (wrong mates 30 -> 0, dvp/stage5/revL/elec)
CODING = {"J5": ("MC 1,5 6-way", 1), "J6": ("MC 1,5 6-way", 2), "J13": ("MC 1,5 6-way", 3), "J17": ("MC 1,5 6-way", 4), "J18": ("MC 1,5 6-way", 5),
          "J12": ("MC 1,5 2-way", 1), "J14": ("MC 1,5 2-way", 2), "J15": ("MC 1,5 2-way", 3),
          "J2": ("MC 1,5 4-way", 1), "J16": ("MC 1,5 4-way", 2), "J3": ("MSTB 2,5 4-way", 1), "J4": ("MSTB 2,5 4-way", 2)}
for ref_, (fam_, k_) in CODING.items():
    B.parts[ref_].note += (f"; rev L P5-PRD-2: coding position {k_} of the {fam_} family (profile in the header, key in the plug"
                           + (", [HUMAN: confirm the maker offers coding on 2-way MC 1,5; else J15 changes pitch]" if fam_ == "MC 1,5 2-way" else "") + ")")

# ------------------------------------------------------------------------------------------------ loads on the rails (amperes)
for rail, amps, what in (("+24V", 1.0, "azimuth driver (2.0 A phase current)"), ("+24V", 1.0, "altitude driver"), ("+24V", 0.42, "5 V logic regulator at full load"),
                         ("+24V", 0.42, "5 V handset regulator at full load"), ("+24V", 1.2, "12 V fan regulator at full load (2 A, Stage 4 P4-ELE-2)"),
                         ("+24V", 0.6, "12 V dew-heater regulator at full load"), ("+24V", 0.03, "status light"),
                         ("+24V", 0.6, "12 V accessory regulator at full load (rev J, P3-ELE-7)"),
                         ("+24V", 0.25, "fine-stage x driver (rev J, P3-TUB-3; Stage 4 P4-ICD-OI-08: 0.5 A a phase as the CAD actuator, 10 ohm a phase [ASSUME])"),
                         ("+24V", 0.25, "fine-stage y driver [ASSUME as x]"),
                         ("+5V", 0.10, "mount computer GB16-MCU1 at 528 MHz [ASSUME as Teensy 4.1 at 600 MHz]"), ("+5V", 0.50, "ESP32 module, peak"), ("+5V", 0.20, "two axis encoders"), ("+5V", 0.25, "3.3 V regulator"),
                         ("+5V", 0.03, "buzzer"), ("+5V_AUX", 1.1, "handset charging"),
                         ("+12V_FAN", 0.88, "four 80 mm fans of 0.22 A (9GA0812P4H001, P3-STR-31; Stage 4 P4-ICD-1)"), ("+12V_AUX", 0.59, "two M2 heaters of 2 W and two eyepiece straps of 1.5 W (rev J, P3-ELE-1/P3-DET-2)"),
                         ("+12V_ACC", 1.0, "accessory socket, at the regulator's rating (rev J, P3-ELE-7)"),
                         ("+3V3", 0.06, "two RS-422 transceivers"), ("+3V3", 0.04, "GPS module"), ("+3V3", 0.05, "driver logic, four drivers"),
                         ("+3V3", 0.01, "sensors and pull-ups"),
                         ("+3V3", 0.00033, "ANVIL_OK pull-up 10k, switch closed (anvil fitted), rev L D-029")):
    B.load(rail, amps, what)

# ------------------------------------------------------------------------------------------------ what goes with the board
for qty, value, maker, mpn, note in (
        (2, "socket strip 1 x 24, 2.54 mm", "", "", "for MOD1 (GB16-MCU1, Teensy 4.1 outline)"), (2, "socket strip 1 x 19, 2.54 mm", "", "", "for the ESP32 board"),
        (8, "socket strip 1 x 8, 2.54 mm", "", "", "for the four driver modules"), (4, "heat sink 14 x 14 x 10 mm with thermal tape", "", "", "one on each driver"),
        (1, "fuse 5 x 20 mm, 8 A time-lag, ceramic, rated for DC (SPT 5x20)", "Schurter", "0001.2513", "in F1"), (1, "plug MSTB 2,5/2-ST-5,08", "Phoenix Contact", "1757019", "for J1"),
        (2, "plug MSTB 2,5/4-ST-5,08", "Phoenix Contact", "1757035", "for J3 and J4"), (3, "plug MC 1,5/2-ST-3,81", "Phoenix Contact", "1803578", "for J12, J14 and J15"),
        (2, "plug MC 1,5/4-ST-3,81", "Phoenix Contact", "1803594", "for J2 and J16"), (5, "plug MC 1,5/6-ST-3,81", "Phoenix Contact", "1803617", "for J5, J6, J13, J17 and J18"),
        (1, "plug MC 1,5/8-ST-3,81", "Phoenix Contact", "1803633", "for J11"), (1, "GPS module board with u-blox MAX-M10S and U.FL socket, without LEDs (rev J, P3-ELE-2)", "", "", "on J8"),
        (1, "BME280 sensor board without LED, on a shielded lead (rev J, P3-ELE-1/-2)", "", "", "on J9; mounted OUTSIDE the enclosure, shaded from the sky "
                                                                                       "(was: in the vent); lead length and place set by the CAD/harness [HUMAN]"),
        (1, "recessed push-button, normally open, IP67, panel mount 12 mm (rev J, P3-FW-4)", "", "", "on J15; box wall beside the M12 service socket [HUMAN part]"),
        (1, "lead, two wires, 0.14 mm2, 100 mm, with a 1 x 2 socket housing", "", "", "J19 to the Teensy's Program and GND pads, soldered at the Teensy [HUMAN H-FM-5]"),
        (4, "standoff M3 x 8 mm, brass, and screw M3 x 6", "", "", "board to enclosure"),
        (1, "plug MC 1,5/3-ST-3,81", "Phoenix Contact", "[HUMAN order no.]", "for J20, anvil switch (rev L, D-029)"),
        (12, "coding profile (header) and coding key (plug) for MC 1,5 and MSTB 2,5, one distinct position per header within a family "
             "(rev L P5-PRD-2)", "Phoenix Contact", "[HUMAN order no.]", "J2 J3 J4 J5 J6 J12 J13 J14 J15 J16 J17 J18; positions in each part's note")):
    B.extra(qty, value, maker, mpn, note)
B.notes += ["Connectors: every pluggable connector is the top-entry type, so that the board fits its enclosure with 9 mm to the front and rear walls; "
            "the strip along the rear edge (y below 16) carries low parts only, because the panel connectors reach 6 mm over it, 5 mm above the board.",
            "Driver modules DRV1, DRV2: set each SilentStepStick for step/direction with SPI (its SD_MODE link to VIO), not for its internal motion controller.",
            "Driver modules DRV3, DRV4 (rev J, fine stage): SD_MODE link to GND, so that the TMC5160 runs its own positioning ramp and STEP/DIR become the "
            "REFL/REFR home inputs [HUMAN: confirm against the TMC5160 data sheet and the Watterott module before the first build]. They share SCK and SDI "
            "with DRV2 and the SDO line with DRV1/DRV2: the firmware must make every driver access from one task (no interleaving).",
            "Rev J protection (P3-ELE-3): every user- or service-accessible connector line has a suppressor to ground near its connector; the parts "
            "marked [HUMAN part] are placeholders by standoff class (3.3 V, 5 V, 15 V, 28 V) whose order codes are still to be chosen and confirmed.",
            "Rev J (P3-ELE-9): acrylic conformal coat on both sides after test, masked on all sockets, connectors, the fuse holder and the buzzer.",
            "Rev J (P3-ELE-1): heaters are controlled in closed loop by the firmware (M2 held at max(ambient, dew point + 1 K) from its DS18B20 and the "
            "outside BME280); all heater outputs are off while the Teensy is in reset.",
            "Driver current: 2.0 A r.m.s. is set by the firmware over SPI; the 4.2 A motors then give 1.00 N.m usable from rest, 2.3 times what slips the "
            "altitude clutch (35 N.m) and 3.9 times what slips the azimuth clutch (31 N.m from rev L, D-030; was 4.9 at 25 N.m) [CALC drive sizing, dvp/stage5/revL/elec].",
            "The 24 V rail must stay below 35 V (driver modules) and 36 V (regulator modules): use a regulated 24 V supply.",
            "Board: four layers (tracks, ground plane, power plane with a 24 V island in the 3.3 V plane, tracks), 1.6 mm, 35 um copper on all four; "
            "24 V input path 2.0 to 2.4 mm wide with seven 0.6 mm vias into the island, motor tracks 1.0 mm, supply branches 0.6 mm, signals 0.25 mm; "
            "clearance 0.2 mm; vias 0.8 / 0.4 mm.",
            "Rev L (D-029): J20 is the docking-anvil switch input ANVIL_OK (pin 1, active low, closed = anvil fitted; pin 2 GND). The switch "
            "carries only 0.33 mA: it needs gold-plated contacts for logic level [HUMAN part, CAD Sw_AnvilPresent].",
            "Board change 2 (safety loop): J20 pin 3 takes the return of the 12 V loop through the six clamp switches and the red altitude lock; open loop = both "
            "mount drivers off in hardware, latched off by the firmware until Resume. J16 pin 3 stays empty in the plug: its conductor carries the loop.",
            "Rev L (P5-PRD-2): fit the coding profiles and keys per the part notes before the first plug is mated.",
            "Rev L (P5-PRD-3): TP1..TP12 are bare pads for the bed-of-nails fixture FX-16; keep them free of conformal coat (mask them with the sockets)."]

# ------------------------------------------------------------------------------------------------ placement
for x, y in ((4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)):
    B.hole(x, y, 3.2, 6.0)
# left edge: power in and the two motors
B.place("J1", 9.0, 104.0, 270)
B.place("J3", 9.0, 86.7, 270)
B.place("J4", 9.0, 55.9, 270)
# the driver modules are turned half a turn: their supply and motor row faces the motor connectors on the board edge, their
# logic row faces the mount computer, and no motor track has to cross a row of pins
B.place("DRV1", 33.7, 70.2, 180)
B.place("DRV2", 33.7, 39.4, 180)
B.place(DRV_CAP["DRV1"], 19.0, 63.6)             # each driver's reservoir capacitor sits right below its supply pins
B.place(DRV_CAP["DRV2"], 19.0, 32.7)
# top band: power entry and regulators
B.place("F1", 18.0, 112.0)
B.place("Q1", 46.5, 100.5)
B.place(QSW, 55.0, 100.5)
B.place(D_TVS, 62.5, 113.5)
B.place(CB1, 75.5, 110.5)
B.place(CB2, 89.2, 110.5)
B.place("J14", 105.4, 113.0, 180)                 # rev J: J14 and J2 moved left to make room for J18
B.place("J2", 123.5, 113.0, 180)
B.place("J18", 149.0, 113.0, 180)                 # rev J: fine stage y
B.place(D_TVSIN, 47.0, 116.5, 0)                 # rev J: suppressor at the fused inlet
for i, rail in enumerate(("+5V", "+5V_AUX", "+12V_FAN", "+12V_AUX", "+12V_ACC")):
    B.place(REG[rail], 65.5 + 15.0 * i, 97.0)
# modules: Teensy and ESP32 lie along the board, USB sockets toward the right-hand end
B.place("MOD1", 154.0, 79.5, 270)
B.place("MOD2", 148.5, 58.5, 270)
# a row 22 mm in from the rear edge: encoders, tube, wired handset, eyepiece heaters, Program button, accessory
B.place("J5", 12.0, 22.0)
B.place("J6", 38.0, 22.0)
B.place("J11", 64.0, 22.0)
B.place("J13", 98.0, 22.0)
B.place("J16", 123.5, 22.0)                       # rev J: in the place of the CAN connector
B.place("J15", 141.5, 22.0)                       # rev J: Program button, beside the service socket
B.place("J12", 152.3, 22.0)
# rev J: the fine-stage drivers between the sensor headers and the Teensy, their connectors on the right-hand edge
B.place("DRV3", 37.4, 75.8, 90)
B.place("DRV4", 73.0, 74.1, 90)
B.place(FS["DRV3"], 60.5, 84.3)
B.place(FS["DRV4"], 82.0, 65.5)
B.place("J17", 154.6, 86.0, 90)
B.place("J19", 141.0, 85.0)
B.place("J8", 59.0, 78.0)
B.place("J9", 59.0, 72.5)
B.place("BZ1", 60.0, 62.0)
B.place("J20", 139.06, 97.57)                   # rev L: anvil switch, above the mount computer's pin 2 (MOD1 L4), between C29, J17 and the anvil-input parts (library courtyards)
for (tp_x, tp_y), n_ in zip(((12.70, 111.76), (43.18, 104.14), (58.42, 93.98), (109.22, 83.82), (76.20, 93.98), (96.52, 10.16), (101.60, 10.16),
                             (134.62, 86.36), (38.10, 68.58), (129.54, 10.16), (58.42, 116.84), (5.08, 10.16)), range(1, 13)):
    B.place(f"TP{n_}", tp_x, tp_y)                # rev L P5-PRD-3: free 2.54 mm-grid spots next to each rail, clear of the library courtyards (dvp/stage5/revL/elec/scripts/tp_spots*.py)
# every part with through-hole pins sits on the routing grid (an eighth of the 2.54 mm pin pitch), so that tracks meet the
# pins of the modules and connectors squarely and pass midway between them
GRID = 2.54 / 8
for p_ in B.parts.values():
    if p_.x is not None and any(not q.smd for q in p_.fp.pads):
        p_.x, p_.y = round(p_.x / GRID) * GRID, round(p_.y / GRID) * GRID


def pack(region, refs, gap=1.2, row_gap=2.3):
    """Place small parts in rows inside a rectangle (x0, y0, x1, y1), left to right, top to bottom."""
    x0, y0, x1, y1 = region
    x, y, row_h = x0, y1, 0.0
    for ref in refs:
        p = B.parts[ref]
        bx0, by0, bx1, by1 = p.fp.body
        px, py = [q.x for q in p.fp.pads], [q.y for q in p.fp.pads]
        sx, sy = [q.size[0] / 2 for q in p.fp.pads], [q.size[1] / 2 for q in p.fp.pads]
        lo_x, hi_x = min(bx0, min(a - s for a, s in zip(px, sx))), max(bx1, max(a + s for a, s in zip(px, sx)))
        lo_y, hi_y = min(by0, min(a - s for a, s in zip(py, sy))), max(by1, max(a + s for a, s in zip(py, sy)))
        w_, h_ = hi_x - lo_x, hi_y - lo_y
        if x + w_ > x1:
            x, y, row_h = x0, y - row_h - row_gap, 0.0
        if y - h_ < y0 - 1e-6:
            raise ValueError(f"region {region} is full at {ref}")
        B.place(ref, x - lo_x, y - hi_y)
        x += w_ + gap
        row_h = max(row_h, h_)


pack((17.0, 97.0, 44.0, 106.5), GROUP["power"])
pack((58.0, 81.6, 129.0, 91.8), GROUP["dcdc"])
pack((42.0, 62.0, 56.0, 72.5), GROUP["drv"])
pack((9.0, 2.0, 55.0, 15.5), GROUP["enc_AZ"])
pack((57.0, 2.0, 103.0, 15.5), GROUP["enc_ALT"])
pack((105.0, 2.0, 151.0, 15.5), GROUP["ui"])
pack((37.0, 26.0, 96.0, 38.0), GROUP["out"])
pack((37.0, 39.5, 70.0, 50.0), GROUP["misc"])
pack((100.0, 102.0, 150.0, 106.5), GROUP["fs"])
pack((130.0, 82.0, 139.5, 92.0), GROUP["acc"])
pack((64.5, 0.8, 152.0, 7.6), GROUP["prot"])
pack((140.5, 102.3, 151.0, 107.8), GROUP["anvil"], row_gap=2.0)   # rev L: the anvil-switch input parts beside J20
pack((73.0, 41.0, 95.5, 58.0), GROUP["loop"])        # board change 2: safety loop, in the free field between the buzzer and the ESP32
LOW_STRIP = 16.0                                    # nothing taller than 3 mm in the strip along the rear edge
for p_ in B.parts.values():
    if B.body_box(p_)[1] < LOW_STRIP and p_.fp.height > 3.0:
        raise ValueError(f"{p_.ref} ({p_.fp.height} mm high) stands in the low strip along the rear edge")


def write_all(out):
    os.makedirs(out, exist_ok=True)
    findings = B.check()
    lines = [f"{NAME}: rule checks", "=" * 60,
             f"parts {len(B.parts)}, nets {len(B.nets)}, pins connected {sum(len(n['nodes']) for n in B.nets.values())}, "
             f"pins marked unused {sum(1 for p in B.parts.values() for q in p.pins.values() if q['net'] == '~NC')}",
             "", "Supply rails (amperes)"]
    for rail, volts, amps, total, items in B.rail_table():
        lines.append(f"  {rail:10s} {volts:5.1f} V   source {amps:4.2f}   loads {total:4.2f}   margin {(amps - total) / amps * 100:3.0f} %")
        for a, w in items:
            lines.append(f"      {a:4.2f}  {w}")
    lines += ["", "Notes for the build"] + [f"  - {n}" for n in B.notes]
    lines += ["", f"Findings: {len(findings)}"] + [f"  {f}" for f in findings]
    lines += ["", "RESULT: " + ("no findings" if not findings else "FINDINGS TO CLEAR")]
    open(os.path.join(out, f"{NAME}_checks.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    n_lines, n_parts = B.bom(os.path.join(out, f"{NAME}_BOM.csv"))
    B.netlist_csv(os.path.join(out, f"{NAME}_netlist.csv"))
    B.kicad_netlist(os.path.join(out, f"{NAME}.net"))
    # the board file itself is made by kicad_board.py, from KiCad's own library footprints (folder kicad/)
    comp = []
    for p in B.parts.values():
        x0, y0, x1, y1 = B.body_box(p)
        comp.append(dict(ref=p.ref, value=p.value, sheet=p.sheet, x=p.x, y=p.y, rot=p.rot, box=[x0, y0, x1, y1], height=p.fp.height, footprint=p.fp.name,
                         dnp=bool(p.extra.get("dnp")),
                         pads=[[q.num, *B.pad_xy(p, q), q.size[0], q.size[1], q.drill, p.pins.get(q.num, {}).get("net")] for q in p.fp.pads],
                         pins={n: [q["name"], q["kind"], q["net"]] for n, q in p.pins.items()}, note=p.note, mpn=p.mpn))
    json.dump(dict(name=NAME, size=[W, H], thickness=1.6, layers=4, holes=B.holes, parts=comp, nets={k: v["nodes"] for k, v in B.nets.items()},
                   rails=[[r, v, a, t] for r, v, a, t, i in B.rail_table()], bom_lines=n_lines, bom_parts=n_parts, findings=findings),
              open(os.path.join(out, f"{NAME}_board.json"), "w"), indent=1)
    return lines, findings


if __name__ == "__main__":
    lines, findings = write_all(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
    print("\n".join(lines))
    sys.exit(1 if findings else 0)
