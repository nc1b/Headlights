// How high the ground is anywhere, and what it is made of there. The picture, the wheels, the monsters and the plants all ask here, so they always agree.
import { clamp, mix, smooth, hills, noise } from '../core/math.js';
const CELL = 32, REACH = 34, { sqrt, abs, floor, max, min } = Math;

export class Ground {
  /** land: see lands.js; roads: see roads.js */
  constructor(world, land) { if (!land.coast) this.forRoads.water = land.water; this.world = world; this.land = land; this.cells = new Map(); this.roads = null; this.seed = world.seed * 13 + world.land * 1009 + 5; this.high = land.hills * (world.hills ?? 1); this.hit = { z: 0, d: 0, s: 0, edge: null, half: 0, over: 1e9, w: 0, i: 0, t: 0 }; }
  /** The land as it was before anybody built a road. */
  natural = (x, y) => { const a = this.high; if (this.shore) { const d = this.shore(y) - x, z = hills(x / 420, y / 420, this.seed + 9, 2) * a; return d <= 0 ? z : max(z - (d < 6 ? d * .03 : .18 + (d - 6) * .085), -4.6); } /* a beach, and the sea */ if (this.land.flat) return this.land.dune ? hills(x / 90, y / 70, this.seed, 2) * 2.2 * (this.world.hills ?? 1) + hills(x / 420, y / 420, this.seed + 9, 2) * a : hills(x / 420, y / 420, this.seed + 9, 2) * a; return hills(x / 330, y / 330, this.seed, 3, .45) * a + hills(x / 60, y / 60, this.seed + 40, 2) * (this.land.rough ?? 1.1); };
  /** The same for whoever builds roads: never lower than a bit above the water. */
  forRoads = (x, y) => Math.max(this.natural(x, y), (this.land.water ?? -1e9) + .62);
  setRoads(roads) {
    this.roads = roads; const cells = this.cells; cells.clear(); this.box = [1e9, 1e9, -1e9, -1e9];
    for (const e of roads.edges) { let last = null; for (let i = 0; i < e.n; i++) { const x = e.x[i], y = e.y[i], b = this.box; b[0] = min(b[0], x); b[1] = min(b[1], y); b[2] = max(b[2], x); b[3] = max(b[3], y); const r = REACH + e.half + 4; for (let cy = floor((y - r) / CELL); cy <= floor((y + r) / CELL); cy++) for (let cx = floor((x - r) / CELL); cx <= floor((x + r) / CELL); cx++) { const k = cx * 65536 + cy; let l = cells.get(k); if (!l) cells.set(k, l = []); last = null; for (let q = l.length - 1; q >= 0; q--) if (l[q].e === e) { last = l[q]; break; } if (last && i - last.b <= 6) last.b = i; else l.push({ e, a: i, b: i }); } } } if (this.land.coast) this.coast(roads);
  }
  /** A city by the sea: a few metres to the left (west) of whatever road lies farthest out there the sand begins. Sets this.shore: y -> x at which it does. */
  coast(roads) {
    const B = 12, b = this.box, y0 = b[1] - 260, n = Math.ceil((b[3] + 260 - y0) / B) + 1, net = roads.shape === 'net', raw = new Float64Array(n).fill(1e9), reach = net ? 1e9 : 66; for (const e of roads.edges) for (let i = 0; i < e.n; i++) { const x = e.x[i] - e.half, lo = net ? 0 : max(0, floor((e.y[i] - reach - y0) / B)), hi = net ? n - 1 : min(n - 1, Math.ceil((e.y[i] + reach - y0) / B)); if (net) { raw[0] = min(raw[0], x); continue; } for (let k = lo; k <= hi; k++) raw[k] = min(raw[k], x); }
    if (net) raw.fill(raw[0]); for (let k = 1; k < n; k++) if (raw[k] > 1e8) raw[k] = raw[k - 1]; for (let k = n - 2; k >= 0; k--) if (raw[k] > 1e8) raw[k] = raw[k + 1]; let s = Float64Array.from(raw); for (let t = 0; t < 24; t++) { const q = Float64Array.from(s); for (let k = 1; k < n - 1; k++) s[k] = (q[k - 1] + 2 * q[k] + q[k + 1]) / 4; } for (let k = 0; k < n; k++) s[k] = min(s[k], raw[k]) - 9.5;
    this.shore = (y) => { const t = clamp((y - y0) / B, 0, n - 1.001), i = floor(t); return s[i] + (s[i + 1] - s[i]) * (t - i); }; this.lines = new Map();
  }
  /** Where the water begins at this place, and how that line leans: for the picture of the sea. */
  waterline(y) { const k = Math.round(y / 6), at = (k) => { let v = this.lines.get(k); if (v === undefined) { const yy = k * 6, w = this.land.water; let x = this.shore(yy); for (let i = 0; i < 90 && this.height(x, yy) > w; i++) x -= 1; this.lines.set(k, v = x); } return v; }, a = at(k - 6), b = at(k + 6), t = (y - (k - 6) * 6) / 72; return [a + (b - a) * t, (b - a) / 72, y]; }
  near(x, y) { return this.cells.get(floor(x / CELL) * 65536 + floor(y / CELL)); }
  /** Place on a road between points a and b of it: nearest point as i + t, d = metres to the right of the middle. */
  project(e, a, b, x, y, o) {
    let best = 1e18, i = a; const X = e.x, Y = e.y; for (let q = a; q <= b; q += 6) { const dx = X[q] - x, dy = Y[q] - y, r = dx * dx + dy * dy; if (r < best) { best = r; i = q; } } const lo = max(a, i - 6), hi = min(b, i + 6); for (let q = lo; q <= hi; q++) { const dx = X[q] - x, dy = Y[q] - y, r = dx * dx + dy * dy; if (r < best) { best = r; i = q; } }
    let j = i, t = 0; best = 1e18; for (let q = max(i - 1, 0); q <= min(i, e.n - 2); q++) { const ux = X[q + 1] - X[q], uy = Y[q + 1] - Y[q], l = ux * ux + uy * uy, f = clamp(((x - X[q]) * ux + (y - Y[q]) * uy) / l, 0, 1), dx = x - X[q] - ux * f, dy = y - Y[q] - uy * f, r = dx * dx + dy * dy; if (r < best) { best = r; j = q; t = f; o.d = (dx * uy - dy * ux) / sqrt(l); } }
    o.i = j; o.t = t; o.far = sqrt(best); o.s = (j + t) * e.ds; return o;
  }
  /** Height; and in this.hit everything else about the place (nearest road, how far to its middle). */
  height(x, y) {
    const n = this.natural(x, y), l = this.near(x, y), h = this.hit; h.over = 1e9; h.edge = null; h.w = 0; if (!l) return h.z = n; let sum = 0, all = 0, top = 0, dip = 0;
    for (const r of l) {
      const e = r.e, p = this.project(e, r.a, r.b, x, y, P), a = p.far, half = e.half, w = 1 - smooth(half + 2.2, half + REACH - 6, a); if (w <= 0) continue; const i = p.i, t = p.t, side = p.d < 0 ? -1 : 1, q = min(a, half + 1.4) * side;
      const z = mix(e.z[i], e.z[i + 1], t) + mix(e.bank[i], e.bank[i + 1], t) * q - abs(q) * .016, k = w * w * w * w * w * w; sum += z * k; all += k; if (w > top) top = w;
      const end = e.loop ? 99 : min(p.s, e.long - p.s), u = a - half - 1.5; if (this.land.ditch && u > 0 && u < 2.6) { const c = u < 1.1 ? u / 1.1 : 1 - (u - 1.1) / 1.5; dip = max(dip, c * c * (3 - 2 * c) * this.land.ditch * smooth(11, 26, end)); } if (a - half < h.over) { h.over = a - half; h.edge = e; h.d = p.d; h.s = p.s; h.half = half; h.i = i; h.t = t; }
    }
    if (all <= 0) return h.z = n; h.w = top; return h.z = mix(n, sum / all, top) - (h.over > .8 ? dip : 0);
  }
  /** How much of the light on the road is left this far from its edge: measured in the wood of RallyBench. */
  dusk(over, far = 6.2) { const w = this.land.wood ?? 0; if (!w || over <= 0) return 1; const q = over / far; return Math.max(.2, 1 - w * .55 * (1 - Math.exp(-q * q))); }
  /** What wheels feel besides: small bumps, stronger off the tarmac. */
  bumps(x, y, over) { const L = this.land, on = 1 - smooth(-.2, .5, over); return noise(x * 1.7, y * 1.7, 91) * mix(.03, L.roadBumps ?? .004, on) + noise(x * .31, y * .31, 92) * mix(.10, (L.roadBumps ?? .004) * 3, on); }
  /** Out of o: water (m), dirt 0..1, soft 0..1, as the tyres want to know it. */
  surface(o, x, y) {
    const h = this.hit, L = this.land, W = this.world, on = 1 - smooth(-.15, .55, h.over), wet = W.wet ?? 0; o.on = on; o.dirt = on * L.road.dirt + (1 - on) * .15; o.soft = (1 - on) * L.soft + on * (L.road.soft ?? 0); o.ice = Math.max(L.ice ?? 0, W.ice ?? 0) * (on * .85 + .15); o.water = 0;
    if (on > .3 && wet > .3) { const p = noise(x * .23, y * .23, 401) + .5 * noise(x * .9, y * .9, 402); o.water = max(0, p - .52) * .05 * wet; } if (this.shore && on < .5) { const s = clamp((this.shore(y) - x) / 2, 0, 1); o.soft = max(o.soft, s * .62); o.dirt = max(o.dirt, s * .35); } const deep = (L.water ?? -1e9) - h.z; o.deep = deep > 0 ? deep : 0; if (o.deep > 0) { o.water = max(o.water, o.deep); o.soft = max(o.soft, .5); } return o;
  }
  normal(x, y, e = .6) { const a = this.height(x + e, y) - this.height(x - e, y), b = this.height(x, y + e) - this.height(x, y - e), k = 1 / sqrt(a * a + b * b + 4 * e * e); return [-a * k, -b * k, 2 * e * k]; }
  /** A place on a road: d metres to the right of the middle. */
  onRoad(e, s, d = 0) { const f = clamp(e.loop ? ((s % e.long) + e.long) % e.long : s, 0, e.long) / e.ds, i = min(floor(f), e.n - 2), t = f - i, h = e.head[i] + (Math.abs(e.head[i + 1] - e.head[i]) > 3 ? 0 : (e.head[i + 1] - e.head[i]) * t), x = mix(e.x[i], e.x[i + 1], t) + Math.cos(h) * d, y = mix(e.y[i], e.y[i + 1], t) - Math.sin(h) * d; return { x, y, head: h, k: e.k[i], i, t }; }
}
const P = { d: 0, far: 0, s: 0, i: 0, t: 0 };
