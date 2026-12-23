// Numbers, vectors, matrices, chance. World: X east, Y north, Z up, metres. Cars: X right, Y forward, Z up. Headings: 0 = north, clockwise.
// The world is built from a code on every computer by itself, so everything it is made from has to come out the same everywhere, to the last bit.
// Browsers may differ in Math.sin and friends; + - * / and Math.sqrt are exact by standard. That's why dsin, dcos, dexp, datan2 are here: the world and the physics use only them.
export const TAU = Math.PI * 2, HALF = Math.PI / 2;
export const clamp = (x, a, b) => (x < a ? a : x > b ? b : x), mix = (a, b, t) => a + (b - a) * t, clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
export const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const toward = (x, goal, step) => (x < goal ? Math.min(goal, x + step) : Math.max(goal, x - step));
export const wrap = (a) => { a = (a + Math.PI) % TAU; return a < 0 ? a + Math.PI : a - Math.PI; }; // an angle into -pi..pi
export const ease = (dt, tau) => 1 - Math.exp(-dt / tau); // share of the way that something slow goes in dt seconds

export function dsin(x) { // folded into -pi/2..pi/2, then a series: 1e-9
  x -= TAU * Math.floor(x / TAU + .5); if (x > HALF) x = Math.PI - x; else if (x < -HALF) x = -Math.PI - x; const y = x * x;
  return x * (1 - y / 6 * (1 - y / 20 * (1 - y / 42 * (1 - y / 72 * (1 - y / 110 * (1 - y / 156))))));
}
export const dcos = (x) => dsin(x + HALF);
export function datan2(y, x) {
  const a = Math.abs(x), b = Math.abs(y); if (a + b === 0) return 0; let t = Math.min(a, b) / Math.max(a, b), base = 0; if (t > .41421356237) { t = (t - 1) / (t + 1); base = Math.PI / 4; } const z = t * t;
  let r = base + t * (1 - z * (1 / 3 - z * (1 / 5 - z * (1 / 7 - z * (1 / 9 - z * (1 / 11 - z * (1 / 13 - z * (1 / 15 - z / 17)))))))); if (b > a) r = HALF - r; if (x < 0) r = Math.PI - r; return y < 0 ? -r : r;
}
export function dexp(x) { const n = Math.floor(x + .5), f = x - n; let r = 1, e = Math.E, k = Math.abs(n); while (k) { if (k & 1) r *= e; e *= e; k >>= 1; } if (n < 0) r = 1 / r; return r * (1 + f * (1 + f / 2 * (1 + f / 3 * (1 + f / 4 * (1 + f / 5 * (1 + f / 6 * (1 + f / 7 * (1 + f / 8)))))))); }
export function dpow(x, p) { if (x <= 0) return 0; let k = 0; while (x > 1.41421356) { x /= 2; k++; } while (x < .70710678) { x *= 2; k--; } const y = (x - 1) / (x + 1), z = y * y; return dexp(p * (2 * y * (1 + z * (1 / 3 + z * (1 / 5 + z * (1 / 7 + z * (1 / 9 + z / 11))))) + k * .6931471805599453)); }

