// What a tree looks like from very close, when its picture has no more to show: a carpet of real leaves, and one of spruce twigs. Every point knows how far it is to the middle of its leaf; there the picture is asked for the colour, and so the blocks of the picture turn into leaves.
import { Dice } from '../core/math.js';
/** Points per side, points per metre: one carpet is 1.6 m wide and goes on without a seam. Leaves to the left, twigs to the right. */
export const LEAF = 256, LEAF_M = 160;
let have = null;
/** Bytes: way to the middle of the leaf in x and y (128 = none, 8 = one point), light (128 = as in the picture), 255. */
export function leafCarpet() {
  if (have) return have; const N = LEAF, M = N - 1, out = new Uint8Array(N * 2 * N * 4), d = new Dice(4711, 3); let left = N * N, side = 0; // from front to back: what lies behind needs no work
  const each = (cx, cy, R, f) => { const X = Math.floor(cx), Y = Math.floor(cy); for (let y = -R; y <= R; y++) { const row = (((Y + y) & M) * 2 + side) * N; for (let x = -R; x <= R; x++) { const o = (row + ((X + x) & M)) * 4; if (out[o + 3]) continue; const l = f(x, y); if (l <= 0) continue; out[o] = 128 - x * 8 * f.k; out[o + 1] = 128 - y * 8 * f.k; out[o + 2] = Math.min(255, l * 128); out[o + 3] = 255; left--; } } };
  for (let i = 0; i < 6000 && left > 900; i++) { // broad leaves: they hang, two halves, a rib, a serrated edge
    const L = d.range(9, 13.5) * (i > 2200 ? 1.3 : 1), W = L * d.range(.62, .84), a = d.range(-1.15, 1.15), c = Math.cos(a), s = Math.sin(a), lie = d.range(.62, 1.22) * (i > 2200 ? .8 : 1), half = d.range(-.16, .16), H = L / 2, f = (x, y) => { const u = (x * s + y * c) / H; if (u > 1 || u < -1) return 0; const v = x * c - y * s, q = Math.abs(v), w = W / 2 * Math.pow(1 - u * u, .62) * (1 - .30 * u) + .45 * Math.sin(u * 13); if (q > w) return 0; return lie * (1 + (v > 0 ? half : -half)) * (q < .55 ? 1.16 : 1) * (q > .72 * w ? .84 : 1); }; f.k = 1; each(d.next() * N, d.next() * N, Math.ceil(H) + 1, f);
  }
  left = N * N; side = 1; for (let i = 0; i < 3000 && left > 900; i++) { // twigs of a spruce: they reach out to both sides and droop, needles stand off them
    const L = d.range(20, 34), W = d.range(6.5, 9.5), a = (d.next() < .5 ? 1 : -1) * d.range(.9, 1.75), c = Math.cos(a), s = Math.sin(a), lie = d.range(.55, 1.2) * (i > 900 ? .8 : 1), H = L / 2, ph = d.next() * 3, f = (x, y) => { const v = x * c - y * s, q = Math.abs(v); if (q > W / 2) return 0; const u = (x * s + y * c) / H; if (u > 1 || u < -1) return 0; const w = W / 2 * Math.min(1, (1 - u) * 2.2 + .15) * Math.min(1, (1 + u) * 3 + .3); if (q > w) return 0; const comb = ((u * H - q * .75 + ph) / 2.6 % 1 + 1) % 1; if (q > .8 && comb > .66) return 0; return lie * (q < .8 ? .62 : .82 + .42 * q / w); }; f.k = .55; each(d.next() * N, d.next() * N, Math.ceil(H) + 1, f);
  }
  for (let o = 0; o < out.length; o += 4) if (!out[o + 3]) { out[o] = out[o + 1] = 128; out[o + 2] = 66; out[o + 3] = 255; } return have = out;
}
