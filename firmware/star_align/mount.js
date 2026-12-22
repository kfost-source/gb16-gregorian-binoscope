/* mount.js -- the two telescopes the page can talk to: the real one (HttpMount) and a simulated one for practice (SimMount).
 * SPDX-License-Identifier: GPL-3.0-or-later
 *
 * Both answer the same few calls, which are the commands of firmware/gb16/gb16_align.c:
 *   status()            {ea, ee, ms, moving, x, y}   encoder angles (rad), the mount's own clock (UT, ms), offsets
 *   model(p)            the 14 terms, used from now on for every go-to, also those of a planetarium app
 *   track(ra, dec)      go to an apparent place and follow it, offset 0
 *   offset(x, y, rate)  move to an offset from it (on the sky: x to the right, y up; rad), at a rate (rad/s)
 *   stop()              stop and stay on the star
 *   halt(), resume()    stop everything; motors on again after an obstruction
 *   save(text), load()  the alignment record, kept in the telescope
 */
"use strict";
class HttpMount {
  constructor() { this.real = true; this.locked = false; }
  async cmd(c) {
    // a lost packet or a busy telescope is tried again: every command may safely arrive twice
    for (let n = 0; ; n++) {
      let t = null, why = "the telescope does not answer"; if (this.halted && !/^[HR]$/.test(c)) throw new Error("stopped");      // a lost command must not be sent again after Stop
      try { const r = await fetch("/gb16/align?c=" + encodeURIComponent(c), { cache: "no-store" }); if (r.ok) t = await r.text(); else { why = "the telescope answered " + r.status; if (r.status < 500) n = 9; if (r.status === 403) this.locked = true; } } catch (e) { /* no connection */ }
      if (t !== null) { if (t[0] === "E") throw Object.assign(new Error(t.slice(1)), { told: true }); if (t) return t; }
      if (n >= 5) throw Object.assign(new Error(why), { login: !!this.locked }); await new Promise((r) => setTimeout(r, 150 * (n + 1)));
    }
  }
  int(v) { return Math.round(v * 1e8); }                                   // the wire speaks whole numbers, 1e-8 rad
  async state(c) {
    const v = (await this.cmd(c)).split(",").map(Number); if (v.length !== 6 || v.some((x) => !isFinite(x))) throw new Error("the telescope's answer was garbled");
    return { ea: v[0] / 1e8, ee: v[1] / 1e8, ms: v[2], x: v[3] / 1e8, y: v[4] / 1e8, moving: v[5] === 1, site: this.place };
  }
  async status() {
    if (!this.place) { const v = (await this.cmd("I")).split(",").map(Number); this.place = { lat: v[0] / 1e8, lon: v[1] / 1e8, pressure: v[2] / 10, temp: v[3] / 10 }; }
    return this.state("S");
  }
  async model(p) { const q = p.slice(); q[0] = StarAlign.wrap(q[0]); for (let k = 0; k < q.length; k += 5) await this.cmd("P" + [k, ...q.slice(k, k + 5).map(this.int)].join(",")); }
  track(ra, dec) { return this.state(`T${this.int(StarAlign.mod(ra, StarAlign.TAU))},${this.int(dec)}`); }
  offset(x, y, rate) { return this.state(`O${this.int(x)},${this.int(y)},${this.int(rate)}`); }
  stop() { return this.state("X"); }
  // twice: a command that was already on its way could arrive after the first
  async halt() { this.halted = true; await this.cmd("H"); await new Promise((r) => setTimeout(r, 500)); return this.cmd("H"); }                                          // the Stop button: go-to, sweep and tracking all end
  resume() { return this.cmd("R"); }                                       // motors on again after they switched themselves off
  async save(text) { const r = await fetch("/gb16/align/record", { method: "POST", body: text }); if (r.status === 403) throw Object.assign(new Error("not logged in"), { login: true }); if (!r.ok) throw new Error("the record was not saved"); await this.cmd("W"); }
  async load() { const r = await fetch("/gb16/align/record", { cache: "no-store" }); return r.ok ? r.text() : ""; }
}

