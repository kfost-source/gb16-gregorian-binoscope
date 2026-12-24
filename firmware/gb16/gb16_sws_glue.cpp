// gb16_sws_glue.cpp -- binds the GB-16 Wi-Fi policy (gb16_misc.c: gb16_cred_ok, gb16_wifi_mode, gb16_cmd_port_allowed) to the
// Smart Web Server 2.11d fork on the ESP32 (MOD2).  TARGET-ONLY, not compiled here (H-FM-1); SWS names marked H-020 are to be
// checked against the 2.11d source.  P3-FW-6 (per-unit credentials, factory NVS "fctry"), D-016 (AP-only control, station
// mode off by default).  Rev M (P6-CX-6): event log in the flash partition "evlog" (gb16_evlog.c), Service-page export.  GPL-3.0.

#include <Arduino.h>
#include <WiFi.h>
#include <Preferences.h>
#include <esp_random.h>
#include "src/lib/wifi/WifiManager.h"
extern "C" {
#include "gb16_core.h"
}

static char apSsid[32], apPsk[64], webPw[64], otaPw[64];
static bool staByUser = false;                             // the home network was on when the Wi-Fi started
const char *gb16WebPassword() { return webPw; }            // for gb16_login_sws_glue.cpp; empty until the factory record is read

static bool loadFactory() {
  Preferences f;                                           // nvs partition GB16_FACTORY_NVS_PARTITION, namespace "factory"
  if (!f.begin(GB16_FACTORY_NVS_NAMESPACE, true, GB16_FACTORY_NVS_PARTITION)) return false;
  bool ok = f.getString("psk", apPsk, sizeof(apPsk)) > 0 && f.getString("web", webPw, sizeof(webPw)) > 0 &&
            f.getString("ota", otaPw, sizeof(otaPw)) > 0;
  f.getString("ssid", apSsid, sizeof(apSsid));
  f.end();
  return ok;
}
void gb16RandomPassword(char *out31) {                     // one that nobody knows, in place of a maker's default
  uint8_t r[15]; esp_fill_random(r, sizeof r);
  for (size_t i = 0; i < sizeof r; i++) snprintf(out31 + 2 * i, 3, "%02x", r[i]);
}

// The settings of the Smart Web Server's own store (wifiManager), which its network page changes, made safe: the telescope's own
// Wi-Fi is always on and never has a short or default password; the home network only with a name and a proper password.
static void labelWifi(bool all) {
  AccessPointSettings &ap = wifiManager.settings.ap; const uint8_t ip[4] = AP_IP_ADDR, gw[4] = AP_GW_ADDR, sn[4] = AP_SN_MASK;
  if (all || !gb16_cred_ok(ap.pwd)) snprintf(ap.pwd, sizeof ap.pwd, "%s", apPsk);
  if ((all || !ap.ssid[0] || !strcmp(ap.ssid, AP_SSID)) && apSsid[0]) snprintf(ap.ssid, sizeof ap.ssid, "%s", apSsid);
  if (all || ap.channel < 1 || ap.channel > 11) ap.channel = AP_CHANNEL;
  if (all || ap.ip[0] < 1 || ap.ip[0] > 223 || ap.ip[0] == 127 || ap.sn[0] != 255) { memcpy(ap.ip, ip, 4); memcpy(ap.gw, gw, 4); memcpy(ap.sn, sn, 4); }
  wifiManager.settings.accessPointEnabled = true;
}
static bool safeSettings() {
  labelWifi(false);
  int32_t mode = gb16_wifi_mode(apPsk, webPw, otaPw, wifiManager.settings.stationEnabled ? 1 : 0, wifiManager.sta->ssid, wifiManager.staPwd->password);
  wifiManager.settings.stationEnabled = mode == GB16_WIFI_AP_STA;
  return mode != GB16_WIFI_REFUSE;
}
void gb16WifiKeep() { safeSettings(); wifiManager.writeSettings(); }           // after a change on the network page; used from the next start

// Install: in setup() of SmartWebServer.ino, IN PLACE OF wifiManager.init().  2.11d (WifiManager.cpp, read on 24 December 2026) starts the
// Wi-Fi nowhere else.  readSettings loads the store once; init() then leaves these settings alone and starts with them.
bool gb16WifiStart() {
  bool known = loadFactory();
  wifiManager.readSettings();
  if (!known || !safeSettings()) {                         // no proper factory record: no radio at all, never an open one or "password"
    webPw[0] = 0; gb16RandomPassword(wifiManager.settings.ap.pwd); wifiManager.settings.stationEnabled = false; return false;
  }
  bool up = wifiManager.init();
  if (!up) { labelWifi(true); up = wifiManager.init(); }   // settings the radio does not take must not lock the owner out: the label's, for this time
  staByUser = wifiManager.settings.stationEnabled;
  return up;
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
