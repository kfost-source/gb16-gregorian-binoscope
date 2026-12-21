# Shipping OnStepX and the Smart Web Server in the GB-16: what the licence asks

Both programs are licensed under the GNU General Public License, version 3 or later. Selling an instrument with them
loaded is "conveying" them in the sense of that licence. This note lists what follows. It is an engineer's reading of
the licence text, not legal advice; have counsel confirm it before the first instrument ships.

## What is covered

| Covered by the GPL | Not covered |
|---|---|
| OnStepX and the Smart Web Server as shipped, with every change made to them | the circuit, the board layout, the CAD model, the optics |
| `incoder/IncOder.h` and `IncOder.cpp` (derived from the firmware's `Jtw24` driver) | `test/biss_model.py` and the simulation in `controls/`, which are separate programs |
| the two `Config.h` files as built into the firmware | a phone or computer program that only talks to the mount over its command set |

## What must be done for every instrument sold

1. **Give the licence.** A copy of the GPL-3.0 text travels with the instrument (in the manual, and on the web page
   the instrument serves).
2. **Keep the notices.** Copyright and licence notices in the source stay as they are. Each changed file carries a
   line saying that it was changed and when (section 5a). The new driver files already say what they derive from.
3. **Provide the complete source of exactly what is loaded** (the "Corresponding Source", section 6): both programs at
   the commits used, our changes, both `Config.h` files, and the build instructions with the versions of the Arduino
   cores and libraries used. For firmware inside a product there are two ways:
   - put the source with the instrument on a durable medium (a USB stick in the box), or
   - include a written offer, valid at least three years and as long as spare parts or support are offered, to give
     anyone who holds the firmware the source, on a medium at cost or from a network server at no charge.

   A download link alone, without the written offer in the box, does not meet this for firmware shipped inside a device.
   The practical form: a card in the box with the offer and the address of a public repository that holds a tag for
   each firmware release shipped.
4. **Let the owner install changed firmware** (the "Installation Information" duty for consumer products, section 6).
   The instrument is a consumer product, so the owner must be able to load a modified build. Both processors are loaded
   over USB with freely available tools, and nothing on the board prevents it. Keep it that way: do not order the
   lockable Teensy variant with secure mode enabled, do not set flash encryption or secure boot on the ESP32, and
   describe the loading procedure with the source. The M12 service socket on the box is the Teensy's USB port; the
   ESP32's own USB socket is reached with the lid off.
   Design revision J (P3-FW-5) adds signature checking to the **over-the-air** update path of the ESP32 only. It is not
   secure boot: the bootloader still starts any image loaded over USB, so the owner's right to install a modified build
   is kept. Describe the USB procedure with the source, and never ship the signing key's public half as a lock on the
   USB path. The Teensy's new Program button (P3-FW-4) makes the owner's USB install easier, not harder.
5. **Add no further restrictions** (section 10): no licence terms, seals or warranty conditions that forbid the owner
   from exercising these rights. Warranty for damage caused by modified firmware may be declined.

## Other software in the build

The firmware is built with the Teensy core and the ESP32 Arduino core and their libraries (permissive and LGPL
licences). List them with their licences in the source package; the build instructions name their versions.

## Sensible, though not required

- Offer the IncOder driver to the OnStepX project. If it is taken into the main line, the constant `INCODER_BIS3`
  keeps its number and later firmware versions need no patching.
- Use the names "OnStepX" and "OnStep" to say what the firmware is, not as the product's own name.
- Record, for each serial number, the firmware tag it left the works with.
