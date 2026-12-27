// The roads of a world: places where roads meet or end (nodes) and the roads between them (edges), as points every 2 metres. Made from the seed alone, with exact arithmetic (see core/math.js).
import { clamp, mix, smooth, wrap, dsin, dcos, datan2, Dice, hills } from '../core/math.js';
import { ROAD_KINDS } from './code.js';
export const STEP = 2;
const { sqrt, abs, PI, round, floor, min, max } = Math;
const RADIUS = [0, 13, 21, 33, 52, 84, 140]; // corners by number: 1 = hairpin ... 6 = nearly straight

/** An edge from plain points: evenly spaced, with heading, bend and distance. */
function edge(px, py, half, loop = false) {
  const n0 = px.length, at = [0]; for (let i = 1; i < n0; i++) at.push(at[i - 1] + sqrt((px[i] - px[i - 1]) ** 2 + (py[i] - py[i - 1]) ** 2)); const long = at[n0 - 1], n = max(3, round(long / STEP) + 1), ds = long / (n - 1);
  const e = { n, ds, long, loop, half, x: new Float64Array(n), y: new Float64Array(n), z: new Float64Array(n), head: new Float64Array(n), k: new Float64Array(n), bank: new Float64Array(n), a: 0, b: 0, closed: false };
  for (let i = 0, j = 0; i < n; i++) { const s = i * ds; while (j < n0 - 2 && at[j + 1] < s) j++; const t = clamp((s - at[j]) / (at[j + 1] - at[j] || 1), 0, 1); e.x[i] = mix(px[j], px[j + 1], t); e.y[i] = mix(py[j], py[j + 1], t); }
  bend(e); return e;
}
function bend(e) {
  const { n, x, y, head, k, ds, loop } = e, at = (i) => (loop ? (i + n - 1) % (n - 1) : clamp(i, 0, n - 1)); for (let i = 0; i < n; i++) { const a = at(i - 1), b = at(i + 1); head[i] = datan2(x[b] - x[a], y[b] - y[a]); }
  const raw = new Float64Array(n); for (let i = 0; i < n; i++) { const a = at(i - 1), b = at(i + 1); raw[i] = wrap(head[b] - head[a]) / ((loop || (i > 0 && i < n - 1) ? 2 : 1) * ds); } for (let i = 0; i < n; i++) { let s = 0; for (let q = -2; q <= 2; q++) s += raw[at(i + q)]; k[i] = s / 5; }
  for (let i = 0; i < n; i++) e.bank[i] = clamp(-k[i] * 1.7, -.075, .075); // the outer side of a bend lies higher
}

