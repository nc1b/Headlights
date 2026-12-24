// Where the sun does not reach, because a house or the crown of a palm stands in its way; and how much darker it is at the foot of a wall. Asked once for every corner of the ground and the roads (gl/land.js), so it costs nothing while one drives.
import { smooth } from '../core/math.js';
const C = 16, key = (i, j) => (i + 2048) * 4096 + j + 2048;
/** Crowns that throw a shadow: how high their middle is, how wide they are. */
const CROWNS = { palm_tall: [13.9, 1.9], palm_royal: [10.6, 3.2], palm_coco: [8.0, 3.2] };
export class Shade {
  /** things: with their boxes and what has been planted (world/things.js); sky: see lands.js */
  constructor(things, sky) {
    const [el, az, col] = sky.sun, a = az * Math.PI / 180; this.tan = Math.tan(el * Math.PI / 180); this.dx = Math.sin(a); this.dy = Math.cos(a); this.cells = new Map(); this.crowns = Object.values(CROWNS).map(([h]) => ({ h, cells: new Map() })); this.top = 0; this.stamp = 0; this.any = false;
    for (const b of things.boxes) { if (Math.min(b.hx, b.hy) < 1.2 || b.parked) continue; const r = Math.hypot(b.hx, b.hy), q = { ...b, c: Math.cos(b.yaw), s: Math.sin(b.yaw), seen: 0 }; this.any = true; this.top = Math.max(this.top, b.top); for (let j = Math.floor((b.y - r) / C); j <= Math.floor((b.y + r) / C); j++) for (let i = Math.floor((b.x - r) / C); i <= Math.floor((b.x + r) / C); i++) { const k = key(i, j); let l = this.cells.get(k); if (!l) this.cells.set(k, l = { top: -1e9, list: [] }); l.list.push(q); l.top = Math.max(l.top, b.top); } }
    /* by low light there is next to nothing of it on the ground, by moonlight nobody sees it */ this.sun = this.any && el > 9 && col[1] > .3; if (this.sun) for (const l of things.planted?.values() ?? []) for (const [name, x, y, z, , scale] of l) { const c = CROWNS[name]; if (!c) continue; const at = this.crowns[Object.keys(CROWNS).indexOf(name)], k = key(Math.floor(x / C), Math.floor(y / C)); (at.cells.get(k) ?? at.cells.set(k, []).get(k)).push([x, y, z + c[0] * scale, c[1] * scale]); }
  }
  /** Share of the sun that arrives at a place on the ground: 0 .. 1. */
  at(x, y, z) {
    if (!this.sun) return 1; const { dx, dy, tan } = this, far = Math.min(170, (this.top - z) / tan), stamp = ++this.stamp; let light = 1, last = -1;
    for (let t = 0; t <= far; t += C * .45) { const k = key(Math.floor((x + dx * t) / C), Math.floor((y + dy * t) / C)); if (k === last) continue; last = k; const l = this.cells.get(k); if (!l || l.top < z + (t - C) * tan) continue; for (const b of l.list) { if (b.seen === stamp) continue; b.seen = stamp; const rx = x - b.x, ry = y - b.y, px = rx * b.c - ry * b.s, py = rx * b.s + ry * b.c, ux = dx * b.c - dy * b.s, uy = dx * b.s + dy * b.c; let t0 = 0, t1 = 1e9; for (const [p, u, h] of [[px, ux, b.hx], [py, uy, b.hy]]) { if (Math.abs(u) < 1e-6) { if (Math.abs(p) > h) t1 = -1; continue; } const a = (-h - p) / u, c = (h - p) / u; t0 = Math.max(t0, Math.min(a, c)); t1 = Math.min(t1, Math.max(a, c)); } if (t1 <= t0) continue; light = Math.min(light, 1 - smooth(-.1, .7 + t0 * .02, b.top - z - t0 * tan)); if (light <= 0) return 0; } }
    for (const c of this.crowns) { if (!c.cells.size) continue; const t = (c.h * .98) / tan, qx = x + dx * t, qy = y + dy * t; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) for (const [X, Y, h, r] of c.cells.get(key(Math.floor(qx / C) + i, Math.floor(qy / C) + j)) ?? []) { const w = (h - z) / tan, d = Math.hypot(x + dx * w - X, y + dy * w - Y); if (d < r) light *= 1 - .66 * smooth(r, r * .45, d); } } return light;
  }
  /** How open the sky is above a place: less right beside a wall. */
  open(x, y) { if (!this.any) return 1; let o = 1; const l = this.cells.get(key(Math.floor(x / C), Math.floor(y / C))); if (!l) return 1; for (const b of l.list) { const rx = x - b.x, ry = y - b.y, a = Math.max(0, Math.abs(rx * b.c - ry * b.s) - b.hx), c = Math.max(0, Math.abs(rx * b.s + ry * b.c) - b.hy), d = Math.hypot(a, c); if (d < 6) o = Math.min(o, 1 - .46 * Math.exp(-d / 1.3)); } return o; }
}
