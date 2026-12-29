/* gb16_core.h -- GB-16 fork of OnStepX 10.30b / SmartWebServer 2.11d: the platform-independent core of the GB16_* features
 * (OI-045, D-015, D-016, D-017, D-027).  Plain C99, no Arduino or OnStepX headers, no heap, no floating-point exceptions
 * relied on, so that the same files are (a) compiled into both forks on the targets (glue: gb16_onstepx_glue.cpp,
 * gb16_sws_glue.cpp) and (b) executed on the PC by the host tests (dvp/stage4/electronics_firmware/oi045_fork/tests).
 *
 * Units: angles in arcsec of AXIS rotation unless named otherwise, time in s, temperatures in deg C, stage in um.
 * GPL-3.0 (part of the Corresponding Source of the OnStepX/SWS forks, firmware/GPL_COMPLIANCE.md).
 * NOT YET COMPILED ON A TARGET (no toolchain on the verification PC, H-FM-1): host-executed only [TEST on target open].
 */
#ifndef GB16_CORE_H
#define GB16_CORE_H

#include <stdint.h>
#include <math.h>
#include <string.h>

/* ------------------------------------------------------------------------------------------------ D-017 tracking loop */
#define GB16_TL_TS_S          0.1f      /* loop period: 10 encoder reads at 100 Hz averaged per sample */
#define GB16_TL_N_AVG         10
#define GB16_TL_KP            0.2846050f /* 1/s   : crossover 0.30 rad/s, PI zero at 0.10 rad/s (loop_design.py) */
#define GB16_TL_KI            0.0284605f /* 1/s^2 */
#define GB16_TL_U_MAX         30.0f     /* arcsec/s rate-offset clamp (2 x sidereal) */
#define GB16_TL_SOFT_U        5.0f      /* arcsec/s clamp for the first GB16_TL_SOFT_S after (re)engaging */
#define GB16_TL_SOFT_S        30.0f
#define GB16_TL_GLITCH_AS     60.0f     /* a read that jumps more than this from the last good read is rejected */
#define GB16_TL_N_BAD         5         /* consecutive bad reads -> open loop */
#define GB16_TL_E_TRIP_AS     300.0f    /* |error| above this ... */
#define GB16_TL_T_TRIP_S      2.0f      /* ... for this long -> open loop */
#define GB16_TL_T_GOOD_S      5.0f      /* healthy reads needed before re-engaging */

#define GB16_TL_OPEN   0
#define GB16_TL_CLOSED 1

typedef struct {
    int32_t state;          /* GB16_TL_OPEN / GB16_TL_CLOSED */
    float integ;            /* integrator, arcsec/s */
    float u_next;           /* rate offset computed this sample, applied next sample (compute delay) */
    int32_t bad;            /* consecutive rejected reads */
    float good_s;           /* time of healthy reads while open */
    float trip_s;           /* time with |e| > E_TRIP */
    float soft_s;           /* time since (re)engaging */
    float last;             /* last accepted read, arcsec */
    int32_t have_last;
    float acc;              /* sum of accepted reads in this sample */
    int32_t nacc;
    int32_t faults;         /* count of fallbacks to open loop (reported to the handset / web page) */
    int32_t enabled;        /* GB16_TRACK_LOOP setting; 0 = way A behaviour (u = 0 always) */
} gb16_trackloop_t;

void gb16_tl_init(gb16_trackloop_t *t, int32_t enabled);
int32_t gb16_tl_read(gb16_trackloop_t *t, float value_as, int32_t crc_ok);
float gb16_tl_step(gb16_trackloop_t *t, float target_as, int32_t stall_trip, int32_t slewing);

/* ------------------------------------------------------------------------------------------------ P3-FW-1 / D-015 stall */
#define GB16_ST_POLL_S          0.02f
#define GB16_ST_WINDOW_S        1.0f
#define GB16_ST_SLEW_AS         200.0f
#define GB16_ST_TRACK_AS        10.0f    /* D-015: REQ-EL-004 'within 1 s or before 10 arcsec of blocked travel' */
#define GB16_ST_BACKLASH_MASK   150.0f
#define GB16_ST_MAX_WINDOW_S    10.0f
#define GB16_ST_HIST            500      /* = MAX_WINDOW_S / POLL_S */

