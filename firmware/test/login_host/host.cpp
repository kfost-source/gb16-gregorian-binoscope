// host.cpp -- the web side of the telescope (five glue files, unchanged) on a PC, for ../test_login.py.  GPL-3.0-or-later
#include "Arduino.h"
#include "WiFi.h"
#include "WebServer.h"
#include "Preferences.h"
#include "src/lib/wifi/WifiManager.h"
#include <random>
#include <new>
#define GB16_FACTORY_NVS_PARTITION "fctry"
#define GB16_FACTORY_NVS_NAMESPACE "factory"
#ifndef GB16_EVLOG                                        // test_evlog.py builds it with the event log
#define GB16_EVLOG OFF
#endif
#define GB16_EVLOG_PARTITION "evlog"
#define GB16_STAR_ALIGN ON
std::map<std::string, std::string> NVS; WiFiStub WiFi; WebServer www; WifiStore wifiStore;
#include "gb16_sws_glue.cpp"
#include "gb16_login_sws_glue.cpp"
#include "gb16_align_sws_glue.cpp"
#include "gb16_link_sws_glue.cpp"
#include "gb16_events_sws_glue.cpp"
OnStepCmd onStep; WifiManager wifiManager; bool loginRequired = true;       // Smart Web Server's own
#include "gb16_network_sws_glue.cpp"
extern "C" { void gb16_hal_pin_write(int32_t, int32_t) {} int32_t gb16_hal_pin_read(int32_t) { return 0; } void gb16_hal_spi_delay(void) {} }   // the motor driver pins in gb16_misc.c, not used here
static int64_t T = 0; static int moved = 0, (*onstep)(const char *, char *) = nullptr;
int64_t esp_timer_get_time() { return T * 1000; }
void esp_fill_random(void *p, size_t n) { static std::random_device r; for (size_t i = 0; i < n; i++) ((uint8_t *)p)[i] = (uint8_t)r(); }
static int raw = 0;                                        // 1: the test gives the characters on the line itself, else '#' is added here
bool OnStepCmd::processCommand(const char *cmd, char *response, long) {
  char line[400] = ""; response[0] = 0; if (!onstep || !onstep(cmd, line)) return false;
  if (!raw) strcat(line, "#");
  int n = 0; for (const char *p = line; *p; p++) { response[n++] = *p; if (n > 79) n = 79; response[n] = 0; if (*p == '#') break; }
  return n > 0 && response[n - 1] == '#'; }
static int stored = 0;
static void netPage() {                                                     // as Network.cpp does it
  String v = www.arg("login"); if (v.length() && !strcmp(wifiManager.settings.masterPassword, v.c_str())) loginRequired = false;
  if (www.arg("logout").length()) loginRequired = true;
  if (!loginRequired) { WifiSettings &w = wifiManager.settings; bool nv = false;
    for (const char *k : {"webpwd", "appwd", "stpwd", "otapwd"}) { v = www.arg(k); if (v.length()) stored++; if (!strcmp(k, "webpwd") && v.length()) { nv = true; snprintf(w.masterPassword, 32, "%s", v.c_str()); } }
    v = www.arg("stssid"); if (v.length()) { snprintf(wifiManager.sta->ssid, 33, "%s", v.c_str()); w.stationEnabled = false; nv = true; }
    v = www.arg("stpwd"); if (v.length()) snprintf(wifiManager.staPwd->password, 64, "%s", v.c_str());
    v = www.arg("staen"); if (v.length()) w.stationEnabled = atoi(v.c_str());
    v = www.arg("apssid"); if (v.length()) { snprintf(w.ap.ssid, 32, "%s", v.c_str()); w.accessPointEnabled = false; nv = true; }
    v = www.arg("appwd"); if (v.length()) snprintf(w.ap.pwd, 32, "%s", v.c_str());
    v = www.arg("apch"); if (v.length()) w.ap.channel = atoi(v.c_str());
    v = www.arg("apen"); if (v.length()) w.accessPointEnabled = atoi(v.c_str());
    for (int i = 0; i < 4; i++) { v = www.arg(("apip" + std::to_string(i + 1)).c_str()); if (v.length()) w.ap.ip[i] = atoi(v.c_str()); }
    if (nv) wifiManager.writeSettings(); }
  moved++; www.send(200, "text/html", loginRequired ? "the maker's login" : "the network settings"); }
