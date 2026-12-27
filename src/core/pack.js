// Reads what tools/convert wrote ("HPK1", see tools/convert/hpk.mjs), and everything else that build.py put into the page. Nothing is ever loaded from anywhere else.
const KIND = { u8: Uint8Array, i8: Int8Array, u16: Uint16Array, i16: Int16Array, u32: Uint32Array, f32: Float32Array };

/** The bytes of a file that sits in this page as text. The text is let go afterwards. */
export async function bytes(name) {
  const el = document.getElementById('file:' + name); if (!el) throw new Error('missing: ' + name); const text = (el.content ?? el).textContent.trim();
  if (Uint8Array.fromBase64) try { return Uint8Array.fromBase64(text); } catch { /* then the old way */ }
  try { return new Uint8Array(await (await fetch('data:application/octet-stream;base64,' + text)).arrayBuffer()); } // quick in browsers from before autumn 2025, but the browser remembers the whole address; and some have a limit for it
  catch { const s = atob(text), out = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i); return out; }
}
export const text = (name) => document.getElementById('file:' + name).textContent;
/** Gives back the memory of these arrays at once; nobody may use them any more. Otherwise it would lie around until the browser cleans up, and after a world has opened that is 300 MB. */
export const letGo = (...l) => { for (const a of l) try { (a.buffer ?? a).transfer?.(0); } catch { /* somebody holds it: then later */ } };
export async function picture(name) { const b = await bytes(name), file = new Blob([b], { type: 'image/webp' }); letGo(b); return createImageBitmap(file, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); }

export async function unzip(b) {
  if (typeof DecompressionStream === 'function') return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  return inflate(b); // browsers from before 2023
}
function inflate(src) { // RFC 1951, plain and slow
  let p = 10, bit = 0, hold = 0; const flags = src[3]; if (flags & 4) p += 2 + src[p] + src[p + 1] * 256; if (flags & 8) while (src[p++]); if (flags & 16) while (src[p++]); if (flags & 2) p += 2;
  const e = src.length, size = src[e - 4] + src[e - 3] * 256 + src[e - 2] * 65536 + src[e - 1] * 16777216, out = new Uint8Array(size); let o = 0;
  const bits = (n) => { while (bit < n) { hold |= src[p++] << bit; bit += 8; } const v = hold & ((1 << n) - 1); hold >>>= n; bit -= n; return v; };
  const tree = (len) => { const count = new Uint16Array(16), next = new Uint16Array(16), sym = []; for (const l of len) count[l]++; count[0] = 0; let c = 0; for (let i = 1; i < 16; i++) { c = (c + count[i - 1]) << 1; next[i] = c; } const map = new Map(); len.forEach((l, i) => { if (l) map.set((1 << l) | next[l]++, i); }); return map; };
  const read = (t) => { let c = 1; for (;;) { c = (c << 1) | bits(1); const s = t.get(c); if (s !== undefined) return s; } };
  const LB = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258], LE = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
  const DB = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577], DE = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
  for (let last = 0; !last;) {
    last = bits(1); const type = bits(2);
    if (type === 0) { hold = 0; bit = 0; const n = src[p] + src[p + 1] * 256; p += 4; out.set(src.subarray(p, p + n), o); o += n; p += n; continue; }
    let lt, dt; if (type === 1) { const l = []; for (let i = 0; i < 288; i++) l.push(i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8); lt = tree(l); dt = tree(new Array(30).fill(5)); }
    else { const nl = bits(5) + 257, nd = bits(5) + 1, nc = bits(4) + 4, cl = new Array(19).fill(0); [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15].slice(0, nc).forEach((k) => (cl[k] = bits(3))); const ct = tree(cl), l = []; while (l.length < nl + nd) { const s = read(ct); if (s < 16) l.push(s); else { const v = s === 16 ? l[l.length - 1] : 0; for (let n = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); n--;) l.push(v); } } lt = tree(l.slice(0, nl)); dt = tree(l.slice(nl)); }
    for (;;) { const s = read(lt); if (s === 256) break; if (s < 256) { out[o++] = s; continue; } const n = LB[s - 257] + bits(LE[s - 257]), d = read(dt), far = DB[d] + bits(DE[d]); for (let i = 0; i < n; i++, o++) out[o] = out[o - far]; }
  }
  return out;
}

export async function unpack(raw) {
  const d = await unzip(raw); letGo(raw); const size = new DataView(d.buffer, d.byteOffset).getUint32(4, true); if (String.fromCharCode(d[0], d[1], d[2], d[3]) !== 'HPK1') throw new Error('not one of our files');
  const head = JSON.parse(new TextDecoder().decode(d.subarray(8, 8 + size))), out = {};
  for (const [name, a] of Object.entries(head.arrays)) {
    const b = d.subarray(8 + size + a.at, 8 + size + a.at + a.bytes);
    if (a.index) { const n = b.length / 4, ix = new Uint32Array(n); let top = 0; for (let i = 0; i < n; i++) { const v = b[i] | (b[n + i] << 8) | (b[2 * n + i] << 16) | (b[3 * n + i] << 24); ix[i] = top - v; if (v === 0) top++; } out[name] = ix; }
    else if (a.stride) { const s = a.stride, n = b.length / s, r = new Uint8Array(b.length); let o = 0; for (let c = 0; c < s; c++) { let last = 0; for (let i = c; i < r.length; i += s) { last = (last + b[o++]) & 255; r[i] = last; } } out[name] = a.type === 'u8' ? r : new KIND[a.type](r.buffer); }
    else { const c = b.slice(); out[name] = new KIND[a.type](c.buffer); }
  }
  return { meta: head.meta, ...out };
}
export const pack = async (name) => unpack(await bytes(name));
/** Several albums as one shelf: a picture by its name; for a wall in which album it is, where in there, and what is known about it. */
export const shelf = (albums) => { const where = new Map(), walls = new Map(); for (const A of albums) { for (const n of A.names) if (n !== 'relief') where.set(n, A); A.meta.names.forEach((n, i) => walls.set(n, { A, i, size: A.meta.sizes[i] })); } return { get: (n) => where.get(n).get(n), wall: (n) => walls.get(n), plain: albums[0].meta.plain }; };
/** Many pictures in one file (tools/facades/pack.py): { meta, names, get(name) }: each is only opened when somebody asks for it. */
export async function album(name) { const d = await bytes(name), size = new DataView(d.buffer, d.byteOffset).getUint32(4, true); if (String.fromCharCode(d[0], d[1], d[2], d[3]) !== 'HPP1') throw new Error('not one of our files'); const head = JSON.parse(new TextDecoder().decode(d.subarray(8, 8 + size))), at = 8 + size, files = new Map(head.files.map(([n, a, b]) => [n, new Blob([d.slice(at + a, at + a + b)], { type: 'image/webp' })])); return { meta: head.meta, names: head.files.map(([n]) => n), get: (n) => createImageBitmap(files.get(n), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }) }; }
