// The driver's body at work, taken over from RallyBench (src/render/body.ts, MIT licence, (c) 2026 @matthewabides) and turned into plain JavaScript.
// Trunk, shoulders, both arms, head and legs hang together in one skeleton: he steers with both hands, reaches for the gear lever and the handbrake with the right one while the left one goes on steering, leans against the forces, and his feet work the pedals.
// Only the picture knows of this, the physics never does. The numbers of the skeleton come with the cockpit (meta.body). Car space: X right, Y forward, Z up, metres. The left arm is the right one in a mirror at the opposite steering angle.
const DEG = Math.PI / 180, GRAV = 9.81, lim = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x), soften = (a, b, x) => { const t = lim((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], size = (a) => Math.hypot(a[0], a[1], a[2]), unit = (a) => mul(a, 1 / (size(a) || 1));
// turns are nine numbers, row by row
const UNIT = [1, 0, 0, 0, 1, 0, 0, 0, 1], NONE = [0, 0, 0], times = (a, b) => { const o = []; for (let i = 0; i < 9; i += 3) for (let k = 0; k < 3; k++) o.push(a[i] * b[k] + a[i + 1] * b[3 + k] + a[i + 2] * b[6 + k]); return o; };
const turned = (a, v) => [a[0] * v[0] + a[1] * v[1] + a[2] * v[2], a[3] * v[0] + a[4] * v[1] + a[5] * v[2], a[6] * v[0] + a[7] * v[1] + a[8] * v[2]], flip = (a) => [a[0], a[3], a[6], a[1], a[4], a[7], a[2], a[5], a[8]], frame = (y, z) => { const x = cross(y, z); return [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]; };
/** Turn about a vector by its length (rad), and back. */
const spin = (w) => { const a = size(w); if (a < 1e-9) return UNIT; const [x, y, z] = mul(w, 1 / a), s = Math.sin(a), c = Math.cos(a), t = 1 - c; return [t * x * x + c, t * x * y - s * z, t * x * z + s * y, t * x * y + s * z, t * y * y + c, t * y * z - s * x, t * x * z - s * y, t * y * z + s * x, t * z * z + c]; };
const angle = (a) => { const c = lim((a[0] + a[4] + a[8] - 1) / 2, -1, 1), t = Math.acos(c), k = t < 1e-6 ? .5 : t / (2 * Math.sin(t)); return [(a[7] - a[5]) * k, (a[2] - a[6]) * k, (a[3] - a[1]) * k]; };
/** Smallest turn that brings a to b. */
const between = (a, b) => { const [x, y, z] = cross(a, b), k = 1 / (1 + dot(a, b)); return [1 - (y * y + z * z) * k, x * y * k - z, x * z * k + y, x * y * k + z, 1 - (x * x + z * z) * k, y * z * k - x, x * z * k - y, y * z * k + x, 1 - (x * x + y * y) * k]; };
const chain = (a, b) => ({ r: times(a.r, b.r), t: add(turned(a.r, b.t), a.t) }), point = (a, p) => add(turned(a.r, p), a.t), inverse = (a) => { const r = flip(a.r); return { r, t: mul(turned(r, a.t), -1) }; }, about = (r, c, t = NONE) => ({ r, t: add(sub(c, turned(r, c)), t) }), STILL = { r: UNIT, t: NONE };
const mirrored = (a, c) => { const r = a.r, k = 2 * c; return { r: [r[0], -r[1], -r[2], -r[3], r[4], r[5], -r[6], r[7], r[8]], t: [k - r[0] * k - a.t[0], r[3] * k + a.t[1], r[6] * k + a.t[2]] }; };

/** Weight on a spring: soft movements that come to rest by themselves. */
class Soft { constructor(hz, damp) { this.x = 0; this.v = 0; this.w = 2 * Math.PI * hz; this.d = damp; } step(goal, dt) { this.v += (this.w * this.w * (goal - this.x) - 2 * this.d * this.w * this.v) * dt; return this.x += this.v * dt; } set(x) { this.x = x; this.v = 0; } }
class Soft3 { constructor(hz, damp) { this.a = [0, 1, 2].map(() => new Soft(hz, damp)); } step(goal, dt) { for (let k = 0; k < 3; k++) this.a[k].step(goal[k], dt); } set(x) { x.forEach((v, k) => this.a[k].set(v)); } get x() { return [this.a[0].x, this.a[1].x, this.a[2].x]; } }

// what the right hand holds
const RIM = 0, LEVER = 1, BRAKE = 2;
/** What the trunk does (degrees: + = back, to the right, to the left) and the right shoulder (m) while the hand is at the levers, and what pulling adds to it. */
const REACH = [{ chest: [0, 0, 0], shoulder: [0, 0, 0] }, { chest: [-1.4, 2.4, 2.6], shoulder: [.002, .013, -.008] }, { chest: [-1.8, 2.2, 1.6], shoulder: [.002, .014, -.012] }], PULL = { lever: { chest: [.9, .2, -1.5], shoulder: [0, -.010, .003] }, brake: { chest: [3.0, .9, -5.2], shoulder: [0, -.018, .006] } };
/** The way of the hand (m): how it lifts off, and from where it comes to its new hold. The rim is left and taken from outside with the palm, the levers from behind and above. */
const LIFT = [[.004, -.012, .004], [.018, -.022, .034], [.022, -.030, .036]], COME = [[.010, -.020, .006], [.020, -.030, .040], [.022, -.036, .040]], PALM = .036;
/** Gear lever: swing in rad, seconds out, held, back; handbrake: rad when pulled. */
const SWING = { angle: .131, up: .056, down: .072, held: .018, back: .125, late: .6 }, HANDBRAKE = .35, WAY = { base: .115, metre: .50, most: .36 }, HANGING = -10;

export class DriverBody {
  constructor(m) {
    this.bones = new Float32Array(5 * 8 * 12); // 5 chains of 8 bones, 3 rows each: what the bone has done since the straight wheel. Chains: right arm, left arm, right leg, left leg, neck
    this.head = [0, 0, 0]; this.lever = 0; this.handbrake = 0; this.pedals = { gas: 0, brake: 0, clutch: 0 }; this.sleeve = 0; this.grip = [0, 0, 0]; this.away = 0; this.goal = RIM;
    this.t = NaN; this.noise = 0; this.chest = new Soft3(2.5, .62); this.heave = new Soft(3.6, .34); this.arm = new Soft3(3.6, .9); this.lean = new Soft3(3.1, .88); this.elbows = [new Soft(2.6, .45), new Soft(2.4, .45)]; this.feet = { gas: new Soft(6, .9), brake: new Soft(7, .9), clutch: new Soft(5, .9), left: new Soft(3.2, .95) }; this.pulled = new Soft(7.5, .85);
    this.in1 = [0, 0, 0]; this.in2 = [0, 0, 0]; this.gap = 0; this.rate = { rpm: 0, low: 0, steer: 0, pull: 0 }; this.rpmWas = this.gearWas = this.lowWas = 0; this.busy = false; this.go = { t: 9, T: .25, p: NONE, pv: NONE, q: NONE, qv: NONE, rest: [0, 0, 0, 0], lift: NONE, come: NONE, from: RIM, mix: [0, 0, 0], away: 0 };
    this.asked = []; this.swing = null; this.stay = 0; this.idle = 0; this.bored = false; this.tug = false; this.held = 0;
    this.m = m; const q = this.reach(this.rim(0), add(m.shoulder, this.shift(0))); this.up0 = q.up; this.hinge0 = q.hinge; this.s0 = q.s; this.rest = this.frames(q, STILL).map(inverse); this.at = this.was = this.rim(0);
    this.legs = [m.legs.right, m.legs.left].map((l, k) => { const n = unit(cross(sub(l.knee, l.hip), sub(l.ankle, l.knee))), f = (a, b) => { const y = unit(sub(b, a)); return inverse({ r: frame(y, unit(add(n, y, -dot(n, y)))), t: a }); }; return { hip: l.hip, ankle: l.ankle, heel: l.heel, pole: [k ? -.1 : .1, 0, 1], lt: size(sub(l.knee, l.hip)), ls: size(sub(l.ankle, l.knee)), thigh: f(l.hip, l.knee), shin: f(l.knee, l.ankle) }; }); this.reset(null);
  }

  // ---- holds
  row(a) { const A = this.m.angles, x = lim((a - A[0]) / (A[1] - A[0]), 0, A.length - 1.0001), i = Math.floor(x); return { a: this.m.rim[i], b: this.m.rim[i + 1], f: x - i }; }
  shift(a) { const { a: p, b: q, f } = this.row(a); return [13, 14, 15].map((k) => p[k] + (q[k] - p[k]) * f); }
  /** Right hand on the rim: it turns with the wheel and rolls a little on it. */
  rim(a) { const { a: p, b: q, f } = this.row(a), n = (k) => p[k] + (q[k] - p[k]) * f, y = unit([n(1), n(4), n(7)]), z0 = [n(2), n(5), n(8)], z = unit(add(z0, y, -dot(z0, y))), W = spin(mul(this.m.wheel.axis, a * DEG)), c = this.m.wheel.at; return { r: times(W, frame(y, z)), w: add(c, turned(W, sub([n(9), n(10), n(11)], c))), rest: [n(12), n(13), n(14), n(15)] }; }
  /** Right hand on the gear lever or on the handbrake, which leans by so many rad (+ = back). */
  tool(t, lean) { const T = spin([lean, 0, 0]); return { r: times(T, t.R), w: add(t.pivot, turned(T, sub(t.W, t.pivot))), rest: [t.swivel, t.shift[0], t.shift[1], t.shift[2]] }; }
  grab(h, steer, lever, brake) { return h === RIM ? this.rim(steer) : h === LEVER ? this.tool(this.m.tools.shift, lever) : this.tool(this.m.tools.brake, brake); }

  // ---- skeleton
  /** Two bones from the shoulder to the wrist. Too far away: the shoulder goes with the arm. */
  reach(g, s) {
    const { upper: U, fore: L } = this.m; let d = sub(g.w, s), l = size(d); const far = l - (U + L) * .994; if (far > 0) { s = add(s, d, far / l); d = sub(g.w, s); l = size(d); }
    const u = mul(d, 1 / l), x = (U * U - L * L + l * l) / (2 * l), h = Math.sqrt(Math.max(0, U * U - x * x)), dn = unit(add([0, 0, -1], u, u[2])); let out = cross(dn, u); if (out[0] < 0) out = mul(out, -1); const p = g.rest[0] * DEG, e = add(s, add(mul(u, x), add(mul(dn, Math.cos(p)), out, Math.sin(p)), h)); return { ...g, s, e, f: unit(sub(g.w, e)), up: unit(sub(e, s)), hinge: add(mul(out, Math.cos(p)), dn, -Math.sin(p)) };
  }
  /** Upper arm without and with its own roll, forearm at the elbow and at the wrist, hand. */
  frames(q, C) { const z0 = [q.r[2], q.r[5], q.r[8]], z = unit(add(z0, q.f, -dot(z0, q.f))), u0 = turned(C.r, this.up0); return [{ r: times(between(u0, q.up), times(C.r, frame(this.up0, this.hinge0))), t: q.s }, { r: frame(q.up, q.hinge), t: q.s }, { r: frame(q.f, q.hinge), t: q.e }, { r: frame(q.f, z), t: q.w }, { r: q.r, t: q.w }]; }
  put(c, i, b) { const o = (c * 8 + i) * 12, f = this.bones; for (let k = 0; k < 3; k++) { f[o + k * 4] = b.r[k * 3]; f[o + k * 4 + 1] = b.r[k * 3 + 1]; f[o + k * 4 + 2] = b.r[k * 3 + 2]; f[o + k * 4 + 3] = b.t[k]; } }
  putArm(c, q, C) { const own = (b) => (c ? mirrored(b, this.m.centre) : b), s = point(inverse(C), q.s); this.put(c, 0, STILL); this.put(c, 1, own(C)); this.put(c, 2, own(chain(C, { r: UNIT, t: sub(s, this.s0) }))); this.frames(q, C).forEach((b, i) => this.put(c, 3 + i, own(chain(b, this.rest[i])))); }
  putLeg(k, foot) {
    const l = this.legs[k], a = point(foot, l.ankle), d = sub(a, l.hip), L = Math.min(size(d), (l.lt + l.ls) * .9995), u = unit(d), x = (l.lt ** 2 - l.ls ** 2 + L * L) / (2 * L), knee = add(add(l.hip, u, x), unit(add(l.pole, u, -dot(u, l.pole))), Math.sqrt(Math.max(l.lt ** 2 - x * x, 0))), n = unit(cross(sub(knee, l.hip), sub(a, knee)));
    const f = (p, q) => { const y = unit(sub(q, p)); return { r: frame(y, unit(add(n, y, -dot(n, y)))), t: p }; }; this.put(2 + k, 0, STILL); this.put(2 + k, 1, chain(f(l.hip, knee), l.thigh)); this.put(2 + k, 2, chain(f(knee, a), l.shin)); for (let i = 3; i < 8; i++) this.put(2 + k, i, foot);
  }

  // ---- what he wants
  /** Seconds until the next gear will be wanted, as a driver feels it coming: from the revs, how fast they change, and how the car speeds up or slows down. s.top: speed in each gear at 8200 revs; revs are told as if every engine ended there. */
  soon(s) {
    const g = s.gear, T = s.top, r = this.rate; if (g < 1 || !T || g > T.length) return 9; const last = T.length, low = g > 1 ? s.rpm * T[g - 1] / T[g - 2] : 9e9, from = s.brake > .15 ? 6900 : s.throttle > .5 ? 5000 : 4700, up = Math.max(r.rpm, r.pull * 8200 / T[g - 1]), down = g > 1 ? Math.min(r.low, r.pull * 8200 / T[g - 2]) : 0; let t = g === 1 && s.throttle > .05 ? .9 : 9;
    if (g < last && s.throttle > .4 && s.brake < .1 && s.rpm > 4500) t = Math.min(t, s.rpm > 7600 ? 0 : up > 200 ? (7650 - s.rpm) / up : 9); if (g > 1 && s.speed > 3 && s.rpm < 6900) t = Math.min(t, low < from ? 0 : down < -200 ? (low - from) / -down : 9); return t;
  }
  send(to, dt) {
    const g = this.go, a = this.in1, b = this.in2, now = this.grab(to, a[0], a[1], a[2]), then = this.grab(to, b[0], b[1], b[2]), p = sub(this.at.w, now.w), q = angle(times(this.at.r, flip(now.r))), k = this.gap > 1e-5 ? 1 / this.gap : 0, palm = (r, v) => add(v, [r[2], r[5], r[8]], PALM), settled = g.t > g.T * .6;
    g.lift = !settled ? NONE : this.goal === RIM ? palm(this.at.r, LIFT[RIM]) : LIFT[this.goal]; g.come = to === RIM ? palm(now.r, COME[RIM]) : COME[to]; g.from = this.goal; g.away = this.away; g.mix = [...this.grip]; g.p = p; g.q = q; g.pv = mul(sub(p, sub(this.was.w, then.w)), k); g.qv = mul(sub(q, angle(times(this.was.r, flip(then.r)))), k); g.rest = this.at.rest.map((x, i) => x - now.rest[i]); g.T = Math.min(WAY.most, WAY.base + WAY.metre * size(p)) * (to === BRAKE ? .86 : 1); g.t = dt; this.goal = to; this.stay = to === RIM ? g.T + .3 : g.T + .45; this.idle = 0; this.held = 0;
  }
  /** Where the right hand should be. Returns whether it is there. */
  decide(s, dt) {
    const there = this.go.t >= this.go.T * .94, slow = Math.abs(s.speed) < 1.5, soon = this.soon(s), bent = Math.abs(s.steerWheel), flying = s.az < -.75 * GRAV && !slow; this.stay -= dt; this.idle = this.swing || (slow && s.clutch > .5) ? 0 : this.idle + dt; if (s.handbrake > .35) this.tug = true; if (this.goal === BRAKE && there) this.held += dt; const brake = s.handbrake > .35 || (this.tug && this.held < .14); if (this.goal === BRAKE && !brake) this.tug = false; if (soon > 1.2 || this.asked.length || slow) this.bored = false;
    let to = this.goal; const w = this.swing, back = w ? (w.dir > 0 ? SWING.up : SWING.down) + SWING.held : 0;
    if (w && !(brake && w.t > back)) to = LEVER; else if (brake) to = BRAKE; else if (this.asked.length || (slow && s.gear > -1 && s.clutch > .5)) to = LEVER; else if (this.goal === RIM) { if (!this.bored && (soon < .34 || (s.brake > .3 && s.gear > 2 && soon < .9)) && bent < 48 && !flying && this.stay < 0) to = LEVER; }
    else if (this.goal === BRAKE ? this.handbrake < .06 : this.stay < 0) { this.bored = this.idle >= 1.6 && soon < .34; to = this.idle < 1.6 && soon < (bent > 55 ? .3 : 1.05) ? LEVER : RIM; } if (to === this.goal) return there; this.send(to, dt); return false;
  }

  // ---- time
  /** Everything where it belongs, without a movement: the first picture, or a jump. */
  reset(s) {
    const steer = s?.steerWheel ?? 0, slow = !s || Math.abs(s.speed) < 1.5, g = this.go; this.asked.length = 0; this.swing = null; this.tug = this.bored = false; this.held = 0; this.stay = .1; this.busy = s?.shifting ?? false; this.goal = s && s.handbrake > .5 ? BRAKE : s && slow && s.clutch > .5 ? LEVER : RIM; this.lever = 0; this.pulled.set(this.goal === BRAKE ? 1 : 0); this.handbrake = this.pulled.x * HANDBRAKE;
    this.in1 = [steer, 0, this.handbrake]; this.in2 = [...this.in1]; this.gap = 0; this.at = this.was = this.grab(this.goal, steer, 0, this.handbrake); g.t = 9; g.T = .25; g.rest = [0, 0, 0, 0]; g.p = g.pv = g.q = g.qv = g.lift = g.come = NONE; this.grip = [0, this.goal === LEVER ? 1 : 0, this.goal === BRAKE ? 1 : 0]; g.mix = [...this.grip]; g.away = this.away = this.goal === RIM ? 0 : 1; this.rate.rpm = this.rate.low = this.rate.steer = this.rate.pull = 0; this.rpmWas = s?.rpm ?? 0; this.gearWas = s?.gear ?? 1; this.lowWas = 0;
    this.chest.set(s ? this.forces(s) : NONE); this.heave.set(0); this.lean.set(REACH[this.goal].chest); this.arm.set(REACH[this.goal].shoulder); for (const e of this.elbows) e.set(0); const f = this.feet, held = slow && (s?.clutch ?? 0) > .5; f.gas.set(s?.throttle ?? 0); f.brake.set(held ? 0 : s?.brake ?? 0); f.clutch.set(held ? 1 : 0); f.left.set(held ? 0 : 1); this.t = s?.t ?? NaN; this.pose(s);
  }
  /** Where the forces push the trunk (degrees: + = back, to the right, to the left); the belts hold more and more. Turning the wheel pulls one shoulder forward and the other one back. */
  forces(s) { const soft = (x, most) => most * Math.tanh(x / most); return [soft(s.ax > 0 ? s.ax / GRAV * .8 : s.ax / GRAV * 2.7, 4), soft(-s.ay / GRAV * 3.1, 4.6), -.036 * s.steerWheel]; }

  /** One picture later. s: t, speed, ax, ay, az, steerWheel (degrees), throttle, brake, handbrake, clutch, gear, rpm, top, shifting, shifter, headYaw, headPitch, headRoll. */
  step(s) {
    const d = s.t - this.t; if (!(Math.abs(d) < .3)) { this.reset(s); return; } const dt = Math.abs(d), steer = s.steerWheel, g = this.go; if (dt < 1e-6) return; this.t = s.t; this.noise += dt; const T = s.top;
    // what happens in the car
    const low = s.gear > 1 && T && s.gear <= T.length ? s.rpm * T[s.gear - 1] / T[s.gear - 2] : 0, same = s.gear === this.gearWas && !s.shifting, k = 1 - Math.exp(-dt / .07); if (!same) this.rate.rpm = this.rate.low = 0; else { this.rate.rpm += ((s.rpm - this.rpmWas) / dt - this.rate.rpm) * k; this.rate.low += ((low - this.lowWas) / dt - this.rate.low) * k; } this.rate.steer += ((steer - this.in1[0]) / dt - this.rate.steer) * k; this.rate.pull += (s.ax - this.rate.pull) * (1 - Math.exp(-dt / .12)); this.rpmWas = s.rpm; this.lowWas = low;
    for (const a of this.asked) a.age += dt; this.asked = this.asked.filter((a) => a.age < SWING.late); if (!this.busy && (s.shifting || s.gear !== this.gearWas)) this.asked.push({ dir: Math.abs(s.shifter ?? 0) > .013 ? Math.sign(s.shifter) : s.gear !== this.gearWas ? Math.sign(s.gear - this.gearWas) : s.brake > .1 || s.throttle < .2 ? -1 : 1, age: 0 }); this.busy = s.shifting; this.gearWas = s.gear;
    // right hand and levers
    g.t += dt; const there = this.decide(s, dt); if (!this.swing && this.asked.length && this.goal === LEVER && there) this.swing = { dir: this.asked.shift().dir, t: 0 };
    let lever = 0; if (this.swing) { const w = this.swing, out = w.dir > 0 ? SWING.up : SWING.down, back = out + SWING.held; w.t += dt; lever = w.dir * soften(0, out, w.t) * (1 - soften(back, back + SWING.back, w.t)); if (w.t > back + SWING.back) { this.swing = null; this.stay = Math.min(this.stay, .06); } }
    this.lever = lever * SWING.angle + .0011 * lim(s.az, -9, 9); const pull = this.goal === BRAKE && there ? (s.handbrake > .35 ? s.handbrake : this.tug ? 1 : 0) : 0;
    // body, in small steps
    const n = Math.max(1, Math.ceil(dt / .004)), h = dt / n, F = this.forces(s), A = REACH[this.goal], P = this.pulled.x, shake = (f, o) => Math.sin(this.noise * f + o) * .6 + Math.sin(this.noise * f * 1.83 + o * 2.1) * .4, alive = .25 + .75 * lim(Math.abs(s.speed) / 12), jolt = lim(s.az / GRAV, -1.6, 2.5);
    const chest = [F[0] + shake(1.9, 1) * .35 * alive - jolt * .5, F[1] + shake(1.3, 4) * .45 * alive, F[2] + shake(1.1, 2) * .3 * alive], lean = [0, 1, 2].map((i) => A.chest[i] + PULL.lever.chest[i] * lever + PULL.brake.chest[i] * P), arm = [0, 1, 2].map((i) => A.shoulder[i] + PULL.lever.shoulder[i] * lever + PULL.brake.shoulder[i] * P);
    const f = this.feet, clutch = Math.abs(s.speed) < 3 && s.clutch > .5, thrown = lim(-s.ay / GRAV * 3, -5, 5), work = lim(this.rate.steer * .012, -5, 5);
    for (let i = 0; i < n; i++) { this.chest.step(chest, h); this.heave.step(-.0065 * jolt, h); this.lean.step(lean, h); this.arm.step(arm, h); this.elbows[0].step(thrown + work, h); this.elbows[1].step(-thrown - work, h); this.pulled.step(pull, h); f.gas.step(lim(s.throttle), h); f.brake.step(clutch ? 0 : lim(s.brake), h); f.clutch.step(clutch ? lim(s.clutch) : 0, h); f.left.step(clutch ? 0 : 1, h); }
    this.handbrake = Math.max(0, this.pulled.x) * HANDBRAKE; this.was = this.at; this.in2 = this.in1; this.in1 = [steer, this.lever, this.handbrake]; this.gap = dt; this.pose(s);
  }
  /** The place of the right hand on its way: what is missing dies away without a jerk (5th degree: starts with the speed the hand had, ends at rest); the wrist goes ahead, the fingers follow. */
  carried(s) {
    const g = this.go, goal = this.grab(this.goal, s.steerWheel, this.lever, this.handbrake), x = lim(g.t / g.T); if (x >= 1) return goal;
    const T = g.T, x2 = x * x, x3 = x2 * x, a = 1 - x3 * (10 - 15 * x + 6 * x2), b = (x - x3 * (6 - 8 * x + 3 * x2)) * T, l = 28.9 * x2 * (1 - x) ** 3, c = 28.9 * x3 * (1 - x) ** 2, w = add(add(add(goal.w, add(mul(g.p, a), g.pv, b)), g.lift, l), g.come, c), q = add(mul(g.q, a), g.qv, b); q[0] += (.16 * l - .14 * c) * (g.from === RIM || this.goal === RIM ? 1 : .5); return { r: times(spin(q), goal.r), w, rest: goal.rest.map((v, i) => v + g.rest[i] * a + (i ? 0 : 5 * l)) };
  }
  pose(s) {
    const m = this.m, g = this.go, steer = s?.steerWheel ?? 0, x = lim(g.t / g.T), hand = s ? this.carried(s) : this.at; this.at = hand;
    // fingers: open, travel, close
    const shut = soften(.70, 1.02, g.t / g.T), open = soften(0, .30, x) * (1 - shut), want = [open, this.goal === LEVER ? shut : 0, this.goal === BRAKE ? shut : 0], old = 1 - soften(0, .30, x); for (let k = 0; k < 3; k++) this.grip[k] = g.t > g.T * 1.1 ? want[k] : lim(want[k] + g.mix[k] * old);
    const L = this.lean.x, B = this.chest.x, C = about(spin([(L[0] + B[0]) * DEG, (L[1] + B[1]) * DEG, (L[2] + B[2]) * DEG]), m.pelvis, [0, 0, this.heave.x]), Cm = mirrored(C, m.centre), a = this.arm.x;
    // arms: the shoulders go with the trunk, the hands stay where they hold
    const right = this.reach({ ...hand, rest: [hand.rest[0] + this.elbows[0].x, 0, 0, 0] }, point(C, add(m.shoulder, add(hand.rest.slice(1), a)))), left = this.rim(-steer), other = this.reach({ ...left, rest: [left.rest[0] + this.elbows[1].x, 0, 0, 0] }, point(Cm, add(m.shoulder, left.rest.slice(1)))); this.putArm(0, right, C); this.putArm(1, other, Cm);
    // head and what hangs on it: its turn belongs to the helmet, its place to the trunk
    this.head = sub(point(C, m.neck), m.neck); const turn = about(s ? spin([s.headPitch ?? 0, s.headRoll ?? 0, -(s.headYaw ?? 0)]) : UNIT, m.neck, this.head); this.put(4, 0, STILL); this.put(4, 1, C); for (let i = 2; i < 8; i++) this.put(4, i, turn);
    // feet: the heels stay on the floor
    const f = this.feet, p = this.pedals; p.gas = f.gas.x; p.brake = f.brake.x; p.clutch = f.clutch.x; this.putLeg(0, about(spin([-.21 * p.gas, 0, 0]), this.legs[0].heel)); const over = lim(f.left.x), step = [.095 * over, -.018 * Math.sin(Math.PI * over), .030 * Math.sin(Math.PI * over)]; this.putLeg(1, about(spin([-.17 * p.brake - .24 * p.clutch, 0, 0]), this.legs[1].heel, step));
    // what the clothes of the right arm show
    const off = this.goal === RIM ? 0 : 1; this.away = off + (g.away - off) * (1 - x * x * (3 - 2 * x)); this.sleeve = steer + (HANGING - steer) * this.away;
  }
}
/** Head of the driver: the helmet is a weight on a neck (src/game/helmet.ts there). */
export class Helmet {
  constructor() { this.yaw = this.pitch = this.roll = 0; this.a = new Soft(1.7, .42); this.b = new Soft(2.6, .35); this.c = new Soft(1.3, .8); }
  /** look: where he wants to look, rad to the right; acc: forward, right, up. */
  step(dt, t, look, ax, ay, az, speed) { const n = Math.max(1, Math.ceil(dt / .008)), h = dt / n, w = (f, o) => Math.sin(t * f + o) * .6 + Math.sin(t * f * 1.7 + o * 3) * .4, roll = -ay / GRAV * 6.5 * DEG + .5 * DEG * w(3.3, 1) * soften(1, 12, Math.abs(speed)), pitch = -ax / GRAV * 7.5 * DEG - lim(az, -14, 14) / GRAV * 2.6 * DEG, yaw = look + 1.2 * DEG * w(2.1, 2); for (let i = 0; i < n; i++) { this.a.step(roll, h); this.b.step(pitch, h); this.c.step(yaw, h); } this.roll = this.a.x; this.pitch = this.b.x; this.yaw = this.c.x; }
}
