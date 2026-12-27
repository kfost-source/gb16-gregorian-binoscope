// gb16_events_sws_glue.cpp -- the event log on the Smart Web Server (ESP32): fetches the mount computer's messages over the serial link, keeps them in the
// flash partition "evlog" (gb16_evlog.c) and shows them on the page /log.htm, with a download.  Nothing is sent by itself.
// Both page and data lie behind the login (gb16_login_sws_glue.cpp).  Run on a PC by ../test/test_evlog.py.  GPL-3.0-or-later
#include <Arduino.h>
#include <WebServer.h>
#include <esp_partition.h>
#include <esp_system.h>
#include <esp_timer.h>
#include "src/libApp/cmd/Cmd.h"
extern "C" {
#include "gb16_core.h"
}
#ifndef GB16_EVLOG
#error "GB-16: the settings of SmartWebServer.Config.gb16.h are not in Config.h"
#endif
#if GB16_EVLOG == ON
extern WebServer www;
bool gb16WebLoggedIn();                                    // gb16_login_sws_glue.cpp
#define LINK_MS 300                                        // the answer has 46 characters at most: 48 ms at 9600 baud

static const esp_partition_t *evPart = nullptr;
static const void *evMem = nullptr;                        // the partition as the program sees it: 2048 single flash reads would stop both cores 2048 times
static gb16_evlog_t evlog;
extern "C" int32_t gb16_hal_flash_read(uint32_t off, uint8_t *buf, int32_t n) { if (!evMem) return -1; memcpy(buf, (const uint8_t *)evMem + off, (size_t)n); return 0; }
extern "C" int32_t gb16_hal_flash_write(uint32_t off, const uint8_t *buf, int32_t n) { return evPart && esp_partition_write(evPart, off, buf, (size_t)n) == ESP_OK ? 0 : -1; }
extern "C" int32_t gb16_hal_flash_erase(uint32_t off) { return evPart && esp_partition_erase_range(evPart, off, GB16_EVLOG_SECTOR_BYTES) == ESP_OK ? 0 : -1; }
static int64_t upS() { return esp_timer_get_time() / 1000000; }

// ---- writing.  A fault that comes and goes must not fill the log or wear the flash: 40 records at once, then one every 30 s; the last ten of the 40
// are kept for what stopped the telescope.  What is left out is counted in the next record.
static int room = 40; static int64_t roomAt = 0; static uint32_t leftOut = 0;
static void add(uint32_t t, int code, int axis, int32_t v0, int64_t up, uint32_t n, uint32_t lost, bool urgent) {
  int64_t more = (upS() - roomAt) / 30; if (more > 0) { room = room + more > 40 ? 40 : room + (int)more; roomAt += more * 30; }
  leftOut += lost;
  if (room <= (urgent ? 0 : 10)) { leftOut++; return; }
  room--;
  if (gb16_evlog_append(&evlog, t, code, axis, v0, (int32_t)up, (int32_t)n, (int32_t)leftOut) >= 0) leftOut = 0; else leftOut++;
}

// ---- fetching: once a second, less often while nobody answers (a wait would hold up the pages, Stop too)
static struct { bool met, lost, clock; uint32_t last, oldN, oldT; int misses; int64_t started, next; } m;     // started: when the mount computer did, on our clock

