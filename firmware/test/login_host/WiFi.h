// a stand-in, see Arduino.h: writes down with what name and password the radio was started
#pragma once
#include "Arduino.h"
struct WiFiClient { uint32_t localIP() { return 1; } };
struct WiFiStub { std::string log, bad; bool home = true; uint32_t softAPIP() { return 1; }
  bool softAP(const char *n, const char *p, int ch) { log += std::string("AP ") + n + " " + p + " " + std::to_string(ch) + "\n"; return bad.empty() || bad != n; }
  void begin(const char *n, const char *p) { log += std::string("home ") + n + " " + p + "\n"; } }; extern WiFiStub WiFi;
