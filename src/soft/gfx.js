// Stands in for src/gl/gl.js where a browser gives a page no WebGL. The scene draws as always; what it asks for is written down here as a list of orders and sent to the threads (crew.js), and what they send back is laid side by side on the canvas.
import { GW, GH } from './crew.js';
import { UNIT } from '../gl/gl.js';
import { restOf } from '../core/film.js';
const OP = { BUFFER: 1, FREEBUF: 2, VAO: 3, FREEVAO: 4, TEX: 5, FILL: 6, MIPS: 7, CARDS: 8, FREETEX: 9, FRAME: 10, VIEW: 11, DRAW: 12, RESOLVE: 13, SIDE: 14, PART: 15, FILLPART: 16, FORGET: 17, MASK: 18, HIDE: 19, FILM: 20, WHOLE: 21, LENS: 22, CRISP: 23 }, PIECE = 1 << 20; // as in native/engine.c
/** Programs: number, where each value lies, how many there are, which pictures, when it is drawn. */
const P = {
  ground: [1, { uTile: 0, uCorner: 4, uLayer: 6, uMetres: 10, uTint: 14, uEmber: 26, uOpen: 27, uGlow: 28 }, 29, ['uNoise', 'uGroundTex'], 4],
  road: [2, { uAt: 0, uRoad: 3, uRoad2: 7, uRoadTint: 11, uOpen: 14, uGlow: 15 }, 16, ['uNoise', 'uGroundTex', 'uTex'], 1],
  water: [3, { uAt: 0 }, 4, ['uNoise'], 3],
  plant: [4, { uLo: 0, uSize: 3, uLeaf: 6, uStem: 15, uKind: 19 }, 23, ['uGroundTex'], 2],
  'plant card': [6, { uTable: 0, uKind: 384, uFall: 388 }, 392, [], 2],
  car: [7, { uModel: 0, uSize: 16, uMat: 20, uMatB: 100, uSheet: 180, uFinish: 200, uTyre: 204, uBand: 208, uCare: 211, uClip: 215, uPane: 216, uStar: 220, uDentP: 224, uDentN: 256 }, 288, ['uDecal', 'uNoise'], 0],
  skin: [5, { uModel: 0, uSize: 16, uFinish: 20, uCare: 24, uGlow: 28, uHue: 36, uDentP: 39, uDentN: 71 }, 103, ['uDecal', 'uTex', 'uNoise'], 0],
  'car patch': [8, { uModel: 0, uSize: 16 }, 20, [], 6], flare: [9, { uAt: 0, uTint: 4 }, 8, [], 6],
  body: [10, { uModel: 0, uSize: 16, uBone: 20, uZone: 344, uWho: 408, uFace: 412, uStyle: 416, uTrim: 420, uEyeAt: 423 }, 427, ['uTex', 'uTex2', 'uNoise'], 0],
  thing: [11, { uAt: 0, uTurn: 3, uOwn: 19, uDark: 20, uPulse: 21 }, 22, ['uSigns', 'uNoise'], 0],
  beam: [12, { uAt: 0, uTint: 4 }, 8, [], 6], bits: [13, { uRight: 0, uUp: 3 }, 6, [], 6], drops: [14, { uFall: 0, uMove: 4 }, 7, [], 6], sky: [0, { uRays: 0, uHeaven: 9, uBolt: 13, uZenith: 17, uRim: 20, uPano: 23 }, 26, ['uNoise'], 5],
};
const KIND = { 0: 4, 1: 2, 2: 2, 3: 2, 4: 1, 5: 1 };

/** A list of orders that grows. */
class List {
  constructor(n = 4096) { this.b = new ArrayBuffer(n * 4); this.u = new Uint32Array(this.b); this.f = new Float32Array(this.b); this.n = 0; }
  room(k) { if (this.n + k <= this.u.length) return; const b = new ArrayBuffer(Math.max(this.u.length * 2, this.n + k + 1024) * 4), u = new Uint32Array(b); u.set(this.u.subarray(0, this.n)); this.b = b; this.u = u; this.f = new Float32Array(b); }
  put(...w) { this.room(w.length); for (const x of w) this.u[this.n++] = x; }
  floats(a, n = a.length) { this.room(n); this.f.set(n === a.length ? a : a.subarray(0, n), this.n); this.n += n; }
  raw(a) { const k = (a.byteLength + 3) >> 2; this.room(k); this.u[this.n + k - 1] = 0; new Uint8Array(this.b, this.n * 4, a.byteLength).set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength)); this.n += k; }
  add(l) { this.room(l.n); this.u.set(l.u.subarray(0, l.n), this.n); this.n += l.n; }
}

