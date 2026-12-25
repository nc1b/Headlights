// Where one looks from while driving.
import { M, V, clamp, ease, mix, smooth, wrap } from '../core/math.js';
export const VIEWS = ['Behind', 'Far behind', 'Hood', 'Driver’s seat', 'Bumper', 'From above', 'Passenger seat'], NEXT = [1, 6, 4, 2, 5, 0, 3]; // which one comes after which
export class Camera {
  constructor() { this.kind = 0; this.yaw = 0; this.reset(); this.out = { eye: [0, 0, 5], fwd: [0, 1, 0], up: [0, 0, 1], fov: 1.05, near: .12 }; this.shake = 0; this.look = 0; this.tip = 0; this.past = 0; }
  reset() { this.fresh = true; this.z = 0; this.dist = 6; this.pan = 0; }
  bump(k) { this.shake = Math.min(1, this.shake + k); }
  /** kind: another view than the chosen one, for as long as that isn't ready. c: what is followed: { m (world matrix), vel, yaw, speed, spots, at, box }; ground: so that nobody ends up under it. steer turns the head a little. */
  update(c, dt, t, { back = false, steer = 0, ground = null, free = 0, tilt = 0, wide = 1, cabin = null, kind: now = this.kind } = {}) {
    if (this.kind !== 3 && this.kind !== 6) this.past = this.kind;
    if (cabin && !back) { const m = c.m, o = this.out; o.eye = M3(m, cabin.eye); o.fwd = V.norm(M.turn(m, cabin.fwd)); o.up = V.norm(M.turn(m, cabin.up)); o.fov = 2 * Math.atan(cabin.tv); o.near = .08; this.shake *= Math.exp(-dt * 5); this.fresh = false; this.inside = true; return o; }
    const m = c.m, o = this.out, p = [m[12], m[13], m[14]], f = [m[4], m[5], m[6]], u = [m[8], m[9], m[10]], sp = Math.hypot(c.vel[0], c.vel[1]), fast = smooth(6, 50, sp), B = c.box; this.shake *= Math.exp(-dt * 5); const s = this.shake, jig = [Math.sin(t * 61) * s * .07, Math.sin(t * 53 + 1) * s * .07, Math.sin(t * 47 + 2) * s * .09];
    this.pan += (clamp(steer, -1, 1) * .22 - this.pan) * ease(dt, .35); const flat = Math.atan2(f[0], f[1]), seat = now === 3 || now === 6, kind = !seat ? now : back ? 0 : 3; /* no cockpit: both seats are the one in the car's own cabin */
    if (kind <= 1 || kind === 5) {
      const way = sp > 2.5 ? Math.atan2(c.vel[0], c.vel[1]) : flat, slide = clamp(wrap(way - flat), -1.1, 1.1), goal = flat + (c.speed > -1 ? slide * .55 : 0); if (this.fresh) { this.yaw = goal; this.z = p[2]; } this.yaw = wrap(this.yaw + wrap(goal - this.yaw) * ease(dt, .13 + .10 * (1 - fast))); this.z += (p[2] - this.z) * ease(dt, .07); const L = B[1] - B[0], d0 = (kind === 1 ? 2.35 : 1.45) * L * wide * (.94 + .10 * fast), h = kind === 1 ? 1.05 + B[3] * 1.15 : back ? 1.3 + B[3] * 1.3 /* over the roof: whatever follows is right behind the car */ : .62 + B[3] * .92; this.dist += (d0 - this.dist) * ease(dt, .4); const a = this.yaw + (back ? Math.PI : 0) + free;
      if (kind === 5) { o.eye = [p[0] - Math.sin(a) * 26, p[1] - Math.cos(a) * 26, this.z + 24]; o.fwd = V.norm([Math.sin(a) * 34, Math.cos(a) * 34, -24]); o.fov = .62; } /* from far away and not steeper: trees are pictures that stand upright, and nobody should see that */
      else { const eye = [p[0] - Math.sin(a) * this.dist, p[1] - Math.cos(a) * this.dist, this.z + h + tilt * 3]; if (ground) eye[2] = Math.max(eye[2], ground.height(eye[0], eye[1]) + .7); const q = back ? 13 : 4, to = [p[0] + Math.sin(a) * q, p[1] + Math.cos(a) * q, this.z + B[3] * .72]; o.eye = V.add(eye, jig); o.fwd = V.norm(V.sub(to, eye)); o.fov = 1.02 + .20 * fast; } o.up = [0, 0, 1]; o.near = .25;
    } else { const at = kind === 2 ? [0, (c.spots.hood?.[1] ?? 1) - .75, (c.spots.hood?.[2] ?? .9) + .32] : kind === 4 ? [0, B[1] - .06, .52] : c.eyeAt ?? [c.at.seat[0], c.at.seat[1] - .05, c.at.seat[2] + .72], eye = M3(m, at), a = this.pan * (kind === 3 ? 1.3 : .5) + (back ? Math.PI : 0) + free, r = [m[0], m[1], m[2]], d = V.add(V.mul(f, Math.cos(a)), V.mul(r, Math.sin(a))); o.eye = V.add(eye, V.mul(jig, .3)); o.fwd = V.norm(V.add(d, V.mul(u, (kind === 3 ? -.10 : -.05) + tilt))); o.up = V.norm(V.mix([0, 0, 1], u, .85)); o.fov = (kind === 3 ? 1.12 : 1.05) + .14 * fast; o.near = .06; }
    this.fresh = false; this.inside = kind === 3; return o;
  }
}
const M3 = (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]];
/** Slowly round a car: garage, menu, results. */
export function orbit(p, yaw, az, el, dist, aim, fov) { const a = yaw + az, t = [p[0], p[1], p[2] + aim], eye = [t[0] + Math.sin(a) * Math.cos(el) * dist, t[1] + Math.cos(a) * Math.cos(el) * dist, t[2] + Math.sin(el) * dist]; return { eye, fwd: V.norm(V.sub(t, eye)), up: [0, 0, 1], fov, near: .1 }; }
export const blend = (a, b, t) => ({ eye: V.mix(a.eye, b.eye, t), fwd: V.norm(V.mix(a.fwd, b.fwd, t)), up: V.norm(V.mix(a.up, b.up, t)), fov: mix(a.fov, b.fov, t), near: Math.min(a.near, b.near) });
