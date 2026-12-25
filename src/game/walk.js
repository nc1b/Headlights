// On foot: somebody who has got out of the car. How they move and what stops them, how legs and arms go, the eye that follows them; and how somebody looks who walks on another computer.
import { M, V, clamp, ease, mix, smooth, wrap } from '../core/math.js';
import { stand } from '../gl/bones.js';
/** Metres a second: strolling (a stick pushed a little), jogging, running. How wide somebody is; what they step up without jumping; how deep water may be. */
export const STROLL = 1.7, JOG = 3.6, RUN = 6.8, ROUND = .30, STEP = .45, WADE = 1.15, REACH_CAR = 2.6;
const TAU = Math.PI * 2, frac = (x) => x - Math.floor(x);
/** How long a full step (left and right) is at this speed. */
const pace = (v) => .72 + .5 * v - .012 * v * v;

/** Legs, arms and back of somebody who walks or runs. ph: where in the step they are, 0 .. 1 is left and right once; v: metres a second; air: off the ground, 0 .. 1; torch: the right hand holds one up; look: head turned to the right, up. */
export function stride(B, ph, v, { air = 0, torch = 0, look = 0, up = 0, bank = 0 } = {}) {
  const J = B.J, a = B.at, run = smooth(2.1, 4.4, v), fast = smooth(4.6, 7, v), duty = mix(.62, .37, run) - .06 * fast, A = pace(v) * duty / 2, w = ph * TAU, mid = Math.PI * duty, bob = mix(.016 * Math.cos(2 * (w - mid)), -.034 * Math.cos(2 * (w - mid)), run) * (1 - air), sw = Math.sin(w - mid + Math.PI / 2) * smooth(0, 1.4, v), lean = mix(.035, .13, run) + .10 * fast;
  B.turn('pelvis', -lean * .55, bank * .5 + .035 * sw * (1 - run * .5), -(.07 + .06 * run) * sw, [0, 0, mix(-.018, -.055, run) - .02 * fast + bob + .03 * air]); B.turn('spine', -lean * .30, -.03 * sw, (.05 + .05 * run) * sw); B.turn('chest', -lean * .15 + .02 * Math.sin(2 * w), -.02 * sw, (.09 + .10 * run) * sw); B.turn('neck', lean * .35 + up * .3, 0, -look * .35 - .04 * sw); B.turn('head', lean * .45 + up * .6, 0, -look * .55 - .05 * sw); B.turn('clavL'); B.turn('clavR');
  for (const s of ['L', 'R']) {
    const g = s === 'L' ? -1 : 1, u = frac(ph + (g < 0 ? 0 : .5)), f = J[a['foot' + s]]; let y, z, tip; if (u < duty) { const p = u / duty; y = A * (1 - 2 * p); const late = clamp((p - .68) / .32, 0, 1); z = .075 * late * late; tip = mix(.24, .05, run) * (1 - smooth(0, .16, p)) - .85 * late * late; } else { const q = (u - duty) / (1 - duty); y = -A + 2 * A * smooth(0, 1, q ** .9); z = mix(.095, .30, run) * Math.sin(Math.PI * q ** mix(.85, .72, run)) + .13 * fast * Math.sin(Math.PI * q ** .8) + .075 * (1 - q) ** 3; tip = -.85 * (1 - smooth(0, .62, q)) + mix(.24, .05, run) * smooth(.6, 1, q); }
    y = mix(y, g > 0 ? .26 : -.16, air); z = mix(z, g > 0 ? .30 : .14, air); tip = mix(tip, -.45, air); const to = [f[0] * mix(.60, .40, run), f[1] - .02 + y - .05 * run, f[2] + z]; B.reach('thigh' + s, 'shin' + s, f, to, [g * .08, 1, .15], 'foot' + s, [[g * .12, Math.cos(tip), Math.sin(tip)], [0, 1, 0]]);
    const h = J[a['arm' + s]], sh = B.point(a.chest, h), swing = -g * sw, len = V.dist(h, J[a['fore' + s]]) + V.dist(J[a['fore' + s]], J[a['hand' + s]]); let hand = [sh[0] + g * mix(.10, .02, run), sh[1] + mix(.03 + swing * .24, .13 + swing * .27, run), sh[2] + mix(-len * .955 + Math.abs(swing) * .035, -.27 + Math.max(0, swing) * .20 - Math.max(0, -swing) * .04, run)], knee = [g * mix(.45, .30, run), -1, mix(0, -.55, run)];
    if (air) hand = V.mix(hand, [sh[0] + g * .30, sh[1] + .16, sh[2] - .16], air); if (torch && g > 0) { hand = V.mix(hand, [sh[0] - .02, sh[1] + .40 + .015 * swing, sh[2] - .14 + .03 * bob], torch); knee = [.7, -.35, -1]; } B.reach('arm' + s, 'fore' + s, J[a['hand' + s]], hand, knee, 'hand' + s);
  }
}
/** A body with its own bones, wherever its owner is. */
export class Body {
  constructor(scene, person) { this.person = person; this.set(scene); this.ph = 0; this.t = Math.random() * 9; this.m = new Float32Array(16); this.m[15] = 1; this.v = 0; this.air = 0; this.torch = 0; this.steps = 0; this.down = 0; }
  set(scene) { this.scene = scene; this.a = scene.bodies.bonesOf(this.person?.girl); this.b = scene.bodies.bonesOf(this.person?.girl); this.sun = 1; }
  /** Once per picture. p: feet; yaw: where they face; v: metres a second; down: 0 upright .. 1 on the ground. Tells when a foot comes down. */
  move(dt, p, yaw, v, { air = false, torch = false, look = 0, up = 0, down = 0 } = {}) {
    this.t += dt; this.v += (v - this.v) * ease(dt, .09); this.air += ((air ? 1 : 0) - this.air) * ease(dt, .07); this.torch += ((torch ? 1 : 0) - this.torch) * ease(dt, .12); this.down += (down - this.down) * ease(dt, down > this.down ? .08 : .22); const was = this.ph; if (this.v > .15 && !air) this.ph += this.v / pace(this.v) * dt; const step = Math.floor(this.ph * 2) !== Math.floor(was * 2) && this.v > .6; if (step) this.steps++;
    this.look = (this.look ?? 0) + (look - (this.look ?? 0)) * ease(dt, .14); this.up = (this.up ?? 0) + (up - (this.up ?? 0)) * ease(dt, .14); const turn = this.yaw === undefined ? 0 : wrap(yaw - this.yaw) / Math.max(dt, .004); this.yaw = yaw; this.bank = (this.bank ?? 0) + (clamp(turn * this.v * .012, -.22, .22) - (this.bank ?? 0)) * ease(dt, .14); this.p = p; this.step = step; return step;
  }
  /** Adds it to what the scene draws. self: seen from its own eyes, then only its shadow is there. */
  show({ self = false, near = true, patch = true } = {}) {
    const S = this.scene, G = S.ground, P = this.person ?? {}, A = this.a, k = smooth(.05, .9, this.v); if (this.fixed) this.fixed(A, this.t); else stand(A, this.t, 0); if (this.torch > .02 && k < 1) { const J = A.J, sh = A.point(A.at.chest, J[A.at.armR]); A.reach('armR', 'foreR', J[A.at.handR], V.mix(A.point(A.at.handR, J[A.at.handR]), [sh[0] - .02, sh[1] + .40, sh[2] - .14], this.torch), [.7, -.35, -1], 'handR'); } if (!this.fixed && (k > 0 || this.air > .01)) { stride(this.b, frac(this.ph), Math.max(this.v, .3), { air: this.air, torch: this.torch, look: this.look, up: this.up, bank: this.bank }); const w = Math.max(k, this.air), x = A.m, y = this.b.m; if (w >= .999) x.set(y); else for (let i = 0; i < x.length; i++) x[i] += (y[i] - x[i]) * w; }
    const tall = P.tall ?? 1, wide = Math.sqrt(P.wide ?? 1), c = Math.cos(this.yaw), s = Math.sin(this.yaw), d = this.down * 1.5, cd = Math.cos(d), sd = Math.sin(d), m = this.m, p = this.p; m[0] = c * wide; m[1] = -s * wide; m[2] = 0; m[4] = s * cd; m[5] = c * cd; m[6] = sd; m[8] = -s * sd * tall; m[9] = -c * sd * tall; m[10] = cd * tall; m[12] = p[0]; m[13] = p[1]; m[14] = p[2] + .14 * this.down; if (this.flat) this.flat(m, p, this.yaw);
    const Q = G?.shade; if (Q?.sun) { const q = Q.at(p[0], p[1], p[2] + .9); this.sun += (q - this.sun) * .15; } else this.sun = 1; if (patch) { const z = this.floor ?? G.height(p[0], p[1]), h = p[2] - z; S.cars.patches.push([p[0], p[1], z, .36 + h * .12, clamp(1 - h * .7, 0, 1)]); } if (!self) S.bodies.add({ person: P, bones: A, m, sun: this.sun, near, r: 2 }); const q = this.torch > .5 ? this.hand() : null; if (q) { this.lamp = q; if (!self) S.things.loose.push({ mesh: S.torch ??= torchMesh(S), m: M.axes(this.tm ??= new Float32Array(16), q.x, q.f, q.u, q.p), r: .5 }); } else this.lamp = null;
  }
  /** Where the right hand is, and where what it holds points. */
  hand() { const B = this.a, m = this.m, h = B.at.handR, j = B.J[h], at = (q) => [m[0] * q[0] + m[4] * q[1] + m[8] * q[2] + m[12], m[1] * q[0] + m[5] * q[1] + m[9] * q[2] + m[13], m[2] * q[0] + m[6] * q[1] + m[10] * q[2] + m[14]], p = at(B.point(h, [j[0] + .07, j[1] + .05, j[2] - .03])), cy = Math.cos(this.yaw + (this.look ?? 0) * .9), sy = Math.sin(this.yaw + (this.look ?? 0) * .9), z = Math.sin((this.up ?? 0) - .06), f = V.norm([sy, cy, z]), x = V.norm(V.cross(f, [0, 0, 1])); return { p, f, x, u: V.cross(x, f) }; }
}
/** A black torch, as long as a hand. */
const torchMesh = (S) => { const v = [], ix = [], N = 8, ring = (y, r, c) => { const o = v.length / 12; for (let i = 0; i <= N; i++) { const a = i / N * TAU; v.push(Math.cos(a) * r, y, Math.sin(a) * r, Math.cos(a), 0, Math.sin(a), ...c, 255, -1, -1); } return o; }, join = (a, b) => { for (let i = 0; i < N; i++) ix.push(a + i, a + i + 1, b + i + 1, a + i, b + i + 1, b + i); }, K = [22, 23, 25], L = [58, 60, 64]; join(ring(-.10, .016, K), ring(.07, .016, K)); join(ring(.07, .016, L), ring(.09, .026, L)); join(ring(.09, .026, L), ring(.125, .027, L)); const o = v.length / 12; v.push(0, .125, 0, 0, 1, 0, 255, 246, 220, 0, -1, -1); for (let i = 0; i <= N; i++) { const a = i / N * TAU; v.push(Math.cos(a) * .026, .125, Math.sin(a) * .026, 0, 1, 0, 255, 246, 220, 0, -1, -1); } for (let i = 0; i < N; i++) ix.push(o, o + i + 1, o + i + 2); return S.things.mesh(v, ix); };

