// SmartWebServer.Config.gb16.h -- settings of the OnStep Smart Web Server (ESP32 module MOD2) for the GB-16 controller P1,
// design revision M (rev M: P6-CX-6 event log, section at the end).
//
// Not a complete Config.h: these are the lines of SmartWebServer's Config.h (version 2.11d) to change, and lines to add.
// NOT YET RUN ON HARDWARE.  Values marked "first article" are to be found on the first instrument.
// GB16_... lines are settings of the GB-16 fork of the Smart Web Server (code still to be written in the fork; NOT upstream
// options).  GPL: this file is part of the Corresponding Source (firmware/GPL_COMPLIANCE.md).

// --- lines of Config.h to change -------------------------------------------------------------------------------------
#define HOST_NAME                  "GB16"       // name on the network (up to 16 characters)
#define SERIAL_SWAP                  ON         // the board uses the swapped serial pins: GPIO23 (RX) and GPIO5 (TX)

// Stage 4, D-017 (way B): the encoders are read by the mount computer (board links P4-FW-1); the Smart Web Server no longer
// reads them, so its encoder support and the way-A stall detector are off.
#define ENC_AUTO_SYNC_DEFAULT        OFF        // was ON (way A)
#define ENC_AUTO_SYNC_MEMORY         ON
#define ENC_SYNC_DURING_GOTO         ON         // also at the end of a go-to (needs OnStepX 10.15 or later)

#define AXIS1_ENCODER                OFF        // was INCODER_BIS3 on GPIO18/19 (way A); links not fitted from Stage 4
#define AXIS1_ENCODER_TICKS_DEG  11650.844444   // 4194304 counts a turn (22 bit frame) / 360
#define AXIS1_ENCODER_REVERSE        OFF        // first article: ON if the angle counts down when the mount turns east of north
#define AXIS1_ENCODER_DIFF_LIMIT_TO    5        // arcsec: the mount's coordinates are corrected when they differ from the encoder by more
                                                // than this.  first article: start at 5; the encoder moves in steps of 1.24 arcsec with
                                                // 0.6 arcsec of noise, so below 3 the coordinates would follow the noise
#define AXIS1_ENCODER_DIFF_LIMIT_FROM OFF

#define AXIS2_ENCODER                OFF        // was INCODER_BIS3 on GPIO22/21 (way A)
#define AXIS2_ENCODER_TICKS_DEG  11650.844444
#define AXIS2_ENCODER_REVERSE        OFF        // first article
#define AXIS2_ENCODER_DIFF_LIMIT_TO    5        // first article
#define AXIS2_ENCODER_DIFF_LIMIT_FROM OFF

// --- lines to add to Config.h ----------------------------------------------------------------------------------------
#define BISSC_CLOCK_RATE_KHZ        1000        // the IncOder accepts 600 to 2000 kHz; the library's default is 4000
#define ENCODER_POLLING_RATE_MS       20        // rev J (P3-FW-1, way A): 50 Hz, for the stall detector below (rev H: 250).  A frame at
                                                // 1 MHz is about 50 us, so two encoders every 20 ms is < 1 % of the time [CALC]
// #define HIGH_SLO LOW                         // first article: if no frame is read although the encoder has its supply, a pair is crossed:
// #define LOW_SLO  HIGH                        //   swap the two wires of that pair in the plug, or enable these two lines (HIGH_MA / LOW_MA for the clock)

// --- rev J, P3-FW-1: stall detector, way A (GB-16 fork, in Encoders.cpp; reference dvp/stage3/firmware_motion/stall_detector.py)
// Each poll: commanded travel (from OnStepX's reported position) against encoder travel.  On a trip: ":Q#" (stop all) and the
// fork's driver-disable command to OnStepX, buzzer, message on the web page.  Parameters as GB16_STALL_* in
// OnStepX.Config.gb16.h; the trip-to-driver-off delay includes one serial frame (about 5 ms [EST]).
#define GB16_STALL_DETECT             OFF        // Stage 4: the detector runs in OnStepX (way B, gb16_stall.c)