// "12,1798761600,3,0,2": exactly five whole numbers
static bool numbers(const char *r, uint32_t *v) {
  for (int k = 0; k < 5; k++) {
    if (*r < '0' || *r > '9') return false;
    uint64_t x = 0; while (*r >= '0' && *r <= '9') { x = x * 10 + (uint64_t)(*r++ - '0'); if (x > 0xFFFFFFFFu) return false; }
    v[k] = (uint32_t)x; if (*r++ != (k < 4 ? ',' : '#')) return false;
  }
  return *r == 0;
}
static bool ask(uint32_t after, uint32_t *v) {
  char c[20], r[81] = ""; snprintf(c, sizeof c, ":XE%lu#", (unsigned long)after);
  return onStep.processCommand(c, r, LINK_MS) && numbers(r, v) && (v[2] == 0 || v[2] > after);
}
// Install (../apply_gb16_sws.py does it): tasks.add(1000, 0, true, 6, gb16EventsPoll, "gb16ev") in setup()
void gb16EventsPoll() {
  if (!evPart || upS() < m.next) return;
  for (int k = 0; k < 4; k++) {                            // at most four messages in one go
    uint32_t v[5];
    if (!ask(m.last, v)) {
      if (++m.misses == 3 && m.met) { add(0, GB16_EV_LINK, 0, 0, upS(), 0, 0, true); m.lost = true; }
      if (m.misses >= 3) m.next = upS() + 10;
      return;
    }
    m.misses = 0;
    int64_t started = upS() - (int64_t)v[0]; uint32_t now = v[1];
    if (m.lost) { add(now, GB16_EV_LINK, 0, 1, upS(), 0, 0, false); m.lost = false; }
    if (!m.met || started > m.started + 3) {               // it has started, or we have
      bool known = !m.met && m.oldN && m.oldT && now && now - v[0] <= m.oldT;       // only we have: it was already running when it sent the last message in the log
      if (!known) add(now ? now - v[0] : 0, GB16_EV_MOUNT_BOOT, 0, 0, started, 0, 0, false);
      m.met = true; m.started = started; m.last = known ? m.oldN : 0; m.clock = false;
      continue;                                            // ask again, from there
    }
    m.started = started;
    if (now && !m.clock) { m.clock = true; add(now, GB16_EV_CLOCK, 0, 0, upS(), 0, 0, false); }
    if (v[2] == 0) return;
    add(now ? now - v[3] : 0, gb16_msg_code((int32_t)v[4]), gb16_msg_axis((int32_t)v[4]), (int32_t)v[4], upS() - (int64_t)v[3], v[2], v[2] - m.last - 1, gb16_msg_urgent((int32_t)v[4]) != 0);
    m.last = v[2];
  }
}

