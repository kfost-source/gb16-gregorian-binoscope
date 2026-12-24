# Star alignment: "which stars are you pointing at?"

21 December 2026. Replaces the finder. The telescope learns where it points by asking the user which group of stars the tube
points at, then confirms and refines the answer with stars in the main eyepiece.

**Status: designed, programmed and tested on a PC, and rechecked the same evening. The recheck found that the first version could not
have worked on the telescope; that is corrected (see "What the recheck found"). Still not compiled for the telescope's
controllers and never used under a real sky.** Every accuracy figure below comes from simulation.

## Result

Go-to error at 40 random targets per telescope, 15° to 80° altitude. "95 %" means 95 of 100 targets land closer than this.

| Alignment | Telescopes simulated | 95 % error | Time |
|---|---|---|---|
| Earlier 3-star alignment, needs factory-measured terms | 400 | 1.2′ | not simulated |
| First night, 3 stars | 400 | 2.8′ | 4.2 min |
| First night, 4 stars | 400 | 1.0′ | 5.8 min |
| **First night, 6 stars** | 400 | **0.4′** | **8.3 min** |
| First night, 6 stars, centred by eye instead of by the edges | 132 | 1.1′ | 6.1 min |
| Later nights, 3 stars (telescope moved, instrument already learned) | 132 | 0.4′ | 4.8 min |

- The field is 17.6′ across in the 40, 32 and 24 mm eyepieces and 8.2′ in the 10 mm. From 4 stars on, centred by the edges,
  every simulated target landed inside the 10 mm field.
- With fewer than 3 stars on a first night the go-to is not reliable: 49 % of targets in the wide field after 1 star, 89 % after 2.
- A telescope that has not been moved since the last night needs one check star.
- The star was identified correctly in all 1,060 simulated nights, including 41 in which the first star was taken for the wrong one.
- The first search missed the star in about 1 sweep in 16 (69 of 1,129) and was repeated.

### With faults the design does not know about

100 simulated telescopes a row, first night, 6 stars. "Shown" is the accuracy the page itself displays.

| Fault | 95 % error | Shown | In 17.6′ field |
|---|---|---|---|
| None | 0.40′ | 0.68′ | 100 % |
| Stops 20″ to either side of the target | 1.10′ | 1.24′ | 100 % |
| Stops 60″ to either side | 2.91′ | 3.19′ | 99.7 % |
| Unknown bending of 90″ | 2.13′ | 2.09′ | 100 % |
| Mount creeps 20″ a minute | 1.84′ | 1.38′ | 100 % |
| Mirrors shift 240″ midway | 3.91′ | 3.02′ | 100 % |
| Encoder errors 4 times larger | 1.98′ | 2.16′ | 100 % |
| Unsteady taps, 0.5 s spread | 0.92′ | 1.18′ | 100 % |
| Phone clock 60 s off | 0.42′ | 0.67′ | 100 % |
| **Phone clock 10 min off** | **67′; 87 of 100 gave up** | 0.86′ | 78 % |
| Position 1° off | 0.43′; 10 of 100 gave up | 0.71′ | 100 % |
| Bad night, all of the mechanical faults large | 4.10′ | 3.74′ | 99.6 % |

- For creep and mirror shift the page is somewhat too optimistic: 71 % to 80 % of targets were inside the figure shown, not 95 %.
- A badly wrong clock is the worst fault. Most nights give up, but in the rest the go-to can miss by a degree while the page shows
  a small error. The page advises checking date, time and place after repeated failures.

## What "in view" can mean

| Stage | What the user sees | What it tells the telescope |
|---|---|---|
| Naked eye, along the tube | whole star groups | heading to about 3° |
| 40 mm eyepiece | 17.6′, about half the Moon's width: one bright star, never a group | that star's position to about 10″ |

So the group question can only be asked of the naked-eye view. It cannot by itself give an accurate go-to; it removes the search.

Matching the faint-star pattern in the eyepiece was considered and rejected. It needs a catalogue to about magnitude 12 and many
careful taps on a phone, and would be no more accurate than one centred bright star.

## The process

1. **Name the group.** The user points the tube at stars they recognise and picks the group from drawings. The tilt encoder
   already gives the tube's height, so groups at that height come first.