/** Oneself on foot. rows(x, y): what stands around there (see match.js), cars(x, y): cars about: { x, y, yaw, vx, vy, nose, tail, half }. */
export class Walker {
  constructor(scene, ground, person, p, yaw, { rows, cars, dark }) {
    this.ground = ground; this.rows = rows; this.cars = cars; this.p = [p[0], p[1], p[2] ?? ground.height(p[0], p[1])]; this.yaw = yaw; this.v = [0, 0]; this.vz = 0; this.on = true; this.body = new Body(scene, person); this.torch = dark; this.look = { yaw, pitch: -.12, dist: 1.2, still: 9 }; this.first = false; this.downT = 0; this.jumpT = 0; this.wait = 0; this.speed = 0; this.events = []; this.sf = {}; this.eyeZ = this.p[2]; this.deep = 0;
  }
  get place() { return this.p; }
  get vel() { return [this.v[0], this.v[1], this.vz]; }
  /** w: { x (right), y (ahead), run, jump, turn (radians), tilt }: what the hands want. */
  step(dt, w, frozen = false) {
    const L = this.look, G = this.ground; L.yaw = wrap(L.yaw + w.turn); L.pitch = clamp(L.pitch + w.tilt, -1.15, .85); L.still = Math.abs(w.turn) + Math.abs(w.tilt) > 1e-4 ? 0 : L.still + dt; this.wait = Math.max(0, this.wait - dt); if (this.downT > 0) this.downT -= dt; const lying = this.downT > .35;
    let wx = w.x, wy = w.y, k = Math.hypot(wx, wy); if (k > 1) { wx /= k; wy /= k; k = 1; } if (frozen || lying) k = 0; const cy = Math.cos(L.yaw), sy = Math.sin(L.yaw), top = (w.run ? RUN : k > .75 ? JOG : STROLL * k / .75) * (1 - .62 * clamp(this.deep / WADE, 0, 1)) * (this.hurt > .5 ? .82 : 1), dx = k ? (cy * wx + sy * wy) / k : 0, dy = k ? (-sy * wx + cy * wy) / k : 0, grip = this.on ? lying ? .28 : .11 : .9;
    for (let left = Math.min(dt, .1); left > 1e-5; left -= .016) {
      const h = Math.min(left, .016), e = ease(h, grip); this.v[0] += (dx * top * (k > 0) - this.v[0]) * e; this.v[1] += (dy * top * (k > 0) - this.v[1]) * e; if (w.jump && this.on && this.wait <= 0 && !lying && !frozen && this.deep < .7) { this.vz = 4.3; this.on = false; this.wait = .32; w.jump = false; this.events.push('jump'); }
      const x0 = this.p[0], y0 = this.p[1], deep0 = this.deep; this.p[0] += this.v[0] * h; this.p[1] += this.v[1] * h; this.push(h);
      const n = G.normal(this.p[0], this.p[1], .35); if (n[2] < .64 && this.on) { this.p[0] += n[0] * h * 5; this.p[1] += n[1] * h * 5; } G.surface(this.sf, this.p[0], this.p[1]); this.deep = this.sf.deep ?? 0; if (this.deep > WADE && this.deep > deep0) { this.p[0] = x0; this.p[1] = y0; this.v[0] *= .5; this.v[1] *= .5; this.deep = deep0; }
      const floor = this.floor(); if (this.on) { if (this.p[2] - floor > .55) { this.on = false; this.vz = 0; } else this.p[2] += (floor - this.p[2]) * (floor > this.p[2] ? ease(h, .035) : ease(h, .05)); } if (!this.on) { this.vz -= 11.5 * h; this.p[2] += this.vz * h; if (this.p[2] <= floor) { if (this.vz < -3.4) this.events.push('land'); this.p[2] = floor; this.on = true; this.vz = 0; } }
    }
    this.speed = Math.hypot(this.v[0], this.v[1]); if (this.first) this.yaw = L.yaw; else if (this.speed > .35 && !lying && k) this.yaw = wrap(this.yaw + wrap(Math.atan2(this.v[0], this.v[1]) - this.yaw) * ease(dt, .085)); if (k && !this.first && L.still > .9) { const off = wrap(Math.atan2(this.v[0], this.v[1]) - L.yaw); if (Math.abs(off) < 2.6) L.yaw = wrap(L.yaw + clamp(off, -1, 1) * dt * .95); L.pitch += (-.12 - L.pitch) * ease(dt, 1.4); }
    this.body.floor = this.floor(); const turn = clamp(wrap(L.yaw - this.yaw), -1.2, 1.2), step = this.body.move(dt, this.p, this.yaw, this.speed, { air: !this.on && this.jumpAir(), torch: this.torch, look: Math.abs(wrap(L.yaw - this.yaw)) < 2 ? turn : 0, up: L.pitch * .6 + .06, down: this.downT > .35 ? 1 : 0 }); if (step && this.on) this.events.push(this.deep > .06 ? 'wade' : this.sf.soft > .35 ? 'soft' : 'step');
  }
  jumpAir() { return this.vz > -9; }
  /** What one stands on: the ground, or something low that has a top. */
  floor() { const [x, y, z] = this.p; let f = this.ground.height(x, y); for (const o of this.rows(x, y)) if (o.kind === 4 && !o.gone && o.top < z + STEP && o.top > f) { const c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dy = y - o.y; if (Math.abs(dx * c - dy * s) < o.hx + .12 && Math.abs(dx * s + dy * c) < o.hy + .12) f = o.top; } return f; }
  /** Walls, trunks, cars: nobody walks through them. A car that comes fast throws one over. */
  push(h) {
    const p = this.p; for (let go = 0; go < 2; go++) for (const o of this.rows(p[0], p[1])) {
      if (o.gone || o.kind === 3) continue; if ((o.top ?? 9e9) < p[2] + STEP * (this.on ? 1 : .35)) continue; if (o.kind === 4) { const c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = p[0] - o.x, dy = p[1] - o.y, a = dx * c - dy * s, b = dx * s + dy * c, ea = o.hx + ROUND - Math.abs(a), eb = o.hy + ROUND - Math.abs(b); if (ea <= 0 || eb <= 0) continue; let na = 0, nb = 0, d; if (ea < eb) { na = Math.sign(a || 1); d = ea; } else { nb = Math.sign(b || 1); d = eb; } this.out(na * c + nb * s, -na * s + nb * c, d); continue; }
      const r = Math.max(.05, o.r - .04) + ROUND * .8, dx = p[0] - o.x, dy = p[1] - o.y, q = dx * dx + dy * dy; if (q >= r * r) continue; const d = Math.sqrt(q) || 1e-3; this.out(dx / d, dy / d, r - d);
    }
    for (const o of this.cars(p[0], p[1])) { const s = Math.sin(o.yaw), c = Math.cos(o.yaw), dx = p[0] - o.x, dy = p[1] - o.y, f = dx * s + dy * c, r = dx * c - dy * s, qf = clamp(f, o.tail, o.nose), qr = clamp(r, -o.half, o.half); let ef = f - qf, er = r - qr, d = Math.hypot(ef, er); if (d >= ROUND || p[2] > (o.z ?? p[2]) + 1.2) continue; if (d > 1e-4) { ef /= d; er /= d; d = ROUND - d; } else { const a = o.half - Math.abs(r); er = Math.sign(r || 1); ef = 0; d = a + ROUND; } const nx = ef * s + er * c, ny = ef * c - er * s, hit = (o.vx ?? 0) * nx + (o.vy ?? 0) * ny; this.out(nx, ny, d); if (hit > 3.2 && this.downT <= 0) this.knock([o.vx * .75 + nx * 1.5, o.vy * .75 + ny * 1.5], Math.min(4.6, 1.2 + hit * .2), hit); }
    void h;
  }
  out(nx, ny, d) { this.p[0] += nx * d; this.p[1] += ny * d; const v = this.v[0] * nx + this.v[1] * ny; if (v < 0) { this.v[0] -= nx * v; this.v[1] -= ny * v; } }
  /** Thrown over. v: how fast it throws one, up; hard: for the noise. */
  knock(v, up = 2.6, hard = 6) { this.v = v.slice(0, 2); this.vz = up; this.on = false; this.downT = 1.35; this.events.push('fall'); this.blow = hard; this.yaw = Math.atan2(-v[0], -v[1]); }
  /** The eye behind it, over the right shoulder; in a narrow place it comes closer. solid(x, y): walls. */
  view(dt, t) {
    const L = this.look, p = this.p, tall = this.body.person?.tall ?? 1, cp = Math.cos(L.pitch), f = [Math.sin(L.yaw) * cp, Math.cos(L.yaw) * cp, Math.sin(L.pitch)], r = [Math.cos(L.yaw), -Math.sin(L.yaw), 0], fast = smooth(3.6, 6.8, this.speed); this.eyeZ += (p[2] - this.eyeZ) * ease(dt, this.on ? .06 : .02); if (Math.abs(this.eyeZ - p[2]) > 1.5) this.eyeZ = p[2]; void t;
    if (this.first) { const e = [p[0] + Math.sin(this.yaw) * .10, p[1] + Math.cos(this.yaw) * .10, this.eyeZ + (this.downT > .35 ? .35 : 1.60 * tall) + .018 * Math.cos(this.body.ph * 12.566) * smooth(.5, 4, this.speed)]; return { eye: e, fwd: f, up: [0, 0, 1], fov: 1.12 + .08 * fast, near: .06 }; }
    const at = [p[0], p[1], this.eyeZ + 1.42 * tall], want = 3.1 + .7 * fast, side = .42; let far = want; for (let d = .25; d <= want + .01; d += .15) { const x = at[0] - f[0] * d + r[0] * side * Math.min(1, d), y = at[1] - f[1] * d + r[1] * side * Math.min(1, d), z = at[2] - f[2] * d; if (this.solidAt(x, y, z, .22) || z < this.ground.height(x, y) + .22) { far = Math.max(.35, d - .22); break; } } L.dist = far < L.dist ? far : L.dist + (far - L.dist) * ease(dt, .25); const D = L.dist, q = side * Math.min(1, D), eye = [at[0] - f[0] * D + r[0] * q, at[1] - f[1] * D + r[1] * q, at[2] - f[2] * D]; eye[2] = Math.max(eye[2], this.ground.height(eye[0], eye[1]) + .2); return { eye, fwd: f, up: [0, 0, 1], fov: 1.02 + .10 * fast, near: .10 };
  }
  /** Is there a wall here? */
  solidAt(x, y, z, r = 0) { for (const o of this.rows(x, y)) { if (o.kind !== 4 || o.gone || (o.top ?? 9e9) < z) continue; const c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dy = y - o.y; if (Math.abs(dx * c - dy * s) < o.hx + r && Math.abs(dx * s + dy * c) < o.hy + r) return true; } return false; }
}

