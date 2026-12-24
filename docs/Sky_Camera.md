# Sky camera: go-to from photos of the sky

> **Untested on real hardware.** Everything below was run in simulation on a PC only.

**Result: in simulation, every go-to put the object inside the 17.6′ eyepiece field: typically 0.3 to 0.5′ from the middle, 95 % within 1.0′, in
about a minute.** Nothing has run on the Raspberry Pi, and neither the real camera nor the real star-matching program (ASTAP) has been tried yet.
The telescope's own firmware also cannot be loaded until its missing hardware functions are written (`firmware/README.md`).

A small camera on the tube photographs the sky, ASTAP recognises the stars in the photo, and the telescope then knows where it points. No star has
to be named and nobody looks through a finder. If the camera cannot be used, the star alignment page is the backup ([Star_Alignment.md](Star_Alignment.md)).

## Using it

The phone and the Raspberry Pi are on the telescope's Wi-Fi. Open `http://<address of the Pi>:8080` and log in with
the camera page's password. A phone stays logged in for 12 hours. **Stop works without logging in.**

1. **Find out where the telescope points.** It takes a photo, moves to five more places and takes one at each: about 3 minutes. Watch the tube.
2. Choose an object and press **Go to this object**. It moves, takes a photo, corrects what is left and says how near it is.
3. **What is it pointing at?** shows the photo, with a ring where the eyepiece points, and names what is near.
4. **Stop** ends every movement at once. After an obstruction the motors stay off until **The way is clear: motors on again**.

**Once, after the camera is fitted or has been touched:** the photo does not yet know where in it the eyepiece points. Do step 1, go to a bright star
(it lands near it, not on it), bring it to the middle of the eyepiece with the arrows, and press **This star is centred in the eyepiece now**.
If the star is not in the eyepiece at all, do the star alignment page first: it finds the star by sweeping. Then repeat step 1. One star is enough;
three, at about 30°, 50° and 70° height, also teach it how the bracket bends.

## Hardware

Raspberry Pi Global Shutter Camera (Sony IMX296), Computar M2514-MP2 25 mm f/1.4 lens, Raspberry Pi 5 4 GB with ASTAP and its G05 star database. One
photo covers 11.5 × 8.6° at 28.5″ a pixel. Mounting and power: [Current_Model_Changes.md](Current_Model_Changes.md), section 1.1.

## How exact

100 simulated telescopes a line, 8 go-tos each, on the telescope's own C and C++ code with a simulated mount and camera
(`firmware/sky_camera/out/simulation.txt`). Distance from the middle of the eyepiece, the worse of on arrival and 20 s later, in arcminutes:

| Case | Half within | 95 % within | Worst | Nights not finished |
|---|---|---|---|---|
| As assumed, calibrated on 1 star | 0.49 | 0.96 | 1.57 | 0 of 100 |
| Calibrated on 3 stars | 0.35 | 0.74 | 1.00 | 0 |
| Bracket bends 3 times more, 1 star | 0.65 | 1.59 | 2.69 | 0 |
| Bracket bends 3 times more, 3 stars | 0.44 | 0.93 | 1.40 | 0 |
| Camera rests 30″ differently after each move | 0.73 | 1.56 | 2.03 | 0 |
| One photo in five lost to cloud | 0.49 | 1.21 | 2.35 | 2 |
| Clock 60 s wrong | 0.34 | 0.76 | 1.04 | 0 |
| Clock 10 min wrong | 0.35 | 0.78 | 1.17 | 0 |
| Place 1° wrong | 0.35 | 0.73 | 1.14 | 0 |

A photo lost to cloud is taken again, up to four times; the 2 nights stopped there with a message and can simply be repeated. The last five lines
are calibrated on 3 stars. Assumed, not measured: star matching good to 5″, camera settling 8″, bracket bending 30″, camera axis within about 0.3° of the
telescope, a star centred by eye to 25″.

## Setting up the Raspberry Pi

1. Install ASTAP (command line version, `astap_cli`), its G05 database, and `python3-erfa` and `python3-numpy`.
2. Copy `firmware/sky_camera` and `firmware/star_align/catalog.js`, keeping the folder structure.
3. Copy `config.example.json` to `config.json` and set the telescope's address and the folders.
4. Set the password of the page: `python3 gb16_sky.py config.json password`. It asks for it twice; at least 12 characters. There is no default, and
   until it is set only Stop works. The same command replaces a forgotten password and logs every phone out.
5. Let the Pi log in to the telescope: with the telescope on and the Pi on its Wi-Fi, `python3 gb16_sky.py config.json telescope`. It asks for the
   settings password on the telescope's label, tries it, and stores it only if the telescope accepts it.
6. Start `python3 gb16_sky.py config.json`.

More objects: `objects.csv` next to the program, one a line: name, right ascension in hours, declination in degrees (J2000).

## Still to be proven, in this order

1. **ASTAP on real photos** from this camera: exposure (0.3 s, gain 8 is a first guess), focus, how often it matches, how long it takes. Two details
   of its answer were taken from its documentation and not confirmed: whether pixels count from 1, and whether it turns photos upside down. If the
   ring sits mirrored in the photo, it is the second.
2. **The camera command** `rpicam-still` with the settings in `config.example.json`.
3. The telescope side on the real board (`firmware/README.md`, "Needed before the motors are powered").
4. How far the camera really moves against the telescope between low and high altitudes.

Known limits: go-tos from the handset use what the photos taught the telescope but are not corrected by a photo, and their accuracy has not been
simulated separately. Planets and the Moon are good to about 1′.

## Who can move the telescope

- **Camera page:** the password above. Only a salted hash of it is kept, on the Pi. A wrong try takes a second, one at a time.
- **The telescope's own pages, with the star alignment:** the settings password on the telescope's label. Stop works without it.
- **Anyone may stop.** Someone on the Wi-Fi could therefore interrupt an observation, but not start a movement from these pages.
- **Planetarium apps are not covered.** They connect to the telescope directly, by a protocol that has no login, so anyone who knows the Wi-Fi
  passphrase can still move the telescope with such an app. That passphrase is the real lock: give it only to people who may use the telescope.
- The pages use plain HTTP, so on a shared network the password could be read in passing. On the telescope's own encrypted Wi-Fi an outsider cannot.

The Pi logs in to the telescope by itself, and again whenever the telescope was switched off or 12 hours have passed. For that it keeps the
telescope's settings password in `telescope.key` in the photo folder. The file is readable, because the telescope wants the password itself: anyone who
can log in to the Pi as the same user, or takes its memory card, has it. Keep `config.json`, `password.json` and `telescope.key` out of any public copy.

## Checks

`python firmware/test/test_login.py`: all pass. The Pi's login against the telescope's own code: missing and wrong password, a telescope switched off and on,
Stop during a login, and a whole go-to. That only the Pi's user can read `telescope.key` was not checked, because the test ran on Windows.

`python firmware/sky_camera/tests/test_sky.py 100` (needs gcc, g++, numpy, pyerfa, astropy, pillow): all pass. It covers the sky arithmetic against Astropy, the page
from calibration to go-to, the password, stop during a move with and without it, refusal of the Sun, and the table above. The built-in object list was compared with SIMBAD.
