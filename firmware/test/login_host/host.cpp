// host.cpp -- the web side of the telescope (three glue files, unchanged) on a PC, for ../test_login.py.  GPL-3.0-or-later
#include "Arduino.h"
#include "WiFi.h"
#include "WebServer.h"
#include "Preferences.h"
#include <random>
#define GB16_FACTORY_NVS_PARTITION "fctry"
#define GB16_FACTORY_NVS_NAMESPACE "factory"
#define GB16_STA_DEFAULT OFF
#define GB16_EVLOG OFF
#define GB16_STAR_ALIGN ON
std::map<std::string, std::string> NVS; WiFiStub WiFi; WebServer www;
#include "gb16_sws_glue.cpp"
#include "gb16_login_sws_glue.cpp"
#include "gb16_align_sws_glue.cpp"
extern "C" { void gb16_hal_pin_write(int32_t, int32_t) {} int32_t gb16_hal_pin_read(int32_t) { return 0; } void gb16_hal_spi_delay(void) {} }   // the motor driver pins in gb16_misc.c, not used here
static int64_t T = 0; static int moved = 0, (*onstep)(const char *, char *) = nullptr;
int64_t esp_timer_get_time() { return T * 1000; }
void esp_fill_random(void *p, size_t n) { static std::random_device r; for (size_t i = 0; i < n; i++) ((uint8_t *)p)[i] = (uint8_t)r(); }
bool gb16OnStepCommand(const char *c, char *o, size_t) { return onstep && onstep(c, o); }
static void split(const char *s, std::vector<std::pair<std::string, std::string>> &v) { v.clear(); while (*s) { const char *t = strchr(s, '\t'), *e = strchr(t, '\n'); v.push_back({std::string(s, t), std::string(t + 1, e)}); s = e + 1; } }
#ifdef _WIN32
#define X extern "C" __declspec(dllexport)
#else
#define X extern "C"
#endif
X int h_boot(const char *web, int (*f)(const char *, char *), int early) {
  if (web) { NVS["fctry/factory/web"] = web; NVS["fctry/factory/psk"] = "PSK-FOR-THE-PC-TEST"; NVS["fctry/factory/ota"] = "OTA-FOR-THE-PC-TEST"; }
  onstep = f; int r = gb16WifiStart("PC");
  for (const char *u : {"/", "/index.htm", "/mount.htm", "/mount-ajax-get.txt", "/net.htm"}) www.on(u, []() { moved++; www.send(200, "text/html", "a page of the Smart Web Server"); });
  www.onNotFound([]() { moved++; www.send(404, "text/plain", ""); });
  gb16AlignWebStart(); if (early) { gb16LoginStart(); www.begin(); } else { www.begin(); gb16LoginStart(); } return r; }
X void h_time(double ms) { T = (int64_t)ms; }
X int h_moved() { return moved; }
X int h_request(int m, const char *uri, const char *args, int keepArgs, const char *head, unsigned ip, char *hd, char *body, int *n) {
  www.m = (HTTPMethod)m; www.uri_ = uri; if (!keepArgs) split(args, www.args_); else { std::vector<std::pair<std::string, std::string>> a; split(args, a); www.args_.insert(www.args_.begin(), a.begin(), a.end()); }
  split(head, www.all); www.c.ip = ip; www.sent.clear(); www.code = 0; www.body.clear(); www.run(0);
  std::string h = "Content-Type\t" + www.type + "\n"; for (auto &s : www.sent) h += s.first + "\t" + s.second + "\n"; strcpy(hd, h.c_str()); memcpy(body, www.body.data(), www.body.size()); *n = (int)www.body.size(); return www.code; }
