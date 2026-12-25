// The pictures of all plants (tools/flora/: trees and undergrowth of RallyBench, CC BY 4.0, @matthewabides, photographed from the side) made ready for the drawing engines, in the colours of a land.
import { bytes, picture } from '../core/pack.js';
const SIZES = 5, sheet = (w, h) => Object.assign(document.createElement('canvas'), { width: w, height: h });
/** All sets of pictures: the wood, and the palms and hedges of the coast (tools/coast/plants.py). */
export const loadFlora = (soft) => Promise.all(['flora', 'coast'].map((name) => loadSet(name, soft)));
/** The set that has pictures of this plant. */
export const setOf = (F, name) => F.find((s) => s.meta.kinds[name]);
/** soft: as plain numbers for our own engine, otherwise as pictures for the graphics card. */
async function loadSet(name, soft) {
  const meta = JSON.parse(new TextDecoder().decode(await bytes(name + '.bin'))), [a, b] = await Promise.all([picture(name + '.webp'), picture(name + '-light.webp')]); const get = (p) => { const c = sheet(p.width, p.height), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(p, 0, 0); const d = g.getImageData(0, 0, p.width, p.height).data; p.close?.(); return d; }, W = b.width, H = b.height, l = get(b); if (!soft) { const w = W / 3, light = new Uint8Array(w * H * 4); for (let y = 0; y < H; y++) for (let x = 0; x < w; x++) { const o = (y * w + x) * 4, i = (y * W + x) * 4; light[o] = l[i]; light[o + 1] = l[i + w * 4]; light[o + 2] = l[i + w * 8]; light[o + 3] = 255; } return { meta, a, light, half: [w, H] }; } /* for a card: three greys as one picture */
  const light = new Uint8Array(l.length / 4); for (let i = 0; i < light.length; i++) light[i] = l[i * 4]; return { meta, rgba: get(a), light };
}
const LIN = Float32Array.from({ length: 256 }, (_, i) => (i / 255) ** 2.2 * .7), R7 = Uint8Array.from({ length: 1025 }, (_, i) => Math.round(Math.sqrt(i / 1024) * 127)), R5 = Uint8Array.from({ length: 1025 }, (_, i) => Math.round(Math.sqrt(i / 1024) * 31)), R4 = Uint8Array.from({ length: 1025 }, (_, i) => Math.round(Math.sqrt(i / 1024) * 15));
/** For native/plants.h: all pictures of these kinds in up to five sizes, 32 bits for a point. kinds: names; land: colours of leaves; best_: 0 = also the largest size; small: people only half as large. */
export function packFlora(F, kinds, land, best_, small = false) {
  const parts = [], ends = [], pics = [], info = []; let off = 0, rows = 0; const tone = (L, white) => ({ m: L, plain: L.every((v, i) => v === (i % 4 ? 0 : 1)) && !white }), leaf = tone(land.leaf, land.snow), needle = tone(land.needle, land.snow), char = land.char ? .34 : 1, snow = land.snow ?? 0;
  for (const name of kinds) {
    const { meta, rgba, light } = setOf(F, name) ?? F[0], W = meta.size[0], lw = W / 2, K = meta.kinds[name], best = small && K?.tree > 1 ? Math.max(1, best_) : best_, first = pics.length / 5 / SIZES; if (!K) { info.push([0, 0, 0, 0, 0, 0]); continue; } info.push([first, K.at.length, K.wide, K.high, K.low, K.tree > 1 ? 4 : K.tree ? (K.leaf === 'none' ? 3 : K.leaf === 'needle' ? 2 : 1) : 0]); /* 1 leaves, 2 needles, 3 bare, 4 somebody: never the wrong way round */ const M = K.leaf === 'needle' ? needle : K.leaf === 'none' ? { plain: !snow } : leaf, m = M.m;
    for (const [page, x0, y1, w, h] of K.at) {
      const y0 = page * 2048 + y1, n = w * h; let r = new Float32Array(n), g = new Float32Array(n), b = new Float32Array(n), a = new Float32Array(n), u = new Float32Array(n), f = new Float32Array(n), v_ = new Float32Array(n), cw = w, ch = h, area = 0;
      for (let y = 0; y < h; y++) for (let x = 0, o = y * w, i = ((y0 + y) * W + x0) * 4, q = ((y0 + y) >> 1) * lw * 3; x < w; x++, o++, i += 4) { const al = rgba[i + 3]; if (al < 6) continue; const k = al / 255, j = q + ((x0 + x) >> 1); let R = LIN[rgba[i]], G = LIN[rgba[i + 1]], B = LIN[rgba[i + 2]]; const U = light[j] / 255, V = light[j + lw] / 255, t = light[j + 2 * lw] / 255; if (!M.plain) { if (m && t > .02) { const p = Math.max(0, m[0] * R + m[1] * G + m[2] * B), s = Math.max(0, m[3] * R + m[4] * G + m[5] * B), v = Math.max(0, m[6] * R + m[7] * G + m[8] * B); R += (p - R) * t; G += (s - G) * t; B += (v - B) * t; } if (snow) { const s = snow * Math.min(1, Math.max(0, (U * U * .7 - .13) * 5)); R += (.60 - R) * s; G += (.64 - G) * s; B += (.70 - B) * s; } } if (char !== 1) { const m = (R + G + B) * .27; R = (R * .18 + m) * char; G = (G * .18 + m) * char; B = (B * .18 + m) * char; } r[o] = R * k; g[o] = G * k; b[o] = B * k; a[o] = k; u[o] = U * U * k; f[o] = V * V * k; v_[o] = K.tree && t < .3 ? k : 0; if (al > 115) area++; }
      for (let l = 0; l < SIZES; l++) {
        if (l) { const p = Math.max(1, cw >> 1), q = Math.max(1, ch >> 1), to = [r, g, b, a, u, f, v_].map((s) => { const d = new Float32Array(p * q); for (let y = 0; y < q; y++) for (let x = 0; x < p; x++) { const i = Math.min(y * 2, ch - 1) * cw + Math.min(x * 2, cw - 1), j = Math.min(y * 2 + 1, ch - 1) * cw + Math.min(x * 2, cw - 1), e = cw > 1 ? 1 : 0; d[y * p + x] = (s[i] + s[i + e] + s[j] + s[j + e]) * .25; } return d; }); [r, g, b, a, u, f, v_] = to; cw = p; ch = q; }
        const skip = l < best, from = skip ? ch : l === 0 && K.tree && K.high > 5 ? Math.floor(ch * .5) : 0; pics.push(off, cw, ch, rows, from); if (skip) { for (let y = 0; y < ch; y++) ends.push(0, 0); rows += ch * 2; continue; }
        // how much has to be there for a point to count, so that small sizes stay as dense as the large one
        let least = .45; if (l) { const goal = area / (w * h); let d = 1; for (const t of [.12, .18, .25, .33, .42, .5]) { let c = 0; for (let i = 0; i < a.length; i++) if (a[i] > t) c++; const e = Math.abs(c / a.length - goal); if (e < d) { d = e; least = t; } } }
        const out = new Uint32Array(cw * (ch - from)); for (let y = 0; y < ch; y++) { let lo = cw, hi = 0; if (y >= from) for (let x = 0, i = y * cw, o = (y - from) * cw; x < cw; x++, i++, o++) { const k = a[i]; if (k <= least) continue; if (x < lo) lo = x; hi = x + 1; const e = 1024 / k, c = e / .7, q = (v) => (v > 1024 ? 1024 : v | 0); out[o] = (R7[q(r[i] * c)] | R7[q(g[i] * c)] << 7 | R7[q(b[i] * c)] << 14 | R5[q(u[i] * e)] << 21 | (v_[i] > k * .5 ? 1 << 26 : 0) | R4[q(f[i] * e)] << 27 | 1 << 31) >>> 0; } ends.push(hi ? lo : 0, hi); }
        pics[pics.length - 5] = off - from * cw; parts.push(out); off += out.length; rows += ch * 2;
      }
    }
  }
  const px = new Uint32Array(off); let o = 0; for (const p of parts) { px.set(p, o); o += p.length; } return { px, ends: Uint16Array.from(ends), pics: Int32Array.from(pics), kinds: Float32Array.from(info.flat()) };
}
