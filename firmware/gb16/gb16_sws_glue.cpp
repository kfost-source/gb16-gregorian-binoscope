// gb16_sws_glue.cpp -- binds the GB-16 Wi-Fi policy (gb16_misc.c: gb16_cred_ok, gb16_wifi_mode, gb16_cmd_port_allowed) to the
// Smart Web Server 2.11d fork on the ESP32 (MOD2).  TARGET-ONLY, not compiled here (H-FM-1); SWS names marked H-020 are to be
// checked against the 2.11d source.  P3-FW-6 (per-unit credentials, factory NVS "fctry"), D-016 (AP-only control, station
// mode off by default).  The event log is in gb16_events_sws_glue.cpp.  GPL-3.0.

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
