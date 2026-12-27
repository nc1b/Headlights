// The back seat: a pistol with eight rounds, a torch on it, and the monster behind the rear window. Looking, aiming, shooting, reloading, and how hands and pistol move meanwhile.
import { M, V, clamp, ease, smooth, mix } from '../core/math.js';
import { css } from '../gl/cars.js';
import { SKIN } from './looks.js';
export const ROUNDS = 8, RATE = .16, HOLD = .32, RELOAD = 1.45, REACH = 130;
/** Eyes of somebody on the back seat, from the driver's seat: to the side, ahead, up. */
const REAR = { 'VARG R4': [.30, -.66, .64], Brawler: [.32, -.62, .56], 'Low Tide': [.34, -.70, .60], Mulehide: [.42, -1.30, 1.02], Vesper: [.30, -1.02, 1.10], Kaze: [.30, -.60, .56], Granite: [.36, -1.45, .74], Bongo: [.40, -2.45, .78], 'Last Ride': [.32, -2.55, .66], 'Route 13': [.62, -3.75, 1.02], Patrol: [.34, -.86, .62], Scorpion: [.26, -.62, .74], Pip: [.24, -.58, .62], 'Fare Game': [.34, -.98, .60], 'Ladder 9': [.42, -5.1, 1.75], Sasquash: [.42, -1.75, 1.02], Firecracker: [.20, -.92, .92], Origami: [.40, -2.05, 1.17], 'Red Carpet': [.36, -4.02, .60], 'Brain Freeze': [.40, -2.70, .85], Photon: [.34, -1.0, 1.10] }, DEF = [.30, -.66, .60];
/** side: -1 behind the driver, 1 behind the other seat. In the space of the car. */
export const rearEye = (r, side) => { const s = r.at.seat, q = REAR[r.look.car] ?? DEF; return [side * q[0], s[1] + q[1], s[2] + q[2]]; };
/** Outside (no roof, or in the bed of the pickup) there is nothing to lean out of. */
const OUT = new Set(['Mulehide', 'Vesper', 'Scorpion', 'Low Tide', 'Ladder 9', 'Sasquash', 'Firecracker', 'Origami', 'Photon']);
/** Whoever looks to their own side leans out of the window: 0 .. 1, and how far the head goes. */
export const leaning = (r, side, yaw) => (OUT.has(r.look.car) ? 0 : smooth(.80, 1.30, -yaw * side));
export const leanBy = (r, side, k) => { const e = rearEye(r, side); return [side * Math.max(0, r.box[2] - .06 - Math.abs(e[0])) * k, .20 * k, .05 * k]; };
/** As far as one can turn: a good way round to one's own side, less across the car. */
const wayOut = 2.25, wayIn = 1.35;
/** yaw 0 = straight back, more = to one's own right; as a direction in the space of the car. */
export const rearDir = (yaw, pitch) => [-Math.sin(yaw) * Math.cos(pitch), -Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch)];
const turned = (m, d) => [m[0] * d[0] + m[4] * d[1] + m[8] * d[2], m[1] * d[0] + m[5] * d[1] + m[9] * d[2], m[2] * d[0] + m[6] * d[1] + m[10] * d[2]];

