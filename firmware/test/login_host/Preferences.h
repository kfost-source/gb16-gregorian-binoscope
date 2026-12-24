// a stand-in, see Arduino.h
#pragma once
#include "Arduino.h"
#include <map>
extern std::map<std::string, std::string> NVS;
class Preferences { std::string ns; public:
  bool begin(const char *n, bool ro, const char *part = "nvs") { ns = std::string(part) + "/" + n + "/"; return strcmp(part, "nvs") == 0 || NVS.count(ns + "web"); } void end() {}
  size_t getString(const char *k, char *o, size_t n) { auto f = NVS.find(ns + k); if (f == NVS.end() || f->second.size() + 1 > n) return 0; strcpy(o, f->second.c_str()); return f->second.size() + 1; }
  bool getBool(const char *, bool d) { return d; }
  size_t putBytes(const char *k, const void *p, size_t n) { NVS[ns + k].assign((const char *)p, n); return n; } size_t getBytesLength(const char *k) { return NVS[ns + k].size(); }
  size_t getBytes(const char *k, void *o, size_t n) { memcpy(o, NVS[ns + k].data(), n); return n; } };
