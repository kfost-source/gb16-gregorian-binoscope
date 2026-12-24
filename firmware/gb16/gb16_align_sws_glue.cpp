// gb16_align_sws_glue.cpp -- star alignment on the Smart Web Server (ESP32): serves the page, passes its commands to the mount
// computer and keeps the alignment record.  Compiled and run on a PC by ../test/test_login.py; not compiled for the ESP32 (H-FM-1); names marked H-020 are to be checked against
// Smart Web Server 2.11d.  SPDX-License-Identifier: GPL-3.0-or-later
#include <Arduino.h>
#include <WebServer.h>
#include <Preferences.h>
#include "gb16_align_page.h"                              // firmware/star_align/out, made by build.py
#if GB16_STAR_ALIGN == ON
extern WebServer www;                                    // the server object of Smart Web Server 2.11d
bool gb16WebLoggedIn();                                  // gb16_login_sws_glue.cpp
bool gb16OnStepCommand(const char *cmd, char *out, size_t n);   // still to be written: H-020, on onStep.processCommand

static void alPage() { www.sendHeader("Content-Encoding", "gzip"); www.send_P(200, "text/html", (const char *)GB16_ALIGN_PAGE, GB16_ALIGN_PAGE_LEN); }
static void alCmd() {
  String c = www.arg("c"); char out[82];
  if (!(c == "H") && !gb16WebLoggedIn()) { www.send(403, "text/plain", ""); return; }   // the login of all pages.  H, stop everything, is open to all
  if (c.length() == 0 || c.length() > 72 || c.indexOf(' ') >= 0 ||          // OnStepX: 79 characters a frame, spaces are dropped
      c.indexOf('#') >= 0 || c.indexOf(':') >= 0) { www.send(400, "text/plain", ""); return; }
  if (!gb16OnStepCommand((":XA" + c + "#").c_str(), out, sizeof out)) { www.send(504, "text/plain", ""); return; }
  www.send(200, "text/plain", out);
}
// about 3 kB of text the page wrote itself: what the instrument has learned about its own errors, and the last model
static void alRecord() {
  if (!gb16WebLoggedIn()) { www.send(403, "text/plain", ""); return; }
  Preferences p; p.begin("gb16align", false);
  if (www.method() == HTTP_POST) {
    String t = www.arg("plain"); bool ok = t.length() > 0 && t.length() < 6000 && t[0] == '{' && p.putBytes("rec", t.c_str(), t.length()) == t.length();
    www.send(ok ? 200 : 507, "text/plain", "");
  } else {
    size_t n = p.getBytesLength("rec"); String t; if (n > 0 && n < 6000) { char *b = (char *)malloc(n + 1); if (b) { p.getBytes("rec", b, n); b[n] = 0; t = b; free(b); } }
    www.send(200, "application/json", t);
  }
  p.end();
}
void gb16AlignWebStart() { www.on("/align", alPage); www.on("/gb16/align", alCmd); www.on("/gb16/align/record", alRecord); }   // H-020: before www.begin()
#endif