export class Gunner {
  constructor(side) { this.side = side; this.yaw = 0; this.pitch = -.03; this.rounds = ROUNDS; this.wait = 0; this.loading = 0; this.kick = 0; this.push = 0; this.slide = 0; this.zoom = 0; this.flash = 0; this.wide = 0; this.t = 0; this.mark = 0; this.shots = 0; this.hits = 0; this.sway = [0, 0]; this.was = null; this.m = new Float32Array(16); this.up = 0; }
  /** What the hands do. inp: { x, y (how far the pointer went, radians), fire, tap, reload, zoom }. Gives 'shot', 'dry', 'load' or null. */
  update(dt, inp, r) {
    this.t += dt; this.up = Math.min(1, this.up + dt * 1.8); this.wait -= dt; this.flash = Math.max(0, this.flash - dt * 14); this.mark = Math.max(0, this.mark - dt * 3.2); this.zoom += ((inp.zoom && !this.loading ? 1 : 0) - this.zoom) * ease(dt, .07); this.kick += (0 - this.kick) * ease(dt, .085); this.push += (0 - this.push) * ease(dt, .06); this.slide = this.rounds ? this.slide + (0 - this.slide) * ease(dt, .03) : 1; this.wide += (0 - this.wide) * ease(dt, .22); const k = 1 - .5 * this.zoom; this.yaw = clamp(this.yaw + inp.x * k, this.side > 0 ? -wayOut : -wayIn, this.side > 0 ? wayIn : wayOut); this.pitch = clamp(this.pitch + inp.y * k, -.6, .7);
    if (r) { const a = this.was ? [r.yaw - this.was[0], r.speed - this.was[1]] : [0, 0]; this.was = [r.yaw, r.speed]; const turn = Math.atan2(Math.sin(a[0]), Math.cos(a[0])) / Math.max(dt, .004); this.sway[0] += (clamp(turn * .05, -.06, .06) + clamp(inp.x / Math.max(dt, .004) * -.012, -.04, .04) - this.sway[0]) * ease(dt, .12); this.sway[1] += (clamp(inp.y / Math.max(dt, .004) * -.012, -.03, .03) + Math.sin(this.t * 13) * .0022 * clamp(Math.abs(r.speed) / 20, 0, 1) - this.sway[1]) * ease(dt, .10); }
    if (this.loading > 0) { this.loading -= dt; if (this.loading <= 0) { this.loading = 0; this.rounds = ROUNDS; this.slide = 0; } return null; }
    this.empty = this.rounds ? 0 : (this.empty ?? 0) + dt; if ((inp.reload && this.rounds < ROUNDS) || this.empty > .32) { this.loading = RELOAD; this.empty = 0; return 'load'; } if (!(inp.tap || (inp.fire && this.wait < RATE - HOLD)) || this.wait > 0 || this.up < 1) return null;
    if (!this.rounds) { this.wait = RATE; return inp.tap ? 'dry' : null; } this.rounds--; this.shots++; this.wait = RATE; this.kick = Math.min(1.5, this.kick + 1); this.push = 1; this.slide = 1; this.flash = 1; this.wide = Math.min(1, this.wide + .34); this.pitch = Math.min(.7, this.pitch + .010); this.yaw += (Math.random() - .5) * .008; return 'shot';
  }
  /** Eye and axes in the world. */
  look(r) { const m = r.m, l = leanBy(r, this.side, leaning(r, this.side, this.yaw)), at = V.add(rearEye(r, this.side), l), eye = [m[12] + m[0] * at[0] + m[4] * at[1] + m[8] * at[2], m[13] + m[1] * at[0] + m[5] * at[1] + m[9] * at[2], m[14] + m[2] * at[0] + m[6] * at[1] + m[10] * at[2]], fwd = V.norm(turned(m, rearDir(this.yaw, this.pitch + this.kick * .022))), u = V.norm(V.mix([0, 0, 1], [m[8], m[9], m[10]], .8)), right = V.norm(V.cross(fwd, u)); return { eye, fwd, right, up: V.cross(right, fwd), fov: mix(1.08, .74, this.zoom) }; }
  /** Where a bullet goes now: a little beside the middle after quick shots. */
  aim(L) { const s = (.0028 + .017 * this.wide) * (1 - .55 * this.zoom), a = Math.random() * 6.283, d = Math.sqrt(Math.random()) * s; return V.norm(V.add(L.fwd, V.add(V.mul(L.right, Math.cos(a) * d), V.mul(L.up, Math.sin(a) * d)))); }
  /** Pistol and hands in front of the eye: a third as large and as far away, which looks the same but never sinks into the car. B: their bones. Gives their place as a matrix. */
  pose(B, L) {
    const z = smooth(0, 1, this.zoom), q = this.loading ? 1 - this.loading / RELOAD : 0, low = this.loading ? smooth(0, .16, q) * (1 - smooth(.80, 1, q)) : 0, rise = 1 - smooth(0, 1, this.up), k = this.kick, br = Math.sin(this.t * 1.7) * .0022; pistolParts(B, this.slide, q); const pit = .085 * k * (1 - .4 * z) + low * .34 - rise * .9, rol = -.05 * (1 - z) - low * .62, yaw = this.sway[0] * .9 + low * .20, X = mix(.084, 0, z) + this.sway[0] * .35 - low * .03, Y = mix(.47, .42, z) - .030 * this.push, Z = mix(-.172, -.0835, z) + this.sway[1] * .5 + br + low * .035 - rise * .30;
    const at = V.add(L.eye, V.add(V.mul(L.right, X), V.add(V.mul(L.fwd, Y), V.mul(L.up, Z)))), cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pit), sp = Math.sin(pit), cr = Math.cos(rol), sr = Math.sin(rol), f0 = V.norm(V.add(V.mul(L.fwd, cy), V.mul(L.right, sy))), r0 = V.norm(V.sub(V.mul(L.right, cy), V.mul(L.fwd, sy))), f = V.add(V.mul(f0, cp), V.mul(L.up, sp)), u0 = V.sub(V.mul(L.up, cp), V.mul(f0, sp)), x = V.add(V.mul(r0, cr), V.mul(u0, -sr)), u = V.add(V.mul(u0, cr), V.mul(r0, sr)); const s = .30; M.axes(this.m, V.mul(x, s), V.mul(f, s), V.mul(u, s), V.mad(L.eye, V.sub(at, L.eye), s)); return this.m;
  }
}
/** Slide, magazine and the left hand. q: how far the reloading is, 0 .. 1. */
export function pistolParts(B, slide, q) { B.turn('all'); B.turn('right'); B.turn('slide', 0, 0, 0, [0, -.030 * slide, 0]); B.turn('trigger', .25 * clamp(slide * 2, 0, 1)); const out = q ? smooth(.08, .30, q) * (1 - smooth(.52, .68, q)) : 0, gone = q > .26 && q < .50 ? 1 : 0; B.turn('mag', 0, 0, 0, [0, -.05 * out, -.16 * out - gone]); const rack = q ? smooth(.70, .78, q) * (1 - smooth(.86, .96, q)) : 0; B.turn('left', -.5 * out + .5 * rack, 0, .35 * out, [-.02 * out - .015 * rack, -.05 * out - .055 * rack, -.20 * out + .060 * rack]); if (q) B.turn('slide', 0, 0, 0, [0, q > .74 && q < .84 ? -.030 : q < .74 ? -.030 * slide : 0, 0]); }
/** The colours of hands and sleeves. */
export const handColours = (p) => { const c = css(SKIN[p?.skin ?? 0] ?? '#c89070'), l = Math.max(...c); return { skin: c.map((x) => mix(x, l * .8, .15) * 1.15), sleeve: p?.clothes === 0 ? [.045, .047, .055] : css(p?.top ?? '#26282c').map((x) => x * .7) }; };