/** From here on (as a share of the way to its edge) the lens fades out. */
const SOFT = .84;
export class SoftGfx {
  constructor(canvas, crew) {
    this.canvas = canvas; this.crew = crew; this.own = this.soft = true; this.card = ''; this.page = canvas.getContext('2d', { alpha: false }); this.sheet = { width: 640, height: 360, get clientWidth() { return canvas.clientWidth; }, get clientHeight() { return canvas.clientHeight; } };
    this.ids = { b: 1, v: 1, t: 1 }; this.free = { b: [], v: [], t: [] }; this.now = new List(1 << 16); this.passes = [0, 1, 2, 3, 4, 5, 6, 7].map(() => new List()); this.subs = new List(); this.units = []; this.draws = this.tris = 0; this.gl = new Calls(this); this.out = new List(1 << 16); this.sky = null; this.grown = new Set();
    this.number = 0; this.after = []; this.waiting = new Map(); this.backs = []; this.ms = new Float32Array(crew.count).fill(10); this.cuts = {}; /** A round piece of the window that is drawn finer: { x, y, a, b (middle, half width, half height in shares of the window), k (how much finer than the rest), around (how many threads draw the rest) }, or nothing. */ this.lens = null; this.fine = document.getElementById('focus') ?? Object.assign(document.createElement('canvas'), { id: 'focus' }); this.fine.hidden = true; if (canvas.isConnected) canvas.after(this.fine); this.near = this.fine.getContext('2d'); this.speed = new Float32Array(crew.count).fill(6000); /* points per ms */ this.seen = []; this.done_ = []; this.load = 12; this.rate = 0; this.ago = 0; crew.wipe(); crew.onstrip = (i, n, px, ms) => this.strip(i, n, px, ms);
  }
  /** Still busy with the last pictures? Then this one is left out. */
  get full() { return this.waiting.size >= 2 || this.crew.dead; }
  id(k) { return this.free[k].pop() ?? this.ids[k]++; }

  // ---- the same doors as in src/gl/gl.js
  program(name) { const p = P[name]; if (!p) return { name, at: {} }; return { name, no: p[0], at: p[1], u: new Float32Array(p[2]), tex: p[3], pass: p[4] }; }
  use(o) { this.prog = o; return o.at; }
  buffer(data) { const b = { id: this.id('b'), size: 0 }; if (ArrayBuffer.isView(data)) this.upload(b, data); return b; }
  upload(b, data) { const n = b.size = data.byteLength; if (n <= PIECE) { this.now.put(OP.BUFFER, b.id, n); this.now.raw(data); } else for (let at = 0; at < n; at += PIECE) { const k = Math.min(PIECE, n - at); this.now.put(OP.PART, b.id, n, at, k); this.now.raw(new Uint8Array(data.buffer, data.byteOffset + at, k)); this.flush(); } if (this.now.n > PIECE / 4) this.flush(); } // big things in pieces: every thread needs room for the longest list
  array(list, index) { const v = { id: this.id('v'), from: 0, each: null }; this.now.put(OP.VAO, v.id, index?.id ?? 0, list.length); for (const [at, n, type, norm, stride, off, buf, div] of list) { this.now.put(at, buf.id, n, type, norm ? 1 : 0, stride || n * KIND[type], off, div ?? 0); if (div) v.each = buf; } return v; }
  texture(w, h, { data = null, srgb = false, mips = false, layers = 0, depth = false } = {}) { if (depth) return { id: 0, w, h }; const t = { id: this.id('t'), w, h, kind: 0, mips }; this.now.put(OP.TEX, t.id, w, h, layers || 1, mips ? 1 : 0, srgb ? 1 : 0); if (data) this.fill(t, data, w, h); return t; }
  fill(t, data, w, h, layer = 0) {
    let px = data; if (!ArrayBuffer.isView(data)) { const wide = data.width, high = data.height; let g = typeof data.getContext === 'function' && wide === t.w && high === t.h ? data.getContext('2d') : null; if (!g) { const c = document.createElement('canvas'); c.width = t.w; c.height = t.h; g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(data, 0, 0, t.w, t.h); } px = g.getImageData(0, 0, t.w, t.h).data; }
    const n = t.w * t.h * 4; for (let at = 0; at < n; at += PIECE) { const k = Math.min(PIECE, n - at); this.now.put(OP.FILLPART, t.id, layer, at / 4, k / 4); this.now.raw(new Uint8Array(px.buffer, px.byteOffset + at, k)); if (this.now.n > PIECE / 4) this.flush(); }
  }
  shrink(t) { this.now.put(OP.MIPS, t.id); }
  bind(name, t) { this.units[UNIT[name]] = t.id ?? 0; }
  target(colours) { return { colours }; }
  /** Another world: what the last one had grown in its colours can go. */
  forget() { for (const v of this.grown) this.now.put(OP.FORGET, v); this.grown.clear(); }
  state(sides, mode = '') { this.side = sides; this.mode = mode; }
  draw(first, count, copies = 0) {
    const p = this.prog, v = this.gl.vao; if (!p.u) return; if (p.no === 4) this.grown.add(v.id); this.draws++; this.tris += count / 3 * (copies || 1);
    const over = p.no === 7 && this.mode === 'over', put = (l, extra) => { l.put(OP.DRAW, p.no, v?.id ?? 0, first, count, copies, this.side + 1, extra, v?.from ?? 0); for (let i = 0; i < 4; i++) l.put(p.no === 6 ? this.three[i]?.id ?? 0 : this.units[UNIT[p.tex[i]]] ?? 0); l.put(p.u.length); l.floats(p.u); }; put(this.passes[over ? 6 : p.pass], over ? 1 : 0); if (p.no === 2) put(this.passes[7], 1); // roads: first what is solid, then, over the ground, the soft edges
  }

