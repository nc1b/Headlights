// Reads the VPK1 data files of RallyBench (their format is described in docs/ASSETS.md of that repository). Needs: npm i meshoptimizer
import fs from 'node:fs'; import zlib from 'node:zlib'; import { MeshoptDecoder } from 'meshoptimizer/decoder';
await MeshoptDecoder.ready;
const KIND = { u8: Uint8Array, i8: Int8Array, u16: Uint16Array, i16: Int16Array, u32: Uint32Array, i32: Int32Array, f32: Float32Array, f16: Uint16Array };
export function load(path) {
  const d = fs.readFileSync(path), n = d.readUInt32LE(4), head = JSON.parse(d.subarray(8, 8 + n).toString());
  return { meta: head.meta, arrays: head.arrays, get(name) {
    const e = head.arrays[name], at = 8 + n + e.offset, raw = d.subarray(at, at + e.bytes); let out;
    if (e.codec === 'raw') out = Uint8Array.from(raw);
    else { const z = new Uint8Array(zlib.gunzipSync(raw)); if (e.codec === 'gz') out = z; else { out = new Uint8Array(e.count * e.stride); (e.codec === 'mvgz' ? MeshoptDecoder.decodeVertexBuffer : MeshoptDecoder.decodeIndexBuffer)(out, e.count, e.stride, z); } }
    return new KIND[e.dtype](out.buffer, out.byteOffset, out.byteLength / KIND[e.dtype].BYTES_PER_ELEMENT);
  } };
}