2. **Tap where the tube points.** The page draws the group as it stands now, with a dashed line at the tube's height.
   Only the place along the line is unknown.
3. **Sweep.** The tube goes to the height of a bright star nearby and turns slowly (0.5°/s) through the uncertain range.
   The user looks in the **left** eyepiece (the right one has the fine-correction stage) and taps when the star flashes through.
   The median sweep takes 40 s.
4. **Centre by the edges.** There is no crosshair. The telescope carries the star slowly out over opposite edges of the field and the user
   taps as it vanishes. The centre is midway, and because the user is equally late on both sides, reaction time cancels.
   Assumed result: about 10″, against 30″ by eye.
5. **Prove it.** One star could be the wrong star. The telescope predicts where a second one must be and goes there. Only if it
   appears is the identity accepted. The named group is a hint; the angles between stars overrule it.
6. **Refine.** Each next star is the one that reduces the whole-sky error most and is still sure to land in the field. The page
   shows the expected error after each star and says when to stop.

Optional spoken prompts leave the eye at the eyepiece; the speaker button turns them on or off, and turning them on repeats the
last one. While a star is awaited, one large button is the main thing on the page, so it can be pressed without looking.

The page draws only pure red on black, with no green or blue, to protect night vision, and the sun button has two dimmer steps.
The phone's own bars, keyboard and pop-ups are outside its control: set the phone to dark mode, turn its brightness down and
silence notifications. Lengthen the phone's screen timeout too: browsers let a page keep the screen on only over https, which the
telescope's own page does not use. Vibration on a tap works on Android phones, not on iPhones.

## The pointing model

Fourteen terms: seven of the mount (two zero points, tilt in two directions, axis squareness, tube-to-axis angle, flexure) and
seven for the repeating errors of the two encoders. The fit starts from each term's design tolerance, so it is stable with few
stars. The terms that belong to the instrument carry over between nights; the zero points and tilt are found again after a move.

## What the recheck found

Checked against the public source of the two programs the telescope runs, OnStepX (commit `7a73235f`) and Smart Web Server
(commit `8954eb74`), and by running the finished page against the telescope's own C code on a PC.

| Found | Now |
|---|---|
| OnStepX drops spaces and discards commands over 79 characters. The page's commands had spaces and could be longer. | Whole numbers and commas, at most 72 characters; longest seen 47 |
| The tracking correction is limited to 5–30″/s. A sweep needs 1,800″/s and an edge run 60″/s. | The page's motion is given to the motors directly; tracking only trims it |
| Go-to positions were sent in radians where degrees are expected | Degrees |
| A refused or still waiting go-to looked as if it had arrived | The page waits, and says when it was refused |
| A go-to that ended a few minutes off was left to the slow correction, so edge timing failed | The rest of the way is driven at 4′/s before the page goes on |
| The accuracy shown was too optimistic on a misbehaving mount (0.52′ shown, 3.6′ true) | The fit estimates the extra scatter; see the table above |
| The saved record could exceed its size limit | Half the size |
| The page had no Stop button, and its stop command did not end a go-to | Stop is always at the top of the page and ends go-to, sweep and tracking |
| Without the telescope's login the page opened the practice telescope, and Stop was refused | It asks to log in; Stop works without the login |
| After an obstruction the motors could not be switched on again | The page says so and offers "The way is clear: motors on" |

The recheck also found faults in the released rev M motor-stop code. They are corrected in `firmware/gb16`; what they were, how that was
tested and what must be tested on the real board: `firmware/README.md`, "After revision M".

## Limits

- Assumed, not measured: encoder errors as in `controls/gb16_sim.py`, tap accuracy, and design tolerances for the mount.
- Hysteresis, creep and mirror shift were simulated at assumed sizes only. Wind and a wobbling ground were not.
- Needs a phone or tablet: the wired handset has no display.
- Needs the date, time and site. It needs the user to recognise at least one group, with clear sky there.
- Planets are flagged when they could be mistaken for a star. The Moon is not handled.
- The sweep moves the tube while the user is at the eyepiece. It keeps the 2°/s limit. The buzzer sounds for 2 s before a go-to and before every sweep that
  starts from rest. **Moves at 0.1°/s or slower start without the buzzer:** the arrows, the slow runs over the edges and the small corrections, 5′/s at
  most. With 2 s before each press of an arrow, centring would not be practical. The times in the table above do not contain these waits: eight simulated first nights took 7 to 12 minutes with them, 7 to 10 before. The sweep stops on the Stop
  button at the top of the page or the handset's and stops after 5 s without contact. Every sweep is checked against the 15° Sun exclusion before it moves. **This use needs its own entry in the risk
  assessment before a first test with a person.**

