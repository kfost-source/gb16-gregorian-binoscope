// WebServer.h -- a stand-in for the web server of arduino-esp32 3.3.8, as its source was read on 24 December 2026: begin() forgets the wanted headers;
// header names in any case; paths compared exactly; the check in front runs for every request, also unknown pages; the fields of the last
// request stay when a body is of an unexpected kind.  That last one was read, not tried: it is the worse assumption.
#pragma once
#include "Arduino.h"
#include <functional>
#include <map>
#include <vector>
#include <strings.h>
enum HTTPMethod { HTTP_GET, HTTP_POST, HTTP_OTHER };
class WebServer;
struct Middleware { typedef std::function<bool(void)> Callback; typedef std::function<bool(WebServer &, Callback)> Function; };
struct NetworkClient { uint32_t ip; IPAddress remoteIP() { IPAddress a; a.a = ip; return a; } };
class WebServer {
public:
  std::map<std::string, std::function<void()>> pages; std::vector<std::string> want; std::vector<Middleware::Function> chain; std::function<void()> none;
  std::vector<std::pair<std::string, std::string>> args_, all, sent; std::string uri_, type, body; HTTPMethod m = HTTP_GET; int code = 0; NetworkClient c;
  void begin() { want.clear(); }
  void collectHeaders(const char *k[], size_t n) { want.assign(k, k + n); }
  WebServer &addMiddleware(Middleware::Function f) { chain.push_back(f); return *this; }
  void on(const char *u, std::function<void()> f) { pages[u] = f; } void onNotFound(std::function<void()> f) { none = f; }
  String uri() const { return uri_; } HTTPMethod method() const { return m; } NetworkClient &client() { return c; }
  String arg(const char *n) const { for (auto &a : args_) if (a.first == n) return a.second; return ""; }
  int args() const { return (int)args_.size(); } String arg(int i) const { return args_[i].second; } String argName(int i) const { return args_[i].first; }
  String header(const char *n) const { for (auto &w : want) if (!strcasecmp(w.c_str(), n)) for (auto &h : all) if (!strcasecmp(h.first.c_str(), n)) return h.second; return ""; }
  void sendHeader(const String &n, const String &v) { sent.push_back({n, v}); }
  void send(int k, const char *t, const String &b) { code = k; type = t; body = b; }
  void send_P(int k, const char *t, const char *p, size_t n) { code = k; type = t; body.assign(p, n); }
  bool handle() { auto p = pages.find(uri_); if (p != pages.end()) p->second(); else if (none) none(); return true; }
  bool run(size_t i) { return i < chain.size() ? chain[i](*this, [this, i]() { return run(i + 1); }) : handle(); }
};
