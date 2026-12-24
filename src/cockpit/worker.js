// The thread that paints the cockpit. It keeps the pictures of the cabin, the driver and the wheel in its own memory (native/cabin.c) and sends back what has changed in its picture.
import { rgba } from './decode.js';
let x = null, view = null, fit = null, cut = '';
const mem = () => new Uint8Array(x.memory.buffer), give = (a) => { const b = a instanceof Uint8Array ? a : new Uint8Array(a.buffer, a.byteOffset, a.byteLength), p = x.room(b.length) >>> 0; mem().set(b, p); return p; };
const views = new Map();
async function open(m) { // the cabin from one seat: taken apart beside the painting, which goes on
  if (!views.has(m.name)) { const [c, l, e] = m.raw ?? await Promise.all([rgba(m.c), rgba(m.l), rgba(m.e)]); if (views.size >= m.keep) views.clear(); views.set(m.name, { name: m.name, c, l, e }); } self.postMessage({ has: [...views.keys()] });
}
function lay() { // for this size of window
  if (!view || !fit) return; const key = `${view.name} ${fit.w} ${fit.h} ${fit.k.toFixed(4)}`; if (key === cut) return; cut = key; x.size(fit.w, fit.h); const c = give(view.c.d), l = give(view.l.d), e = give(view.e.d); x.still(c, l, e, view.c.w, view.c.h, fit.k, view.c.w / 2, view.c.h / 2); for (const p of [c, l, e]) x.drop(p);
  const w = Math.ceil(fit.w / 4), h = Math.ceil(fit.h / 4), p = x.room(w * h) >>> 0; x.cover(p, w, h, fit.edge, fit.zoom); const hide = mem().slice(p, p + w * h); x.drop(p); self.postMessage({ hide, w, h, key }, [hide.buffer]);
}
const jobs = {
  async wasm(m) { x = (await WebAssembly.instantiate(m.wasm, {})).instance.exports; x.start(); self.postMessage({ ready: true }); },
  mesh(m) { const p = [m.vb, m.ib, m.shapes, m.grip, m.draws, m.numbers].map(give); x.mesh(p[0], m.vb.length / 6, p[1], m.ib.length, p[2], m.morph, m.angles, p[3], m.gloves, p[4], m.draws.length / 9, p[5]); },
  async skin(m) { const [c, l] = m.raw ?? await Promise.all([rgba(m.c), rgba(m.l)]), a = give(c.d), b = give(l.d); x.skin(a, b, c.w, c.h); x.drop(a); x.drop(b); },
  table(m) { x.table(give(m.t), m.n, m.top); },
  paint(m) {
    view = views.get(m.name) ?? null; fit = m.fit; lay(); if (!view) { self.postMessage({ done: 0, back: m.back }); return; } const t = performance.now(); if (m.face) { const p = x.display(m.face.w, m.face.h) >>> 0; mem().set(m.face.d, p); }
    const s = give(m.s), full = x.paint(s); x.drop(s); const [a, b, c, d, e, f] = new Int32Array(x.memory.buffer, x.changed() >>> 0, 6), rects = full ? [[0, 0, fit.w, fit.h]] : []; if (!full) { if (f > e) rects.push([0, e, fit.w, f - e]); if (c > a && d > b) { const u = f > e && e <= b && f > b ? f : b, v = f > e && f >= d && e < d ? e : d; if (v > u) rects.push([a, u, c - a, v - u]); } } const n = rects.reduce((q, r) => q + r[2] * r[3] * 4, 0); if (!n) { self.postMessage({ done: 0, back: m.back, ms: performance.now() - t }); return; }
    const px = m.back && m.back.byteLength >= n ? m.back : new ArrayBuffer(fit.w * fit.h * 4), out = new Uint8Array(px), from = mem(), at = x.picture() >>> 0; let o = 0; for (const [x0, y0, w, h] of rects) for (let y = 0; y < h; y++, o += w * 4) { const q = at + ((y0 + y) * fit.w + x0) * 4; out.set(from.subarray(q, q + w * 4), o); }
    self.postMessage({ done: 1, name: m.name, px, rects, w: fit.w, h: fit.h, ms: performance.now() - t }, [px]);
  },
};
let line = Promise.resolve();
const bad = (e) => self.postMessage({ bad: String(e?.stack ?? e) });
self.onmessage = ({ data: m }) => { if (m.k === 'open') open(m).catch(bad); else line = line.then(() => jobs[m.k](m)).catch(bad); };