## Putting it on the telescope

Rev M is released, so its two configuration files are unchanged. For the next revision:

1. Add `#define GB16_STAR_ALIGN ON` to `firmware/config/OnStepX.Config.gb16.h` and to `SmartWebServer.Config.gb16.h`. Add both
   to the interface document and to `test_new_config_defines_for_icd`, which fails on any setting it does not list.
2. Copy `firmware/gb16/gb16_align.*` and `gb16_align_onstepx_glue.cpp` into OnStepX. Call `gb16ObservedToMount` and
   `gb16MountToObserved` at the top of `observedPlaceToMount` and `mountToObservedPlace` in `Transform.cpp`.
3. Install the login first ([firmware/README.md](../firmware/README.md#the-telescopes-login-24-december-2026)). Copy `gb16_align_sws_glue.cpp` and `firmware/star_align/out/gb16_align_page.h` (51 kB of flash) into the Smart Web Server.
   The page is then at `/align`.
4. Write the hardware functions the project's code calls but nobody has written yet. They are listed at the top of
   `firmware/star_align/tests/host/host.cpp`, which stands in for them on the PC. Until they exist there is no firmware to compile,
   whatever compiler is used.
5. `gb16AxisSetBaseRate` carries sweeps and edge runs. OnStepX resets its rates once a second, so it must be applied after that.
6. Every kind of stop (stop button, Sun, blocked axis, park, handset, any other go-to) must call `gb16AlignEnd`.
7. Check every line marked `H-020` in the two glue files. They compile on a PC against the stand-in, not yet against OnStepX.

First tests on hardware, in order: motion with the tube balanced and nobody at the eyepiece; the stop button and lost contact; edge
timing on one star, ten times; one full first night with twenty go-to targets measured afterwards.

## Checks

Scripts are in `firmware/star_align/tests/`.

| Check | Result |
|---|---|
| `run_js.py test_engine.html` | 15 of 15: sky and mount equations equal the project's Python kernel; planets within 5′ of JPL Horizons |
| `check_sky.py` | 877 star places against Astropy: worst 1.0″ without refraction, 8.2″ with it. The limit was first set at 6″ and raised to 10″, the centring accuracy, after refraction exceeded it |
| `run_sim.py 100`, `run_stress.py 100` | the two tables above; full output in `firmware/star_align/out/` |
| `test_page.py` | the finished page with a simulated observer and telescope: 12 of 12 nights |
| `test_chain.py 1 2 … 12` | the finished page, over a slow link that loses about 2 % of messages, to the telescope's own C and C++ code on a simulated mount: 12 of 12, each with a second night. Go-to landed 0.04′ to 0.24′ off; a later run of 8 reached 0.32′. One earlier run of four on the same code had two failures whose messages were not kept; 56 of 56 have passed since, 12 of them with the PC heavily loaded, and the cause is not known |
| `test_chain.py buttons` | 10 of 10: Stop pressed on the real page in a go-to, a sweep and an edge run; Resume after a blocked axis; not logged in: no movement, but Stop works |
| `test_stops.py` | 20 of 20: the buzzer before a sweep, stop, Resume, silent encoder, blocked axis, lost contact, altitude lock, Sun, north, first move after power-up, push by hand |
| `test_align.c` | 50 of 50, telescope-side C code |
| Existing rev M firmware tests | 70 of 70 |

The tools are GCC, Python, Astropy and cppcheck, all open source. The page tests ran in Google Chrome, which is not; Chromium should do the same job.

Star positions: Hipparcos, the new reduction (van Leeuwen 2007), from the ESA Gaia archive. Star letters: VizieR catalogue IV/27A.
