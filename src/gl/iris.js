// The eye gets used to the shade: under trees and between houses more light is let in, slowly, out in the sun less again.
import { TILE } from '../world/plants.js';
import { clamp } from '../core/math.js';
export class Iris {
  constructor() { this.now = 0; this.want = 0; this.next = 0; this.world = null; }
  /** How much longer the film is exposed, in stops. sun: towards it; lum: how bright the sun, how bright the sky is. */
  step(scene, cam, dt, sun, lum) {
    const fresh = this.world !== scene.ground; if (fresh) this.soon = 3; this.soon -= dt; if (lum[0] < .35 || sun[2] < .12) { this.now = 0; this.world = null; return 0; } this.next -= dt; if (fresh || this.next <= 0) { this.next = this.soon > 0 ? .1 : .28; this.want = clamp(Math.log2((lum[0] * .75 * sun[2] + lum[1]) / Math.max(.02, this.light(scene, cam, sun, lum))) * .5, -.15, .95); } this.now = fresh ? this.want : this.now + (this.want - this.now) * (1 - Math.exp(-dt / (this.soon > 0 ? .3 : 1.1))); this.world = scene.ground; return this.now;
  }
  /** Average over places on the ground before the eye: does the sun get there, and how much of the sky? */
  light(scene, cam, sun, lum) {
    const G = scene.ground, P = scene.plants, e = cam.eye, l = Math.hypot(cam.fwd[0], cam.fwd[1]) || 1, fx = cam.fwd[0] / l, fy = cam.fwd[1] / l, h = Math.hypot(sun[0], sun[1]) || 1e-3, sx = sun[0] / h, sy = sun[1] / h, rise = sun[2] / h, wood = !!scene.look.wood, far = Math.min(60, 24 / Math.max(rise, .2)); let sum = 0, all = 0, seen = null;
    const trees = () => { if (seen) return seen; seen = []; if (!P.scatter) return seen; const cx = e[0] + fx * 14 + sx * far * .4, cy = e[1] + fy * 14 + sy * far * .4, x0 = Math.floor((cx - 34) / TILE), x1 = Math.floor((cx + 34) / TILE), y0 = Math.floor((cy - 34) / TILE), y1 = Math.floor((cy + 34) / TILE); for (let j = y0; j <= y1; j++) for (let i = x0; i <= x1; i++) for (const g of P.tiles.get((i + 4096) * 8192 + j + 4096)?.trees ?? []) { const k = P.kinds[g.id], c = k.card; if (!c || c.high < 3 || c.leaf === 'none') continue; const d = g.data, f = g.f ??= new Float32Array(d.buffer); for (let q = 0; q < d.length; q += 4) { const s = (d[q + 3] >> 8 & 255) * .025; if (s) seen.push(f[q], f[q + 1], f[q + 2] + c.high * s * .22, f[q + 2] + c.high * s, c.wide * .42 * s); } } return seen; };
    for (let i = 0; i < 14; i++) { const d = 3 + i * i * .22, a = ((i * 5) % 7 - 3) * .13, x = e[0] + (fx * Math.cos(a) - fy * Math.sin(a)) * d, y = e[1] + (fy * Math.cos(a) + fx * Math.sin(a)) * d, z = G.height(x, y) + .3, open = G.dusk(G.hit.over), w = 1 / (1 + i * .12); let lit = G.shade ? clamp(G.shade.at(x, y, z), 0, 1) : 1; if (lit > .1 && wood) { const T = trees(); for (let q = 0; q < T.length; q += 5) { const dx = T[q] - x, dy = T[q + 1] - y, t = dx * sx + dy * sy; if (t < -1 || t > far) continue; const off = Math.abs(dx * sy - dy * sx), u = (z + t * rise - T[q + 2]) / (T[q + 3] - T[q + 2]); if (u > 0 && u < 1 && off < T[q + 4] * (1.15 - u)) { lit *= .25; if (lit < .08) break; } } } sum += w * (lit * lum[0] * sun[2] + lum[1] * open); all += w; }
    return sum / all;
  }
}
