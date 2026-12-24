// a stand-in for Smart Web Server 2.11d, see ../../../Arduino.h, as its source was read: the maker's defaults; the store is loaded once and then
// left alone; init() switches the access point on when nothing is on, and goes over to it when the home network does not answer.
#pragma once
#include "Arduino.h"
#include "WiFi.h"
#define AP_SSID "GB16"
#define AP_CHANNEL 7
#define AP_IP_ADDR {192, 168, 0, 1}
#define AP_GW_ADDR {192, 168, 0, 1}
#define AP_SN_MASK {255, 255, 255, 0}
struct AccessPointSettings { char ssid[32]; char pwd[32]; unsigned char channel; uint8_t ip[4], gw[4], sn[4]; };
struct WifiSettings { char masterPassword[32]; bool accessPointEnabled; AccessPointSettings ap; bool stationEnabled, stationApFallback; };
struct StationSettings { char ssid[33]; bool dhcpEnabled; }; struct StationPassword { char password[64]; };
struct WifiStore { bool used = false; WifiSettings s; StationSettings a; StationPassword p; }; extern WifiStore wifiStore;    // the flash: stays when the power goes
class WifiManager { bool settingsReady = false; StationSettings station = {"Home", true}; StationPassword stationPassword = {"password"}; public:
  StationSettings *sta = &station; StationPassword *staPwd = &stationPassword; bool active = false;
  WifiSettings settings = {"password", true, {AP_SSID, "password", AP_CHANNEL, AP_IP_ADDR, AP_GW_ADDR, AP_SN_MASK}, false, true};
  void readSettings() { if (settingsReady) return; if (wifiStore.used) { settings = wifiStore.s; station = wifiStore.a; stationPassword = wifiStore.p; } else { settingsReady = true; writeSettings(); } settingsReady = true; }
  void writeSettings() { if (settingsReady) wifiStore = {true, settings, station, stationPassword}; }
  bool init() {
    if (active) return true;
    readSettings(); if (!settings.accessPointEnabled && !settings.stationEnabled) settings.accessPointEnabled = true;
    bool ap = settings.accessPointEnabled && WiFi.softAP(settings.ap.ssid, settings.ap.pwd, settings.ap.channel);
    if (settings.stationEnabled) WiFi.begin(sta->ssid, staPwd->password);
    if (settings.stationEnabled && !WiFi.home && !settings.accessPointEnabled && settings.stationApFallback) { settings.stationEnabled = false; settings.accessPointEnabled = true; return init(); }
    return active = ap || (settings.stationEnabled && WiFi.home); } };
extern WifiManager wifiManager;