typedef struct {
    float hc[GB16_ST_HIST];  /* ring buffer: commanded travel per poll */
    float he[GB16_ST_HIST];  /* encoder travel per poll */
    int32_t head, n;
    float since_rev;
    int32_t last_dir;
    float cum;
    int32_t tripped;
} gb16_stall_t;

/* after rev M: the readings behind the detector.  See the end of gb16_stall.c */
typedef struct { gb16_stall_t d; float last_cmd, last_enc; int32_t have_last, was_slewing, missed; } gb16_stallpoll_t;
#define GB16_ST_FAST_AS         250.0f   /* arcsec/s, from here on judged as a slew also without 'slewing' (page sweeps); until below 200 */
#define GB16_ST_FAST_OFF_AS     200.0f
#define GB16_ST_MISSED_MAX      5        /* polls in a row without a good reading, 0.1 s: a fast move is stopped */
typedef struct { double raw; int32_t turns, have; } gb16_turn_t;

void gb16_st_init(gb16_stall_t *s);
int32_t gb16_st_update(gb16_stall_t *s, float d_cmd, float d_enc, int32_t slewing);
void gb16_sp_init(gb16_stallpoll_t *q);
int32_t gb16_sp_poll(gb16_stallpoll_t *q, float cmd_as, float enc_as, int32_t slewing);   /* positions, not differences */
int32_t gb16_sp_missed(gb16_stallpoll_t *q, int32_t fast);     /* no good reading at this poll; 1 = stop the move */
void gb16_turn_init(gb16_turn_t *u);
double gb16_turn_unwrap(gb16_turn_t *u, double deg);     /* absolute reading, deg -> continuous angle, deg */
double gb16_turn_nearest(double target_as, double ref_as);  /* the same direction, in the turn nearest to ref */

/* ------------------------------------------------------------------------------------------------ P3-ELE-1 dew control */
#define GB16_DEW_MARGIN_K        1.0f
#define GB16_DEW_OVER_K          1.0f
#define GB16_DEW_KP              0.5f
#define GB16_DEW_KI              0.002f
#define GB16_DEW_FAILSAFE_DUTY   0.25f
#define GB16_DEW_PERIOD_S        10.0f
#define GB16_EYE_FULL_BELOW_K    1.0f
#define GB16_EYE_OFF_ABOVE_K     5.0f

typedef struct { float i; } gb16_dew_t;

float gb16_dew_point(float t_c, float rh_pct);
float gb16_dew_setpoint(float t_amb, float t_dew);
void gb16_dew_init(gb16_dew_t *d);
float gb16_dew_duty(gb16_dew_t *d, float t_amb, float t_dew, float t_m2, int32_t m2_valid, float dt);
float gb16_eyepiece_duty(float t_amb, float t_dew);
int32_t gb16_time_prop_on(float duty, float t_in_period_s, float period_s);

/* ------------------------------------------------------------------------------------------------ P3-TUB-3 fine stage */
#define GB16_FS_ALT_NODES   10
#define GB16_FS_T_NODES     9
#define GB16_FS_ALT_STEP    10.0f
#define GB16_FS_T_MIN_C     (-10.0f)
#define GB16_FS_T_STEP_C    5.0f
#define GB16_FS_LSB_UM      0.1f

typedef struct {
    int16_t tab[2][GB16_FS_ALT_NODES][GB16_FS_T_NODES];  /* x, y in 0.1 um (factory record) */
    float grad[2][3];        /* um per K: stage axis (x,y) x gradient (X right-left, Y top-bottom, Z front-back per m) */
    float trim[2];           /* user trim, um */
    float ustep_per_um[2];   /* GB16_FS_*_USTEP_PER_UM; 0 = actuator not chosen -> stage disabled (OI-047, H-018) */
    float stroke_um[2];
    float deadband_um[2];
    float pos[2];            /* commanded position, um from home-centred zero */
    int32_t moves;
    int32_t limited;
    int32_t enabled;
    float en_s;              /* rev L P5-SAF-15b: time left with the drivers enabled for a move in progress (gb16_fs_en_level) */
    int32_t en_timeouts;     /* moves that did not report 'position reached' within GB16_FS_EN_TIMEOUT_S */
} gb16_fs_t;

void gb16_fs_init(gb16_fs_t *f);
float gb16_fs_interp(const gb16_fs_t *f, int32_t axis, float alt_deg, float t_c);
int32_t gb16_fs_update(gb16_fs_t *f, float alt_deg, float t_c, float gx, float gy, float gz, int32_t slewing);

