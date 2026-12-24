// gb16_link_sws_glue.cpp -- one command from the star alignment page or the sky camera to the mount computer, on the Smart Web Server (ESP32).
// It uses the server's own serial line, onStep.processCommand (2.11d, src/libApp/cmd/Cmd.cpp, read on 24 December 2026): that clears old input, sends,
// and collects up to 79 characters until '#' or the time is up.  It does not look at what came back, so that is done here.
// Run on a PC by ../test/test_link.py; not compiled for the ESP32 (H-FM-1).  GPL-3.0-or-later
#include <Arduino.h>
#include "src/libApp/cmd/Cmd.h"
#define GB16_LINK_MS 400                                   // the longest command and answer take 165 ms at 9600 baud, 14 ms at 115200

// Is this an answer to that command?  A piece of another answer must not pass for "stopped" or "arrived".
static bool answers(char c, const char *r) {
  if (r[0] == 'E') return r[1] != 0;                       // refused, in words
  int commas = c == 'I' ? 3 : strchr("STOX", c) ? 5 : 0;
  if (!commas) return strcmp(r, "K") == 0;
  for (bool digit = false;; r++) {                         // whole numbers with commas between
    if (*r >= '0' && *r <= '9') { digit = true; continue; }
    if (*r == '-' && !digit && r[1] >= '0' && r[1] <= '9') continue;
    if (!digit) return false;
    if (*r == 0) return commas == 0;
    if (*r != ',' || commas-- == 0) return false;
    digit = false;
  }
}
// cmd: ":XA...#".  false: no proper answer; the page and the camera then ask again, which every command allows
bool gb16OnStepCommand(const char *cmd, char *out, size_t n) {
  size_t len = strlen(cmd); char r[81] = "";               // processCommand writes 80 at most
  out[0] = 0;
  if (len < 5 || len > 79 || strncmp(cmd, ":XA", 3) != 0 || strcspn(cmd, "#") != len - 1) return false;
  for (const char *p = cmd; *p; p++) if (*p < 33 || *p > 126) return false;
  if (!onStep.processCommand(cmd, r, GB16_LINK_MS)) return false;
  size_t k = strlen(r); if (k < 2 || r[k - 1] != '#' || k > n) return false;
  r[k - 1] = 0; if (!answers(cmd[3], r)) return false;
  memcpy(out, r, k); return true;
}