/** Whole-number mixing: a good hash of up to four whole numbers, 0 .. 2^32. */
export function hash(a, b = 0, c = 0, d = 0) { let h = Math.imul(a ^ 0x9e3779b9, 0x85ebca6b); h = Math.imul((h ^ (h >>> 13)) + b, 0xc2b2ae35); h = Math.imul((h ^ (h >>> 16)) + c, 0x27d4eb2f); h = Math.imul((h ^ (h >>> 15)) + d, 0x165667b1); h ^= h >>> 13; h = Math.imul(h, 0x85ebca6b); return (h ^ (h >>> 16)) >>> 0; }
export const hash01 = (a, b, c, d) => hash(a, b, c, d) / 4294967296;
/** A chain of chances that always goes the same way from the same seed. */
export class Dice {
  constructor(...seed) { this.s = hash(...seed) || 1; }
  next() { let t = (this.s = (this.s + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  range(a, b) { return a + (b - a) * this.next(); }
  int(n) { return Math.floor(this.next() * n); }
  pick(list) { return list[this.int(list.length)]; }
  chance(p) { return this.next() < p; }
  sign() { return this.next() < .5 ? -1 : 1; }
  mix(list) { for (let i = list.length - 1; i > 0; i--) { const j = this.int(i + 1), t = list[i]; list[i] = list[j]; list[j] = t; } return list; }
}
/** Smooth noise, about -1..1, one bump per unit. */
export function noise(x, y, seed) {
  const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * u * (u * (u * 6 - 15) + 10), b = v * v * v * (v * (v * 6 - 15) + 10);
  const g = (p, q) => { const h = hash(i + p, j + q, seed) & 15, X = u - p, Y = v - q; return h < 4 ? (h & 1 ? X + Y : X - Y) : h < 8 ? (h & 1 ? -X + Y : -X - Y) : h < 12 ? (h & 1 ? X * 1.4142 : -X * 1.4142) : h & 1 ? Y * 1.4142 : -Y * 1.4142; };
  return mix(mix(g(0, 0), g(1, 0), a), mix(g(0, 1), g(1, 1), a), b);
}
export function hills(x, y, seed, octaves, fall = .5) { let s = 0, a = 1, n = 0; for (let k = 0; k < octaves; k++) { s += a * noise(x, y, seed + k * 101); n += a; a *= fall; const t = x * 1.6 - y * 1.2; y = x * 1.2 + y * 1.6; x = t; } return s / n; }

// ---- vectors are plain arrays of three; matrices are Float32Array(16), columns first
export const V = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k], mad: (a, b, k) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len: (a) => Math.hypot(a[0], a[1], a[2]), dist: (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]),
  norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mix: (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)],
};
export const M = {
  make: () => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; return m; },
  /** columns: right, forward, up, place */
  axes(m, x, y, z, p, s = 1) { m[0] = x[0] * s; m[1] = x[1] * s; m[2] = x[2] * s; m[3] = 0; m[4] = y[0] * s; m[5] = y[1] * s; m[6] = y[2] * s; m[7] = 0; m[8] = z[0] * s; m[9] = z[1] * s; m[10] = z[2] * s; m[11] = 0; m[12] = p[0]; m[13] = p[1]; m[14] = p[2]; m[15] = 1; return m; },
  mul(o, a, b) { for (let c = 0; c < 4; c++) { const x = b[c * 4], y = b[c * 4 + 1], z = b[c * 4 + 2], w = b[c * 4 + 3]; T[c * 4] = a[0] * x + a[4] * y + a[8] * z + a[12] * w; T[c * 4 + 1] = a[1] * x + a[5] * y + a[9] * z + a[13] * w; T[c * 4 + 2] = a[2] * x + a[6] * y + a[10] * z + a[14] * w; T[c * 4 + 3] = a[3] * x + a[7] * y + a[11] * z + a[15] * w; } o.set(T); return o; },
  point: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]],
  turn: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2], m[1] * p[0] + m[5] * p[1] + m[9] * p[2], m[2] * p[0] + m[6] * p[1] + m[10] * p[2]],
  unturn: (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2], m[4] * p[0] + m[5] * p[1] + m[6] * p[2], m[8] * p[0] + m[9] * p[1] + m[10] * p[2]], // back out of a pure turn
  /** attitude = turn about up by -yaw, then nose up by pitch, then roll to the right */
  attitude(m, yaw, pitch, roll, p = [0, 0, 0]) {
    const a = Math.sin(yaw), b = Math.cos(yaw), c = Math.sin(pitch), d = Math.cos(pitch), e = Math.sin(roll), f = Math.cos(roll), x0 = [b, -a, 0], y = [a * d, b * d, c], u = [-a * c, -b * c, d];
    return M.axes(m, [x0[0] * f - u[0] * e, x0[1] * f - u[1] * e, x0[2] * f - u[2] * e], y, [u[0] * f + x0[0] * e, u[1] * f + x0[1] * e, u[2] * f + x0[2] * e], p);
  },
  view(m, x, y, z) { m[0] = x[0]; m[4] = x[1]; m[8] = x[2]; m[1] = z[0]; m[5] = z[1]; m[9] = z[2]; m[2] = -y[0]; m[6] = -y[1]; m[10] = -y[2]; m[3] = m[7] = m[11] = m[12] = m[13] = m[14] = 0; m[15] = 1; return m; }, // the eye sits in the origin and looks along y
  lens(m, fovY, aspect, near, far) { const f = 1 / Math.tan(fovY / 2); m.fill(0); m[0] = f / aspect; m[5] = f; m[10] = (far + near) / (near - far); m[11] = -1; m[14] = 2 * far * near / (near - far); return m; },
  flat(m, w, h, near, far) { m.fill(0); m[0] = 1 / w; m[5] = 1 / h; m[10] = -2 / (far - near); m[14] = -(far + near) / (far - near); m[15] = 1; return m; },
};
const T = new Float32Array(16);
/** Turn an axis pair (forward, up) into three right-angled ones. */
export function axesOf(fwd, up = [0, 0, 1]) { const y = V.norm(fwd); let x = V.cross(y, up); if (V.len(x) < 1e-5) x = [1, 0, 0]; x = V.norm(x); return [x, y, V.cross(x, y)]; }
