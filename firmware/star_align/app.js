/* app.js -- the conversation with the observer.  The arithmetic is in engine.js, the telescope in mount.js.
 * SPDX-License-Identifier: GPL-3.0-or-later */
"use strict";
{
const S = StarAlign, { D2R, AS, AM } = S, cat = GB16_CATALOG, $ = (id) => document.getElementById(id);
const FIELD = 17.6 * AM, R = FIELD / 2, CREEP = 1 * AM, SIG = 10 * AS, SIG_EYE = 30 * AS;       // field of the 40, 32 and 24 mm eyepieces
const REACTION = 0.4, MAXSTARS = 10, GOOD = 0.55;                                                // s; arcmin, "good enough" for the 95 % figure
const sleep = (t) => new Promise((r) => setTimeout(r, t / (mount && mount.speed || 1)));
const starName = (i) => cat.names[i] || "a bright star";
let mount = null, site = null, voice = true, drawer = null, trace = { events: [] };
let lastSaid = "";
const say = (t) => { trace.events.push(t); lastSaid = t; try { if (!voice || !window.speechSynthesis) return; speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.rate = 1.05; speechSynthesis.speak(u); } catch (e) { /* no voice on this phone */ } };

// ------------------------------------------------------------------------------------------------ screen
/* all colours are pure red: green and blue light is what spoils night vision */
const RED = "#f00", MID = "#a80000", LOW = "#6a0000", GRID = "#300000", red = (a) => `rgba(255,0,0,${a})`;
const keep = { get: (k) => { try { return localStorage.getItem("starAlign." + k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem("starAlign." + k, v); } catch (e) { /* private window */ } } };
const buzz = (ms) => { try { if (navigator.vibrate) navigator.vibrate(ms); } catch (e) { /* no motor */ } };
/* three brightness steps below whatever the phone itself is set to */
const DIM = [["full", 0], ["dim", 0.35], ["dimmest", 0.6]];
function dim(l) { const b = $("dim"); b.dataset.l = l; b.setAttribute("aria-label", "Brightness: " + DIM[l][0]); $("shade").style.opacity = DIM[l][1]; keep.set("dim", l); }
dim(Math.min(2, Math.max(0, parseInt(keep.get("dim"), 10) || 0))); $("dim").onclick = () => dim((+$("dim").dataset.l + 1) % 3);
function talk(on) { voice = on; $("talk").setAttribute("aria-pressed", String(on)); keep.set("voice", on ? 1 : 0); if (!on) try { speechSynthesis.cancel(); } catch (e) { /* no voice on this phone */ } }
talk(keep.get("voice") !== "0"); $("talk").onclick = () => { talk(!voice); if (voice && lastSaid) say(lastSaid); };
/* a phone that goes dark in the middle of a sweep loses the star.  Browsers allow this only on https pages, so not on the telescope's own */
const awake = async () => { try { if (navigator.wakeLock && document.visibilityState === "visible") await navigator.wakeLock.request("screen"); } catch (e) { /* not allowed here */ } };
document.addEventListener("visibilitychange", awake); addEventListener("pointerdown", awake, { once: true });
/* where we are in the night: 1 point, 2 first star, 3 more stars, 4 go-to; 0 hides it */
function step(n) { $("steps").hidden = !n; [...$("steps").children].forEach((e, i) => { e.className = i + 1 < n ? "did" : ""; i + 1 === n ? e.setAttribute("aria-current", "step") : e.removeAttribute("aria-current"); }); }
function show(title, text, quiet) {
  $("ti").textContent = title; $("tx").textContent = text || ""; $("btns").replaceChildren();
  for (const i of ["list", "pad", "tap", "form"]) $(i).hidden = true;
  document.body.classList.remove("eye"); scrollTo(0, 0);
  if (!quiet) say(title);
}
/* buttons: [[label, value, main?]]; resolves with the value of the one pressed */
function choose(buttons, keep) {
  return new Promise((res) => {
    if (!keep) $("btns").replaceChildren();
    for (const [t, v, main] of buttons) { const b = document.createElement("button"); b.textContent = t; if (main) b.className = "go"; b.dataset.v = String(v); b.onclick = () => { buzz(12); $("btns").replaceChildren(); res(v); }; $("btns").append(b); }
  });
}
/* one big button, also space and enter; resolves at the moment of the press */
function tapped(label) {
  const b = $("tap"); b.textContent = label; b.hidden = false; document.body.classList.add("eye"); let end;
  const p = new Promise((res) => { end = (v) => { b.onpointerdown = null; removeEventListener("keydown", key); b.hidden = true; if (v === "tap") buzz(45); res(v); }; const key = (e) => { if (e.code === "Space" || e.code === "Enter") { e.preventDefault(); end("tap"); } };
    b.onpointerdown = (e) => { e.preventDefault(); end("tap"); }; addEventListener("keydown", key); });
  return { p, cancel: () => end("cancel") };
}
const cv = $("cv");
function canvas(h) { $("view").hidden = false; const w = cv.clientWidth || 360, k = Math.min(2, devicePixelRatio || 1); cv.width = w * k; cv.height = h * k; cv.style.height = h + "px"; const c = cv.getContext("2d"); c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, w, h); return [c, w, h]; }
const dot = (c, x, y, r, col) => { c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
const size = (m, k) => Math.max(0.7, (4.9 - m) * k);
/* gnomonic drawing of the sky as seen when facing 'at': right is right, up is up */
function projector(at, scale, w, h) {
  const [a0, h0] = at, F = S.vec(a0, h0), E = [-Math.sin(a0), Math.cos(a0), 0], U = [-Math.sin(h0) * Math.cos(a0), -Math.sin(h0) * Math.sin(a0), Math.cos(h0)], d = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
  const f = (q) => { const v = S.vec(q[0], q[1]), z = d(v, F); return z < 0.2 ? null : [w / 2 + scale * d(v, E) / z, h / 2 - scale * d(v, U) / z]; };
  f.back = (x, y) => { const e = (x - w / 2) / scale, u = (h / 2 - y) / scale; return S.azalt(F.map((v, i) => v + e * E[i] + u * U[i])); };
  return f;
}
function drawSky(c, w, h, sky, at, scale, o) {
  const pr = projector(at, scale, w, h), col = RED;
  c.fillStyle = "#000"; c.fillRect(0, 0, w, h);
  const curve = (pts) => { c.beginPath(); let on = false; for (const p of pts) { const q = pr(p); if (!q) { on = false; continue; } on ? c.lineTo(...q) : c.moveTo(...q); on = true; } c.stroke(); };
  if (o.grid) {                                                             // heights every 15 degrees, directions every 15 degrees
    c.strokeStyle = GRID; c.lineWidth = 1; const a1 = Math.round(at[0] / D2R / 15) * 15, span = (n, t, f) => Array.from({ length: n + 1 }, (_, i) => f(-t + 2 * t * i / n));
    for (let e = 15; e < 90; e += 15) curve(span(40, 90, (a) => [at[0] + a * D2R, e * D2R]));
    for (let a = a1 - 90; a <= a1 + 90; a += 15) curve(span(14, 42, (e) => [a * D2R, (e + 42) * D2R]));
  }
  if (o.lines) for (const line of o.lines) { c.strokeStyle = MID; c.lineWidth = 1.5; c.beginPath(); let on = false; for (const i of line) { const q = pr(sky[i]); if (!q) { on = false; continue; } on ? c.lineTo(...q) : c.moveTo(...q); on = true; } c.stroke(); }
  sky.forEach((q, i) => { if (q[1] < 0 || (o.limit && cat.stars[i][4] > o.limit)) return; const p = pr(q); if (p && p[0] > -5 && p[0] < w + 5 && p[1] > -5 && p[1] < h + 5) dot(c, p[0], p[1], size(cat.stars[i][4], o.dot || 0.95), o.only && !o.only.includes(i) ? MID : col); });
  if (o.planets) for (const q of o.planets) { const p = pr(q.pos); if (p && q.pos[1] > 0) { dot(c, p[0], p[1], 5, RED); if (!o.natural) { c.fillStyle = RED; c.font = "15px system-ui"; c.fillText(q.name, p[0] + 9, p[1] + 5); } } }
  // the horizon
  c.strokeStyle = LOW; c.lineWidth = 1.5; curve(Array.from({ length: 41 }, (_, i) => [at[0] + (i * 4 - 80) * D2R, 0]));
  if (o.grid) { c.fillStyle = RED; c.font = "600 15px system-ui"; c.textAlign = "center"; ["N", "NE", "E", "SE", "S", "SW", "W", "NW"].forEach((t, i) => { const q = pr([i * 45 * D2R, 0]); if (q && q[1] < h + 14) c.fillText(t, q[0], Math.min(h - 8, q[1] - 6)); }); c.textAlign = "left"; }
  // the brightest stars of the group by name
  if (o.names) { c.fillStyle = RED; c.font = "15px system-ui"; const put = []; for (const i of o.names.filter((i) => cat.names[i]).sort((a, b) => a - b).slice(0, 3)) { const p = pr(sky[i]), t = cat.names[i]; if (!p) continue; const l = c.measureText(t).width, x = p[0] + 10 + l > w - 6 ? p[0] - 10 - l : p[0] + 10, y = p[1] + 5; if (put.some((q) => Math.abs(q[1] - y) < 18 && Math.abs(q[0] - x) < 90)) continue; put.push([x, y]); c.strokeStyle = "#000"; c.lineWidth = 5; c.strokeText(t, x, y); c.fillText(t, x, y); } }
  return pr;
}
// practice: what the eye sees, along the tube and in the eyepiece
const DSO = [["the Orion Nebula, M42", 83.822, -5.391], ["the Hercules Cluster, M13", 250.4217, 36.46], ["Bode's Galaxy, M81", 148.888, 69.065], ["the Whirlpool Galaxy, M51", 202.4696, 47.1953]];
const hash = (a, b) => { const x = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return x - Math.floor(x); };
function eyepiece(c, w, h) {
  const at = mount.pointing(), jd = S.jdFromMs(mount.ms), rr = Math.min(w, h) / 2 - 8, k = rr / R, sl = Math.sin(site.lat), cl = Math.cos(site.lat);
  c.fillStyle = "#000"; c.fillRect(0, 0, w, h); c.save(); c.beginPath(); c.arc(w / 2, h / 2, rr, 0, 7); c.clip(); c.fillStyle = "#0c0000"; c.fillRect(0, 0, w, h);
  const put = (q, r, col) => { const x = S.wrap(q[0] - at[0]) * Math.cos(q[1]) * k, y = (q[1] - at[1]) * k; if (Math.hypot(x, y) < rr + 60) dot(c, w / 2 + x, h / 2 - y, r, col); return [x, y]; };
  // invented faint stars, fixed on the sky, so that movement can be seen
  const alt = at[1], dec = Math.asin(sl * Math.sin(alt) + cl * Math.cos(alt) * Math.cos(at[0])), ha = Math.atan2(-Math.cos(alt) * Math.sin(at[0]), Math.sin(alt) * cl - Math.cos(alt) * Math.cos(at[0]) * sl), ra = S.lst(jd, site.lon) - ha, st = 0.1 * D2R, cd = Math.max(0.05, Math.cos(dec)), n = Math.round(S.TAU * cd / st);
  const j0 = Math.floor(dec / st), i0 = Math.floor(S.mod(ra, S.TAU) / S.TAU * n);
  if (Math.abs(dec) < 85 * D2R) for (let j = j0 - 2; j <= j0 + 2; j++) { const m = Math.round(S.TAU * Math.max(0.05, Math.cos((j + 0.5) * st)) / st), ic = Math.floor(S.mod(ra, S.TAU) / S.TAU * m); for (let i = ic - 2; i <= ic + 2; i++) { const a = hash(i, j), b = hash(j, i + 7); put(S.horizontal((i + a) / m * S.TAU, (j + b) * st, jd, site), 0.7 + 1.1 * hash(i + 3, j + 5), red(.62)); } }
  for (const [, r, d] of DSO) { const a = S.apparent(r * D2R, d * D2R, jd, 0, 0), q = S.horizontal(a[0], a[1], jd, site), x = S.wrap(q[0] - at[0]) * Math.cos(q[1]) * k, y = (q[1] - at[1]) * k; if (Math.hypot(x, y) < 2 * rr) { const gr = c.createRadialGradient(w / 2 + x, h / 2 - y, 0, w / 2 + x, h / 2 - y, 0.5 * rr); gr.addColorStop(0, red(.8)); gr.addColorStop(1, red(0)); c.fillStyle = gr; c.fillRect(0, 0, w, h); } }
  S.skyNow(cat, mount.ms, site).forEach((q, i) => { if (S.separation(q, at) < 3 * R) { const s = size(cat.stars[i][4], 2.2); put(q, s * 2.2, red(.24)); put(q, s, RED); } });
  c.restore(); c.strokeStyle = LOW; c.lineWidth = 2; c.beginPath(); c.arc(w / 2, h / 2, rr, 0, 7); c.stroke();
}
function frame() { if (drawer) drawer(); requestAnimationFrame(frame); }
const lookEyepiece = () => { if (mount.real) { drawer = null; $("view").hidden = true; return; } $("cap").textContent = "Practice: the view in the left eyepiece. The faint stars are invented."; drawer = () => eyepiece(...canvas(Math.min(300, innerHeight * 0.25))); };
function starList(ids, f, stars) {
  $("stars").replaceChildren(...ids.map((i, k) => { const li = document.createElement("li"), a = document.createElement("span"), b = document.createElement("span"); a.textContent = starName(i)[0].toUpperCase() + starName(i).slice(1); const r = f.res[f.res.length - ids.length + k]; b.textContent = r ? "fits to " + Math.round(Math.hypot(r[0], r[1]) / AS) + '"' : ""; li.append(a, b); return li; }));
  const e = S.expected(f); $("acc").hidden = false; $("an").textContent = e.p95 < 9.95 ? e.p95.toFixed(e.p95 < 1 ? 2 : 1) + "′" : "not yet"; $("an").className = e.p95 < 9.95 ? "" : "word"; $("at").textContent = e.p95 < 9.95 ? "19 of 20 go-tos should land this close to the center. The low-power field is 8.8′ from center to edge." : "One star fixes the direction only near itself. The next ones fix the whole sky.";
  $("ab").style.width = Math.max(4, Math.min(100, 100 * Math.log(20 / Math.min(20, e.p95)) / Math.log(20 / 0.4))) + "%"; return e;
}

// ------------------------------------------------------------------------------------------------ moving
async function settled(limit) { const t0 = Date.now(); for (;;) { const s = await mount.status(); if (!s.moving) return s; if (Date.now() - t0 > (limit || 240) * 1000) throw new Error("The telescope did not get there."); await sleep(120); } }
async function goto(i, f) { const s = await mount.status(); S.skyNow(cat, s.ms, site); await setModel(f.p); await mount.track(...cat._app[i]); return settled(); }
async function moveTo(x, y, rate) { await mount.offset(x, y, rate); return settled(); }
/* the arrows: hold to move */
function pad() {
  const b = $("pad"); b.hidden = false; document.body.classList.add("eye");
  for (const e of b.querySelectorAll("button")) {
    const [dx, dy] = e.dataset.d.split(",").map(Number); let on = false;
    e.onpointerdown = async (ev) => { ev.preventDefault(); on = true; try { e.setPointerCapture(ev.pointerId); } catch (x) { /* a script's press */ } const s = await mount.status(); if (on) await mount.offset(s.x + dx * 60 * AM, s.y + dy * 60 * AM, 3 * AM); };
    e.onpointerup = e.onpointercancel = async () => { on = false; await mount.stop(); };
  }
}

// ------------------------------------------------------------------------------------------------ steps
/* the star groups that are up, as small drawings; the tube's altitude puts the likely ones first */
async function askGroup(st, sky, planets, prior) {
  step(1);
  show("Which group of stars is the tube pointing at?", "Stand behind the telescope and look along the tube with your own eyes. Being a few degrees off is fine. The groups at the tube's height come first.");
  const alt = st.ee + prior.mean[1], gs = S.groupsUp(cat, sky, alt), L = $("list"); L.hidden = false; L.replaceChildren();
  return new Promise((res) => {
    for (const g of gs) {
      const b = document.createElement("button"), c = document.createElement("canvas"); const t = document.createElement("span"); t.textContent = g.name; b.append(c, t); b.dataset.g = g.i; b.onclick = () => { L.hidden = true; res(g); }; L.append(b);
      c.width = 280; c.height = 190; const x = c.getContext("2d"), r = Math.max(6 * D2R, ...g.ids.map((i) => S.separation(sky[i], g.centre))); drawSky(x, 280, 190, sky, g.centre, 85 / Math.tan(r), { lines: cat.groups[g.i][1], only: g.ids, limit: 4.3, dot: 1.9 });
    }
    const push = document.createElement("button"); push.className = "none"; push.textContent = "None of these: I will point it at another group"; push.onclick = () => res(null); L.append(push);
  });
}
/* where in the group: the height is known from the encoder, so it is a tap along a line */
async function askSpot(g, sky, planets, alt) {
  show("Tap where the tube points", "This is how " + g.name.replace(/^The /, "the ") + (/, /.test(g.name) ? "," : "") + " stands in the sky now. The dashed line is the tube's height, which the telescope already knows.");
  return new Promise((res) => {
    const ro = Math.max(12 * D2R, ...g.ids.map((i) => S.separation(sky[i], g.centre))) + 5 * D2R; let mark = null, pr = null; trace.pr = null; const at = [g.centre[0], (g.centre[1] * 2 + alt) / 3];
    $("cap").textContent = "Up is up, right is right.";
    drawer = () => { const [c, w, h] = canvas(Math.min(400, innerHeight * 0.39)); pr = drawSky(c, w, h, sky, at, Math.min(w, h) / 2 / Math.tan(Math.min(ro, 50 * D2R)), { lines: cat.groups[g.i][1], only: g.ids, planets, grid: true, names: g.ids }); trace.pr = pr;
      c.setLineDash([6, 6]); c.lineWidth = 2; c.strokeStyle = RED; c.beginPath(); let on = false; for (let a = -60; a <= 60; a += 2) { const q = pr([at[0] + a * D2R, alt]); if (!q) continue; on ? c.lineTo(...q) : c.moveTo(...q); on = true; } c.stroke(); c.setLineDash([]);
      if (mark) { const q = pr(mark); c.strokeStyle = RED; c.lineWidth = 3; c.beginPath(); c.arc(q[0], q[1], 14, 0, 7); c.stroke(); } };
    const done = (v) => { cv.onpointerdown = null; drawer = null; res(v); };
    cv.onpointerdown = (e) => { if (!pr) return; const b = cv.getBoundingClientRect(); mark = [pr.back(e.clientX - b.left, e.clientY - b.top)[0], alt]; choose([["That is the place", 1, true], ["Another group", 0]]).then((v) => done(v ? mark : null)); };
    choose([["Another group", 0]]).then(() => done(null));
  });
}
/* sweep the strip for the lead star; returns the offset at which it was seen, or null */
async function sweep(f, lead, wide) {
  const n = starName(lead.i); step(2); show("Going to " + n, "Fit the 40 mm eyepieces and look into the left one. Keep the phone in your hand.");
  lookEyepiece(); let s = await goto(lead.i, f); const plan = S.sweepPlan(f, [s.ea, s.ee], FIELD, wide);
  let dir = 1, first = true;
  for (const row of plan.rows) {
    if (first) show("Tap when a brilliant star crosses", `The telescope is not exactly on ${n} yet. It sweeps from left to right and back. ${n} will flash through, far brighter than anything else. If it shows a disc it is a planet: let it pass.`);
    await mount.offset(-dir * plan.half, row, 1.5 * D2R); const t = tapped("I see it"); let hit = null; t.p.then((v) => { hit = v; });
    if (first) await sleep(1200); await settled(); if (hit !== "tap") { hit = null; await mount.offset(dir * plan.half, row, plan.rate); }
    const end = (async () => { while (!hit) { const q = await mount.status(); if (!q.moving) { t.cancel(); break; } await sleep(80); } })();
    const v = await t.p; s = await mount.status(); await mount.stop(); await end.catch(() => {}); first = false;
    if (v === "tap") {
      await moveTo(s.x - dir * REACTION * plan.rate, s.y, 0.3 * D2R);
      const r = await inView(n, "Hunt with the arrows if it is just outside.", "Not there: sweep on"); if (r) return r;
      await moveTo(s.x, row, 1 * D2R);                                         // a false alarm: finish this row, then the others
      const t2 = tapped("I see it"); let done = false; await mount.offset(dir * plan.half, row, plan.rate); (async () => { while (!done) { const q = await mount.status(); if (!q.moving) { t2.cancel(); break; } await sleep(80); } })();
      const w = await t2.p; done = true; if (w === "tap") { s = await mount.status(); await moveTo(s.x - dir * REACTION * plan.rate, s.y, 0.3 * D2R); const r2 = await inView(n, "", "Not there"); if (r2) return r2; }
    }
    dir = -dir;
  }
  return null;
}
async function inView(n, more, no) {
  show("Is " + n + " in view?", "Bring it roughly to the middle with the arrows; it does not have to be exact. " + (more || "")); pad();
  const v = await choose([["Yes, it is in view", 1, true], [no || "I do not see it", 0]]); $("pad").hidden = true; await mount.stop(); return v ? mount.status() : null;
}
/* the exact centre, without a crosshair: the star is carried out over the four edges */
async function centreStar(n, s) {
  for (;;) {
    show("Tap when " + n + " vanishes", "The telescope now carries it slowly over the edge, four times: left, right, top, bottom. Tap the moment it goes. Your reaction time cancels out.");
    const e = {}, x0 = s.x, y0 = s.y; let bad = false, cx = x0;
    // the tube moves right: the star leaves on the left
    for (const [k, dx, dy, w] of [["right", 1, 0, "left"], ["left", -1, 0, "right"], ["up", 0, 1, "bottom"], ["down", 0, -1, "top"]]) {
      const bx = dy ? cx : x0, near = 0.4 * R;                       // start each run well inside: the second edge is where the first one says
      const px = k === "left" ? e.right - 0.72 * FIELD : bx + dx * near, py = k === "down" ? e.up - 0.8 * FIELD : y0 + dy * near; await moveTo(px, py, 4 * AM);
      say(w); const t = tapped("Gone (" + w + " edge)"); await mount.offset(px + dx * 1.7 * R, py + dy * 1.7 * R, CREEP);
      let over = false; (async () => { while (!over) { const q = await mount.status(); if (!q.moving) { t.cancel(); break; } await sleep(100); } })();
      const v = await t.p; const q = await mount.status(); over = true; await mount.stop(); if (v !== "tap") { bad = true; break; }
      e[k] = dx ? q.x : q.y; if (k === "left") cx = (e.left + e.right) / 2;
    }
    const c = bad ? { ok: false } : S.centre(e, FIELD, y0); (trace.edges = trace.edges || []).push([n, bad, x0 / AM, y0 / AM, e.left / AM, e.right / AM, e.up / AM, e.down / AM].map((v) => typeof v === "number" ? +v.toFixed(2) : v));
    if (c.ok) { const q = await moveTo(c.x, c.y, 4 * AM); return { s: { ...q, cx: c.x, cy: c.y }, sigma: SIG }; }
    await moveTo(x0, y0, 4 * AM);
    show("Those four taps do not make a circle", "One came too early or too late. Try again, or put the star in the middle by eye, which is about three times less exact.");
    if (await choose([["Try again", 1, true], ["Center it by eye", 0]])) {       // from the same place it would fail the same way: nearer the middle first
      const q = await inView(n, "The nearer to the middle, the surer the four taps.", "I have lost it"); if (q) { s = q; continue; }
    }
    show("Put " + n + " in the exact middle", "Use the arrows."); pad(); await choose([["It is in the middle", 1, true]]); $("pad").hidden = true; await mount.stop(); return { s: await mount.status(), sigma: SIG_EYE };
  }
}
/* one observation: the encoder readings with the star in the centre.  The tube is seldom exactly there (s.x, s.y say where it is), so the
 * small remaining step to the centre found, s.cx, s.cy, is added from the model in use, which is exact over a few arcminutes */
function observe(i, s, sigma) {
  const q = S.skyNow(cat, s.ms, site)[i], o = { ea: s.ea, ee: s.ee, ms: s.ms, az: q[0], alt: q[1], sigma };
  if (s.cx !== undefined && using) { const at = (x, y) => S.toEncoders(using, q[0] + x / Math.cos(q[1]), q[1] + y), a = at(s.cx, s.cy), b = at(s.x, s.y); o.ea += S.wrap(a[0] - b[0]); o.ee += a[1] - b[1]; }
  return o;
}
let using = null;                                                          // the model the telescope has now
const setModel = async (p) => { using = p.slice(); await mount.model(p); };

/* centre a star we have a name for, and add it */
async function addStar(i, f, obs, ids, prior, s) {
  const c = await centreStar(starName(i), s), o = observe(i, c.s, c.sigma);
  if (obs.length && S.surprise(f, o) > 14) {
    show("That does not fit the other stars", "Was this really the brightest star in the view, and did the telescope stay where it was?");
    if (await choose([["Leave this star out", 0, true], ["I am sure: use it", 1]]) === 0) return f;
  }
  obs.push(o); ids.push(i); return S.solve(obs, prior);
}
/* the first star is only trusted when a second one, in the same model, turns up in the eyepiece */
async function firstStars(prior) {
  for (let wide = false; ;) {
    let st = await mount.status(), sky = S.skyNow(cat, st.ms, site), planets = S.planetsNow(st.ms, site), sun = S.sunPosition(S.jdFromMs(st.ms), site), g = null;
    if (!mount.real) await pushTube(sky, planets);
    st = await mount.status(); const alt = st.ee + prior.mean[1];
    for (;;) { g = await askGroup(st, sky, planets, prior); if (!g) break; const a = await askSpot(g, sky, planets, alt); if (a) { g.az = a[0]; break; } }
    if (!g) { if (mount.real) { show("Point the tube at a group you know", "Push it by hand, or use the handset. The telescope follows on its encoders."); await choose([["Done", 1, true]]); } continue; }
    let f = S.fromSight([st.ea, st.ee], g.az, prior); const lead = S.leadStar(cat, sky, g, sun, planets);
    if (!lead) { show("No bright star near that group just now", "Choose a group higher up, away from the horizon and the zenith."); await choose([["Choose again", 1, true]]); continue; }
    let s = await sweep(f, lead, wide);
    if (!s) { wide = true; show(starName(lead.i) + " did not come by", "Most often the group was a different one, or the tube pointed further off than it seemed. The next sweep is wider."); await choose([["Look along the tube again", 1, true]]); continue; }
    // where it was seen already says which way the telescope faces; use that, so that it is followed at the right rate
    const cand = S.identify(cat, [{ ea: s.ea, ee: s.ee, ms: s.ms }], site, prior, { ia: f.p[0], sigma: S.D2R * 3 / Math.cos(st.ee) }).filter((c) => c.prob > 1e-3).slice(0, 4);
    trace.candidates = cand.map((c) => [starName(c.ids[0]), c.prob]);
    if (!cand.length) { show("No star fits there", "Let us look along the tube again."); await choose([["Continue", 1, true]]); continue; }
    let i = cand[0].ids[0], rough = observe(i, s, 180 * AS); f = S.fit([rough], prior); await goto(i, f); s = await mount.status();
    const c = await centreStar("the star", s), raw = c.s;
    for (const h of cand) {
      i = h.ids[0]; const obs = [observe(i, raw, c.sigma)], ids = [i]; f = S.fit(obs, prior); sky = S.skyNow(cat, (await mount.status()).ms, site);
      const nx = S.nextStar(cat, sky, f, ids, { sun, enc: [raw.ea, raw.ee], sigma: SIG, fieldRadius: R, group: g.ids }); if (!nx) continue;
      show("Checking: if that was " + starName(i) + ", then " + starName(nx.i) + " is next", "The telescope goes there now."); starList(ids, f); s = await goto(nx.i, f);
      const v = await inView(starName(nx.i), "It is far brighter than anything else in the view."); if (!v) continue;
      f = await addStar(nx.i, f, obs, ids, prior, v); if (obs.length > 1) return { f, obs, ids };
    }
    show("The second star did not appear", "So the first one had the wrong name. Let us look along the tube again. If this keeps happening, check the telescope's date, time and place."); await choose([["Continue", 1, true]]);
  }
}
async function moreStars(o, prior) {
  const skip = []; step(3);
  for (;;) {
    const e = starList(o.ids, o.f), st = await mount.status(), sky = S.skyNow(cat, st.ms, site), sun = S.sunPosition(S.jdFromMs(st.ms), site);
    const nx = o.ids.length < MAXSTARS && S.nextStar(cat, sky, o.f, o.ids.concat(skip), { sun, enc: [st.ea, st.ee], sigma: SIG, fieldRadius: R });
    await setModel(o.f.p); await store(o.f);
    if (!nx) return; const enough = e.p95 < GOOD || nx.p95 > 0.93 * e.p95;
    if (o.ids.length >= 3) {
      show(enough ? "Aligned" : "Good. One more star makes it better", enough ? `${o.ids.length} stars. Another would bring the figure from ${e.p95.toFixed(2)}′ to about ${nx.p95.toFixed(2)}′.` : `${starName(nx.i)} would bring the figure from ${e.p95.toFixed(1)}′ to about ${nx.p95.toFixed(1)}′.`);
      if (!await choose(enough ? [["Finish", 0, true], ["One more star", 1]] : [["One more star", 1, true], ["Finish here", 0]])) return;
    }
    show("Next: " + starName(nx.i), "The telescope goes there now."); lookEyepiece(); await goto(nx.i, o.f);
    const v = await inView(starName(nx.i)); if (!v) { skip.push(nx.i); continue; }
    o.f = await addStar(nx.i, o.f, o.obs, o.ids, prior, v); if (!o.ids.includes(nx.i)) skip.push(nx.i);
  }
}
// the telescope keeps at most 6000 characters: ten digits are plenty, and the instrument's own terms are part of the fit
const store = (f) => mount.save(JSON.stringify({ v: 1, fit: { p: f.p, cov: f.cov, extra: f.extra || 0 } }, (k, v) => (typeof v === "number" ? +v.toPrecision(10) : v)));
async function recall() { try { const t = await mount.load(), r = t ? JSON.parse(t) : null; if (!r || r.v !== 1 || r.fit.p.length !== 14 || r.fit.cov.length !== 14) return null; r.unit = S.learn(r.fit); return r; } catch (e) { return null; } }
/* the telescope has not been moved: one star proves it, and sharpens the model */
async function checkOnly(rec) {
  const prior = S.carryOn({ p: rec.fit.p, cov: rec.fit.cov }), f = { p: rec.fit.p, cov: rec.fit.cov, extra: rec.fit.extra || 0, res: [] }, st = await mount.status(), sky = S.skyNow(cat, st.ms, site), sun = S.sunPosition(S.jdFromMs(st.ms), site);
  const nx = S.nextStar(cat, sky, f, [], { sun, enc: [st.ea, st.ee], sigma: SIG, fieldRadius: R }); if (!nx) return null;
  show("Checking on " + starName(nx.i), "If the telescope has not been moved, it will be in the eyepiece."); lookEyepiece(); await goto(nx.i, f);
  const v = await inView(starName(nx.i)); if (!v) return null;
  const obs = [], ids = [], g = await addStar(nx.i, { ...f, cov: S.fit([], prior).cov }, obs, ids, prior, v); return obs.length ? { f: g, obs, ids, prior } : null;
}

// ------------------------------------------------------------------------------------------------ practice
async function pushTube(sky, planets) {
  step(1);
  show("Point the tube at stars you recognize", "Practice: this is the sky as you look along the tube, drawn in red. Drag it to push the tube. The ring is where the tube points, as well as an eye can judge it.");
  $("cap").textContent = "Practice: the sky over your telescope now."; const at = mount.pointing(); let a = [at[0], at[1]], p0 = null;
  drawer = () => { const [c, w, h] = canvas(Math.min(380, innerHeight * 0.46)); const k = Math.min(w, h) / 2 / Math.tan(30 * D2R); drawSky(c, w, h, sky, a, k, { natural: true, planets, grid: true }); c.strokeStyle = red(.4); c.lineWidth = 10; c.beginPath(); c.arc(w / 2, h / 2, k * Math.tan(4 * D2R), 0, 7); c.stroke(); };
  cv.onpointerdown = (e) => { p0 = [e.clientX, e.clientY, a[0], a[1]]; cv.setPointerCapture(e.pointerId); };
  cv.onpointermove = (e) => { if (!p0) return; const k = 1 / (cv.clientHeight * 0.87); a = [S.mod(p0[2] - (e.clientX - p0[0]) * k / Math.max(0.3, Math.cos(p0[3])), S.TAU), Math.max(12 * D2R, Math.min(72 * D2R, p0[3] + (e.clientY - p0[1]) * k))]; };
  cv.onpointerup = () => { p0 = null; }; trace.aim = (az, alt) => { a = [az, alt]; };
  await choose([["I know these stars", 1, true]]); cv.onpointerdown = cv.onpointermove = cv.onpointerup = null; drawer = null;
  const w = () => (Math.random() + Math.random() - 1) * 3 * D2R; mount.push(a[0] + w() / Math.cos(a[1]), a[1] + w());           // the eye is not a finder
}
async function tryGoto(o) {
  step(4);
  for (;;) {
    const st = await mount.status(), jd = S.jdFromMs(st.ms), up = DSO.map((d) => { const a = S.apparent(d[1] * D2R, d[2] * D2R, jd, 0, 0); return { n: d[0], a, q: S.horizontal(a[0], a[1], jd, site) }; }).filter((d) => d.q[1] > 15 * D2R && d.q[1] < 80 * D2R);
    show("Aligned with " + o.ids.length + (o.ids.length === 1 ? " star" : " stars"), "Every go-to now uses this, from the handset, this page or a planetarium app." + (mount.real ? "" : " Try one:")); starList(o.ids, o.f);
    const v = await choose([...(mount.real ? [] : up.map((d, i) => [d.n[0].toUpperCase() + d.n.slice(1), i, true])), ["Sharpen with another star", "more"], ...(mount.real ? [["Close", "end"]] : [["Next night, moved telescope", "move"]])]);
    if (v === "more" || v === "move" || v === "end") return v;
    show("Going to " + up[v].n, ""); lookEyepiece(); await setModel(o.f.p); await mount.track(...up[v].a); await settled();
    const e = S.separation(mount.pointing(), S.horizontal(...up[v].a, S.jdFromMs(mount.ms), site)) / AM; trace.landed = e;
    show("It landed " + e.toFixed(2) + "′ from the center", "The eyepiece shows 8.8′ from the center to the edge."); await choose([["Good", 1, true]]);
  }
}
async function askSite(practice, st) {
  show(practice ? "Where are you?" : "Check the place", "To a tenth of a degree is enough; the alignment takes out the rest."); $("form").hidden = false;
  const s = st && st.site, a = s ? s.lat / D2R : 40, b = s ? s.lon / D2R : -105;
  $("form").innerHTML = '<div class="row"><label>Latitude, south is minus<input id="lat" inputmode="text"></label><label>Longitude, west is minus<input id="lon" inputmode="text"></label></div>'; $("lat").value = a.toFixed(1); $("lon").value = b.toFixed(1);
  for (;;) { await choose([["Start", 1, true]]); const x = parseFloat($("lat").value), y = parseFloat($("lon").value); if (Math.abs(x) <= 89 && Math.abs(y) <= 180) { $("form").hidden = true; return { lat: x * D2R, lon: y * D2R, pressure: (s && s.pressure) || 1010, temp: s && s.temp !== undefined ? s.temp : 10 }; } $("tx").textContent = "Latitude runs from -89 to 89, longitude from -180 to 180."; }
}
/* the Stop button.  The telescope is told first; then nothing that was going on may move it again: every later call of it fails */
let halted = false;
async function halt() {
  const m = mount, late = () => Promise.reject(new Error("stopped")); halted = true; $("stop").hidden = true; let ok = true;
  try { const p = m.halt(); for (const k of ["status", "model", "track", "offset", "stop", "save"]) m[k] = late; await p; } catch (e) { ok = false; }
  drawer = null; cv.onpointerdown = null; show(ok ? "Stopped" : "The telescope did not answer", ok ? "Nothing moves now." : "Use the power switch on the telescope if it is still moving.");
  if (!ok) { await choose([["Try to stop again", 1, true]]); return halt(); }
  await choose([["Start again", 1, true]]); location.reload();
}
/* the telescope has switched its motors off because an axis did not follow */
async function blocked(told) {
  drawer = null; $("stop").hidden = true;
  for (let why = "";;) {
    show("The motors switched themselves off", why + (/clamp|lock/.test(told || "") ? "A clamp of the front cage or a latch of the tube is open, or the red lock is pushed in. Close every clamp and both red tube latches, and pull the red lock right out. If a clamp is open, do not lift the cage off unless the red lock is in. Then switch the motors on again. Nothing moves until the next go-to." : "Something was in the telescope's way, or the tube was pushed while it was moving. Look at the telescope and clear the way. Then switch the motors on again. Nothing moves until the next go-to."));
    await choose([[/clamp|lock/.test(told || "") ? "All closed: motors on" : "The way is clear: motors on", 1, true]]);
    try { await mount.resume(); show("The motors are on", "The alignment is kept."); await choose([["Continue", 1, true]]); location.reload(); return; } catch (e) { why = "They did not come on: " + e.message + ". "; }
  }
}
/* the telescope's own login, the same as for its other pages.  Stop works without it */
async function login() {
  trace.login = true; drawer = null; cv.onpointerdown = null; $("stop").hidden = false; $("stop").onclick = halt;
  show("Log in to the telescope first", "Open the telescope's own page and log in with its web password. Then come back to this page.");
  if (await choose([["Open the telescope's page", 1, true], ["I have logged in", 0]])) location.href = "/"; else location.reload();
}
/* the opening picture: Orion on a January evening */
function opening() {
  const at = { lat: 40 * D2R, lon: -105 * D2R, pressure: 830, temp: 0 }, sky = S.skyNow(cat, Date.UTC(2026, 0, 16, 5, 0), at), i = cat.groups.findIndex((g) => g[0] === "Orion"), ids = [...new Set(cat.groups[i][1].flat())], m = S.groupCentre(cat.groups[i], sky);
  drawer = () => { const [c, w, h] = canvas(Math.min(380, innerHeight * 0.42)), k = h / 2 / Math.tan(15 * D2R), pr = drawSky(c, w, h, sky, m, k, { grid: true, lines: cat.groups[i][1], only: ids, names: ids, dot: 1.5 });
    const q = pr(sky[ids.find((j) => cat.names[j] === "Alnilam")]); c.strokeStyle = RED; c.lineWidth = 2; c.beginPath(); c.arc(q[0], q[1], h * 0.19, 0, 7); c.stroke(); for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { c.beginPath(); c.moveTo(q[0] + x * h * 0.165, q[1] + y * h * 0.165); c.lineTo(q[0] + x * h * 0.235, q[1] + y * h * 0.235); c.stroke(); } };
}
async function main() {
  let st = null;
  if (/^http/.test(location.protocol) && !/claude|localhost|127\.0\.0\.1/.test(location.hostname)) { const m = new HttpMount(); try { st = await m.status(); mount = m; } catch (e) { if (e.told || e.login) { mount = m; throw e; } mount = null; } }
  if (!mount) {
    opening(); show("Find out exactly where the telescope points", "You say which group of stars it is looking at; the telescope does the rest. No telescope is connected, so this is practice with a simulated one.", true);
    const q = await choose([["Practice", 1, true], ["Practice without the voice", 0]]); talk(!!q); site = await askSite(true); drawer = null; $("view").hidden = true;
    let ms = Date.now(); for (let k = 0; k < 96 && S.sunPosition(S.jdFromMs(ms), site)[1] > -14 * D2R; k++) ms += 9e5;       // tonight, once it is dark
    mount = new SimMount(site, ms); if (trace.speed) mount.speed = trace.speed;
  } else site = await askSite(false, st);
  $("stop").hidden = false; $("stop").onclick = halt; trace.mount = mount; $("where").textContent = mount.real ? "Telescope connected" : "Practice telescope";
  for (;;) {
    const rec = await recall(); let o = null, prior = S.priorFor(rec && rec.unit);
    if (rec && !trace.moved) { show("Has the telescope been moved since last time?", "If it stands exactly where it stood, one star is enough."); if (!await choose([["No, it has not moved", 0, true], ["Yes, or I am not sure", 1]])) { const c = await checkOnly(rec); if (c) { o = c; prior = c.prior; } else { show("It has moved after all", "Then we start with the sky."); await choose([["Continue", 1, true]]); } } }
    trace.moved = false; if (!o) { o = await firstStars(prior); await moreStars(o, prior); } else { await setModel(o.f.p); await store(o.f); }
    for (;;) { trace.result = { stars: o.ids.map(starName), p95: S.expected(o.f).p95 }; const v = await tryGoto(o); if (v === "more") { await moreStars(o, prior); continue; } if (v === "end") { show("Done", "You can put the phone away."); drawer = null; return; } mount.place(); mount.ms += 864e5; trace.moved = true; $("stars").replaceChildren(); $("acc").hidden = true; break; }
  }
}
window.starAlignTest = trace;                                              // tests/test_page.html drives the page through this
frame(); main().catch((e) => { if (halted) return; if (e.login) return login(); if (e.told && /motors are off/.test(e.message)) { trace.blocked = true; return blocked(e.message); } drawer = null; show("Something went wrong", String(e.message || e) + " Reload the page to start again."); trace.error = String(e.stack || e); });
}