/* hardware access, supplied by the glue (target) or by the host test */
void gb16_hal_tmc_write(int32_t drv, int32_t reg, int32_t value);

/* ------------------------------------------------------------------------------------------------ D-027 calibration acceptance */
#define GB16_CAL_TX_MAX    0.40f   /* residual fraction of the thermal-gradient term left after correction (D-027) */
#define GB16_CAL_TY_MAX    0.40f
#define GB16_CAL_TZ_MAX    0.24f
#define GB16_CAL_OTHER_MAX 0.10f   /* gravity, L/R mismatch, soak: the '10 % residual set' */
#define GB16_CAL_TERMS     6       /* 0 T_X, 1 T_Y, 2 T_Z, 3 gravity, 4 mismatch, 5 soak */

typedef struct {
    float raw_v[GB16_CAL_TERMS], raw_h[GB16_CAL_TERMS];   /* vergence change, stage held at table-only position, arcmin at 528x */
    float cor_v[GB16_CAL_TERMS], cor_h[GB16_CAL_TERMS];   /* the same with the full correction active */
    float ratio[GB16_CAL_TERMS];
    int32_t pass[GB16_CAL_TERMS];
    int32_t accept;
} gb16_cal_t;

int32_t gb16_cal_accept(gb16_cal_t *c);

/* ------------------------------------------------------------------------------------------------ P3-ELE-2 / REQ-EL-003 lights */
#define GB16_LED_LEVELS     8
#define GB16_LED_PWM_MAX    4095    /* 12-bit PWM on Teensy pin 23 [HUMAN H-3: confirm PWM on pin 23 at this resolution] */
#define GB16_LED_PAT_OK       0
#define GB16_LED_PAT_FAULT    1     /* stall trip: 2 Hz blink */
#define GB16_LED_PAT_OPENLOOP 2     /* tracking loop fell back to open loop: 1 short flash every 4 s */

int32_t gb16_led_pwm(int32_t level, int32_t pattern, float t_s);

/* ------------------------------------------------------------------------------------------------ P3-FW-6 / D-016 Wi-Fi policy (SWS) */
#define GB16_CRED_MIN_LEN   12
#define GB16_WIFI_AP_ONLY   0
#define GB16_WIFI_AP_STA    1
#define GB16_WIFI_REFUSE    (-1)

int32_t gb16_cred_ok(const char *s);
int32_t gb16_wifi_mode(const char *ap_psk, const char *web_pw, const char *ota_pw, int32_t sta_enabled_by_user,
                       const char *sta_ssid, const char *sta_psk);
int32_t gb16_cmd_port_allowed(int32_t from_ap_interface, int32_t sta_enabled_by_user);

/* ================================================================================================ rev L (Stage 5) additions
 * gb16_sun.c (P5-SAF-3) and gb16_safety.c (D-029, P5-SAF-3/3b/8/15b, P4-INT-61/62).  Host tests: dvp/stage5/revL/elec/fw_tests. */

/* ------------------------------------------------------------------------------------------------ P5-SAF-3 Sun exclusion (gb16_sun.c)
 * Coordinates: RA/Dec of the EQUINOX OF DATE (JNow, as OnStepX's LX200 interface works); JD in UT; longitude east positive. */
void gb16_sun_radec(double jd, double *ra_deg, double *dec_deg);
double gb16_sep_deg(double ra1, double dec1, double ra2, double dec2);
double gb16_lst_deg(double jd, double lon_deg);
void gb16_radec_to_altaz(double ra, double dec, double lat, double lst, double *alt, double *az);
double gb16_altaz_sep(double alt1, double az1, double alt2, double az2);
int gb16_sun_goto_check(double jd, double lat, double lon, double ra_t, double dec_t, double alt0, double az0, int filter_confirmed);
int gb16_sun_track_check(double jd, double lat, double lon, double alt, double az, int filter_confirmed);

#define GB16_SUN_EXCL_DEG        15.0     /* = gb16_sun.c (REQ-SA-001 15 deg [ASSUME]) */
#define GB16_SUN_MIN_ALT_DEG     -1.0     /* = gb16_sun.c */

