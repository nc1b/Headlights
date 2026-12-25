// Somebody in a car, for the picture: ours, a computer's, or one that lives on another computer. And our own one, with its physics.
import { M, V, clamp, ease, wrap, mix } from '../core/math.js';
import { Car } from '../car/chassis.js';
import { Hands } from '../car/hands.js';
import { DT, driveOf } from '../car/tune.js';
import { UTurn } from '../car/turn.js';
import { Damage } from '../car/damage.js';
import { aimBack, sit } from '../gl/bones.js';
import { css } from '../gl/cars.js';
import { handColours, leanBy, leaning, pistolParts, rearDir, rearEye } from './gunner.js';
const OPEN = new Set(['Low Tide']); // no roof to fit under
/** Which seats are empty because somebody has got out: { drive, map, gunL, gunR }. */
const NOBODY = {};
export const newLights = () => ({ head: 1, high: 0, tail: 1, brake: 0, back: 0, left: 0, right: 0, blink: 0, extra: 0, siren: 0 });

/** What the scene gets to draw: car, driver, lamps. */
export class Ride {
  constructor(scene, look, person) { this.scene = scene; this.m = new Float32Array(16); this.m[0] = this.m[5] = this.m[10] = this.m[15] = 1; this.wheels = [0, 1, 2, 3].map(() => ({ spin: 0, steer: 0, up: 0 })); this.lights = newLights(); this.vel = [0, 0, 0]; this.speed = 0; this.yaw = 0; this.wheelTurn = 0; this.lean = 0; this.head = 0; this.lever = 0; this.dirt = 0; this.damage = 0; this.dress(look, person); }
  /** Who sits in the back: [left, right], people or nothing. */
  seat(left, right) { const old = this.back ?? [], B = this.scene.bodies; this.back = [left, right].map((p, i) => (p ? { person: p, side: i ? 1 : -1, bones: B.bonesOf(p.girl), hands: B.bonesFor('hands'), fit: this.fitIn(p), colours: handColours(p), aim: old[i]?.aim ?? { yaw: 0, pitch: 0, kick: 0, load: 0, slide: 0 }, m: new Float32Array(16) } : null)); }
  dress(look, person, mate = this.mate) { this.skin?.drop(); this.look = look; this.person = person; this.mate = mate; this.skin = this.scene.cars.skin(look, this.scene.tier); const c = this.skin.car; this.box = c.box; this.spots = c.spots; this.at = c.at; this.bones = this.scene.bodies.bonesOf(person?.girl); this.bones2 = mate ? this.scene.bodies.bonesOf(mate.girl) : null; this.wreck ??= new Damage(c.box); this.wreck.box = c.box; this.entry = { skin: this.skin, m: this.m, wheels: this.wheels, lights: this.lights, dirt: 0, wreck: this.wreck }; this.fit = this.fitIn(person); this.fit2 = mate ? this.fitIn(mate) : null; const B = this.bones, P = this.scene.bodies.people.people[person?.girl ? 'female' : 'male'], S = this.fit; sit(B, S.seat, S.wheel, 0, 0, 0); this.eyeAt = B.point(B.at.head, [0, P.eye[1] + .02, P.eye[2]]).map((x, i) => x * S.k[i]); if (this.back) this.seat(this.back[0]?.person, this.back[1]?.person); }
  /** Whoever sits here has to fit under the roof: a little smaller if need be, and the tallest hats stay outside. */
  fitIn(q) { const P = this.scene.bodies.people.people[q?.girl ? 'female' : 'male'], tall = q?.tall ?? 1, wide = q?.wide ?? 1, up = (P.tall - P.joints[0][2]) * .965 + .03, room = OPEN.has(this.look.car) ? 9 : (this.spots.roof?.[2] ?? 1.4) - .075 - this.at.seat[2]; let hat = Math.max(.01, (this.scene.bodies.hat(q?.hat ?? 0, 0, q?.girl ? 1 : 0)?.top ?? 0) - P.tall); const noHat = hat > .12 && (up + hat) * tall > room; if (noHat) hat = 0; const f = clamp(room / ((up + hat) * tall), .84, 1), k = [Math.sqrt(wide) * f, f, tall * f], by = (p) => p.map((x, i) => x / k[i]), low = Math.max(0, (up + hat) * tall * f - room) * 1.6; return { k, noHat, seat: by([this.at.seat[0], this.at.seat[1], this.at.seat[2] - low]), wheel: by(this.at.wheel), m: new Float32Array(16) }; }
  /** The car's place, with the size of the one who sits in it. */
  size(S) { const m = S.m; m.set(this.m); for (let c = 0; c < 3; c++) for (let i = 0; i < 3; i++) m[c * 4 + i] *= S.k[c]; return m; }
  gone() { this.skin?.drop(); this.skin = null; }
  get place() { return [this.m[12], this.m[13], this.m[14]]; }
  /** Adds everything to the lists of the scene. inside: seen from the driver's own seat, then the head stays away. */
  show(dt, t, { inside = false, near = false, noHead = false, mateHead = false, cabin = null, own = null, liner = false } = {}) {
    const s = this.scene, e = this.entry; if (!this.skin) return; const Q = s.ground?.shade; if (Q?.sun) { const k = Q.at(this.m[12], this.m[13], this.m[14] + .6); this.sun = this.sun === undefined ? k : this.sun + (k - this.sun) * ease(dt, .12); } else this.sun = 1; e.sun = this.sun; e.near = near; e.liner = liner; /* seen from the back seat: src/gl/varg.js */ if (liner && this.skin.real) s.things.loose.push({ mesh: s.plate ??= blackPlates(s), m: this.m, r: 3 }); e.dirt = Math.max(this.dirt, this.skin.real ? 0 : .24); /* nobody has a clean car out here; the mud of the VARG is in its picture */ e.wet = (s.world?.wet ?? 0) > .6 ? 1 : 0; e.hidden = this.hidden; if (this.hidden) return; e.clip = cabin?.[0] ?? 0; e.high = cabin?.[1] ?? 9; e.sink = cabin?.[2] ?? 0; s.cars.add(e); if (cabin) return; /* the cockpit has a driver of its own */
    if (this.person && (s.lite ? inside : s.tier + (near ? 2 : 0) > 0)) { const d = V.dist(this.place, s.frame.eye); if (d < 45 || near) { const legless = !inside && !liner && d > 3 && this.look.car !== 'Scorpion' /* that one has no doors */, r = clamp(this.wheelTurn, -2, 2); const S = this.fit, O = this.out ?? NOBODY; if (!O.drive) { sit(this.bones, S.seat, S.wheel, r, this.lean, this.head, { lever: this.lever > 0 ? [.06, S.seat[1] + .42, S.seat[2] + .16] : null }); s.bodies.add({ person: this.person, bones: this.bones, m: this.size(S), noHead: inside || noHead, noHat: S.noHat, inside: true, legless, sun: this.sun, r: 3 }); } if (this.mate && !O.map) { const Q = this.fit2; sit(this.bones2, [-Q.seat[0], Q.seat[1], Q.seat[2]], [0, 9, 0], 0, this.lean, -this.head * .5 + .1 * Math.sin(t * .4), { passenger: true, nod: .25 }); s.bodies.add({ person: this.mate, bones: this.bones2, m: this.size(Q), noHead: mateHead, noHat: Q.noHat, inside: true, legless, sun: this.sun, r: 3 }); } if (this.back) for (const b of this.back) if (b && b !== own && !O[b.side > 0 ? 'gunR' : 'gunL']) this.gunner(b, t); } }
  }
  /** Somebody on the back seat with a pistol. */
  gunner(b, t) {
    const s = this.scene, k = b.fit.k, by = (p) => p.map((x, i) => x / k[i]), P = s.bodies.people.people[b.person.girl ? 'female' : 'male'], A = b.aim, d = rearDir(A.yaw, A.pitch), q = aimBack(b.bones, by(rearEye(this, b.side)), V.norm(by(d)), P.eye, { kick: A.kick, load: A.load, lean: by(leanBy(this, b.side, leaning(this, b.side, A.yaw))) }), m = this.size(b.fit), dir = (v) => V.norm([m[0] * v[0] + m[4] * v[1] + m[8] * v[2], m[1] * v[0] + m[5] * v[1] + m[9] * v[2], m[2] * v[0] + m[6] * v[1] + m[10] * v[2]]), G = q[0], at = [m[12] + m[0] * G[0] + m[4] * G[1] + m[8] * G[2], m[13] + m[1] * G[0] + m[5] * G[1] + m[9] * G[2], m[14] + m[2] * G[0] + m[6] * G[1] + m[10] * G[2]]; s.bodies.add({ person: b.person, bones: b.bones, m, noHat: b.fit.noHat, inside: true, sun: this.sun, r: 3 }); pistolParts(b.hands, A.slide, A.load); const f = dir(q[2]), x = V.norm(V.cross(f, dir(q[3]))); M.axes(b.m, x, f, V.cross(x, f), at); s.bodies.add({ hands: b.colours, bones: b.hands, m: b.m, only: true, r: 1 }); b.at = at; b.fwd = f;
  }
  /** Lamps of this car as lights of the world. own: two that cast shadows; others: one, simpler. */
  lamps(list, own, dark, scale = 1) {
    const l = this.lights, m = this.m, h = this.spots.head ?? [.6, 2, .6], c = css(this.look.lampColour), f = [m[4], m[5], m[6]], r = [m[0], m[1], m[2]], u = [m[8], m[9], m[10]], k = (own ? 84 : 66) * scale * (dark ? 1 : .22) * (l.high ? 1.25 : 1) * (this.flick ?? 1), at = (x, y, z) => [m[12] + r[0] * x + f[0] * y + u[0] * z, m[13] + r[1] * x + f[1] * y + u[1] * z, m[14] + r[2] * x + f[2] * y + u[2] * z], fwd = V.norm(V.add(f, V.mul(u, -.018)));
    if (l.head) { if (own) for (const x of [-1, 1]) if (!this.wreck.lamps[x > 0 ? 1 : 0]) list.push({ p: at(h[0] * x, h[1] + .05, h[2]), fwd, right: r, col: c.map((v) => v * k), reach: 190, high: l.high ? 1 : .22, shadow: true }); else list.push({ p: at(0, h[1] + .1, h[2]), fwd, right: r, col: c.map((v) => v * k * 1.6 * (this.wreck.lamps[0] ? this.wreck.lamps[1] ? 0 : .5 : this.wreck.lamps[1] ? .5 : 1)), reach: 110, high: l.high ? .8 : .2 }); }
    if (l.brake && own && dark) list.push({ p: at(0, this.box[0] - .5, .7), fwd: f, right: r, col: [.55, .020, .012], reach: 7, bulb: true }); if (this.look.glow && own) list.push({ p: at(0, 0, .12), fwd: f, right: r, col: css(this.look.glow).map((v) => v * 5), reach: 6, bulb: true });
    if (l.siren && dark) { const b = (performance.now() / 260 | 0) % 2; list.push({ p: at(0, this.spots.roof?.[1] ?? 0, (this.spots.roof?.[2] ?? 1.4) + .4), fwd: f, right: r, col: b ? [26, 1, 1] : [1, 3, 30], reach: 34, bulb: true }); }
  }
}

