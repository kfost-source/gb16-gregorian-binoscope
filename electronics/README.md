# Controller board P1

The routed board in `kicad/GB16_Controller_P1.kicad_pcb` (open `kicad/GB16_Controller_P1.kicad_pro` in KiCad 10) is the authority for
part positions, together with the manufacturing files in `kicad/fab/`.

`out/GB16_Controller_P1_board.json` holds the parts and their planned places that the KiCad project is generated from. Its coordinates do
not match the routed board directly: the y axis points the other way, and many part positions differ by up to about 5 mm. Do not use it
for assembly or for placing parts.

The board was laid out again on 26 December 2026 with 13 more parts for the safety loop, which takes the enable signal away from both motor
drivers when a cage clamp is open or the red altitude lock is in. **That cut-off has never been tested on real hardware.** The model's control box
still shows the board from before.

The board passes KiCad's design-rule check. It has not been manufactured or tested. `docs/Control_System.md` describes the circuit.