// ---- a road from here to there, one corner after the other
function stage(kind, d) {
  const T = kind.twist, hill = T >= 1, marks = []; let h = 0, x = 0, y = 0, s = 0, side = d.sign(); const px = [0], py = [0], run = (k0, k1, long) => { const m = max(1, round(long)); for (let i = 0; i < m; i++) { h += mix(k0, k1, (i + .5) / m); x += dsin(h); y += dcos(h); s++; if (s % 2 === 0) { px.push(x); py.push(y); } } };
  const clear = (from) => { for (let i = from; i < px.length; i += 3) for (let j = 0; j < i - 34; j += 3) if ((px[i] - px[j]) ** 2 + (py[i] - py[j]) ** 2 < 26 * 26) return false; return true; };
  run(0, 0, 90);
  for (let guard = 0; s < kind.long - 130 && guard < 900; guard++) {
    const keep = [h, x, y, s, side, px.length, marks.length]; if (d.chance(hill ? .55 : .8)) side = -side;
    let grade = hill ? d.pick([1, 1, 1, 2, 3, 4]) : T > .52 ? d.pick([2, 3, 3, 4, 4, 5, 6, 1]) : d.pick([3, 4, 4, 5, 5, 6, 6, 2, 1]), turn = [0, d.range(2.3, 3), d.range(1.2, 2), d.range(.8, 1.7), d.range(.6, 1.3), d.range(.4, 1), d.range(.25, .7)][grade]; const limit = hill ? 1.75 : 1.5;
    if (abs(h + side * turn) > limit) { side = -side; if (abs(h + side * turn) > limit) turn = max(.25, limit - side * h); if (turn < 1.2 && grade < 3) grade = 4; }
    const k = side / (RADIUS[grade] * d.range(.92, 1.15)), ramp = clamp(RADIUS[grade] * .45, 7, 26), arc = max(2, turn / abs(k) - ramp); run(0, k, ramp); run(k, k, arc); run(k, 0, ramp); run(0, 0, hill ? d.range(35, 120) : d.chance(.3) ? d.range(4, 25) : d.range(30, 190 - 90 * T));
    if (!clear(keep[5])) { [h, x, y, s, side] = keep; px.length = py.length = keep[5]; } // it would cross itself: another one
  }
  run(0, 0, 110); return [edge(px, py, d.range(2.7, 3.2))];
}
// ---- once round and back to the start
function loop(kind, d) {
  for (let tries = 0; tries < 60; tries++) {
    const m = (kind.twist > .5 ? 12 : 9) + d.int(4), R = kind.size, wild = kind.twist * (kind.twist > .5 ? 1.05 : 1), P = []; let a = 0; for (let i = 0; i < m; i++) { const r = R * (1 - wild * .62 * d.next()), t = (i + d.range(-.28, .28)) / m * 2 * PI; P.push([dsin(t) * r * 1.35, dcos(t) * r]); a = t; }
    let px = [], py = []; for (let i = 0; i < m; i++) { const [p, q, r, t] = [0, 1, 2, 3].map((k) => P[(i + k) % m]); for (let u = 0; u < 1; u += 1 / 48) { const f = (k) => .5 * (2 * q[k] + (r[k] - p[k]) * u + (2 * p[k] - 5 * q[k] + 4 * r[k] - t[k]) * u * u + (3 * q[k] - p[k] - 3 * r[k] + t[k]) * u * u * u); px.push(f(0)); py.push(f(1)); } }
    let e; for (let go = 0; go < 26; go++) { e = edge([...px, px[0]], [...py, py[0]], d.range(3.6, 4.2), true); let worst = 0; for (const k of e.k) worst = max(worst, abs(k)); if (worst < 1 / (kind.twist > .5 ? 15 : 34)) break; const L = px.length, r = go < 6 ? 3 : 7, nx = [], ny = []; for (let i = 0; i < L; i++) { let sx = 0, sy = 0; for (let q = -r; q <= r; q++) { sx += px[(i + q + L) % L]; sy += py[(i + q + L) % L]; } nx.push(sx / (2 * r + 1)); ny.push(sy / (2 * r + 1)); } px = nx; py = ny; }
    let ok = true; for (let i = 0; i < e.n && ok; i += 4) for (let j = i + 24; j < e.n - 1; j += 4) if (min(j - i, e.n - 1 - j + i) > 22 && (e.x[i] - e.x[j]) ** 2 + (e.y[i] - e.y[j]) ** 2 < 30 * 30) { ok = false; break; } if (!ok) continue;
    let best = 0, run_ = -1; for (let i = 0; i < e.n - 1; i++) { let q = 0; while (q < 60 && abs(e.k[(i + q) % (e.n - 1)]) < .004) q++; if (q > run_) { run_ = q; best = i; } } // the start lies on the longest straight, some way into it
    const shift = (best + floor(run_ * .6)) % (e.n - 1), sx = [], sy = []; for (let i = 0; i < e.n - 1; i++) { sx.push(e.x[(i + shift) % (e.n - 1)]); sy.push(e.y[(i + shift) % (e.n - 1)]); } sx.push(sx[0]); sy.push(sy[0]); return [edge(sx, sy, e.half, true)];
  }
  const px = [], py = []; for (let i = 0; i <= 200; i++) { px.push(dsin(i / 100 * PI) * kind.size * 1.3); py.push(dcos(i / 100 * PI) * kind.size); } return [edge(px, py, 4, true)];
}
// ---- a net: places on a bent grid, a tree that joins all of them, some more ways besides
function net(kind, d, straight) {
  const { nx, ny, gap } = kind, N = [], id = (i, j) => j * nx + i, wob = straight ? 0 : .24; for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) N.push({ x: (i - (nx - 1) / 2 + d.range(-wob, wob) + (kind.split && i >= nx / 2 ? .7 : 0)) * gap, y: (j + d.range(-wob, wob)) * gap, ways: [] });
  const all = []; for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { if (i + 1 < nx) all.push([id(i, j), id(i + 1, j)]); if (j + 1 < ny) all.push([id(i, j), id(i, j + 1)]); }
  const root = N.map((_, i) => i), find = (i) => { while (root[i] !== i) i = root[i] = root[root[i]]; return i; }, half = floor(nx / 2), across = (a, b) => kind.split && (a % nx < half) !== (b % nx < half); let bridges = 0; const picked = [], rest = [];
  d.mix(all); all.sort((p, q) => across(...p) - across(...q)); for (const [a, b] of all) { if (find(a) !== find(b)) { root[find(a)] = find(b); picked.push([a, b, true]); if (across(a, b)) bridges++; } else rest.push([a, b]); }
  for (const [a, b] of rest) { if (across(a, b)) { if (bridges++ < 3) picked.push([a, b, false]); } else if (d.chance(kind.extra) && N[a].deg !== 4) picked.push([a, b, false]); }
  const E = picked.map(([a, b, tree]) => {
    const A = N[a], B = N[b], dx = B.x - A.x, dy = B.y - A.y, long = sqrt(dx * dx + dy * dy), ox = dy / long, oy = -dx / long, w1 = straight ? 0 : d.range(-.17, .17) * long, w2 = straight ? 0 : d.range(-.13, .13) * long, m = max(8, round(long / 4)); let e;
    for (let k = 1; ; k *= .75) { const px = [], py = []; for (let i = 0; i <= m; i++) { const t = i / m, env = dsin(PI * t), o = k * (w1 * env * env + w2 * dsin(2 * PI * t) * env); px.push(A.x + dx * t + ox * o); py.push(A.y + dy * t + oy * o); } e = edge(px, py, straight ? 5 : d.range(2.6, 3.1)); let worst = 0; for (const q of e.k) worst = max(worst, abs(q)); if (worst < 1 / 15 || k < .1) break; }
    e.a = a; e.b = b; e.tree = tree; return e;
  });
  return [E, N];
}

