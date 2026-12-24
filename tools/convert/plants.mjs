// RallyBench's plants (CC BY 4.0, @matthewabides) -> assets/plants.bin: fewer kinds, fewer triangles, one more level in between for weak computers.
//   node tools/convert/plants.mjs <rallybench>/public/assets assets/plants.bin
import { load } from './vpk.mjs'; import { write, compact } from './hpk.mjs'; import { OWN, rowsOf } from './ownplants.mjs';
const [, , SRC, OUT] = process.argv, p = load(SRC + '/veg/veg.pack'), ib = p.get('ib'), vb = p.get('vb'), bark = p.meta.bark, S = 20;
// what we take: near = level of the original (or a share of it), mid = made here from level 1, far = their last level for trees
const TREES = { spruce_edge_a: [.62, 2000], spruce_edge_b: [.55, 1700], spruce_edge_c: [.62, 2000], spruce_deep_a: [.8, 1700], spruce_deep_b: [.8, 1700], pine_a: [.75, 1900], pine_b: [.75, 1900], birch_a: [.42, 2000], birch_b: [.5, 1800], birch_c: [.5, 1900], birch_d: [.7, 1500], rowan_a: [1, 1100], rowan_b: [1, 1000], small_birch_a: [.8, 1300], young_spruce_a: [1, 420], young_spruce_b: [1, 700], young_spruce_c: [1, 1100], shrub_a: [1, 900], shrub_b: [1, 800], shrub_c: [1, 900], sapling_a: [1, 260], sapling_b: [1, 300] };
const SMALL = ['blueberry_a', 'blueberry_b', 'lingonberry_a', 'lingonberry_b', 'bracken_a', 'bracken_b', 'bracken_c', 'fern_a', 'fern_b', 'fern_c', 'grass_tall_a', 'grass_tall_b', 'grass_tall_c', 'grass_tall_d', 'grass_short_a', 'grass_short_b', 'grass_short_c', 'heather_a', 'heather_b', 'moss_b', 'stick_b', 'leaves_a', 'leaves_d']; // levels 2, 3, 4
const HARD = { boulder_a: [1, 2], boulder_b: [1, 2], boulder_c: [1, 2], boulder_d: [1, 2], boulder_e: [1, 2], log_a: [1, 3], log_c: [1, 3], stump_a: [1, 3], stump_c: [1, 3], root_plate_a: [1, 2] };
let seed = 7; const rnd = () => (seed = (seed * 48271) % 2147483647) / 2147483647, lin = (c) => (c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4), srgb = (c) => (c <= .0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - .055);
const dv = new DataView(vb.buffer, vb.byteOffset, vb.byteLength), U16 = 65535;

