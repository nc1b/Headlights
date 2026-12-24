// What blows do to a car. Laminated windscreen: it adds up what every blow does to it, cracks in up to four places, then all over, and falls out with one more. Tempered side and rear windows burst at once. Lamps go out, metal bends. The thresholds are those of RallyBench (src/damage/model.ts). The same blows give the same damage on every computer.
import { clamp } from '../core/math.js';
const LOOSE = 6.5, CRACKS = [.36, .9, 1.7, 2.7], CRAZED = 3.5, OUT = 14, torn = (v) => (v / LOOSE) ** 2.5, hash = (a, b) => { let x = Math.imul((a * 1e6) | 0, 0x9E3779B1) ^ Math.imul(b + 77, 0x85EBCA6B); x = Math.imul(x ^ (x >>> 15), 0xC2B2AE35); x ^= x >>> 13; return (x >>> 0) / 4294967296; };
export const SIDES = ['back', 'left', 'right'];
export class Damage {
  /** box: [tail, nose, half width, height] */
  constructor(box) { this.box = box; this.mercy = true; /* one lamp always stays */ this.version = 0; this.reset(); }
  reset() { this.load = 0; this.stars = []; /* on the pane, mm: { x, y, force, seed } */ this.crazed = this.out = false; this.gone = { back: false, left: false, right: false }; this.lamps = [false, false]; this.dents = []; /* { p, n, r, deep } */ this.log = []; this.version++; }
  get any() { return this.version > 1 && (this.stars.length || this.dents.length || this.gone.back || this.gone.left || this.gone.right || this.lamps[0] || this.lamps[1]); }
  /** For the picture from outside: windscreen 0 whole .. .5 cracked .. 1 a net .. 2 gone, then rear, left, right. */
  get panes() { return [this.out ? 2 : this.crazed ? 1 : this.stars.length * .2, this.gone.back ? 2 : 0, this.gone.left ? 2 : 0, this.gone.right ? 2 : 0]; }
  /** at: where on the body (right, ahead, up; m), v: speed that the blow took away or that hit it (m/s), kind: 'metal', 'claw' (something strikes with its paw), 'shot' (through a window from inside), seed 0 .. 1. Says what broke: [{ k: 'crack' | 'craze' | 'out' | 'burst' | 'lamp', side, force }] */
  blow(at, v, kind = 'metal', seed = 0, again = false) {
    const [tail, nose, half, high] = this.box, [x, y, z] = at, r = (k) => hash(seed + .013, k), out = [], claw = kind === 'claw', L = nose - tail, front = y > nose - L * .30, back = y < tail + L * .24, side = x < 0 ? 'left' : 'right', roof = z > high * .74; if (!(v > 0) || !Number.isFinite(x + y + z)) return out; if (!again && this.log.length < 24) this.log.push([Math.round(x * 100) / 100, Math.round(y * 100) / 100, Math.round(z * 100) / 100, Math.round(v * 10) / 10, kind, Math.round(seed * 1e4) / 1e4]);
    const burst = (s) => { if (this.gone[s]) return; this.gone[s] = true; out.push({ k: 'burst', side: s, force: clamp(v / 14, .3, 1) }); }; if (kind === 'shot') { burst('back'); if (out.length) this.version++; return out; }
    // ---- windscreen
    if (!this.out) { const feels = claw ? (front ? 9.5 : 0) : v * (roof ? 1.25 : front ? 1 : back ? .35 : .55), was = this.load, now = this.load += torn(feels), n = CRACKS.filter((c) => now > c).length; if ((this.crazed && feels > (claw ? 5 : 2.6)) || now > OUT) { this.out = true; if (!this.stars.length) this.stars.push(this.star(x, half, 1, r)); out.push({ k: 'out', force: 1 }); } else { while (this.stars.length < Math.min(n, 4)) { const s = this.star(x, half, clamp(.35 + torn(feels) * .22 + r(this.stars.length) * .12, .35, 1), (k) => r(k + this.stars.length * 5)); this.stars.push(s); out.push({ k: 'crack', force: s.force }); } if (now > CRAZED && !this.crazed) { this.crazed = true; out.push({ k: 'craze', force: 1 }); } } void was; }
    // ---- the other windows
    if (claw) { if (!front) burst(back ? 'back' : side); } else { if (back && v > 4.6) burst('back'); if (!front && !back && v > 3.4) burst(side); if (front && v > 15) burst(side); if (roof && v > 2.6) { burst(side); if (v > 5) { burst(side === 'left' ? 'right' : 'left'); burst('back'); } } }
    // ---- lamps: only what hits them breaks them, and only a crash that destroys the whole front takes both
    if (front && !roof && v > (claw ? 1 : 3.2)) { const s = Math.abs(x) < .12 ? (r(9) < .5 ? 0 : 1) : x < 0 ? 0 : 1; for (const q of v > 14 ? [s, 1 - s] : [s]) if (!this.lamps[q] && !((claw || this.mercy) && this.lamps[1 - q])) { this.lamps[q] = true; out.push({ k: 'lamp', side: q ? 'right' : 'left', force: clamp(v / 12, .3, 1) }); } }
    // ---- metal: about 4 cm for every m/s, a trunk leaves a notch, a wall flattens
    if (v > 1.3) { const c = [x * .25, clamp(y, tail * .55, nose * .55), high * .42], d = [c[0] - x, c[1] - y, roof ? -.9 : (c[2] - z) * .25], l = Math.hypot(...d) || 1, n = d.map((q) => q / l), deep = clamp(.040 * v * (claw ? .8 : 1), .04, .34), near = this.dents.find((q) => Math.hypot(q.p[0] - x, q.p[1] - y, q.p[2] - z) < .34); if (near) near.deep = Math.min(.42, Math.hypot(near.deep, deep)); else if (this.dents.length < 8) this.dents.push({ p: [x, y, z], n, r: clamp(.36 + deep * 1.5, .4, .85), deep }); else { const q = this.dents.reduce((a, b) => (a.deep < b.deep ? a : b)); if (q.deep < deep) Object.assign(q, { p: [x, y, z], n, r: .36 + deep * 1.5, deep }); } }
    this.version++; return out;
  }
  star(x, half, force, r) { return { x: clamp(x / half * 430 + (r(1) - .5) * 420, -560, 560), y: 130 + 480 * r(2), force, seed: r(3) }; }
  /** All blows once more: for somebody who comes later. */
  replay(l) { this.reset(); for (const [x, y, z, v, kind, seed] of l.slice(0, 24)) { this.blow([x, y, z], v, kind, seed, true); this.log.push([x, y, z, v, kind, seed]); } }
}
