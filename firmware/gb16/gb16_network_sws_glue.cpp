// gb16_network_sws_glue.cpp -- the network page of the Smart Web Server without its own password.
// Upstream (2.11d, src/pages/network/Network.cpp, src/lib/wifi/WifiManager.*, read on 24 December 2026) that page has a second password,
// "password" from the maker, and one login there opens it for everybody.  Here:
//   - the maker's password is overwritten with the unit's own at the start and at every visit, so that no stored setting brings it back;
//   - who has logged in to the telescope (gb16_login_sws_glue.cpp) needs no second login, and it opens the page for that visit only;
//   - a password that is too short or a known default is refused before the page can store it, and so is a Wi-Fi setting that
//     would lock the owner out;
//   - every accepted Wi-Fi setting is stored, for gb16WifiStart (upstream loses a new password that comes without the name).
// Run on a PC by ../test/test_link.py; not compiled for the ESP32 (H-FM-1).  GPL-3.0-or-later
#include <Arduino.h>
#include <WebServer.h>
#include "src/lib/wifi/WifiManager.h"
extern WebServer www;
extern bool loginRequired;                                 // Network.cpp
bool gb16WebLoggedIn();                                    // gb16_login_sws_glue.cpp
const char *gb16WebPassword(); bool gb16AcceptNewPassword(const char *pw);   // gb16_sws_glue.cpp
void gb16RandomPassword(char *out31); void gb16WifiKeep();                   // the same

static void ownPassword() {
  char *m = wifiManager.settings.masterPassword; const size_t n = sizeof wifiManager.settings.masterPassword;
  if (gb16AcceptNewPassword(gb16WebPassword())) { snprintf(m, n, "%s", gb16WebPassword()); return; }
  gb16RandomPassword(m);                                   // no factory record: a password nobody knows
}
static bool plain(const String &v) { for (const char *p = v.c_str(); *p; p++) if (*p < 32 || *p > 126) return false; return true; }
static const char *refusal(const String &name, const String &v) {
  if (v.length() == 0) return nullptr;                     // the page ignores empty fields
  if (name == "webpwd") return "The settings password is the one on the telescope's label. It cannot be changed here.";
  if ((name == "appwd" || name == "otapwd") && !gb16AcceptNewPassword(v.c_str())) return "That password is too short or a known default. Use at least 12 characters. Nothing was changed.";
  if (name == "stpwd" && (v.length() < 8 || v == "password" || v == "12345678")) return "That Wi-Fi password is too short or a known default. Nothing was changed.";
  return nullptr;
}
static bool number(const String &v, int lo, int hi) {
  if (v.length() > 3 || strspn(v.c_str(), "0123456789") != v.length()) return false;
  int n = atoi(v.c_str()); return n >= lo && n <= hi;
}
static bool wifiField(const String &n) { return !strncmp(n.c_str(), "ap", 2) || !strncmp(n.c_str(), "st", 2); }
static const char *wifiRefusal(WebServer &s) {             // the settings as a whole; upstream takes the first of two equal fields, and switches off what is not ticked
  for (int i = 0; i < s.args(); i++) {
    String v = s.arg(i), name = s.argName(i); const char *n = name.c_str(); if (v.length() == 0) continue;
    if ((!strcmp(n, "appwd") || !strcmp(n, "stpwd")) && (v.length() > (n[0] == 'a' ? 31u : 63u) || !plain(v))) return "A Wi-Fi password may have up to 31 plain characters (home Wi-Fi: 63). Nothing was changed.";
    if ((!strcmp(n, "apssid") && v.length() > 31) || (!strcmp(n, "stssid") && v.length() > 32)) return "That Wi-Fi name is too long. Nothing was changed.";
    if (!strcmp(n, "apch") && !number(v, 1, 11)) return "The channel must be 1 to 11. Nothing was changed.";
    bool four = strlen(n) == 5 && wifiField(name) && (!strncmp(n + 2, "ip", 2) || !strncmp(n + 2, "gw", 2) || !strncmp(n + 2, "sn", 2));
    if (four && (!number(v, 0, 255) || (!strcmp(n, "apip1") && (!number(v, 1, 223) || v == "127")) || (!strcmp(n, "apsn1") && !(v == "255")))) return "That network address is not usable. Nothing was changed.";
  }
  if ((s.arg("apssid").length() || s.arg("apen").length()) && !(s.arg("apen") == "1")) return "The telescope's own Wi-Fi cannot be switched off: Stop on the phone depends on it. Nothing was changed.";
  if (s.arg("staen").length() && !(s.arg("staen") == "0")) {
    String p = s.arg("stpwd"); if (p.length() == 0) p = wifiManager.staPwd->password;
    if ((s.arg("stssid").length() == 0 && !wifiManager.sta->ssid[0]) || p.length() < 8 || p == "password" || p == "12345678") return "The home Wi-Fi needs its name and a password of at least 8 characters. Nothing was changed.";
  }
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
  const char *no = wifiRefusal(s); if (no) { s.send(400, "text/plain", no); return true; }
  loginRequired = false; bool r = next(); loginRequired = true;
  for (int i = 0; i < s.args(); i++) if (wifiField(s.argName(i))) { gb16WifiKeep(); break; }
  return r;
}
// Call it straight after gb16LoginStart(), that is after www.begin().
void gb16NetworkStart() { ownPassword(); loginRequired = true; www.addMiddleware(networkPage); }