// --- rev J, P3-FW-6: credentials (Extended.config.h and the fork) ------------------------------------------------------
// Upstream ships AP_PASSWORD, STA_PASSWORD and PASSWORD_DEFAULT as "password".  In the GB-16 fork:
//   * no password is compiled in: the three defaults below are empty and the fork refuses to start the access point, join a
//     network or accept a web login with an empty password or with any of the upstream defaults ("password");
//   * the unit's own credentials are read at start-up from the factory NVS partition "fctry", namespace "factory", written at
//     the programming station by firmware/fixture/gen_unit_credentials.py (AP passphrase 99 bits, web password 59 bits,
//     OTA secret 99 bits) and printed on the unit's label and quick-start card;
//   * there is no open (password-less) access point, and the user cannot set an empty or a too-short password (>= 12);
//   * "reset to defaults" restores the label credentials from "fctry", never "password".
// D-016 (decided A): AP-only control.  Station mode (joining the owner's network) is OFF by default and only the user can turn
// it on (web page, with SSID and passphrase); the command ports (LX200/Alpaca, TCP 9996-9999) keep the upstream protocol (no
// login, so third-party apps work) and answer only on the unit's own WPA2 access point unless the user has turned station
// mode on (firmware/gb16/gb16_misc.c gb16_wifi_mode, gb16_cmd_port_allowed).  Review with the RED cybersecurity assessment.
// AP_PASSWORD, STA_PASSWORD, PASSWORD_DEFAULT (Extended.config.h): left as upstream; the fork never uses them.  Do NOT set
// them to "" to "remove" the default: in an upstream build an empty AP password could mean an open access point [EST: HUMAN
// confirm in the SWS source].  A build without the fork's credential code is not a GB-16 release build (release checklist).
#define AP_ENABLED                  true        // the unit's own access point, always WPA2 with its unique passphrase
#define GB16_CREDENTIALS_FROM_FACTORY ON
#define GB16_FACTORY_NVS_PARTITION    "fctry"
#define GB16_FACTORY_NVS_NAMESPACE    "factory"
#define GB16_REFUSE_DEFAULT_PASSWORDS ON
#define GB16_OPEN_AP_ALLOWED          OFF
#define GB16_MIN_PASSWORD_LENGTH      12
#define GB16_STA_DEFAULT              OFF       // D-016: station mode off by default (P4-ICD-OI-12)
#define GB16_CMD_PORTS_AP_ONLY        ON        // D-016: command ports only on the AP interface while station mode is off
#define STA_ENABLED                 false       // upstream option for the station default (name read in 2.11d).  gb16WifiStart
                                                // turns a stored station setting off unless it has a name and a proper password
// DEBUG (Extended.config.h) must stay OFF in a release: otherwise 2.11d writes the Wi-Fi passwords to the serial port.

// --- rev J, P3-FW-5: signed OTA with rollback --------------------------------------------------------------------------
// * Build with arduino-esp32 3.3.8 or later and its signed-update support (Updater_Signing, ECDSA P-256 with SHA-256);
//   the public key is compiled in, the private key stays with the release manager [HUMAN: key custody, H-FM key ceremony].
//   An image whose signature does not verify is refused before the boot partition is switched.
// * Partition table firmware/config/partitions_gb16.csv: two OTA application slots, otadata, and the factory NVS "fctry".
// * Rollback: a new image boots as "pending verify"; the fork marks it valid only after Wi-Fi is up and the serial link to
//   OnStepX answers, else the next reset returns to the previous image (ESP-IDF CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE).
//   [HUMAN: confirm that the arduino-esp32 3.3.x prebuilt bootloader has rollback enabled; if not, build the SWS as an
//   ESP-IDF project with the Arduino component -- H-FM-1 toolchain work.]
// * GPL section 6 (firmware/GPL_COMPLIANCE.md): no secure boot and no flash encryption; the owner can still load a build
//   of their own over the ESP32's USB socket (lid off).  Signing only protects the over-the-air path.
#define GB16_OTA_SIGNED               ON
#define GB16_OTA_ROLLBACK             ON

// --- rev M, P6-CX-6 (R11.5): persistent event log --------------------------------------------------------------------------
// Ring buffer of 32-byte records (time, code, axis, four values) in the flash partition "evlog" (partitions_gb16.csv: data,
// subtype 0x40, 0x3E0000, 0x10000 = 2048 slots; 1921..2048 records kept after the first wrap).  Writer: firmware/gb16/gb16_evlog.c
// (host-tested, dvp/stage6/revM/elec/fw_tests/test_evlog.py); glue gb16_sws_glue.cpp.  Export: the Service page offers the log as
// a JSON file to the user; nothing is sent automatically (no telemetry).  Not compiled on a target (H-FM-1); flash wear and
// power-cut behaviour on the module [TEST, OI-073].
#define GB16_EVLOG                     ON
#define GB16_EVLOG_PARTITION       "evlog"
#define GB16_EVLOG_PART_BYTES     0x10000      // must equal the partition size (the glue checks it at start-up)
#define GB16_EVLOG_AUTO_SEND          OFF      // fixed OFF: export only on the user's request (P6-CX-6, privacy)