  // ---- one picture
  /** The numbers that everything sees. A picture begins with them. */
  frame(F) { const l = this.head ??= new List(); l.n = 0; l.put(OP.FRAME); l.floats(F.d); const v = Math.tan(F.fov / 2); l.floats([...F.axes[0], ...F.axes[1], ...F.axes[2], v * F.aspect, v, F.near]); while (l.n < 177) l.put(0); }
  gather(out, w, h, side) { // everything that was asked for, in the order that saves most work: near and small things first, the ground later, then the fog, and at last whatever one can see through
    out.add(this.subs); out.add(this.head); out.put(OP.VIEW, w, h, 0, w, 0, h, 0); const spot = out.n - 7; if (side < 0 && (this.masked || this.lens)) out.put(OP.HIDE); for (const k of [0, 1, 2, 3, 4, 7]) out.add(this.passes[k]); const s = this.sky; out.put(OP.RESOLVE, this.skyTex ?? 0, s ? s.length : 0, side >= 0 ? 1 : 0, this.farTex ?? 0); if (s) out.floats(s); if (side >= 0) out.put(OP.SIDE, side); else out.add(this.passes[6]); for (const l of this.passes) l.n = 0; this.subs.n = 0; this.sky = null; return spot;
  }
  /** From light to the screen: the curve of the greys, and a cube of what colours add to it. */
  film(c, n, top, fit) { this.now.put(OP.FILM, n); this.now.floats([top, ...fit]); this.now.raw(restOf(c, n, fit)); }
  /** Where the cockpit covers the picture: { hide, w, h } or nothing. There nothing has to be drawn. */
  hide(m) { this.now.put(OP.MASK, m?.w ?? 0, m?.h ?? 0, m?.hide.length ?? 0); if (m) this.now.raw(m.hide); this.masked = !!m; }
  /** Calls f at the moment at which the picture that is being put together now appears. */
  then(f) { this.after.push([this.number + 1, f]); }
  /** One of the six sides of what the paint mirrors. */
  side_(i) { this.gather(this.now, 32, 32, i); }
  done() {
    const out = this.out, w = this.sheet.width, h = this.sheet.height, n = ++this.number, crew = this.crew, L = this.lens; out.n = 0; out.add(this.now); this.now.n = 0; if (this.whole?.fresh) { const q = this.whole; q.fresh = false; out.put(OP.WHOLE); out.raw(q.d); } out.put(OP.CRISP, this.crisp ?? 80); if (L) { out.put(OP.LENS); out.floats([L.x, L.y, L.a, L.b, SOFT]); } const spot = this.gather(out, w, h, -1), views = this.plan(w, h); this.waiting.set(n, { w, h, views, px: [], ms: [], left: crew.count, t: performance.now() }); crew.send(out.b, out.n * 4, n, spot, views, this.backs.splice(0)); if (this.now.b.byteLength > 1 << 23) this.now = new List(1 << 16);
  }
  flush() { if (!this.now.n) return; this.crew.send(this.now.b, this.now.n * 4, 0, 0, null, null); this.now.n = 0; }
  /** Who draws what: [width and height of the whole window in points, columns from, to, rows from, to, 0 = everything, 1 = around the lens, 2 = the lens]. */
  plan(w, h) {
    const n = this.crew.count, L = n > 1 ? this.lens : null; if (!L) return this.share('all', 0, n, 0, w).map(([a, b]) => [w, h, a, b, 0, h, 0]);
    const out = this.share('around', 0, L.around, 0, w).map(([a, b]) => [w, h, a, b, 0, h, 1]), W = Math.round(w * L.k / 8) * 8, H = Math.round(h * L.k), at = (v, q) => Math.min(q, Math.max(0, v)), x0 = at(Math.floor((L.x - L.a) * W / 8) * 8, W), x1 = at(Math.ceil((L.x + L.a) * W / 8) * 8, W), y0 = at(Math.floor((L.y - L.b) * H), H), y1 = at(Math.ceil((L.y + L.b) * H), H); for (const [a, b] of this.share('lens', L.around, n - L.around, x0, x1)) out.push([W, H, a, b, y0, y1, 2]); out.box = [W, H, x0, x1, y0, y1]; return out;
  }
  /** Columns from a to b for the threads from `first` on: so that all are ready at the same time. */
  share(key, first, n, a, b) {
    const w = b - a; let q = this.cuts[key]; if (!q || q.c.length !== n + 1) q = this.cuts[key] = { c: Array.from({ length: n + 1 }, (_, i) => i / n), fresh: false }; const c = q.c;
    if (n > 1 && this.fresh) { const cost = []; let sum = 0; for (let i = 0; i < n; i++) { cost.push(this.ms[first + i]); sum += this.ms[first + i]; } const goal = [0]; let i = 0, had = 0; for (let k = 1; k < n; k++) { const want = sum * k / n; while (i < n - 1 && had + cost[i] < want) had += cost[i++]; goal.push(c[i] + (c[i + 1] - c[i]) * Math.min(1, (want - had) / Math.max(cost[i], 1e-6))); } for (let k = 1; k < n; k++) c[k] += (goal[k] - c[k]) * .3; } if (first + n >= this.crew.count) this.fresh = false;
    const out = []; let last = a; for (let i = 1; i <= n; i++) { const e = i === n ? b : Math.max(last + 8, Math.min(b - (n - i) * 8, a + Math.round(c[i] * w / 8) * 8)); out.push([last, e]); last = e; } return out;
  }
  strip(i, n, px, ms) {
    if (ms >= 0) this.ms[i] += (ms - this.ms[i]) * .25; const f = this.waiting.get(n); if (!f) return; f.px[i] = px; f.ms[i] = ms; f.top = Math.max(f.top ?? 0, ms); if (--f.left) return; this.waiting.delete(n); this.fresh = true; const c = this.canvas; if (c.width !== f.w || c.height !== f.h) { c.width = f.w; c.height = f.h; }
    const q = this.whole ??= { d: new Uint32Array(GW * GH) }, box = f.views.box; q.d.fill(0); q.fresh = true; /* behind each piece: what the window looks like from far away, see native/sky.h */ this.seen = [0, 0, 0];
    if (box) { const [W, H, x0, x1, y0, y1] = box, e = this.fine, key = `${box} ${innerWidth} ${innerHeight}`; if (e.width !== x1 - x0 || e.height !== y1 - y0) { e.width = x1 - x0; e.height = y1 - y0; } if (this.boxKey !== key) { this.boxKey = key; const b = c.getBoundingClientRect(); Object.assign(e.style, { left: `${b.width * x0 / W}px`, top: `${b.height * y0 / H}px`, width: `${b.width * (x1 - x0) / W}px`, height: `${b.height * (y1 - y0) / H}px` }); } } this.fine.hidden = !box;
    f.px.forEach((b, k) => { const [W, H, x0, x1, y0, y1, part] = f.views[k], wide = x1 - x0, high = y1 - y0, tail = new Uint32Array(b, wide * high * 4, GW * GH + 1), d = q.d; for (let i = 0; i < d.length; i++) if (tail[i] >>> 31) d[i] = tail[i]; const count = tail[GW * GH]; this.seen[part] += count / (W * H); if (f.ms[k] > .5) this.speed[k] += (count / f.ms[k] - this.speed[k]) * .1; const im = new ImageData(new Uint8ClampedArray(b, 0, wide * high * 4), wide, high); if (part === 2) this.near.putImageData(im, x0 - box[2], y0 - box[4]); else this.page.putImageData(im, x0, y0); });
    if (this.crew.workers.length) this.backs = f.px; const t = performance.now(); this.load += (f.top - this.load) * .15; this.done_.push(t); while (this.done_.length && this.done_[0] < t - 1000) this.done_.shift(); this.rate = this.done_.length > 1 ? (this.done_.length - 1) * 1000 / (t - this.done_[0]) : 0; this.shown = n; while (this.after.length && this.after[0][0] <= n) this.after.shift()[1]();
  }
}
/** The handful of WebGL calls that the drawing code makes itself. */
class Calls {
  constructor(g) { this.g = g; this.vao = null; this.target = null; this.port = [0, 0, 1, 1]; Object.assign(this, { FLOAT: 0, HALF_FLOAT: 1, UNSIGNED_SHORT: 2, SHORT: 3, UNSIGNED_BYTE: 4, BYTE: 5, ARRAY_BUFFER: 1, UNIFORM_BUFFER: 2, ELEMENT_ARRAY_BUFFER: 3 }); }
  isContextLost() { return this.g.full; }
  getExtension() { return null; }
  bindVertexArray(v) { this.vao = v; } bindBuffer(kind, b) { if (kind === 1) this.buf = b; } createBuffer() { return {}; } createVertexArray() { return { id: 0, from: 0 }; } bindBufferBase() {} bufferData() {}
  bufferSubData(kind, at, data, from = 0, n = data.length) { if (kind !== 1) return; const g = this.g, d = data.subarray(from, from + n); g.subs.put(OP.BUFFER, this.buf.id, d.byteLength); g.subs.raw(d); }
  vertexAttribPointer(at, n, type, norm, stride, off) { if (at === 5) this.vao.from = off / stride; }
  deleteBuffer(b) { if (b?.id) { this.g.now.put(OP.FREEBUF, b.id); this.g.free.b.push(b.id); b.id = 0; } } deleteVertexArray(v) { if (v?.id) { this.g.now.put(OP.FREEVAO, v.id); this.g.free.v.push(v.id); v.id = 0; } } deleteTexture(t) { if (t?.id) { this.g.now.put(OP.FREETEX, t.id); this.g.free.t.push(t.id); t.id = 0; } }
  set(at, a) { if (at !== undefined && this.g.prog.u) this.g.prog.u.set(a, at); }
  uniform1f(at, a) { this.set(at, [a]); } uniform1fv(at, a) { this.set(at, a); } uniform2f(at, ...a) { this.set(at, a); } uniform3f(at, ...a) { this.set(at, a); } uniform4f(at, ...a) { this.set(at, a); } uniform3fv(at, a) { this.set(at, a); } uniform4fv(at, a) { this.set(at, a); } uniformMatrix3fv(at, turn, a) { this.set(at, a); } uniformMatrix4fv(at, turn, a) { this.set(at, a); }
  drawArrays() { const g = this.g; if (g.prog.name === 'sky') { g.sky = g.prog.u.slice(); g.skyTex = g.units[UNIT.uNoise]; g.farTex = g.units[UNIT.uPano]; } }
  bindFramebuffer(kind, f) { this.target = f; } viewport(...q) { this.port = q; }
  enable() {} disable() {} polygonOffset() {} clear() {} clearColor() {} createRenderbuffer() { return {}; } bindRenderbuffer() {} renderbufferStorage() {} framebufferRenderbuffer() {} deleteFramebuffer() {} deleteRenderbuffer() {} activeTexture() {} bindTexture() {}
}
/** What the paint mirrors, as in src/gl/env.js. */
export class SoftEnv {
  constructor(gfx, look) { this.gfx = gfx; this.tex = { id: 0 }; this.next = 0; this.fresh = true; this.look = look; }
  take(scene, eye, light, count) { if (this.fresh) { count = 6; this.fresh = false; } for (let k = 0; k < count; k++) { const i = this.next; this.next = (i + 1) % 6; this.look(scene, i, eye, light); this.gfx.side_(i); } }
}