/* gb16_safety.c */
#define GB16_SUN_REFUSE_NOTIME   (-2)     /* go-to refused: no valid date/time/site, the Sun's position is unknown */
void gb16_precess_j2000_to_date(double jd, double *ra_deg, double *dec_deg);
double gb16_sun_alt_deg(double jd, double lat, double lon);
int32_t gb16_sun_goto_gate(int32_t time_valid, int32_t coords_j2000, double jd, double lat, double lon, double ra, double dec,
                           double alt0, double az0, int32_t filter_confirmed);
int32_t gb16_sun_path_altaz(double jd, double lat, double lon, double alt0, double az0, double alt1, double az1, int32_t filter_confirmed);

/* ------------------------------------------------------------------------------------------------ D-029 docking-anvil interlock
 * Board input ANVIL_OK (J20 pin 1 -> Teensy pin 2), active low: low = microswitch closed = -5 deg anvil fitted.  Polled every
 * GB16_ANVIL_POLL_MS; a new state is taken after GB16_ANVIL_DEBOUNCE_N equal reads in a row.  Starts NOT asserted (fail-safe). */
#define GB16_ANVIL_POLL_MS       10
#define GB16_ANVIL_DEBOUNCE_N    5        /* 50 ms */
typedef struct {
    int32_t ok;              /* debounced: 1 = anvil fitted (ANVIL_OK asserted), altitude may move */
    int32_t cnt;             /* reads in a row that disagree with ok */
    int32_t losses;          /* asserted -> not asserted transitions (reported) */
} gb16_anvil_t;
void gb16_anvil_init(gb16_anvil_t *a);
int32_t gb16_anvil_poll(gb16_anvil_t *a, int32_t pin_level);
float gb16_anvil_alt_rate(const gb16_anvil_t *a, float alt_rate);
int32_t gb16_anvil_goto_allowed(const gb16_anvil_t *a, double alt_from_deg, double alt_to_deg);

/* ------------------------------------------------------------------------------------------------ safety loop (26 December 2026)
 * Board input LOOP_OPEN (Teensy pin 11): low = the 12 V loop is closed (the cage clamps and tube latches closed, red altitude lock pulled out, every
 * wire and plug whole); high = open.  The board itself holds both motor drivers off while it is high (OR gates in the enable lines);
 * this code stops the commands, keeps the motors off after the loop has closed again, and tells the user.
 * Opening is taken after 2 equal reads (20 ms), closing after 50 (0.5 s).  Starts open and off.  A loop that is found closed right after
 * power-up switches the motors on by itself; in every other case only a deliberate Resume does. */
#define GB16_LOOP_OPEN_N         2
#define GB16_LOOP_CLOSE_N        50
#define GB16_LOOP_BOOT_N         300      /* 3 s of 10 ms polls */
#define GB16_LOOP_NONE           0
#define GB16_LOOP_OPENED         1
#define GB16_LOOP_CLOSED         2        /* closed again: the motors stay off until Resume */
#define GB16_LOOP_READY          3        /* found closed at power-up: motors may be switched on */
#define GB16_LOOP_LOCK_ALT_DEG   3.0      /* the red lock goes in at 0 to 1 deg only: open further up = a clamp or a wire */
typedef struct {
    int32_t ok;              /* debounced: 1 = loop closed */
    int32_t off;             /* 1 = motors held off by the loop, until gb16_loop_resume */
    int32_t cnt;             /* reads in a row that disagree with ok */
    int32_t polls;           /* since power-up, stops at GB16_LOOP_BOOT_N */
    int32_t opens;           /* closed -> open transitions */
} gb16_loop_t;
void gb16_loop_init(gb16_loop_t *p);
int32_t gb16_loop_poll(gb16_loop_t *p, int32_t pin_level);
int32_t gb16_loop_resume(gb16_loop_t *p);                                  /* 0 = released, 1 = loop still open, stays off */
int32_t gb16_loop_alarm(const gb16_loop_t *p, int32_t alt_known, double alt_deg);   /* 1 = keep the buzzer going: cage loose with the tube free */

/* ------------------------------------------------------------------------------------------------ P5-SAF-8 pre-motion warning
 * A slew (go-to, park, home, or a move faster than guiding) started from a command channel (Wi-Fi app, web page, USB/serial
 * computer: LX200/Alpaca) starts only after GB16_REMOTE_SLEW_WARN_MS of buzzer.  Wired handset (ST4 buttons): at once. */
