/* gb16_misc.c -- D-027 factory-calibration acceptance (fine stage), P3-ELE-2 / REQ-EL-003 status-light dimming,
 * P3-FW-6 / D-016 Wi-Fi credential and access policy (the last part is compiled into the SmartWebServer fork).
 */
#include "gb16_core.h"

/* ------------------------------------------------------------------------------------------------ D-027 acceptance
 * The fixture (end-of-line chamber, firmware/README.md 'Rev J' fine-stage procedure, step 5) imposes each disturbance
 * state with the stage (a) at the table-only position (correction term under test removed) and (b) with the full
 * correction, and measures the right-image vergence change (V, H, arcmin at 528x) against the left image.
 * ratio = |(V,H) corrected| / |(V,H) raw|; accepted when every ratio is within D-027 (T_X 0.40, T_Y 0.40, T_Z 0.24) and
 * gravity, L/R mismatch and soak within 0.10 (the '10 % residual set' of revJ_close/base_iter).  A term whose raw effect
 * is below 0.05 arcmin is not measurable and is counted as passed with ratio 0.
 */
int32_t gb16_cal_accept(gb16_cal_t *c)
{
    int32_t k, all = 1;
    float lim, raw, cor;
    for (k = 0; k < GB16_CAL_TERMS; k++) {
        lim = (k == 0) ? GB16_CAL_TX_MAX : ((k == 1) ? GB16_CAL_TY_MAX : ((k == 2) ? GB16_CAL_TZ_MAX : GB16_CAL_OTHER_MAX));
        raw = sqrtf(c->raw_v[k] * c->raw_v[k] + c->raw_h[k] * c->raw_h[k]);
        cor = sqrtf(c->cor_v[k] * c->cor_v[k] + c->cor_h[k] * c->cor_h[k]);
        if (raw < 0.05f) {
            c->ratio[k] = 0.0f;
            c->pass[k] = 1;
        } else {
            c->ratio[k] = cor / raw;
            c->pass[k] = c->ratio[k] <= lim;
        }
        if (!c->pass[k]) all = 0;
    }
    c->accept = all;
    return all;
}

/* ------------------------------------------------------------------------------------------------ status light (ring)
 * 8 user levels, 0 = off.  Perceptual (cubic) steps; level 1 = 1/4096 of full, the darkest step the 12-bit PWM can make,
 * so the ring can be dimmed to the < 0.1 cd/m2 of REQ-EL-003 if the full-brightness luminance is below ~400 cd/m2
 * [TEST: luminance meter on the red ring].  Patterns override the steady light: stall trip blinks at 2 Hz, an open-loop
 * fallback of the tracking loop gives one 0.2 s flash every 4 s.  The light is off in reset by hardware (rev J pull-up). */
int32_t gb16_led_pwm(int32_t level, int32_t pattern, float t_s)
{
    int32_t pwm, ph;
    float x, frac;
    if (level <= 0) return 0;
    if (level >= GB16_LED_LEVELS) level = GB16_LED_LEVELS - 1;
    x = (float)level / (float)(GB16_LED_LEVELS - 1);
    pwm = (int32_t)(x * x * x * (float)GB16_LED_PWM_MAX + 0.5f);
    if (pwm < 1) pwm = 1;
    if (pattern == GB16_LED_PAT_FAULT) {
        ph = (int32_t)(t_s * 4.0f);                      /* 0.25 s on, 0.25 s off */
        return (ph % 2 == 0) ? pwm : 0;
    }
    if (pattern == GB16_LED_PAT_OPENLOOP) {
        frac = t_s - 4.0f * (float)((int32_t)(t_s / 4.0f));
        return (frac < 0.2f) ? pwm : 0;
    }
    return pwm;
}

/* ------------------------------------------------------------------------------------------------ Wi-Fi policy (SWS fork)
 * P3-FW-6: per-unit credentials from the factory NVS; refuse empty, short (< 12), or upstream default ("password")
 * values; never an open AP.  D-016 (decided A): the unit's own access point only; station mode is OFF by default
 * (GB16_STA_DEFAULT OFF) and is used only if the user enables it AND gives a valid SSID/passphrase; the command ports
 * (LX200 / Alpaca, TCP 9996-9999) answer only on the AP interface unless the user has enabled station mode.
 */