// bark, rock and wood carry their colour in a texture: into the corners with its mean; which texture it was goes where the roughness is (0 = none)
const LAYER = { spruce_bark: 1, birch_bark: 2, birch_foot: 1, pine_top: 1, pine_bark: 1, rock: 3, moss: 0, wood: 4 };
function tris(v, level) { // corners of one level as numbers of rows; painted once
  const out = []; for (const q of v.lods[level].parts) { const t = q.tex === undefined ? -1 : q.tex; for (let i = q.first; i < q.first + q.count; i++) { out.push(ib[i]); paint(ib[i], t); } } return out;
}
const done = new Set();
function paint(i, t) {
  if (done.has(i)) return; done.add(i); const o = i * S; if (t < 0) { vb[o + 15] = 0; return; } const b = bark[t], g = p.meta.barkGain;
  for (let k = 0; k < 3; k++) vb[o + 12 + k] = Math.round(255 * srgb(Math.min(1, lin(vb[o + 12 + k] / 255) * g * b.mean[k] * (b.mean[1] < .12 ? 1.5 : 1)))); vb[o + 15] = LAYER[b.name] ?? 0;
}
const pos = (i) => [0, 2, 4].map((k) => dv.getUint16(i * S + k, true));
function pieces(t) { // corners that hang together: a leaf, a twig
  const root = new Map(), find = (a) => { let r = a; while (root.get(r) !== r) r = root.get(r); while (root.get(a) !== r) { const n = root.get(a); root.set(a, r); a = n; } return r; };
  for (const i of t) if (!root.has(i)) root.set(i, i); for (let i = 0; i < t.length; i += 3) { const a = find(t[i]); root.set(find(t[i + 1]), a); root.set(find(t[i + 2]), a); }
  const by = new Map(); for (let i = 0; i < t.length; i += 3) { const r = find(t[i]); (by.get(r) ?? by.set(r, []).get(r)).push(t[i], t[i + 1], t[i + 2]); } return [...by.values()];
}
const leafy = (piece) => { let s = 0; for (const i of piece) s += vb[i * S + 11]; return s / piece.length > 24; };
const area = (piece, size) => { let s = 0; for (let i = 0; i < piece.length; i += 3) { const [a, b, c] = [0, 1, 2].map((k) => pos(piece[i + k]).map((x, m) => x / U16 * size[m])), u = b.map((x, k) => x - a[k]), w = c.map((x, k) => x - a[k]); s += Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2; } return s; };
const verts = [], index = [], meta = {}; let nv = 0, ni = 0;
function add(rows_, t) { const base = nv, c = compact(rows_, S, t); verts.push(c.vb); for (const i of c.ix) index.push(i + base); nv += c.n; const at = [ni, t.length]; ni += t.length; return at; }
/** Fewer pieces, each one larger, so that the crown stays as dense as it was: hard parts keep their size, the smallest of them go. */
function thin(v, t, want) {
  const all = pieces(t), hard = [], leaf = []; for (const q of all) (leafy(q) ? leaf : hard).push(q); const nh = hard.reduce((s, q) => s + q.length / 3, 0), nl = leaf.reduce((s, q) => s + q.length / 3, 0), total = nh + nl; if (want >= total) return order(vb, hard, leaf);
  const forHard = Math.min(nh, Math.max(want * .22, Math.min(nh, 130))), keepL = Math.min(1, (want - forHard) / Math.max(nl, 1)), k = Math.min(3.2, 1 / Math.sqrt(keepL)); hard.sort((a, b) => area(b, v.size) - area(a, v.size)); const h = []; let n = 0; for (const q of hard) { if (n + q.length / 3 > forHard && n) continue; h.push(q); n += q.length / 3; }
  const mix = leaf.map((q) => [rnd(), q]).sort((a, b) => a[0] - b[0]), l = []; n = 0; for (const [, q] of mix) { if (n >= want - forHard) break; l.push(q); n += q.length / 3; }
  // bigger about their own middle: new rows
  const extra = [], from = []; for (const q of l) { const mid = [0, 0, 0]; for (const i of q) pos(i).forEach((x, m) => (mid[m] += x / q.length)); const to = new Map(); from.push(q.map((i) => { if (!to.has(i)) { const row = vb.slice(i * S, i * S + S), d = new DataView(row.buffer); pos(i).forEach((x, m) => d.setUint16(m * 2, Math.max(0, Math.min(U16, mid[m] + (x - mid[m]) * k)), true)); to.set(i, vbRows + extra.length); extra.push(row); } return to.get(i); })); }
  const rows_ = new Uint8Array(vb.length + extra.length * S); rows_.set(vb); extra.forEach((r, i) => rows_.set(r, vb.length + i * S)); return order(rows_, h, from);
}
const vbRows = vb.length / S;
function order(rows_, hard, leaf) { const h = hard.flat(), l = leaf.flat(); const [first, count] = add(rows_, [...h, ...l]); return [first, count, h.length]; } // twigs and bark first: a bare tree draws only them
for (const [name, [share, mid]] of Object.entries(TREES)) { const v = p.meta.variants[name], one = tris(v, 1), far = tris(v, 2); meta[name] = { kind: v.kind, lo: v.lo, size: v.size, height: v.height, radius: v.radius, lods: [thin(v, one, Math.round(one.length / 3 * share)), thin(v, one, mid), thin(v, far, 1e9)] }; }
for (const name of SMALL) { const v = p.meta.variants[name]; meta[name] = { kind: v.kind, lo: v.lo, size: v.size, height: v.height, radius: v.radius, lods: [2, 3, 4].map((l) => thin(v, tris(v, l), 1e9)), fine: thin(v, tris(v, 1), 1e9) }; } // fine: for the first few metres, where a frond has to have leaflets
for (const [name, ls] of Object.entries(HARD)) { const v = p.meta.variants[name]; meta[name] = { kind: v.kind, lo: v.lo, size: v.size, height: v.height, radius: v.radius, lods: ls.map((l) => thin(v, tris(v, l), 1e9)) }; }
for (const [name, o] of Object.entries(OWN)) { const r = rowsOf(o.levels, S); meta[name] = { kind: o.kind, lo: r.lo, size: r.size, height: r.height, radius: r.radius, lods: r.levels.map((l) => { const hard = o.kind === 'cactus' ? l.ix.length : 0, [a, b] = add(l.rows, l.ix); return [a, b, hard]; }) }; }
const all = new Uint8Array(nv * S); let o = 0; for (const b of verts) { all.set(b, o); o += b.length; }
const bytes = write(OUT, { plants: meta }, { vb: { data: all, stride: S }, ib: { data: Uint32Array.from(index), index: true } });
for (const [n, v] of Object.entries(meta)) console.log(n.padEnd(16), v.lods.map((l) => `${l[1] / 3} (${l[2] / 3} hard)`).join('  ')); console.log('corners', nv, 'triangles', ni / 3, 'file', (bytes / 1e6).toFixed(2), 'MB');