/** Our own car: 480 steps a second, whatever the picture does. */
export class Mine extends Ride {
  constructor(scene, ground, look, person, near, rules) { super(scene, look, person); this.ground = ground; this.near = near; this.rules = rules; const p = driveOf(look.car, this.skin.car, rules.tuning ? look.tune : {}); this.car = new Car(ground, p, near); this.hands = new Hands(this.car); this.over = 0; this.gearbox = 'auto'; this.help = .6; this.pilot = null; this.held = true; this.blinkT = 0; this.hurt = 0; this.dirtBy = 0; }
  put(x, y, yaw, v = 0) { this.turn = null; this.car.aidFront = this.car.aidRear = 1; this.car.place(x, y, yaw, v); this.hands.reset(); this.idle(); this.pull(0); this.over = 0; }
  /** Full manual waits in neutral with the engine running; in gear it would die at once. */
  idle() { if (this.gearbox === 'real' && !this.pilot) this.car.drive.reset(this.car.p.idle, 0); }
  pull(dt) { const c = this.car; c.matrix(this.m); this.vel = [c.vel[0], c.vel[1], c.vel[2]]; this.speed = c.speed; this.yaw = c.yaw; for (let i = 0; i < 4; i++) { const w = this.wheels[i]; w.spin = c.spin[i]; w.steer = c.steer[i]; w.up = c.heave[i]; } const st = c.steerNow / c.p.steerMax; this.wheelTurn += (Math.sign(st) * (1 - (1 - Math.min(1, Math.abs(st))) ** 2.2) * 1.9 - this.wheelTurn) * ease(dt, .05); this.lean += (clamp(c.acc[0] * -.022, -.3, .3) - this.lean) * ease(dt, .15); this.head += (clamp(st * .8, -.6, .6) - this.head) * ease(dt, .2); this.lever = Math.max(0, this.lever - dt); if (c.drive.shiftTime < .05) this.lever = .28; const L = this.lights; L.brake = c.inp?.brake > .08 ? 1 : 0; L.back = c.drive.gear < 0 ? 1 : 0; this.blinkT += dt; L.blink = (L.left || L.right) && this.blinkT % .8 < .42 ? 1 : 0; }
  /** The quick way round. aim: see car/turn.js; then: once it is done. */
  turnBack(aim, then) { this.turn = new UTurn(this.car, aim); this.then = then; }
  turned() { const c = this.car; this.turn = this.helper = null; c.drive.reset(c.p.idle * 1.8, this.gearbox === 'real' && !this.pilot ? 0 : 1); this.hands.reset(); this.then?.(); }
  /** inp: wishes from input.js, or null while a pilot drives. */
  update(dt, inp, frozen = false) {
    const c = this.car; this.over = Math.min(this.over + dt, .12); const m = { gearbox: this.gearbox === 'self' ? 'auto' : this.gearbox, help: this.help }; let n = Math.floor(this.over / DT); this.over -= n * DT; if (dt > .045) n = Math.min(n, 44);
    for (; n > 0; n--) { let want = this.pilot ? this.pilot.step() : this.hands.step(inp, m); if (this.turn) { if (this.helper && this.turn.wide === null && Math.abs(inp?.steer ?? 0) < .05) want = this.helper.step(); /* nobody steers: it stays on the road */ want = this.turn.step(want); if (this.turn.done) this.turned(); } if (frozen) { want.brake = 1; want.handbrake = 1; want.throttle = Math.min(want.throttle, .8); if (this.gearbox !== 'real') want.clutch = 1; } if (this.hurt > .5 && !this.pilot) want.steer += Math.sin(c.t * 2.3) * .02 * this.hurt; c.step(want); } this.pull(dt);
    const g = this.ground.land, sp = Math.abs(c.speed), dirty = Math.max(c.dirt[2], c.soft[2] * 1.4) * (g.snow ? 0 : 1); this.dirt = clamp(this.dirt + dt * (dirty * sp * .0016 - (this.ground.world.wet > .8 && dirty < .3 ? .004 : 0)), 0, .95);
  }
}