#define GB16_SRC_HANDSET         0
#define GB16_SRC_REMOTE          1
#ifndef GB16_REMOTE_SLEW_WARN_MS
#define GB16_REMOTE_SLEW_WARN_MS 2000
#endif
#define GB16_SW_IDLE             0
#define GB16_SW_WARN             1
#define GB16_SW_GO               2
typedef struct {
    int32_t state;
    int32_t t_ms;
    int32_t warnings;
} gb16_slewwarn_t;
void gb16_sw_init(gb16_slewwarn_t *w);
int32_t gb16_sw_request(gb16_slewwarn_t *w, int32_t source);
int32_t gb16_sw_tick(gb16_slewwarn_t *w, int32_t dt_ms);
int32_t gb16_sw_take_start(gb16_slewwarn_t *w);
void gb16_sw_cancel(gb16_slewwarn_t *w);

/* ------------------------------------------------------------------------------------------------ P5-ENV-5 / P5-SAF-3b park position
* INTERFACE_revL.md item 2, INTERFACE_revM.md item 2: altitude 1 deg (just above the horizon; rev L 0 deg), azimuth toward
 * the celestial pole (0 = true north for a northern site,
 * 180 for a southern one), so the tube front faces away from the midday Sun. */
#ifndef GB16_PARK_ALT_DEG
#define GB16_PARK_ALT_DEG        1.0      /* rev M (P6-DEC-6, OI-073): 1 deg above AXIS2_LIMIT_MIN 0 (was 0.0, on the limit) */
#endif
void gb16_park_altaz(double lat_deg, double *alt_deg, double *az_deg);

/* ------------------------------------------------------------------------------------------------ P4-INT-61 ring night dimming */
#ifndef GB16_RING_DAY_LEVEL
#define GB16_RING_DAY_LEVEL      4        /* default user level by day */
#endif
#ifndef GB16_RING_NIGHT_LEVEL
#define GB16_RING_NIGHT_LEVEL    1        /* default at night: the lowest step; the user may set 0 (off) */
#endif
#define GB16_RING_NIGHT_SUN_ALT  (-6.0)   /* night = Sun below civil twilight; no valid time -> night */
int32_t gb16_ring_level(int32_t day_level, int32_t night_level, int32_t time_valid, double sun_alt_deg);

/* ------------------------------------------------------------------------------------------------ P5-SAF-15b / P4-INT-62 fine-stage drivers */
#define GB16_FS_EN_TIMEOUT_S     3.0f     /* a move longer than this is reported and the drivers switched off */
#ifndef GB16_FS_IHOLD_MA                         /* normally from OnStepX.Config.gb16.h */
#define GB16_FS_IHOLD_MA         0        /* P4-INT-62: no hold current; the lead screws are self-locking */
#endif
#ifndef GB16_FS_IRUN_MA                         /* normally from OnStepX.Config.gb16.h */
#define GB16_FS_IRUN_MA          500      /* = OnStepX.Config.gb16.h */
#endif
#define GB16_FS_RSENSE_OHM       0.075f   /* [HUMAN H-4: sense resistor of the Watterott SilentStepStick TMC5160] */
#define GB16_TMC_VFS_V           0.325f   /* [HUMAN H-4: TMC5160 full-scale sense voltage] */
#define GB16_TMC_IHOLD_IRUN      0x10
int32_t gb16_fs_en_level(gb16_fs_t *f, int32_t moved, int32_t reached, float dt);
int32_t gb16_tmc_cs(float i_rms_ma, float rsense_ohm);
int32_t gb16_tmc_ihold_irun(float irun_ma, float ihold_ma, float rsense_ohm, int32_t iholddelay);


/* ================================================================================================ rev M (Stage 6) additions
 * dvp/stage6/decisions (P6-DEC-1, P6-DEC-2, P6-DEC-6).  Host tests: dvp/stage6/decisions/fw/test_revM.py (copy) and dvp/stage6/revM/elec/fw_tests (design files). */

/* ------------------------------------------------------------------------------------------------ P6-DEC-1 (D-031) slew cap
 * Every slew rate the fork hands to OnStepX (base rate x the user's rate step, handset, LX200 :RA/:RE, Alpaca) is limited to
 * GB16_SLEW_RATE_MAX_DEGS: REQ-EL-004 contact force <= 150 N at the eyepiece end and the fork arm with the 31 N.m clutch (D-030). */
