// The film of RallyBench (its post.py and src/render/post/, MIT licence, (c) 2026 @matthewabides): how light becomes a picture. Three layers that see a little of each other's colour, a density curve, hues that shift with the density.
// The table of the film (assets/film.bin, 24 x 24 x 24 colours) is mixed once with the wishes for a place into a cube of colours; the drawing engines only look into that.
export const LOOKS = { // stops, hardness, richness, warmth, green; fit: how grey becomes bright, s (a + s (b + s c)) / (1 + s (d + s (e + s f))) with s = root of the light
  day: { ev: 2.7, contrast: 1.62, sat: 1.18, temp: .05, tint: -.06, fit: [0.4942, -1.3158, 8.0231, -0.4434, -0.1551, 7.9235] },
  seat: { ev: 2.93, contrast: 1.9, sat: 1.18, temp: .07, tint: -.12, fit: [0.4516, -1.4525, 7.7518, -0.7015, -0.2764, 7.6332] },
  night: { ev: 3.1, contrast: 1.35, sat: 1.05, temp: -.04, tint: 0, fit: [0.5834, -1.4545, 9.1702, -0.0361, -0.2490, 9.0914] },
  evening: { ev: 1.2, contrast: 1.45, sat: 1.12, temp: .08, tint: .03, fit: [0.5432, -1.3504, 8.2290, -0.2948, -0.1292, 8.1219] },
};
const LAYERS = [[.88, .085, .035], [.036, .905, .059], [.034, .076, .89]], WEIGHTS = [.3, .52, .18], COUPLE = [.26, .385], FADE = [5, 3.5], HARD = .35, A = 4, B = 3.5, ZERO = .5397, BELOW = .5613, ABOVE = .4939, GREY = 2.473931188, N = 24;
/** The cube is looked up at the fourth root of the light, from 0 to this. */
export const TOP = 1.6;
const mul = (a, b) => a.map((r) => b[0].map((_, j) => r.reduce((s, x, k) => s + x * b[k][j], 0)));
function balance(temp, tint) { const M = mul([[.4002, .7076, -.0808], [-.2263, 1.1653, .0457], [0, 0, .9182]], [[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]), [a, b, c] = M, x = (p, q) => [p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]], cols = [x(b, c), x(c, a), x(a, b)], det = a.reduce((s, v, i) => s + v * cols[0][i], 0), inv = [0, 1, 2].map((i) => cols.map((k) => k[i] / det)), k = [1 + .045 * temp - .02 * tint, 1 + .02 * tint, 1 - .17 * temp - .04 * tint], m = mul(inv, M.map((r, i) => r.map((v) => v * k[i]))), n = [.2126, .7152, .0722].reduce((s, w, i) => s + w * (m[i][0] + m[i][1] + m[i][2]), 0); return m.map((r) => r.map((v) => v / n)); }
/** n x n x n colours (blue slowest, red fastest) as RGBA for one look; t: the table as bytes. bright: how much brighter than usual. */
export function cubeOf(t, look, n, bright = 1) {
  const M = mul(LAYERS, balance(look.temp, look.tint)), out = new Uint8Array(n * n * n * 4), k = 1 + (look.contrast - 1) * HARD, cp = COUPLE[0] + COUPLE[1] * (look.sat - 1), g = Array.from({ length: n }, (_, i) => (i / (n - 1) * TOP) ** 4 * bright), add = GREY + 0, e = [0, 0, 0], u = [0, 0, 0]; let o = 0;
  for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    for (let q = 0; q < 3; q++) e[q] = Math.log2(Math.max(M[q][0] * g[x] + M[q][1] * g[y] + M[q][2] * g[z], 1e-6)) + add; const l = e[0] * WEIGHTS[0] + e[1] * WEIGHTS[1] + e[2] * WEIGHTS[2], c = cp * Math.min(1, Math.max(0, (FADE[0] - l) / FADE[1]));
    for (let q = 0; q < 3; q++) { const v = k * (e[q] + c * (e[q] - l)), up = v > 0, s = v / (up ? B : A); u[q] = Math.min(1, Math.max(0, ZERO + (up ? ABOVE : BELOW) * s / Math.sqrt(1 + s * s))) * (N - 1); }
    const i = Math.min(u[0] | 0, N - 2), j = Math.min(u[1] | 0, N - 2), h = Math.min(u[2] | 0, N - 2), a = u[0] - i, b = u[1] - j, d = u[2] - h, p = ((h * N + j) * N + i) * 3, Y = N * 3, Z = N * N * 3; for (let q = 0; q < 3; q++) { const T = (r) => t[p + r + q], m = (r) => (T(r) * (1 - a) + T(r + 3) * a) * (1 - b) + (T(r + Y) * (1 - a) + T(r + Y + 3) * a) * b; out[o++] = m(0) * (1 - d) + m(Z) * d + .5; } out[o++] = 255; }
  return out;
}
/** What such a cube adds to the curve of its greys: small numbers, so that a coarse cube is enough even without mixing its points. byte = (rest + 64) x .9 */
export function restOf(cube, n, [a, b, c, d, e, f]) { const out = new Uint8Array(cube.length), g = Float32Array.from({ length: n }, (_, i) => { const s = (i / (n - 1) * TOP) ** 2; return 255 * s * (a + s * (b + s * c)) / (1 + s * (d + s * (e + s * f))); }); let o = 0; for (let z = 0; z < n; z++) for (let y = 0; y < n; y++) for (let x = 0; x < n; x++, o += 4) { out[o] = Math.max(0, Math.min(255, (cube[o] - g[x] + 64) * .9 + .5)); out[o + 1] = Math.max(0, Math.min(255, (cube[o + 1] - g[y] + 64) * .9 + .5)); out[o + 2] = Math.max(0, Math.min(255, (cube[o + 2] - g[z] + 64) * .9 + .5)); } return out; }
