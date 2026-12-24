// gb16_sws_glue.cpp -- binds the GB-16 Wi-Fi policy (gb16_misc.c: gb16_cred_ok, gb16_wifi_mode, gb16_cmd_port_allowed) to the
// Smart Web Server 2.11d fork on the ESP32 (MOD2).  TARGET-ONLY, not compiled here (H-FM-1); SWS names marked H-020 are to be
// checked against the 2.11d source.  P3-FW-6 (per-unit credentials, factory NVS "fctry"), D-016 (AP-only control, station
// mode off by default).  Rev M (P6-CX-6): event log in the flash partition "evlog" (gb16_evlog.c), Service-page export.  GPL-3.0.

#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
extern "C" {
#include "gb16_core.h"
}

static char apPsk[64], webPw[64], otaPw[64], staSsid[33], staPsk[64];
static bool staByUser = false;
const char *gb16WebPassword() { return webPw; }            // for gb16_login_sws_glue.cpp; empty until the factory record is read

static bool loadFactory() {
  Preferences f;                                           // nvs partition GB16_FACTORY_NVS_PARTITION, namespace "factory"
  if (!f.begin(GB16_FACTORY_NVS_NAMESPACE, true, GB16_FACTORY_NVS_PARTITION)) return false;
  bool ok = f.getString("psk", apPsk, sizeof(apPsk)) > 0 && f.getString("web", webPw, sizeof(webPw)) > 0 &&
            f.getString("ota", otaPw, sizeof(otaPw)) > 0;
  f.end();
  return ok;
}

// called instead of the upstream wifi start-up (H-020: WifiManager::init)
bool gb16WifiStart(const char *apSsid) {
  if (!loadFactory()) return false;                        // no factory record: no radio at all (never an open AP)
  Preferences u; u.begin("gb16user", true);                // user settings: station mode only if the user turned it on
  staByUser = u.getBool("sta_on", GB16_STA_DEFAULT == ON);
  u.getString("sta_ssid", staSsid, sizeof(staSsid)); u.getString("sta_psk", staPsk, sizeof(staPsk));
  u.end();
  int32_t mode = gb16_wifi_mode(apPsk, webPw, otaPw, staByUser ? 1 : 0, staSsid, staPsk);
  if (mode == GB16_WIFI_REFUSE) return false;
  WiFi.mode(mode == GB16_WIFI_AP_STA ? WIFI_AP_STA : WIFI_AP);
  WiFi.softAP(apSsid, apPsk);                              // WPA2 with the unit's own passphrase
  if (mode == GB16_WIFI_AP_STA) WiFi.begin(staSsid, staPsk);
  return true;
}

// called by the command-port servers (TCP 9996-9999) for each new client (H-020: CmdServer accept hook)
bool gb16CmdClientAllowed(WiFiClient &c) {
  bool fromAp = (c.localIP() == WiFi.softAPIP());
  return gb16_cmd_port_allowed(fromAp ? 1 : 0, staByUser ? 1 : 0) != 0;
}

// user changes a password on the web page (H-020: settings handler)
bool gb16AcceptNewPassword(const char *pw) { return gb16_cred_ok(pw) != 0; }

// ---- rev M, P6-CX-6 (R11.5): persistent event log in the flash partition "evlog" (gb16_evlog.c) ------------------------------
// TARGET-ONLY (H-FM-1).  ESP-IDF partition API as shipped with arduino-esp32 3.3.x [HUMAN H-020: check the names against the
// version used].  No flash encryption (GPL_COMPLIANCE.md), so 32-byte writes at 32-byte offsets need no further alignment.
#if GB16_EVLOG == ON
#include <esp_partition.h>
static const esp_partition_t *evPart = nullptr;
static gb16_evlog_t evlog;

extern "C" int32_t gb16_hal_flash_read(uint32_t off, uint8_t *buf, int32_t n) {
  return (evPart && esp_partition_read(evPart, off, buf, (size_t)n) == ESP_OK) ? 0 : -1;
}
extern "C" int32_t gb16_hal_flash_write(uint32_t off, const uint8_t *buf, int32_t n) {
  return (evPart && esp_partition_write(evPart, off, buf, (size_t)n) == ESP_OK) ? 0 : -1;
}
extern "C" int32_t gb16_hal_flash_erase(uint32_t off) {
  return (evPart && esp_partition_erase_range(evPart, off, GB16_EVLOG_SECTOR_BYTES) == ESP_OK) ? 0 : -1;
}

// called once at start-up (H-020: SWS setup) after the time source is known
bool gb16EvlogStart() {
  evPart = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, (esp_partition_subtype_t)0x40, GB16_EVLOG_PARTITION);
  if (!evPart || evPart->size != GB16_EVLOG_PART_BYTES) { evPart = nullptr; return false; }   // wrong table: no log, no harm
  return gb16_evlog_open(&evlog, evPart->size) >= 0;
}

// any event the SWS sees (its own: boot, OTA; from OnStepX's status polled over the serial link: stall, anvil, Sun refusal,
// limit, open loop, fine-stage timeout -- H-020: SWS status poll).  time_s 0 when no valid time.
int32_t gb16EvlogAdd(uint32_t time_s, int32_t code, int32_t axis, int32_t v0, int32_t v1, int32_t v2, int32_t v3) {
  if (!evPart) return -1;
  return gb16_evlog_append(&evlog, time_s, code, axis, v0, v1, v2, v3);
}

// Service page: JSON export, oldest first, on the user's request only (H-020: SWS web server handler / chunked response)
void gb16EvlogExport(void (*emit)(const char *chunk)) {
  char line[160];
  gb16_evrec_t r;
  emit("{\"format\":\"gb16-evlog-1\",\"records\":[");
  bool first = true;
  int32_t slots = (int32_t)(evlog.part_bytes / GB16_EVLOG_REC_BYTES);
  for (int32_t k = 0; k < slots; k++) {
    if (gb16_evlog_read(&evlog, k, &r) != 1) continue;
    snprintf(line, sizeof(line), "%s{\"seq\":%lu,\"t\":%lu,\"code\":%u,\"axis\":%u,\"v\":[%ld,%ld,%ld,%ld]}", first ? "" : ",",
             (unsigned long)r.seq, (unsigned long)r.time_s, (unsigned)r.code, (unsigned)r.axis,
             (long)r.v[0], (long)r.v[1], (long)r.v[2], (long)r.v[3]);
    emit(line);
    first = false;
  }
  emit("]}");
}
#endif