#ifndef GB16_SLEW_RATE_MAX_DEGS
#define GB16_SLEW_RATE_MAX_DEGS  2.0
#endif
double gb16_slew_rate_limit(double requested_degs);

/* ------------------------------------------------------------------------------------------------ P6-DEC-6 / OI-073 fine-stage software SPI
 * DRV3/DRV4 (fine stage) share SCK 13 / SDI 41 with DRV2 and SDO 34 with all four drivers.  The hardware SPI object would claim
 * pins 11 (MOSI, not wired to the drivers) and 12 (MISO = the altitude encoder SLO input): the datagram is bit-banged instead, as
 * OnStepX does for its TMC drivers.  TMC5160 SPI mode 3 (SCK idles high, SDI set on the falling edge, sampled on the rising edge),
 * 40-bit datagram MSB first: 8-bit address (| 0x80 = write) then 32-bit data; the first 8 bits clocked out on SDO are SPI_STATUS.
 * Returns that status byte.  [HUMAN H-4: datagram format and timing against the TMC5160 datasheet] */
void gb16_hal_pin_write(int32_t pin, int32_t level);
int32_t gb16_hal_pin_read(int32_t pin);
void gb16_hal_spi_delay(void);           /* half an SCK period: >= 250 ns, SCK <= 2 MHz [HUMAN H-4 limit] */
int32_t gb16_swspi_tmc_write(int32_t cs_pin, int32_t sck_pin, int32_t sdi_pin, int32_t sdo_pin, int32_t reg, int32_t value);

/* ------------------------------------------------------------------------------------------------ P6-DEC-2 (D-036) column permit
 * The 24 V lifting column may run only while no slew is in progress or pending (P5-SAF-8 warning included).  The permit drives
 * the COLUMN_INHIBIT output (released = permit) through a spare 2 A slip ring to the column load-priority switch. */
int32_t gb16_column_permit(int32_t slewing, int32_t slew_pending);
#ifndef GB16_COLUMN_INHIBIT_PIN
#define GB16_COLUMN_INHIBIT_PIN  -1       /* rev M: no free routed pin on board P1 rev L (OI-072); the glue drives the pin only if >= 0 */
#endif

/* ------------------------------------------------------------------------------------------------ P6-CX-6 event log (gb16_evlog.c)
 * Persistent event log on the ESP32 (MOD2) flash, partition "evlog" (data, subtype 0x40, offset 0x3E0000, size 0x10000 in
 * firmware/config/partitions_gb16.csv).  A ring of 32-byte records written in order; flash is NOR: a write can only clear bits,
 * an erase sets a whole 4096-byte sector to 0xFF.  The writer erases a sector when it enters it, so the oldest 128 records go at
 * once: the log holds 1921..2048 records after the first wrap.  Each record carries a sequence number and a CRC, so the newest
 * record is found again after a power cut and a torn (half-written) record is recognised and skipped.  Nothing is sent
 * automatically: the Smart Web Server's Service page exports the log as JSON on the user's request (P6-CX-6, R11.5).
 *
 * Record (little-endian): 0 seq u32 (0xFFFFFFFF = blank) | 4 time_s u32 (Unix time, 0 = no valid time) | 8 code u16 | 10 axis u8 |
 * 11 version u8 | 12 v[4] i32 | 28 magic u16 0x4C45 | 30 crc u16 CRC-16/CCITT-FALSE of bytes 0..29. */
#define GB16_EVLOG_REC_BYTES      32
#define GB16_EVLOG_SECTOR_BYTES   4096
#define GB16_EVLOG_MAGIC          0x4C45
#define GB16_EVLOG_VERSION        1
#ifndef GB16_EVLOG_PART_BYTES
#define GB16_EVLOG_PART_BYTES     0x10000  /* = the "evlog" partition size; a whole number of sectors, at least 2 */
#endif
/* event codes (u16); the values are part of the export format: never re-use a number */
#define GB16_EV_BOOT              1
#define GB16_EV_FAULT_STALL       2
#define GB16_EV_ANVIL_LOST        3
#define GB16_EV_SUN_REFUSED       4
#define GB16_EV_LIMIT             5
#define GB16_EV_TRACK_OPEN_LOOP   6
#define GB16_EV_FS_TIMEOUT        7
#define GB16_EV_POWER_LOW         8
#define GB16_EV_PARK              9
#define GB16_EV_OTA               10
#define GB16_EV_LOOP              11       /* safety loop: a cage clamp, the red altitude lock or their wires */
#define GB16_EV_DRIVER            12
#define GB16_EV_ENCODER           13
#define GB16_EV_REFUSED           14       /* a go-to that was asked for and not made */
#define GB16_EV_MOTORS_ON         15
#define GB16_EV_SETTINGS          16
#define GB16_EV_MOUNT_BOOT        17       /* the mount computer has started */
#define GB16_EV_LINK              18       /* v[0] = 0: it does not answer; 1: it answers again */
#define GB16_EV_CLOCK             19       /* from here on date and time are known */
#define GB16_EV_OTHER             99
#define GB16_EV_USER              100
/* What the Smart Web Server writes into v[]: v[0] = message number (gb16_msg.c) if v[2] > 0, else a detail of the event (BOOT: esp_reset_reason);
 * v[1] = seconds since the web server started (also when the date is not known; negative = before it started);
 * v[2] = running number of the message on the mount computer, 0 = the web server's own event; v[3] = messages lost or left out just before this one. */
