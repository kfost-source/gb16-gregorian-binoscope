// gb16_login_sws_glue.cpp -- the login of the telescope's web pages, on the Smart Web Server (ESP32).
// Smart Web Server 2.11d itself asks for a password only on its network page; its mount page lets anybody on the Wi-Fi move the
// telescope.  Here one check stands in front of EVERY page.  Without the login only this works: the login itself, the star
// alignment page (it holds no secrets) and the command H, stop everything.
// The password is the unit's own "settings password" from its label (gb16_sws_glue.cpp, factory record).
// Run on a PC by ../test/test_login.py against a stand-in web server; not compiled for the ESP32 (H-FM-1).  GPL-3.0-or-later
#include <Arduino.h>
#include <WebServer.h>                                     // arduino-esp32 3.3.8: middleware
#include <esp_random.h>
#include <esp_timer.h>
extern "C" {
#include "gb16_login.h"
}
extern WebServer www;                                      // the server object of Smart Web Server 2.11d
const char *gb16WebPassword();                             // gb16_sws_glue.cpp

static gb16_login_t login;
static uint64_t nowMs() { return (uint64_t)esp_timer_get_time() / 1000; }
bool gb16WebLoggedIn() { return gb16_login_ok(&login, www.header("Cookie").c_str(), nowMs()) != 0; }

static const char LOGIN_PAGE[] = R"(<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Log in</title><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:480px;padding:16px;background:#000;color:#f00;font:18px/1.45 system-ui,sans-serif}h1{font-size:30px;line-height:1.1;margin:28px 0 10px}label{display:block;margin:18px 0 6px}
input,button{font:inherit;color:inherit;width:100%;min-height:60px;border-radius:14px;border:1px solid #8a0000;background:#170000;padding:10px 16px}button{margin-top:12px;background:#360000;border:2px solid #f00;font-weight:700;font-size:21px}#s{margin:0;background:#e60000;color:#000;border:0}:focus-visible{outline:3px solid #f00;outline-offset:2px}
</style></head><body><button id="s">Stop the telescope</button><h1>Log in to the telescope</h1><p id="t" role="status">The settings password is on the telescope's label. Stop works without it.</p>
<form id="f"><label for="p">Settings password</label><input id="p" type="password" autocomplete="current-password" autocapitalize="characters" required><button>Log in</button></form><script>{
const $=i=>document.getElementById(i),say=t=>$("t").textContent=t,rest=t=>new Promise(r=>setTimeout(r,t));
$("f").onsubmit=async e=>{e.preventDefault();try{const r=await fetch("/login",{method:"POST",headers:{"X-GB16-Password":$("p").value.replace(/[^!-~]/g,"")}});
if(r.ok)location.replace(location.pathname);else say(r.status===429?"Too quick after a wrong try. Wait a second, then try again.":"That is not the settings password.");}catch(x){say("The telescope does not answer.");}};
$("s").onclick=async()=>{let ok=false;for(let n=0;n<6;n++){try{const r=await fetch("/gb16/align?c=H",{cache:"no-store"});if(r.ok&&(await r.text())[0]==="K"){if(ok){say("Stopped. Nothing moves now.");return;}ok=true;}}catch(x){}await rest(400);}say("The telescope did not answer. Use its power switch if it is still moving.");};
}</script></body></html>)";

// The password travels in a header, not in the address or the body: the library can leave the last request's fields in place when a
// body is of an unexpected kind, and another website cannot send this header.
static void tryLogin() {
  char token[GB16_LOGIN_TOKEN]; uint8_t rnd[16]; esp_fill_random(rnd, sizeof rnd);              // true random numbers while the Wi-Fi is on
  int32_t r = gb16_login_try(&login, gb16WebPassword(), www.header("X-GB16-Password").c_str(), (uint32_t)www.client().remoteIP(), nowMs(), rnd, token);
  if (r == GB16_LOGIN_OK) www.sendHeader("Set-Cookie", String(GB16_LOGIN_COOKIE "=") + token + "; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200");
  www.send(r == GB16_LOGIN_OK ? 200 : r == GB16_LOGIN_BUSY ? 429 : 403, "text/plain", "");
}
static bool gate(WebServer &s, Middleware::Callback next) {
  String u = s.uri();
  s.sendHeader("Cache-Control", "no-store"); s.sendHeader("X-Frame-Options", "DENY");
  if (u == "/login") { if (s.method() == HTTP_POST) tryLogin(); else s.send(200, "text/html", LOGIN_PAGE); return true; }
  if (u == "/align" || (u == "/gb16/align" && s.arg("c") == "H") || gb16WebLoggedIn()) {
    if (u == "/logout") { gb16_login_out(&login, s.header("Cookie").c_str(), nowMs()); s.send(200, "text/html", LOGIN_PAGE); return true; }
    return next();
  }
  bool page = u == "/" || u.endsWith(".htm");
  s.send(403, page ? "text/html" : "text/plain", page ? LOGIN_PAGE : "");
  return true;
}
// Call it straight AFTER www.begin(): begin() forgets which headers are wanted, and without them nobody would be logged in.
void gb16LoginStart() {
  static const char *want[] = {"Cookie", "X-GB16-Password"};
  www.collectHeaders(want, 2);
  www.addMiddleware(gate);
}