/** Somebody else's: places come in now and then, in between we guess. */
export class Other extends Ride {
  constructor(scene, look, person) { super(scene, look, person); this.q = []; this.rpm = 900; this.gear = 1; this.throttle = 0; this.p = [0, 0, -50]; this.r = [0, 0, 0]; this.err = [0, 0, 0]; this.mass = driveOf(look.car, this.skin.car).bodyMass; }
  /** s: { t (our clock), p, yaw, pitch, roll, v, w (turning speed), steer, rpm, gear, gas, bits } */
  heard(s) { const l = this.q[this.q.length - 1]; if (l && s.t <= l.t) return; this.q.push(s); if (this.q.length > 12) this.q.shift(); this.last = performance.now(); }
  update(dt, now) {
    const q = this.q; if (!q.length) { this.hidden = true; return; } this.hidden = false; const t = now - .11; while (q.length > 2 && q[1].t <= t) q.shift(); const a = q[0], b = q[1]; let p, yaw, pitch, roll, v, s = a;
    if (b && t >= a.t) { const h = Math.max(.001, b.t - a.t), k = clamp((t - a.t) / h, 0, 1), k2 = k * k, k3 = k2 * k; p = [0, 1, 2].map((i) => (2 * k3 - 3 * k2 + 1) * a.p[i] + (k3 - 2 * k2 + k) * h * a.v[i] + (3 * k2 - 2 * k3) * b.p[i] + (k3 - k2) * h * b.v[i]); yaw = a.yaw + wrap(b.yaw - a.yaw) * k; pitch = mix(a.pitch, b.pitch, k); roll = a.roll + wrap(b.roll - a.roll) * k; v = V.mix(a.v, b.v, k); s = k > .5 ? b : a; } else { const l = q[q.length - 1], e = clamp(t - l.t, -.2, .5); p = V.mad(l.p, l.v, e); yaw = l.yaw + l.w * e; pitch = l.pitch; roll = l.roll; v = l.v; s = l; }
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch), cr = Math.cos(roll), sr = Math.sin(roll), f = [sy * cp, cy * cp, sp], u0 = [-sy * sp, -cy * sp, cp], x0 = [cy, -sy, 0], m = this.m; for (let i = 0; i < 3; i++) { m[i] = x0[i] * cr - u0[i] * sr; m[4 + i] = f[i]; m[8 + i] = u0[i] * cr + x0[i] * sr; m[12 + i] = p[i]; } this.vel = v; this.yaw = yaw; this.speed = v[0] * f[0] + v[1] * f[1] + v[2] * f[2]; for (let i = 0; i < 4; i++) { const w = this.wheels[i]; w.spin += this.speed / this.skin.car.wheels[i >> 1].r * dt; w.steer += ((i < 2 ? s.steer : 0) - w.steer) * ease(dt, .06); }
    this.wheelTurn += (s.steer * 3 - this.wheelTurn) * ease(dt, .08); this.rpm += (s.rpm - this.rpm) * ease(dt, .06); this.gear = s.gear; this.throttle = s.gas; const L = this.lights, B = s.bits; L.head = B & 1; L.high = (B >> 1) & 1; L.brake = (B >> 2) & 1; L.back = (B >> 3) & 1; L.left = (B >> 4) & 1; L.right = (B >> 5) & 1; L.siren = (B >> 6) & 1; this.horn = (B >> 7) & 1; L.blink = (L.left || L.right) && performance.now() % 800 < 420 ? 1 : 0; L.extra = L.high; this.away = performance.now() - this.last > 4000;
  }
  /** For bumping into it. */
  get block() { return { x: this.m[12], y: this.m[13], z: this.m[14] + .5, yaw: this.yaw, vx: this.vel[0], vy: this.vel[1], nose: this.box[1], tail: this.box[0], half: this.box[2], mass: this.mass }; }
}
/** Black plates right above the roof of the rally car and below its windows: from the back seat one would see the sky through the joints of its shell, the road through the wheel arches, and its lamps from behind. */
const blackPlates = (s) => { const v = [], ix = [], X = .71, A = -1.44, B = .4, L = .10, H = .855, plate = (n, ...c) => { const o = v.length / 12; for (const p of c) v.push(...p, ...n, 5, 5, 6, 255, -1, -1); ix.push(o, o + 1, o + 2, o, o + 2, o + 3, o, o + 2, o + 1, o, o + 3, o + 2); }; plate([0, 0, -1], [-.74, -1.52, 1.455], [-.74, .5, 1.455], [.74, .5, 1.455], [.74, -1.52, 1.455]); plate([0, 1, 0], [-X, A, L], [X, A, L], [X, A, H], [-X, A, H]); for (const x of [-X, X]) plate([-Math.sign(x), 0, 0], [x, A, L], [x, B, L], [x, B, H], [x, A, H]); return s.things.mesh(v, ix); };
