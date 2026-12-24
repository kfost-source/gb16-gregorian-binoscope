// a stand-in for Smart Web Server 2.11d, see ../../../Arduino.h: only the settings the tests use, with the maker's defaults
#pragma once
struct AccessPointSettings { char ssid[32]; char pwd[32]; }; struct WifiSettings { char masterPassword[32]; bool accessPointEnabled; AccessPointSettings ap; };
struct WifiManager { WifiSettings settings = {"password", false, {"Unknown", "password"}}; }; extern WifiManager wifiManager;