static int32_t is_default(const char *s)
{
    return strcmp(s, "password") == 0 || strcmp(s, "Password") == 0 || strcmp(s, "12345678") == 0;
}

int32_t gb16_cred_ok(const char *s)
{
    if (s == 0) return 0;
    if (strlen(s) < GB16_CRED_MIN_LEN) return 0;
    if (is_default(s)) return 0;
    return 1;
}

int32_t gb16_wifi_mode(const char *ap_psk, const char *web_pw, const char *ota_pw, int32_t sta_enabled_by_user,
                       const char *sta_ssid, const char *sta_psk)
{
    if (!gb16_cred_ok(ap_psk) || !gb16_cred_ok(web_pw) || !gb16_cred_ok(ota_pw)) return GB16_WIFI_REFUSE;
    if (sta_enabled_by_user && sta_ssid != 0 && strlen(sta_ssid) > 0 && sta_psk != 0 && strlen(sta_psk) >= 8 && !is_default(sta_psk))
        return GB16_WIFI_AP_STA;
    return GB16_WIFI_AP_ONLY;
}

int32_t gb16_cmd_port_allowed(int32_t from_ap_interface, int32_t sta_enabled_by_user)
{
    if (from_ap_interface) return 1;
    return sta_enabled_by_user ? 1 : 0;
}

/* ------------------------------------------------------------------------------------------------ rev M P6-DEC-6 / OI-073 software SPI
 * Fine-stage drivers DRV3/DRV4: bit-banged TMC5160 datagram (SPI mode 3, 40 bits, MSB first) on SCK/SDI/SDO given by the caller
 * (config: GB16_FS_SCK_PIN 13, GB16_FS_SDI_PIN 41, GB16_FS_SDO_PIN 34).  Never touches pins 11 or 12. */
int32_t gb16_swspi_tmc_write(int32_t cs_pin, int32_t sck_pin, int32_t sdi_pin, int32_t sdo_pin, int32_t reg, int32_t value)
{
    int32_t i, bit, status = 0;
    uint32_t addr = (uint32_t)((reg | 0x80) & 0xFF);
    uint32_t data = (uint32_t)value;
    gb16_hal_pin_write(sck_pin, 1);                 /* mode 3: SCK idles high before CS falls */
    gb16_hal_pin_write(cs_pin, 0);
    gb16_hal_spi_delay();
    for (i = 0; i < 40; i++) {
        if (i < 8) bit = (int32_t)((addr >> (7 - i)) & 1u);
        else bit = (int32_t)((data >> (39 - i)) & 1u);
        gb16_hal_pin_write(sck_pin, 0);             /* falling edge: the driver shifts its next SDO bit out */
        gb16_hal_pin_write(sdi_pin, bit);
        gb16_hal_spi_delay();
        gb16_hal_pin_write(sck_pin, 1);             /* rising edge: the driver samples SDI */
        if (i < 8) status = (status << 1) | (gb16_hal_pin_read(sdo_pin) & 1);
        gb16_hal_spi_delay();
    }
    gb16_hal_pin_write(cs_pin, 1);                  /* the datagram is latched on the rising CS edge */
    gb16_hal_spi_delay();
    return status;
}

/* ------------------------------------------------------------------------------------------------ rev M P6-DEC-1 (D-031) slew cap */
double gb16_slew_rate_limit(double requested_degs)
{
    if (requested_degs > GB16_SLEW_RATE_MAX_DEGS) return GB16_SLEW_RATE_MAX_DEGS;
    if (requested_degs < -GB16_SLEW_RATE_MAX_DEGS) return -GB16_SLEW_RATE_MAX_DEGS;
    return requested_degs;
}

/* ------------------------------------------------------------------------------------------------ rev M P6-DEC-2 (D-036) column permit */
int32_t gb16_column_permit(int32_t slewing, int32_t slew_pending)
{
    return (slewing == 0 && slew_pending == 0) ? 1 : 0;
}
