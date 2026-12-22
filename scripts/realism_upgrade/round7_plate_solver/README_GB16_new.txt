GB-16 TWIN-GREGORIAN BINOCULAR TELESCOPE  --  Blender model
=================================================================
Units: metres (displayed in mm). All parts are modelled at true size.

WHAT YOU SEE WHEN THE FILE OPENS
  The telescope set up at night on a rough, sloping lawn (collection Field_Night): night sky with the Milky Way,
  moonlight, trees, a cabin, the observing chair and the power station on the grass, the mains lead on the ground.
  The three levelling feet are wound out to different lengths so the mount stands level on the slope.
  The viewport opens in Material Preview with the scene's own sky and lights: no rendering is needed.
  Hidden on open (still in the file): the cameras (collection Cameras), the daytime studio lights and floor
  (collection "Studio (daytime lights and floor)"), helper lines and the cutaway controls (collection Controls).

HIERARCHY
  GB16_Mount            root of the mount (move it to move everything)
    AZ_Axis             rotate about Z to slew in azimuth
      GB16_OTA          the binocular telescope as ONE unit: rotate about X to change altitude
                        (rotation_x = 90 deg - altitude).  It turns about the altitude axis.
        OTA_Origin      optical datum: z = 0 is the plane of the two primary-mirror vertices

COLLECTIONS
  OTA.Structure   housing, rear cover, carbon tubes, baffles, bridges, balance bars, diagonal turrets, handles, trunnions
  OTA.Optics      M1 primaries, M2 secondaries, M3 tertiaries, M4 quaternaries, M5 + M6 eyepiece diagonals
  OTA.Mechanics   flotation cells, collimation hardware, spiders, IPD slides, focusers, eyepieces, fans
  OTA.Fasteners   screws
  OTA.LightPath   ray-traced light path (off by default)
  Mount           fork, azimuth bearing, lifting pier with the eyepiece tray and its dew hood, outrigger base
  Observing_Chair, Power_Station   accessories standing beside the telescope
  Field_Night     the night-time field;  Cameras, Studio, Controls  hidden (see above)

FINDER AND PLATE-SOLVING CAMERA
  The telescope has no finder for the eye. On the outer side of the left front ring (objects PSC_*) a Raspberry Pi
  Global Shutter Camera with a 25 mm f/1.4 lens points exactly where the telescope points. A Raspberry Pi 5 beside it
  will match the stars in each picture (ASTAP) and tell the go-to where it points (software unfinished). Asking the
  observer which group of stars is in view is the backup (docs/Star_Alignment.md in the deliverables).

CUTAWAY VIEW
  Unhide the Controls collection, select CUTAWAY_CONTROL -> Object Properties -> Custom Properties:
     cutaway    = 1   sections every shell part with the box CUTAWAY_CUTTER (viewport + render)
     light_path = 1   shows the real ray paths M1 -> M2 -> M3 -> M4 -> M5 -> M6 -> eyepiece
  Move / rotate / scale CUTAWAY_CUTTER to section the instrument anywhere you like.
  The two eyepiece-diagonal turrets and their focusers are sectioned by their own cutter,
  CUTAWAY_CUTTER_DIAGONALS (two boxes, one per turret). Optics and their adjustable mounts are never cut.
  Cut faces are painted signal red (material 'cut_face').

CAMERAS
  The cameras are kept in the hidden collection Cameras for anyone who wants to render. Timeline markers can bind
  them to frames; in the studio set-up use the world Studio_World and enable the Studio collection.

VIEWING GEOMETRY
  Each eyepiece sits on a 45 deg erecting diagonal (flats M5 + M6): the observer looks down at 45 deg to
  the pointing direction and the image stays upright and correct-reading.

KEY DATA  (from the masses of the parts in the model, December 2026)
  Tube with trunnions and the tube side of the altitude drive 98.7 kg; complete instrument 258.6 kg
  (observing chair 18.4 kg and power station 22.4 kg are accessories, not included).
  The altitude axis is 240.7 mm in front of the primary vertices and 11.1 mm above the tube axes,
  on the centre of gravity of the tube: out of balance 0.36 N.m.
  Each part carries 'mass_kg' (labels and scale marks excepted); mirrors also carry an 'optic' description.

MODEL PAIR  (Blender + FreeCAD, one file each)
  GB16_Binocular_Telescope.blend and GB16_Binocular_Telescope.FCStd hold the same 2,101 telescope and accessory
  parts with the same names, materials and positions (the night field exists only in Blender, and the FreeCAD
  levelling feet are at their flat-floor setting). The FreeCAD file nests them in the same hierarchy
  (GB16_Mount > AZ_Axis > GB16_OTA > OTA_Origin) and colours every part by its material.

DETAIL IN THE MODEL
  Cables (Cbl_*)     one smooth swept solid each, relaxed to the bend radius of its construction; custom properties
                     length_mm, min_bend_radius_mm, outer_diameter_mm.
  Knobs / ring nuts  straight knurls cut into every hand-operated knob (custom property 'grip').
  Electronics        the "Remote Slew" box under the fork beam holds the controller board as routed in KiCad, with its
                     modules, plugs and harness; the weather probe sits in a louvred radiation shield.
  Eyepiece tray      paired seats for the 40 / 32 / 19 / 13 / 10 mm eyepieces (the 24 mm pair is in the focusers),
                     rubber dust caps on the stored eyepieces and a two-piece dew hood with copper-anodised trim.
  Details            removable rear cover with six hand knobs, carbon inlays on the fork arms, NEMA 23 drive motors,
                     push-pull quick-disconnect on the altitude axis, twist-lock focusers, pleated column gaiter,
                     springs, heater straps, mains adaptor, column boxes with cable glands, rubber bumpers.