/** All roads of a world. `natural(x, y)` is the height of the land without any roads; `troll` the centre line of the original stage. */
export function makeRoads(world, natural, troll, straight, wide = 1) { // wide: how much wider than usual
  const kind = ROAD_KINDS[world.roads], d = new Dice(world.seed + 1, world.roads, straight ? 7 : 3); let E, N;
  if (kind.shape === 'net') [E, N] = net(kind, d, straight);
  else {
    if (kind.shape === 'troll') { E = [edge(troll.x, troll.y, 3)]; E[0].given = troll; } else E = kind.shape === 'loop' ? loop(kind, d) : stage(kind, d);
    const e = E[0], l = e.n - 1; N = kind.shape === 'loop' ? [{ x: e.x[0], y: e.y[0] }] : [{ x: e.x[0], y: e.y[0] }, { x: e.x[l], y: e.y[l] }]; e.a = 0; e.b = N.length - 1; e.tree = true;
  }
  for (const e of E) e.half *= wide; for (const n of N) { n.ways = []; let z = 0; for (const [a, b] of [[0, 0], [12, 0], [-12, 0], [0, 12], [0, -12]]) z += natural(n.x + a, n.y + b); n.z = z / 5; }
  E.forEach((e, i) => { e.id = i; N[e.a].ways.push({ e: i, end: 0, to: e.b }); if (!(e.loop && N.length === 1)) N[e.b].ways.push({ e: i, end: 1, to: e.a }); profile(e, N, natural, kind.shape === 'net', world, straight ? .28 : 1 /* a town is flat */); });
  for (const n of N) for (const w of n.ways) { const e = E[w.e]; w.head = w.end ? wrap(e.head[e.n - 1] + PI) : e.head[0]; } // which way a road leaves
  N.forEach((n, i) => { n.id = i; n.ways.sort((a, b) => a.head - b.head); }); return { nodes: N, edges: E, shape: kind.shape };
}
/** A road through water lies on a dam; here and there, where it would have gone deepest, one drives through a ford: a hand deep and some metres long. */
function fords(e, w) {
  const { n, z, ds } = e, at = []; for (let i = 12; i < n - 12; i++) { const s = i * ds; if (z[i] > w - .25 || s < 60 || e.long - s < 60) continue; let low = true; for (let q = -10; q <= 10; q++) if (z[i + q] < z[i]) low = false; if (low && !(at.length && s - at[at.length - 1] < 170)) at.push(s); }
  for (let i = 0; i < n; i++) { const s = i * ds; let f = w + .16; for (const q of at) f = min(f, w + .16 - .36 * (1 - smooth(5, 14, abs(s - q)))); const h = max(.24 - abs(z[i] - f), 0) / .24; z[i] = max(z[i], f) + h * h * .06; }
}
/** Height along a road: the land, without its small bumps; and level where roads meet. */
function profile(e, N, natural, isNet_, world, bumpy) {
  const { n, x, y, z } = e; if (e.given) { const g = e.given; for (let i = 0; i < n; i++) { const t = i / (n - 1) * (g.z.length - 1), j = min(floor(t), g.z.length - 2), f = t - j; z[i] = mix(g.z[j], g.z[j + 1], f); e.bank[i] = mix(-g.bank[j], -g.bank[j + 1], f) * (bumpy < 1 ? .4 : 1); } if (bumpy < 1) { let low = 1e9; for (const v of z) low = min(low, v); for (let i = 0; i < n; i++) z[i] = (z[i] - low) * .08 + .2; } if (natural.water !== undefined) fords(e, natural.water); N[e.a].z = z[0]; N[e.b].z = z[n - 1]; return; }
  for (let i = 0; i < n; i++) z[i] = natural(x[i], y[i]); const L = e.loop, t = new Float64Array(n), m = L ? n - 1 : n, r = 9;
  for (let go = 0; go < 3; go++) { let sum = 0; const at = (i) => z[L ? (i % m + m) % m : clamp(i, 0, m - 1)]; for (let q = -r; q <= r; q++) sum += at(q); for (let i = 0; i < m; i++) { t[i] = sum / (2 * r + 1); sum += at(i + r + 1) - at(i - r); } for (let i = 0; i < m; i++) z[i] = t[i]; if (L) z[n - 1] = z[0]; }
  if (world.jumps !== 0) for (let i = 0; i < n; i++) { const s = i * e.ds, c = hills(s / 95 + e.id * 17, .5, world.seed + 77, 2) * 2.1 * bumpy * (world.jumps ?? 1), end = L ? min(s, e.long - s) : 99; z[i] += c * smooth(0, 40, end); }
  if (L) { if (natural.water !== undefined) { fords(e, natural.water); z[n - 1] = z[0]; } N[e.a].z = z[0]; return; } const za = isNet_ ? N[e.a].z : z[0], zb = isNet_ ? N[e.b].z : z[n - 1]; N[e.a].z = za; N[e.b].z = zb; const ea = za - z[0], eb = zb - z[n - 1];
  for (let i = 0; i < n; i++) { const s = i * e.ds, q = e.long - s, w = min(90, e.long * .45); z[i] += ea * (1 - smooth(0, w, s)) + eb * (1 - smooth(0, w, q)); if (isNet_) { z[i] = mix(za, z[i], smooth(7, 34, s)); z[i] = mix(zb, z[i], smooth(7, 34, q)); const f = smooth(8, 30, min(s, q)); e.bank[i] *= f; } }
  if (natural.water !== undefined) fords(e, natural.water);
}