static void split(const char *s, std::vector<std::pair<std::string, std::string>> &v) { v.clear(); while (*s) { const char *t = strchr(s, '\t'), *e = strchr(t, '\n'); v.push_back({std::string(s, t), std::string(t + 1, e)}); s = e + 1; } }
#ifdef _WIN32
#define X extern "C" __declspec(dllexport)
#else
#define X extern "C"
#endif
X int h_boot(const char *web, int (*f)(const char *, char *), int early) {
  if (web) { NVS["fctry/factory/web"] = web; NVS["fctry/factory/psk"] = "PSK-FOR-THE-PC-TEST"; NVS["fctry/factory/ota"] = "OTA-FOR-THE-PC-TEST"; NVS["fctry/factory/ssid"] = "GB16-00042"; }
  onstep = f; int r = gb16WifiStart();
  for (const char *u : {"/", "/index.htm", "/mount.htm", "/mount-ajax-get.txt"}) www.on(u, []() { moved++; www.send(200, "text/html", "a page of the Smart Web Server"); });
  www.on("/net.htm", netPage);
  www.onNotFound([]() { moved++; www.send(404, "text/plain", ""); });
#if GB16_EVLOG == ON
  gb16EventsStart();
#endif
  gb16AlignWebStart(); if (early) { gb16LoginStart(); gb16NetworkStart(); www.begin(); } else { www.begin(); gb16LoginStart(); gb16NetworkStart(); } return r; }
#if GB16_EVLOG == ON
// the flash partition as a NOR chip has it: writing clears bits only, erasing sets a sector; "cut" takes the power away after so many more bytes
static uint8_t *chip = nullptr; static int cut = -1, wrote = 0, erased = 0, reset_ = ESP_RST_POWERON; static esp_partition_t part{GB16_EVLOG_PART_BYTES};
const esp_partition_t *esp_partition_find_first(int, esp_partition_subtype_t s, const char *n) { return chip && s == 0x40 && !strcmp(n, "evlog") ? &part : nullptr; }
esp_err_t esp_partition_mmap(const esp_partition_t *, size_t o, size_t, int, const void **p, esp_partition_mmap_handle_t *) { *p = chip + o; return ESP_OK; }
esp_err_t esp_partition_write(const esp_partition_t *, size_t o, const void *b, size_t n) { for (size_t i = 0; i < n; i++) { if (cut == 0) return -1; if (cut > 0) cut--; chip[o + i] &= ((const uint8_t *)b)[i]; } wrote++; return ESP_OK; }
esp_err_t esp_partition_erase_range(const esp_partition_t *, size_t o, size_t n) { if (cut == 0) return -1; if (o % 4096 || n % 4096) abort(); memset(chip + o, 0xFF, n); erased++; return ESP_OK; }
esp_reset_reason_t esp_reset_reason() { return (esp_reset_reason_t)reset_; }
X void h_flash(uint8_t *p, int why) { chip = p; reset_ = why; }
X void h_cut(int n) { cut = n; }
X int h_wrote(int what) { return what ? erased : wrote; }
X void h_poll() { gb16EventsPoll(); }
X void h_add(unsigned t, int code, int v0, int urgent) { add(t, code, 0, v0, upS(), 0, 0, urgent != 0); }
#endif
X void h_time(double ms) { T = (int64_t)ms; }
X void h_raw(int on) { raw = on; }
X int h_stored() { return stored; }
X int h_locked() { return loginRequired; }
X const char *h_master() { return wifiManager.settings.masterPassword; }
X void h_setmaster(const char *p) { snprintf(wifiManager.settings.masterPassword, 32, "%s", p); }
X int h_link(const char *c, char *o, int n) { return gb16OnStepCommand(c, o, n); }
X int h_restart(const char *bad, int home) { wifiManager.~WifiManager(); new (&wifiManager) WifiManager(); WiFi.log.clear(); WiFi.bad = bad; WiFi.home = home; int r = gb16WifiStart(); gb16NetworkStart(); www.chain.pop_back(); return r; }   // power off and on
X const char *h_wifi() { return WiFi.log.c_str(); }
X void h_factory(const char *k, const char *v) { NVS[std::string("fctry/factory/") + k] = v; }
X void h_store(const char *n, const char *p, int ap, int sta, int ch, int ip) { wifiStore.used = true; snprintf(wifiStore.s.ap.ssid, 32, "%s", n); snprintf(wifiStore.s.ap.pwd, 32, "%s", p); wifiStore.s.accessPointEnabled = ap; wifiStore.s.stationEnabled = sta; wifiStore.s.ap.channel = ch; wifiStore.s.ap.ip[0] = ip; }
X int h_ip() { return wifiManager.settings.ap.ip[0]; }
X int h_moved() { return moved; }
X int h_request(int m, const char *uri, const char *args, int keepArgs, const char *head, unsigned ip, char *hd, char *body, int *n) {
  www.m = (HTTPMethod)m; www.uri_ = uri; if (!keepArgs) split(args, www.args_); else { std::vector<std::pair<std::string, std::string>> a; split(args, a); www.args_.insert(www.args_.begin(), a.begin(), a.end()); }
  split(head, www.all); www.c.ip = ip; www.sent.clear(); www.code = 0; www.body.clear(); www.run(0);
  std::string h = "Content-Type\t" + www.type + "\n"; for (auto &s : www.sent) h += s.first + "\t" + s.second + "\n"; strcpy(hd, h.c_str()); memcpy(body, www.body.data(), www.body.size()); *n = (int)www.body.size(); return www.code; }
