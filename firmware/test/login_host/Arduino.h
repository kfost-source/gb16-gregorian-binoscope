// Arduino.h -- a stand-in for the ESP32's Arduino core on a PC, only for ../test_login.py.  GPL-3.0-or-later
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>
#define ON -1
#define OFF -2
typedef const char *PGM_P;
struct String : std::string {
  using std::string::reserve;
  String(const char *c = "") : std::string(c) {} String(const std::string &s) : std::string(s) {}
  int indexOf(char c) const { size_t p = find(c); return p == npos ? -1 : (int)p; }
  bool endsWith(const char *e) const { size_t n = strlen(e); return size() >= n && compare(size() - n, n, e) == 0; }
};
inline String operator+(const String &a, const char *b) { return String((const std::string &)a + b); } inline String operator+(const char *a, const String &b) { return String(a + (const std::string &)b); }
struct IPAddress { uint32_t a = 0; operator uint32_t() const { return a; } };