// ---- finding one's way
/** Shortest ways from one place to all others; closed roads count as not there. Gives distance and the way back. */
export function routes(net_, from, shut = () => false) {
  const { nodes, edges } = net_, far = nodes.map(() => Infinity), back = nodes.map(() => null), todo = new Set(nodes.map((n) => n.id)); far[from] = 0;
  while (todo.size) { let b = -1; for (const i of todo) if (b < 0 || far[i] < far[b]) b = i; if (far[b] === Infinity) break; todo.delete(b); for (const w of nodes[b].ways) if (!shut(edges[w.e])) { const f = far[b] + edges[w.e].long; if (f < far[w.to]) { far[w.to] = f; back[w.to] = { node: b, e: w.e, end: w.end }; } } } return { far, back };
}
export function routeTo(r, to) { const way = []; for (let n = to; r.back[n]; n = r.back[n].node) way.push({ e: r.back[n].e, end: r.back[n].end, from: r.back[n].node, to: n }); return way.reverse(); }

// ---- what a co-driver says about a road: corners by number, how far to the next one, crests
export function paceNotes(e) {
  const out = [], n = e.n; let i = 0; const lim = 1 / 210;
  while (i < n) {
    if (abs(e.k[i]) < lim) { i++; continue; } const sg = Math.sign(e.k[i]), i0 = i; let turn = 0, peak = 0, gap = 0, last = i; while (i < n && gap < 5) { if (e.k[i] * sg > lim) { turn += e.k[i] * sg * e.ds; peak = max(peak, e.k[i] * sg); last = i; gap = 0; } else gap++; if (e.k[i] * sg < -lim) break; i++; }
    if (turn < .2) continue; const R = 1 / peak; let g = 6; for (let q = 1; q <= 6; q++) if (R < (RADIUS[q] + (RADIUS[q + 1] ?? 260)) / 2) { g = q; break; } const m = (i0 + last) >> 1; let first = 0, second = 0; for (let q = i0; q <= last; q++) if (q < m) first = max(first, e.k[q] * sg); else second = max(second, e.k[q] * sg);
    out.push({ s: i0 * e.ds, end: last * e.ds, side: sg, grade: g, turn, long: turn > 1.2 && g > 2 && (last - i0) * e.ds > 65, tight: second > first * 1.45 && g > 1 });
  }
  for (let q = 14; q < n - 14; q++) { const c = e.z[q - 10] - 2 * e.z[q] + e.z[q + 10]; if (c < -1.1 && c <= e.z[q - 11] - 2 * e.z[q - 1] + e.z[q + 9] && c < e.z[q - 9] - 2 * e.z[q + 1] + e.z[q + 11]) out.push({ s: q * e.ds, end: q * e.ds, crest: true, big: c < -1.9 }); }
  return out.sort((a, b) => a.s - b.s);
}
