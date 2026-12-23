// Writes the data files of Headlights ("HPK1"): a JSON header and arrays, everything gzipped at the end.
// Rows of a vertex buffer are stored column by column, each byte as the difference to the row above; indices as the distance from the highest one so far. That is what makes gzip small. src/core/pack.js undoes it.
import fs from 'node:fs'; import zlib from 'node:zlib';
export function rows(bytes, stride) { const n = bytes.length / stride, out = new Uint8Array(bytes.length); let o = 0; for (let c = 0; c < stride; c++) { let last = 0; for (let r = 0; r < n; r++) { const v = bytes[r * stride + c]; out[o++] = v - last; last = v; } } return out; }
export function indices(ix) { const n = ix.length, out = new Uint8Array(n * 4); let top = 0; for (let i = 0; i < n; i++) { const v = top - ix[i]; if (v < 0) throw new Error('indices must be in order of first use'); if (v === 0) top++; out[i] = v; out[n + i] = v >>> 8; out[2 * n + i] = v >>> 16; out[3 * n + i] = v >>> 24; } return out; }
const NAME = new Map([[Uint8Array, 'u8'], [Int8Array, 'i8'], [Uint16Array, 'u16'], [Int16Array, 'i16'], [Uint32Array, 'u32'], [Float32Array, 'f32']]);
export function write(path, meta, arrays) { // arrays: name -> { data, stride? (vertex rows), index? }
  const table = {}, blobs = []; let at = 0;
  for (const [k, a] of Object.entries(arrays)) {
    const raw = new Uint8Array(a.data.buffer, a.data.byteOffset, a.data.byteLength), b = a.index ? indices(a.data) : a.stride ? rows(raw, a.stride) : raw;
    table[k] = { type: a.index ? 'u32' : NAME.get(a.data.constructor), at, bytes: b.length, ...(a.stride ? { stride: a.stride } : {}), ...(a.index ? { index: 1 } : {}) }; blobs.push(b); at += b.length;
  }
  const head = Buffer.from(JSON.stringify({ meta, arrays: table })), size = Buffer.alloc(8); size.write('HPK1'); size.writeUInt32LE(head.length, 4);
  const z = zlib.gzipSync(Buffer.concat([size, head, ...blobs.map((b) => Buffer.from(b.buffer, b.byteOffset, b.byteLength))]), { level: 9 }); fs.writeFileSync(path, z); return z.length;
}
/** Triangles that use rows of `src` (stride bytes each) -> rows in order of first use, and the indices to them. */
export function compact(src, stride, tris) { const to = new Map(), out = [], ix = new Uint32Array(tris.length); for (let i = 0; i < tris.length; i++) { let n = to.get(tris[i]); if (n === undefined) { n = to.size; to.set(tris[i], n); out.push(tris[i]); } ix[i] = n; } const vb = new Uint8Array(out.length * stride); out.forEach((v, i) => vb.set(src.subarray(v * stride, v * stride + stride), i * stride)); return { vb, ix, n: out.length }; }