class SimMount {
  constructor(site, ms) {
    const S = StarAlign, AS = S.AS, u = () => Math.random() * S.TAU, g = (s) => s * Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(u());
    this.real = false; this.site = site; this.t0 = ms; this.speed = 1; this.last = performance.now(); this.ms = ms; this.g = g; this.record = "";
    // a telescope as it might come from the workshop: errors the page has to find out
    this.unit = { IE: g(600 * AS), NPAE: g(60 * AS), CA: g(90 * AS), TF: g(30 * AS), pa: [u(), u(), u()], pe: [u(), u(), u()] };
    this.place();
  }
  /* roll it to a new spot: heading and levelling are new, the instrument is the same */
  place() {
    const AS = StarAlign.AS, U = this.unit;
    this.truth = [(Math.random() - 0.5) * StarAlign.TAU, U.IE, this.g(500 * AS), this.g(500 * AS), U.NPAE, U.CA, U.TF, 0, 0, 0, 0, 0, 0, 0];
    this.E = [Math.random() * 6, 45 * StarAlign.D2R]; this.star = null; this.off = [0, 0]; this.to = [0, 0]; this.rate = 0; this.p = null; this.arrived = true;
  }
  err(t, q) { return (32 * Math.sin(t + q[0]) + 8 * Math.sin(2 * t + q[1]) + 3 * Math.sin(360 * t + q[2])) * StarAlign.AS; }
  axis(c, q) { let t = c; for (let k = 0; k < 4; k++) t = c - this.err(t, q); return t; }
  /* where the tube really points */
  pointing() { this.run(); return StarAlign.azalt(StarAlign.pointing(this.truth, this.axis(this.E[0], this.unit.pa), this.axis(this.E[1], this.unit.pe))); }
  target() {
    const S = StarAlign, q = S.horizontal(this.star[0], this.star[1], S.jdFromMs(this.ms), this.site);
    return S.toEncoders(this.p, q[0] + this.off[0] / Math.cos(q[1]), q[1] + this.off[1]);      // never started from where the tube is now: from far away the iteration can run off
  }
  run() {
    const now = performance.now(); let dt = Math.min(5, (now - this.last) / 1000 * this.speed); this.last = now;
    while (dt > 1e-6) {
      const h = Math.min(0.1, dt); dt -= h; this.ms += h * 1000;
      if (!this.star || !this.p) continue;
      const dx = this.to[0] - this.off[0], dy = this.to[1] - this.off[1], d = Math.hypot(dx, dy), k = d ? Math.min(1, this.rate * h / d) : 1;
      if (this.arrived || this.offFirst) { this.off[0] += dx * k; this.off[1] += dy * k; }
      const T = this.target(), a = StarAlign.wrap(T[0] - this.E[0]), e = T[1] - this.E[1], v = 2 * StarAlign.D2R * h, big = Math.max(Math.abs(a), Math.abs(e)), f = big > v ? v / big : 1;
      this.E[0] = StarAlign.mod(this.E[0] + a * f, StarAlign.TAU); this.E[1] += e * f; this.arrived = f === 1;
    }
  }
  async status() {
    this.run(); const n = () => this.g(0.6 * StarAlign.AS);
    return { ea: this.E[0] + n(), ee: this.E[1] + n(), ms: this.ms, x: this.off[0], y: this.off[1], arrived: this.arrived, moving: !this.arrived || Math.hypot(this.to[0] - this.off[0], this.to[1] - this.off[1]) > 1e-8,
      site: { lat: this.site.lat, lon: this.site.lon, pressure: this.site.pressure, temp: this.site.temp } };
  }
  async model(p) { this.run(); this.p = p.slice(); }
  async track(ra, dec) { this.run(); this.star = [ra, dec]; this.off = [0, 0]; this.to = [0, 0]; this.arrived = false; }
  async offset(x, y, rate) { this.run(); this.to = [x, y]; this.rate = rate; }
  async stop() { this.run(); this.to = this.off.slice(); }
  async halt() { this.run(); this.star = null; }
  async resume() {}
  async save(t) { this.record = t; }
  async load() { return this.record; }
  /* practice only: the observer pushes the tube by hand */
  push(az, alt) { this.run(); this.star = null; const t = StarAlign.toEncoders(this.truth, az, alt); this.E = [t[0] + this.err(t[0], this.unit.pa), t[1] + this.err(t[1], this.unit.pe)]; this.arrived = true; }
}
