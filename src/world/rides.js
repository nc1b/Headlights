// Tracks on which something runs by itself: up a hill on a chain, down again as it likes.
/** From places all around (each with the way that is up there): how far it is along them, and when a train gets there. */
export function trackOf(P, up) {
  const n = P.length, at = new Float64Array(n + 1), when = new Float64Array(n + 1), top = Math.max(...P.map((p) => p[2])); for (let i = 0; i < n; i++) { const a = P[i], b = P[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); at[i + 1] = at[i] + l; }
  const peak = P.findIndex((p) => p[2] === top); for (let i = 0; i < n; i++) { const fall = top - P[i][2], v = i < peak ? (P[i + 1][2] - P[i][2] > .02 ? 3.2 : 4.5) : Math.min(24, Math.sqrt(9 + 2 * 9.81 * fall * (.86 - .30 * (i - peak) / (n - peak)))); when[i + 1] = when[i] + (at[i + 1] - at[i]) / v; } return { P, up, at, when, n, long: at[n], round: when[n] };
}
const find = (a, x) => { let lo = 0, hi = a.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (a[m] <= x) lo = m; else hi = m; } return lo; };
/** Metres along the track after t seconds. */
export function rideAt(T, t) { const x = ((t % T.round) + T.round) % T.round, i = find(T.when, x); return T.at[i] + (T.at[i + 1] - T.at[i]) * (x - T.when[i]) / (T.when[i + 1] - T.when[i] || 1); }
/** Where that is and how one sits there. */
export function onTrack(T, s) {
  const x = ((s % T.long) + T.long) % T.long, i = find(T.at, x), j = (i + 1) % T.n, f = (x - T.at[i]) / (T.at[i + 1] - T.at[i] || 1), mix = (a, b) => [0, 1, 2].map((k) => a[k] + (b[k] - a[k]) * f), norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((q) => q / l); }, a = T.P[(i + T.n - 1) % T.n], b = T.P[i], c = T.P[j], d = T.P[(j + 1) % T.n], fwd = norm(mix([0, 1, 2].map((k) => c[k] - a[k]), [0, 1, 2].map((k) => d[k] - b[k]))), u = mix(T.up[i], T.up[j]), right = norm([fwd[1] * u[2] - fwd[2] * u[1], fwd[2] * u[0] - fwd[0] * u[2], fwd[0] * u[1] - fwd[1] * u[0]]), up = [right[1] * fwd[2] - right[2] * fwd[1], right[2] * fwd[0] - right[0] * fwd[2], right[0] * fwd[1] - right[1] * fwd[0]]; return { p: mix(b, c), fwd, right, up };
}
