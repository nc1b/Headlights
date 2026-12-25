// Real shadows for our own engine: which pieces of the sun's maps (native/shade.h) have to be drawn, and what stands between the sun and the ground there: whatever has been built, plants, cars, bodies.
import { TILE } from '../world/plants.js';
const T = 128, PER = [8, 2], AHEAD = [38, 70], LOW = -100, WIDE = 512, key = (x, y) => (x + 32768) * 65536 + y + 32768;
export class Shades {
  constructor(gfx) { this.g = gfx; this.have = [new Array(64), new Array(64)]; this.on = false; this.spots = new Int32Array(12); }
  /** Another world. Only a sun (or a moon) that outshines the sky throws shadows. */
  open(scene) { const S = scene.air, [el, az, col] = S.sun, a = el * Math.PI / 180, b = az * Math.PI / 180; this.k = 1 / Math.tan(a); this.kx = Math.sin(b) * this.k; this.ky = Math.cos(b) * this.k; this.on = !S.rain && S.fog[0] < .01 && el > 3 && col[1] > .05 && col[1] > S.up[1] * .6; for (const h of this.have) h.fill(null); this.spots.fill(0); this.fresh = true; this.g.kinds(scene.plants.bufs, scene.plants.table); if (!this.on) this.g.sun(0, 0, 0, LOW, this.spots); }
  /** Something here is no longer as it was. */
  spoil(x, y, z) { if (this.on) for (const w of [0, 1]) { const t = T / PER[w], h = z - LOW, r = 3; for (const u of [z, z + 14]) { const cx = x - this.kx * (u - LOW), cy = y - this.ky * (u - LOW); for (const i of [-r, r]) for (const j of [-r, r]) { const tx = Math.floor((cx + i) / t), ty = Math.floor((cy + j) / t), s = (ty & 7) * 8 + (tx & 7); if (this.have[w][s] === key(tx, ty)) this.have[w][s] = -1; } } void h; } }
  plan(scene, cam) {
    if (!this.on) return; const e = cam.eye, f = cam.fwd, G = scene.ground, h = Math.min(e[2], G.height(e[0], e[1]) + 3) - LOW, t0 = performance.now();
    for (const w of [0, 1]) {
      const t = T / PER[w], cx = (e[0] + f[0] * AHEAD[w] - this.kx * h) / t, cy = (e[1] + f[1] * AHEAD[w] - this.ky * h) / t, X = Math.round(cx) - 4, Y = Math.round(cy) - 4, have = this.have[w], todo = []; for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) { const x = X + i, y = Y + j, s = (y & 7) * 8 + (x & 7); if (have[s] !== key(x, y)) todo.push([(x + .5 - cx) ** 2 + (y + .5 - cy) ** 2, x, y, s]); }
      if (todo.length) { todo.sort((a, b) => a[0] - b[0]); let n = 0; for (const [, x, y, s] of todo) { if (n && performance.now() - t0 > (this.fresh ? 900 : w ? 2.5 : 1.5)) break; this.tile(scene, w, x, y, h + LOW); have[s] = key(x, y); n++; } }
      // the largest rectangle around the middle without a gap
      let a = 0, b = 0, c = 8, d = 8; for (let go = 0; go < 16; go++) { let gap = null; for (let j = b; j < d && !gap; j++) for (let i = a; i < c; i++) if (have[((Y + j) & 7) * 8 + ((X + i) & 7)] !== key(X + i, Y + j)) { gap = [i, j]; break; } if (!gap) break; const [i, j] = gap, cuts = [[(c - i - 1) * (d - b), 0], [(i - a) * (d - b), 1], [(c - a) * (d - j - 1), 2], [(c - a) * (j - b), 3]].sort((p, q) => q[0] - p[0]), k = cuts[0][1]; if (k === 0) a = i + 1; else if (k === 1) c = i; else if (k === 2) b = j + 1; else d = j; if (a >= c || b >= d) { a = c = b = d = 0; break; } }
      this.spots.set([(X + a) * T, (Y + b) * T, (X + c) * T, (Y + d) * T], w * 4);
    }
    this.movers(scene, e, f, h); this.fresh = false; this.g.sun(1, this.kx, this.ky, LOW, this.spots);
  }
  /** One square: everything whose shadow can fall on it. */
  tile(scene, w, tx, ty, ground) {
    const t = T / PER[w], x0 = tx * t, y0 = ty * t, x1 = x0 + t, y1 = y0 + t, { kx, ky } = this, meshes = [], cards = [], boxes = [], hits = (ax, bx, ay, by, lo, hi) => { const l = lo - LOW, u = hi - LOW, p = kx * l, q = kx * u, r = ky * l, s = ky * u; return ax - Math.max(p, q) < x1 && bx - Math.min(p, q) > x0 && ay - Math.max(r, s) < y1 && by - Math.min(r, s) > y0; };
    for (const p of scene.things.parts) if (hits(p.x0, p.x1, p.y0, p.y1, p.lo, p.hi)) { if (!p.vao) scene.things.make(p); meshes.push([p.vao, 0, p.n, 1, 0, 0, 0, 1, 0, 0, 0, 1, p.at[0], p.at[1], 0]); }
    for (const q of scene.things.props.all) if (!q.gone && hits(q.x - q.r, q.x + q.r, q.y - q.r, q.y + q.r, q.z, q.z + q.r)) { const h = scene.things.props.mesh(q.k, w ? 2 : 1, q.tint), a = q.m; meshes.push([h.vao, 0, h.n, a[0], a[1], a[2], a[4], a[5], a[6], a[8], a[9], a[10], a[12], a[13], a[14]]); }
    if (w) for (const b of scene.parkedBoxes ?? []) if (!b.gone && hits(b.x - 2.4, b.x + 2.4, b.y - 2.4, b.y + 2.4, b.top - 1.3, b.top)) boxes.push([b.x, b.y, b.top - 1.1, b.hx, b.hy, b.yaw, 1.0]);
    const P = scene.plants, hill = scene.look.flat ? 2 : 10, most = Math.min(24, (w ? 100 : 70) / this.k), lo = ground - hill - LOW, hi = ground + hill + most - LOW, X = [kx * lo, kx * hi], Y = [ky * lo, ky * hi], ax = Math.floor((x0 + Math.min(...X) - 4) / TILE), bx = Math.floor((x1 + Math.max(...X) + 4) / TILE), ay = Math.floor((y0 + Math.min(...Y) - 4) / TILE), by = Math.floor((y1 + Math.max(...Y) + 4) / TILE);
    for (let j = ay; j <= by; j++) for (let i = ax; i <= bx; i++) for (const g of P.treesAt(i, j)) { const k = P.kinds[g.id], c = k.card, d = g.data, f = g.f ??= new Float32Array(d.buffer); if (!c) { if (k.p && /boulder|stump|root/.test(k.name)) for (let q = 0; q < d.length; q += 4) { const s = (d[q + 3] >> 8 & 255) * .025, r = Math.min(k.p.size[0], k.p.size[1]) * .42 * s, u = (k.p.lo[2] + k.p.size[2]) * .8 * s; if (s && r > .3 && hits(f[q] - r, f[q] + r, f[q + 1] - r, f[q + 1] + r, f[q + 2], f[q + 2] + u)) boxes.push([f[q], f[q + 1], f[q + 2] - .3, r, r, (d[q + 3] & 255) * .0246, u + .3]); } continue; } const half = c.wide * .5, tall = c.low + c.high; for (let q = 0; q < d.length; q += 4) { const s = (d[q + 3] >> 8 & 255) * .025; if (s && hits(f[q] - half * s, f[q] + half * s, f[q + 1] - half * s, f[q + 1] + half * s, f[q + 2], f[q + 2] + tall * s)) cards.push(d[q], d[q + 1], d[q + 2], d[q + 3]); } }
    this.g.shade(w, tx, ty, meshes, cards, boxes, []);
  }
  /** What moves: cars near the eye, whoever walks there, monsters by their bones. */
  movers(scene, e, f, h) {
    const cx = e[0] + f[0] * 22, cy = e[1] + f[1] * 22, x0 = Math.floor((cx - this.kx * h) * 8) - WIDE / 2, y0 = Math.floor((cy - this.ky * h) * 8) - WIDE / 2, near = (x, y, r = 40) => (x - cx) ** 2 + (y - cy) ** 2 < r * r, meshes = [], cards = [], rods = [], C = scene.cars, put = (vao, first, n, m, S = 1) => meshes.push([vao, first, n, m[0] * S, m[1] * S, m[2] * S, m[4] * S, m[5] * S, m[6] * S, m[8] * S, m[9] * S, m[10] * S, m[12], m[13], m[14]]);
    for (const c of C.list) if (near(c.m[12], c.m[13]) && !c.noShadow) { const car = c.skin.car, [first, n, glass] = car.lods[2]; put(C.vao, first, n + glass, c.m, car.scale); } for (const l of scene.things.loose) if (near(l.m[12], l.m[13])) put(l.mesh.vao, 0, l.mesh.n, l.m);
    const G = scene.plants.guests; if (G) for (let i = 0; i < G.n; i += 4) if (near(G.f[i], G.f[i + 1])) cards.push(G.d[i], G.d[i + 1], G.d[i + 2], G.d[i + 3]);
    for (const b of scene.bodies.list) { if (b.hands || !near(b.m[12], b.m[13], 48)) continue; const B = b.bones, m = b.m, at = (p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]], J = B.J.map((j, i) => at(B.point(i, j))); for (let i = 0; i < B.n; i++) { const p = B.parent[i]; if (p < 0) continue; const a = J[p], c = J[i], l = Math.hypot(a[0] - c[0], a[1] - c[1], a[2] - c[2]); if (l < .02) continue; const wide = /spine|chest|hip|neck|head|body|pelvis/i.test(B.names[i]) ? Math.max(.13, l * .45) : Math.max(.06, l * .13); rods.push([...a, ...c, wide]); } const H = B.at.head; if (H !== undefined) { const p = J[H]; rods.push([p[0], p[1], p[2], p[0], p[1], p[2] + .2 * (b.monster ? 2 : 1), b.monster ? .3 : .11]); } }
    this.g.shade(2, x0, y0, meshes, cards, [], rods); this.spots.set([x0, y0, x0 + WIDE, y0 + WIDE], 8);
  }
}
