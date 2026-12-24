// The cockpit of RallyBench (models, textures and light CC BY 4.0, @matthewabides) as a picture over the world: the cabin was worked out beforehand (tools/cockpit/), driver, wheel and levers are painted live by a thread of their own (worker.js, native/cabin.c).
// Why not together with the world: the world rushes past and can be coarse, the cabin stands still in the picture and has to be sharp. So it gets every pixel of the window and smooth edges, and still costs a weak computer next to nothing.
import { bytes, text, unzip, unpack } from '../core/pack.js';
import { cubeOf, LOOKS, TOP } from '../core/film.js';
import { clamp, ease } from '../core/math.js';
import { quick } from '../soft/crew.js';
import { rgba, canDecode } from './decode.js';
import { DriverBody, Helmet } from './body.js';
const DEG = Math.PI / 180, N = 48, unit = (a) => { const l = Math.hypot(...a); return a.map((x) => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const turn = ([x, y, z], a, p) => { const S = Math.sin(a), c = Math.cos(a), t = 1 - c, r = [t * x * x + c, t * x * y - S * z, t * x * z + S * y, t * x * y + S * z, t * y * y + c, t * y * z - S * x, t * x * z - S * y, t * y * z + S * x, t * z * z + c]; return [0, 1, 2].flatMap((i) => [r[i * 3], r[i * 3 + 1], r[i * 3 + 2], p[i] - r[i * 3] * p[0] - r[i * 3 + 1] * p[1] - r[i * 3 + 2] * p[2]]); };
/** How much one sees: half the picture as tangents, wide and high, for a window of 16 : 9; and the least width for windows that are higher. */
const LENS = { side: { w: .6494, h: .3653, least: .585, top: .56 }, seat: { w: .78, h: .439, least: .70, top: .65 } };
/** Where the eyes of the driver are in the space of the cabin, and how far ahead the bonnet begins. */
export const WHEEL = [-.365, .15, .868];
const FACE = [264, 134], ZOOM = 1.03; // the picture is a little larger than the window, so that it can give way

export class Cockpit {
  constructor() { this.ok = false; this.dead = false; this.busy = 0; this.shown = false; /* is it on the screen, */ this.up = ''; /* from which seat, */ this.want = ''; /* from which one it should be, */ this.have = []; /* which ones are at hand */ this.loading = ''; this.keep = (navigator.deviceMemory ?? 4) > 2 ? 2 : 1; this.held = null; this.when = (f) => f(); /* calls f as soon as the picture of the world that is being made now can be seen */ this.onhide = null; this.ms = 8; this.shift = [0, 0]; this.state = new Float32Array(560); this.count = 0; this.helmet = new Helmet(); this.t = 0; }
  /** Gets everything ready in the background, this seat first. */
  async start(first = 'side') {
    if (this.starting) return this.starting; return (this.starting = (async () => { try {
      if (typeof Worker !== 'function' || typeof WebAssembly !== 'object') throw new Error('no threads'); const [pack, wasm] = await Promise.all([unpack(await bytes('cockpit.bin')), unzip(await bytes(quick() ? 'cabin.bin' : 'cabin-old.bin'))]), M = this.meta = pack.meta; this.body = new DriverBody(M.body); this.film = await bytes('film.bin');
      const u = URL.createObjectURL(new Blob([text('cabinworker')], { type: 'text/javascript' })), w = this.worker = new Worker(u); await new Promise((ok, no) => { const late = setTimeout(() => no(new Error('silent')), 12000); w.onerror = (e) => no(new Error(e.message ?? 'worker')); w.onmessage = ({ data: m }) => { clearTimeout(late); if (m.ready) ok(); else no(new Error(m.bad)); }; w.postMessage({ k: 'wasm', wasm }, [wasm.buffer]); }); URL.revokeObjectURL(u); w.onerror = (e) => this.fail(e.message); w.onmessage = ({ data: m }) => this.heard(m);
      const s16 = (a) => new Int16Array(a.buffer, a.byteOffset, a.byteLength / 2); w.postMessage({ k: 'mesh', vb: new Uint16Array(pack.vb.buffer), ib: pack.ib, shapes: s16(pack.shapes), grip: s16(pack.grip), morph: M.morph, angles: M.angles.length, gloves: M.gloves, draws: new Int32Array(M.draws.flatMap((d) => [d.turn, d.tag, d.seat, d.first, d.count, d.from, d.to, d.side, d.both])), numbers: new Float32Array([...M.lo, ...M.size, M.scale, ...M.angles, ...M.screen.flat(), ...M.leds.flat()]) });
      const [c, l] = await Promise.all([bytes('cockpit.webp'), bytes('cockpit-light.webp')]); if (canDecodeThere()) w.postMessage({ k: 'skin', c, l }); else w.postMessage({ k: 'skin', raw: [await rgba(c), await rgba(l)] });
      const cv = this.canvas = document.createElement('canvas'); cv.id = 'cabin'; cv.hidden = true; (document.getElementById('focus') ?? document.getElementById('view')).after(cv); this.page = cv.getContext('2d'); this.face = Object.assign(document.createElement('canvas'), { width: FACE[0], height: FACE[1] }).getContext('2d', { willReadFrequently: true }); this.look(LOOKS.seat); this.ok = true; this.load(first);
    } catch (e) { console.warn('cockpit:', e?.message ?? e); this.fail(String(e?.message ?? e)); } return this.ok; })());
  }
  fail(why) { if (this.dead) return; this.dead = true; this.ok = false; this.why = why; this.hide(); if (this.canvas) this.canvas.hidden = true; this.worker?.terminate(); console.warn('cockpit', why); }
  /** Which film is in the camera. */
  look(l) { const key = JSON.stringify(l); if (key === this.lookKey) return; this.lookKey = key; const t = new Uint32Array(cubeOf(this.film, l, N).buffer); this.worker.postMessage({ k: 'table', t, n: N, top: TOP }, [t.buffer]); }
  heard(m) {
    if (m.bad) { this.fail(m.bad); return; } if (m.has) { this.have = m.has; this.loading = ''; const q = this.keep > 1 && ['side', 'seat'].find((n) => !this.have.includes(n)); if (q) this.load(q); return; } if (m.hide) { this.mask = m; this.newMask = true; return; } this.busy--; if (m.ms) this.ms += (m.ms - this.ms) * .1; if (m.back) this.back = m.back; if (!m.done) return; const other = this.up !== m.name; this.up = m.name; if (this.held) this.held.push(m); else if (this.shown && other) { this.held = [m]; this.when(() => { const h = this.held; this.held = null; h.forEach((q) => this.put(q)); }); } else this.put(m); /* the other seat: together with what one sees from there */
    if (this.want === m.name && !this.shown) this.show(); else if (this.shown && this.newMask) { this.newMask = false; this.onhide?.(this.mask); }
  }
  put(m) { const c = this.canvas; if (c.width !== m.w || c.height !== m.h) { c.width = m.w; c.height = m.h; } let o = 0; for (const [x, y, w, h] of m.rects) { this.page.putImageData(new ImageData(new Uint8ClampedArray(m.px, o, w * h * 4), w, h), x, y); o += w * h * 4; } this.back = m.px; }
  async load(name) { if (this.loading || this.have.includes(name)) return; this.loading = name; try { const f = await Promise.all(['', '-light', '-edge'].map((q) => bytes(`${name}${q}.webp`))), keep = this.keep; if (canDecodeThere()) this.worker.postMessage({ k: 'open', name, keep, c: f[0], l: f[1], e: f[2] }); else this.worker.postMessage({ k: 'open', name, keep, raw: await Promise.all(f.map(rgba)) }); } catch (e) { this.fail(String(e?.message ?? e)); } }
  /** The cockpit comes over the world, or goes: at the moment at which the world is seen from there, or no longer. */
  show() { this.shown = true; this.newMask = false; this.onhide?.(this.mask); this.when(() => { if (this.shown) this.canvas.hidden = false; }); }
  hide() { this.want = ''; if (!this.shown) return; this.shown = false; this.onhide?.(null); this.when(() => { if (!this.shown) this.canvas.hidden = true; }); }
  /** The lens for a window of this shape: half height as a tangent. */
  lens(name, aspect) { const L = LENS[name]; return Math.max(L.h * Math.min(1, 2.5 / aspect), Math.min(L.top, L.least / aspect)); }
  /** Where the eye is in the space of the cabin, and where it looks. */
  eye(name) { const v = this.meta.views[name], f = unit(v.to.map((x, i) => x - v.eye[i])), r = unit(cross(f, [0, 0, 1])); return { eye: v.eye, fwd: f, right: r, up: cross(r, f) }; }
  get seen() { return !!this.canvas && !this.canvas.hidden; }
  /** Can it be painted from this seat? If not yet, that is on its way now. */
  ready(name) { if (!this.ok) return false; if (!this.have.includes(name)) { this.load(name); return false; } return true; }

  /** One picture; says whether it is on the screen already, seen from this seat. s: what the driver feels and does (see DriverBody.step), light: six colours, show: what the display says, most: pixels at most. */
  draw(name, s, light, show, { most = 1.1e6, dt = .016 } = {}) {
    if (!this.ready(name)) return false; this.want = name; const cw = innerWidth, ch = innerHeight, dpr = Math.min(devicePixelRatio || 1, 2), tv = this.lens(name, cw / ch), src = this.meta.views[name].px, q = Math.min(dpr, Math.sqrt(most / (cw * ch)), src * 2.2 * tv / ch), H = Math.round(ch * q / 2) * 2, W = Math.round(cw * q / 8) * 8, k = H / 2 / tv / ZOOM; this.t += dt;
    const h = this.helmet; h.step(dt, this.t, clamp(s.steerWheel / 105, -1, 1) * .42 * Math.min(1, Math.abs(s.speed) / 9), s.ax, s.ay, s.az, s.speed); s.headYaw = h.yaw; s.headPitch = h.pitch; s.headRoll = h.roll; s.t = this.t; this.body.step(s); this.nudge(s, dt, name); const c = this.canvas; if (!this.shown && this.up === name && c.width === W && c.height === H) this.show(); /* the last picture is still good */ const on = this.shown && this.up === name;
    if (this.busy >= 2 || (this.busy && this.ms > 22)) return on; const B = this.body, M = this.meta, f = this.state, E = this.eye(name), A = M.angles, shape = (x) => { x = clamp(x, A[0], A[A.length - 1]); let i = 0; while (i + 2 < A.length && A[i + 1] <= x) i++; return i + (x - A[i]) / (A[i + 1] - A[i]); }, g = B.grip;
    f.set(E.eye); f.set(E.right, 3); f.set(E.up, 6); f.set(E.fwd, 9); f[12] = f[13] = k; f[14] = W / 2; f[15] = H / 2; for (let i = 0; i < 6; i++) f.set(light[i], 16 + i * 3); f[34] = name === 'side' ? 1 : 2; f[35] = g[0] + g[1] + g[2] > .5 ? 0 : 1; f[36] = shape(s.steerWheel); f[37] = shape(B.sleeve); f.set(g, 38); f[41] = show.leds; f[42] = this.count++ & 63; f.set(turn(M.body.wheel.axis, s.steerWheel * DEG, M.body.wheel.at), 44); f.set(turn([1, 0, 0], B.lever, [0, .155, .432]), 56); f.set(turn([1, 0, 0], B.handbrake, [-.076, .135, .442]), 68); f.set(B.bones, 80);
    const m = { k: 'paint', name, s: f.slice(), fit: { w: W, h: H, k: src / k, edge: 11 * innerHeight / 720 * q + 2, zoom: ZOOM } }, move = [m.s.buffer]; const key = `${show.gear}|${show.big}|${show.unit}|${show.line}`; if (key !== this.faceKey) { this.faceKey = key; m.face = { d: this.write(show), w: FACE[0], h: FACE[1] }; move.push(m.face.d.buffer); } if (this.back) { m.back = this.back; this.back = null; move.push(m.back); } this.busy++; this.worker.postMessage(m, move); return on;
  }
  /** What the display on the steering wheel says. */
  write({ gear, big, unit: u, line, warn }) { const g = this.face, [w, h] = FACE; g.fillStyle = '#060809'; g.fillRect(0, 0, w, h); g.textBaseline = 'alphabetic'; g.fillStyle = warn ? '#ff5a3c' : '#f2f7ff'; g.font = '900 118px Overpass, Arial, sans-serif'; g.textAlign = 'center'; g.fillText(gear, 56, 108); g.textAlign = 'right'; g.font = '900 60px Overpass, Arial, sans-serif'; g.fillText(big, w - 12, 58); g.font = '700 17px Overpass, Arial, sans-serif'; g.fillStyle = '#8ea6bd'; g.fillText(u, w - 13, 78); g.fillStyle = '#26313c'; g.fillRect(112, 87, w - 124, 3); g.fillStyle = '#dbe8f5'; g.font = '700 27px Overpass, Arial, sans-serif'; g.fillText(line, w - 12, 121); return new Uint8Array(g.getImageData(0, 0, w, h).data.buffer); }
  /** The camera hangs on the roll cage and trembles a little; whoever sits there is moved by the forces: the picture as a whole gives way. */
  nudge(s, dt, name) { const e = ease(dt, .10), sp = Math.min(1, Math.abs(s.speed) / 25), t = this.t, w = (f, o) => Math.sin(t * f + o) * .6 + Math.sin(t * f * 1.9 + o * 2) * .4, big = name === 'side' ? 1 : .8, gx = clamp(s.ay * .55, -7, 7) * big + w(23, 1) * sp * .7, gy = clamp(s.ax * -.45 + s.az * .5, -9, 9) * big + w(29, 4) * sp * .9; this.shift[0] += (gx - this.shift[0]) * e; this.shift[1] += (gy - this.shift[1]) * e; const k = innerHeight / 720; this.canvas.style.transform = `translate(${(this.shift[0] * k).toFixed(1)}px, ${(this.shift[1] * k).toFixed(1)}px) scale(${ZOOM})`; }
}
let there = null;
function canDecodeThere() { return (there ??= typeof OffscreenCanvas === 'function' && canDecode()); }