// ---- reading
static const char *words(const gb16_evrec_t &r) {
  if (r.v[2] > 0) return gb16_msg_text(r.v[0]);
  switch (r.code) {
    case GB16_EV_BOOT: switch (r.v[0]) { case ESP_RST_POWERON: return "Web server started: power switched on"; case ESP_RST_BROWNOUT: return "Web server restarted: supply voltage too low";
                                         case ESP_RST_PANIC: case ESP_RST_INT_WDT: case ESP_RST_TASK_WDT: case ESP_RST_WDT: return "Web server restarted after a program fault"; default: return "Web server started"; }
    case GB16_EV_MOUNT_BOOT: return "Mount computer started";
    case GB16_EV_LINK: return r.v[0] ? "Mount computer answers again" : "Mount computer does not answer";
    case GB16_EV_CLOCK: return "Date and time known";
  }
  return "";
}
// 40 records at a time, so that a Stop from another phone is never held up for long
static void logData() {
  if (!gb16WebLoggedIn()) { www.send(403, "text/plain", ""); return; }
  uint32_t after = (uint32_t)strtoul(www.arg("after").c_str(), nullptr, 10); char l[260]; int n = 0; bool more = false; gb16_evrec_t r; String t; t.reserve(9000);
  snprintf(l, sizeof l, "{\"format\":\"gb16-evlog-1\",\"works\":%d,\"errors\":%lu,\"records\":[", evPart ? 1 : 0, (unsigned long)evlog.errors); t += l;
  int32_t slots = evPart ? (int32_t)(evlog.part_bytes / GB16_EVLOG_REC_BYTES) : 0;
  for (int32_t k = 0; k < slots; k++) {
    if (gb16_evlog_read(&evlog, k, &r) != 1 || r.seq <= after) continue;
    if (n == 40) { more = true; break; }
    snprintf(l, sizeof l, "%s{\"seq\":%lu,\"t\":%lu,\"code\":%u,\"axis\":%u,\"v\":[%ld,%ld,%ld,%ld],\"text\":\"%s\"}", n++ ? "," : "", (unsigned long)r.seq, (unsigned long)r.time_s, (unsigned)r.code, (unsigned)r.axis,
             (long)r.v[0], (long)r.v[1], (long)r.v[2], (long)r.v[3], words(r)); t += l;
  }
  t += more ? "],\"more\":1}" : "],\"more\":0}";
  www.send(200, "application/json", t);
}
static const char LOG_PAGE[] = R"X(<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Event log</title><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:640px;padding:16px;background:#000;color:#f00;font:18px/1.45 system-ui,sans-serif}h1{font-size:30px;line-height:1.1;margin:20px 0 10px}a{color:#f00}
button{font:inherit;color:inherit;width:100%;min-height:60px;border-radius:14px;background:#360000;border:2px solid #f00;font-weight:700;padding:10px 16px}button:disabled{opacity:.5}ol{list-style:none;margin:16px 0;padding:0}li{border-top:1px solid #5a0000;padding:10px 0}time{display:block;font-size:15px}:focus-visible{outline:3px solid #f00;outline-offset:2px}
</style></head><body><a href="/index.htm">Back</a><h1>Event log</h1><p id="s" role="status">Reading the log.</p><button id="d" disabled>Download</button><ol id="l"></ol><script>{
const $=i=>document.getElementById(i),rest=t=>new Promise(r=>setTimeout(r,t));let all=[];
const when=(r,i)=>{if(r.t)return new Date(r.t*1000).toLocaleString();
 for(let k=i+1;k<all.length&&all[k].code!==1;k++)if(all[k].t)return new Date((all[k].t-all[k].v[1]+r.v[1])*1000).toLocaleString();
 return "Date not known, "+Math.abs(r.v[1])+(r.v[1]<0?" s before":" s after")+" the web server started";};
const show=()=>{$("l").replaceChildren(...all.map((r,i)=>{const e=document.createElement("li"),t=document.createElement("time");t.textContent=when(r,i);e.append(t,r.text+(r.v[3]?" ("+r.v[3]+" left out before this)":""));return e;}).reverse());};
(async()=>{let after=0,miss=0,head={};for(;;){try{const q=await fetch("/gb16/log?after="+after,{cache:"no-store"});if(q.status===403){location.reload();return;}if(!q.ok)throw 0;const j=await q.json();miss=0;head=j;
  all.push(...j.records);if(all.length)after=all[all.length-1].seq;$("s").textContent=all.length+" events read.";if(!j.more)break;}catch(x){if(++miss>5){$("s").textContent="The telescope does not answer. "+all.length+" events read; the rest is missing.";break;}await rest(500);}}
 show();if(miss<=5)$("s").textContent=!head.works?"The log is not working: its place in the memory is missing.":(all.length?all.length+" events, newest first.":"Nothing has happened yet.")+(head.errors?" The memory reported "+head.errors+" errors.":"");
 $("d").disabled=!all.length;})();
$("d").onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify({format:"gb16-evlog-1",records:all},null,1)],{type:"application/json"}));a.download="telescope-event-log.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);};
}</script></body></html>)X";

// Install: in setup(), before www.begin().  false: the partition is not there (wrong partitions.csv); everything else works without the log
bool gb16EventsStart() {
  www.on("/log.htm", []() { www.send(200, "text/html", LOG_PAGE); }); www.on("/gb16/log", logData);
  m = {}; room = 40; roomAt = upS(); leftOut = 0; evlog = {};
  evPart = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, (esp_partition_subtype_t)0x40, GB16_EVLOG_PARTITION);
  esp_partition_mmap_handle_t h;
  if (evPart && evPart->size == GB16_EVLOG_PART_BYTES && !evMem && esp_partition_mmap(evPart, 0, evPart->size, ESP_PARTITION_MMAP_DATA, &evMem, &h) != ESP_OK) evMem = nullptr;
  if (!evPart || !evMem || gb16_evlog_open(&evlog, evPart->size) < 0) { evPart = nullptr; return false; }
  gb16_evrec_t r;
  for (int32_t k = (int32_t)(evlog.part_bytes / GB16_EVLOG_REC_BYTES) - 1; k >= 0 && !m.oldN; k--) if (gb16_evlog_read(&evlog, k, &r) == 1 && r.v[2] > 0) { m.oldN = (uint32_t)r.v[2]; m.oldT = r.time_s; }
  add(0, GB16_EV_BOOT, 0, (int32_t)esp_reset_reason(), upS(), 0, 0, true);
  return true;
}
#endif
