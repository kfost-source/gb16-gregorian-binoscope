// gb16_network_sws_glue.cpp -- the network page of the Smart Web Server without its own password.
// Upstream (2.11d, src/pages/network/Network.cpp, src/lib/wifi/WifiManager.*, read on 24 December 2026) that page has a second password,
// "password" from the maker, and one login there opens it for everybody.  Here:
//   - the maker's password is overwritten with the unit's own at the start and at every visit, so that no stored setting brings it back;
//   - who has logged in to the telescope (gb16_login_sws_glue.cpp) needs no second login, and it opens the page for that visit only;
//   - a password that is too short or a known default is refused before the page can store it.
// Run on a PC by ../test/test_link.py; not compiled for the ESP32 (H-FM-1).  GPL-3.0-or-later
#include <Arduino.h>
#include <WebServer.h>
#include <esp_random.h>
#include "src/lib/wifi/WifiManager.h"
extern WebServer www;
extern bool loginRequired;                                 // Network.cpp
bool gb16WebLoggedIn();                                    // gb16_login_sws_glue.cpp
const char *gb16WebPassword(); bool gb16AcceptNewPassword(const char *pw);   // gb16_sws_glue.cpp

static void ownPassword() {
  char *m = wifiManager.settings.masterPassword; const size_t n = sizeof wifiManager.settings.masterPassword;
  if (gb16AcceptNewPassword(gb16WebPassword())) { snprintf(m, n, "%s", gb16WebPassword()); return; }
  uint8_t r[15]; esp_fill_random(r, sizeof r);             // no factory record: a password nobody knows
  for (size_t i = 0; i < sizeof r; i++) snprintf(m + 2 * i, 3, "%02x", r[i]);
}
static const char *refusal(const String &name, const String &v) {
  if (v.length() == 0) return nullptr;                     // the page ignores empty fields
  if (name == "webpwd") return "The settings password is the one on the telescope's label. It cannot be changed here.";
  if ((name == "appwd" || name == "otapwd") && !gb16AcceptNewPassword(v.c_str())) return "That password is too short or a known default. Use at least 12 characters. Nothing was changed.";
  if (name == "stpwd" && (v.length() < 8 || v == "password" || v == "12345678")) return "That Wi-Fi password is too short or a known default. Nothing was changed.";
  return nullptr;
}
static bool networkPage(WebServer &s, Middleware::Callback next) {
  if (!(s.uri() == "/net.htm")) return next();
  ownPassword(); loginRequired = true;
  if (!gb16WebLoggedIn()) { s.send(403, "text/plain", ""); return true; }     // the login stands in front already; this holds if it was not installed
  for (int i = 0; i < s.args(); i++) {
    if (s.argName(i) == "logout" && s.arg(i).length() > 0) { s.sendHeader("Location", "/logout"); s.send(303, "text/plain", ""); return true; }
    const char *no = refusal(s.argName(i), s.arg(i)); if (no) { s.send(400, "text/plain", no); return true; }
  }
  loginRequired = false; bool r = next(); loginRequired = true;
  return r;
}
// Call it straight after gb16LoginStart(), that is after www.begin().
void gb16NetworkStart() { ownPassword(); loginRequired = true; www.addMiddleware(networkPage); }