/** Somebody else on foot: places come in a few times a second, in between we guess. */
export class Stranger {
  constructor(scene, person) { this.body = new Body(scene, person); this.q = []; this.p = [0, 0, -50]; this.v = [0, 0, 0]; this.yaw = 0; this.speed = 0; this.torch = false; this.hidden = true; this.downT = 0; }
  heard(s) { const l = this.q[this.q.length - 1]; if (l && s.t <= l.t) return; this.q.push(s); if (this.q.length > 10) this.q.shift(); }
  update(dt, now) {
    const q = this.q; if (!q.length) return; const t = now - .13; while (q.length > 2 && q[1].t <= t) q.shift(); const a = q[0], b = q[1], l = q[q.length - 1]; let s = l; if (b && t < l.t) { const k = clamp((t - a.t) / Math.max(.001, b.t - a.t), 0, 1); this.p = V.mix(a.p, b.p, k); this.yaw = a.yaw + wrap(b.yaw - a.yaw) * k; this.look = a.look + wrap(b.look - a.look) * k; this.up = mix(a.up, b.up, k); s = k > .5 ? b : a; } else { const e = clamp(t - l.t, 0, .4); this.p = [l.p[0] + Math.sin(l.way) * l.v * e, l.p[1] + Math.cos(l.way) * l.v * e, l.p[2]]; this.yaw = l.yaw; this.look = l.look; this.up = l.up; }
    this.hidden = false; this.speed = s.v; this.v = [Math.sin(s.way) * s.v, Math.cos(s.way) * s.v, 0]; this.torch = !!(s.bits & 1); this.stepped = this.body.move(dt, this.p, this.yaw, s.v, { air: !!(s.bits & 2), torch: this.torch, look: clamp(wrap(this.look - this.yaw), -1.2, 1.2), up: this.up * .6 + .06, down: s.bits & 4 ? 1 : 0 });
  }
  get place() { return this.p; } get vel() { return this.v; }
}
/** A place on foot as 32 bytes: 5, whose, torch 1 | in the air 2 | on the ground 4. */
export function packWalk(t, w) { const b = new ArrayBuffer(32), d = new DataView(b), i = (x, k) => Math.max(-32767, Math.min(32767, Math.round(x * k))); d.setUint8(0, 5); d.setUint8(2, (w.torch ? 1 : 0) | (w.on ? 0 : 2) | (w.downT > .35 ? 4 : 0)); d.setFloat64(4, t); d.setFloat32(12, w.p[0]); d.setFloat32(16, w.p[1]); d.setFloat32(20, w.p[2]); d.setInt16(24, i(wrap(w.yaw), 10000)); d.setInt16(26, i(wrap(Math.atan2(w.v[0], w.v[1])), 10000)); d.setInt16(28, i(wrap(w.look.yaw), 10000)); d.setInt8(30, i(w.look.pitch, 80)); d.setUint8(31, Math.min(255, Math.round(w.speed * 16))); return b; }
export function readWalk(d) { if (d.byteLength < 32) return null; const s = { bits: d.getUint8(2), t: d.getFloat64(4), p: [d.getFloat32(12), d.getFloat32(16), d.getFloat32(20)], yaw: d.getInt16(24) / 10000, way: d.getInt16(26) / 10000, look: d.getInt16(28) / 10000, up: d.getInt8(30) / 80, v: d.getUint8(31) / 16 }; return [s.t, ...s.p].every(Number.isFinite) && Math.abs(s.p[0]) < 2e4 && Math.abs(s.p[1]) < 2e4 && Math.abs(s.p[2]) < 2e3 ? s : null; }