typedef struct {
    uint32_t seq;
    uint32_t time_s;
    uint16_t code;
    uint8_t axis;
    uint8_t version;
    int32_t v[4];
} gb16_evrec_t;
typedef struct {
    uint32_t part_bytes;       /* partition size in bytes */
    uint32_t next_off;         /* offset of the slot the next record goes to */
    uint32_t next_seq;         /* sequence number of the next record (first record: 1) */
    uint32_t count;            /* valid records in the log */
    uint32_t erases;           /* sector erases since open (wear bookkeeping) */
    uint32_t skipped;          /* slots skipped because they were not blank (torn or corrupt record) */
    uint32_t corrupt;          /* non-blank slots with a bad magic or CRC found by the last open */
    uint32_t errors;           /* flash HAL calls that returned an error */
} gb16_evlog_t;
/* flash HAL (target: esp_partition_read/write/erase_range on the "evlog" partition, gb16_events_sws_glue.cpp; host: a NOR model).
 * Offsets are relative to the partition start.  Return 0 on success. */
int32_t gb16_hal_flash_read(uint32_t off, uint8_t *buf, int32_t n);
int32_t gb16_hal_flash_write(uint32_t off, const uint8_t *buf, int32_t n);
int32_t gb16_hal_flash_erase(uint32_t off);              /* one GB16_EVLOG_SECTOR_BYTES sector at a sector-aligned offset */
uint16_t gb16_crc16(const uint8_t *b, int32_t n);
void gb16_evrec_pack(const gb16_evrec_t *r, uint8_t *b);
int32_t gb16_evrec_unpack(const uint8_t *b, gb16_evrec_t *r);   /* 1 valid, 0 blank, -1 corrupt (torn or bad CRC) */
int32_t gb16_evlog_open(gb16_evlog_t *L, uint32_t part_bytes);  /* scan; returns the number of valid records, -1 bad size */
int32_t gb16_evlog_append(gb16_evlog_t *L, uint32_t time_s, int32_t code, int32_t axis, int32_t v0, int32_t v1, int32_t v2, int32_t v3);
uint32_t gb16_evlog_slot_off(const gb16_evlog_t *L, int32_t k); /* k-th slot from the oldest (k = 0 .. slots-1) */
int32_t gb16_evlog_read(const gb16_evlog_t *L, int32_t k, gb16_evrec_t *r);   /* record in slot k from the oldest: 1/0/-1 as unpack */
/* gb16_msg.c: messages as numbers, and the queue on the mount computer in which they wait until the web server fetches them (":XE") */
#define GB16_EVQ_N                16
typedef struct { int32_t id; uint32_t ms; } gb16_evq_item_t;
typedef struct { uint32_t n; gb16_evq_item_t item[GB16_EVQ_N]; } gb16_evq_t;     /* all zero = empty; n = number of the last one */
int32_t gb16_msg_id(const char *text);                   /* 0 = not in the table */
const char *gb16_msg_text(int32_t id);
int32_t gb16_msg_code(int32_t id);
int32_t gb16_msg_axis(int32_t id);
int32_t gb16_msg_urgent(int32_t id);
void gb16_evq_add(gb16_evq_t *q, int32_t id, uint32_t now_ms);
uint32_t gb16_evq_next(const gb16_evq_t *q, uint32_t after, gb16_evq_item_t *out);

#endif
