// a stand-in, see Arduino.h
#pragma once
#include "Arduino.h"
#define WIFI_AP 1
#define WIFI_AP_STA 2
struct WiFiClient { uint32_t localIP() { return 1; } };
struct WiFiStub { void mode(int) {} bool softAP(const char *, const char *) { return true; } uint32_t softAPIP() { return 1; } void begin(const char *, const char *) {} }; extern WiFiStub WiFi;
