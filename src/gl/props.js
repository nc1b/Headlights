// What stands about in the city: hydrants, bins, tables, benches, parasols, lamps (assets/props.bin, tools/coast/props.py). Single things in three levels of detail; only those near the eye are drawn.
import { bytes, unzip } from '../core/pack.js';
const CELL = 32, key = (x, y) => (Math.floor(x / CELL) + 4096) * 8192 + Math.floor(y / CELL) + 4096;
export async function loadProps() { const d = await unzip(await bytes('props.bin')), n = new DataView(d.buffer, d.byteOffset).getUint32(4, true); if (String.fromCharCode(...d.subarray(0, 4)) !== 'PRP1') throw new Error('not one of our files'); return { kinds: JSON.parse(new TextDecoder().decode(d.subarray(8, 8 + n))).props, blob: d.slice(8 + n) }; }
/** How far each level of detail goes, for the four levels of the picture; our own engine takes less. */
const CARD = [[14, 34, 75], [20, 48, 110], [30, 75, 160], [48, 120, 220]], OWN = [[5, 15, 46], [7, 22, 62], [10, 30, 85], [16, 44, 120]];

export class Props {
  constructor(things, pack) { this.T = things; this.pack = pack; this.meshes = new Map(); this.grid = new Map(); this.all = []; this.near = []; }
  /** Which sheets of pictures these things need (tools/coast/props.py): numbers from 0. */
  sheetsOf(list) { const all = new Set(); for (const k of new Set(list.map((p) => p.k))) { const K = this.pack.kinds[k], b = this.pack.blob; if (!K.sheets) { const s = K.sheets = new Set(); for (const [at, n] of K.lods) for (let i = 0; i < n; i++) { const o = at + i * 22; if (b[o + 13] < 128) s.add(b[o + 14]); } } for (const s of K.sheets) all.add(s); } return [...all].sort((a, b) => a - b); }
  /** list: { k (which), x, y, z, yaw, tint } */
  open(list) { for (const m of this.meshes.values()) this.T.drop(m); this.meshes.clear(); this.grid.clear(); this.near.length = 0; this.all = list ?? []; for (const p of this.all) { const c = Math.cos(p.yaw), s = Math.sin(p.yaw), m = p.m = new Float32Array(16); m[0] = c; m[1] = -s; m[4] = s; m[5] = c; m[10] = m[15] = 1; m[12] = p.x; m[13] = p.y; m[14] = p.z; p.gone = false; p.r = this.pack.kinds[p.k].r; const k = key(p.x, p.y); (this.grid.get(k) ?? this.grid.set(k, []).get(k)).push(p); } }
  mesh(k, l, tint) {
    const id = `${k}/${l}/${tint ?? ''}`; let m = this.meshes.get(id); if (m) return m; const [at, n, ia, many] = this.pack.kinds[k].lods[l], b = this.pack.blob, v = new DataView(b.buffer, b.byteOffset), rows = new ArrayBuffer(n * 28), f = new Float32Array(rows), s = new Int8Array(rows), u = new Uint8Array(rows), ix = new Uint32Array(many), T = tint ?? [255, 255, 255];
    for (let i = 0; i < n; i++) { const o = at + i * 22, q = i * 7, B = q * 4, how = v.getInt8(o + 13), len = 63.5 + 63.5 * b[o + 9] / 255; f[q] = v.getInt16(o, true) / 3000; f[q + 1] = v.getInt16(o + 2, true) / 3000; f[q + 2] = v.getInt16(o + 4, true) / 3000; for (let c = 0; c < 3; c++) { s[B + 12 + c] = v.getInt8(o + 6 + c) / 127 * (how < 0 ? 127 : len); /* how long it is: how much sky this corner sees */ u[B + 16 + c] = b[o + 10 + c] * (how > 0 ? T[c] / 255 : 1); } if (how < 0) { s[B + 15] = 0; u[B + 19] = 0; f[q + 5] = f[q + 6] = -1; } else { s[B + 15] = 126; u[B + 19] = 40 + this.T.sheetAt(b[o + 14]); f[q + 5] = v.getUint16(o + 16, true) / 65535; f[q + 6] = v.getUint16(o + 18, true) / 65535; } }
    for (let i = 0; i < many; i++) ix[i] = v.getUint16(ia + i * 2, true); m = this.T.rowsMesh(new Uint8Array(rows), ix); this.meshes.set(id, m); return m;
  }
  /** Before a picture: what is near enough, each as fine as it has to be. */
  gather(eye, fwd, tier, own) {
    const L = (own ? OWN : CARD)[tier], out = this.near; out.length = 0; if (!this.all.length) return; const far = L[2], n = Math.ceil(far / CELL); for (let j = -n; j <= n; j++) for (let i = -n; i <= n; i++) for (const p of this.grid.get(key(eye[0] + i * CELL, eye[1] + j * CELL)) ?? []) { if (p.gone) continue; const x = p.x - eye[0], y = p.y - eye[1], d = Math.sqrt(x * x + y * y), far_ = p.r > 3 ? far * 1.7 : far; if (d > far_ || x * fwd[0] + y * fwd[1] < -4 - p.r) continue; const k = d / (p.r > 3 ? 2 : p.r > 1.3 ? 1.4 : 1); out.push({ mesh: this.mesh(p.k, k < L[0] ? 0 : k < L[1] ? 1 : 2, p.tint), m: p.m, r: p.r, d }); } out.sort((a, b) => a.d - b.d); if (out.length > 420) out.length = 420;
  }
}
