// What hunts you: where it goes, what it notices, when it strikes; and how that looks.
import { V, clamp, ease, wrap, smooth, mix } from '../core/math.js';
import { gallop, crawl, walk } from '../gl/bones.js';
import { routes, routeTo } from '../world/roads.js';
import { MONSTERS } from './rules.js';
import { Ride } from './driver.js';
import { cleanCar } from './looks.js';
export const MOOD = { lurk: 0, hunt: 1, strike: 2, stun: 3 };
const KIND = { stag: { top: 23.5, turn: 2.3, reach: 2.6, puff: 17, rest: 5 }, legs: { top: 19.5, turn: 1.9, reach: 3.6, puff: 60, rest: 2, over: true }, man: { top: 26, turn: 3, reach: 2.2, puff: 9, rest: 6 }, pack: { top: 23, turn: 3.2, reach: 1.9, puff: 13, rest: 4 }, truck: { top: 30, turn: 1.5, reach: 3.4, puff: 99, rest: 1, road: true } };

/** Thinks only on the host's computer. */
export class Monster {
  constructor(id, kind, ground, solids, { speed = 1, size = 1, sharp = 1, by = null } = {}) { this.id = id; this.kind = kind; this.K = KIND[kind]; this.ground = ground; this.solids = solids; this.speed = speed; this.size = size; this.sharp = sharp; this.by = by; this.p = [0, 0, 0]; this.yaw = 0; this.v = 0; this.mood = MOOD.lurk; this.t = 0; this.breath = this.K.puff; this.lost = 0; this.seen = null; this.wait = 0; this.blind = 0; this.proof = 0; this.goal = null; this.far = 0; this.hitWait = 0; }
  put(x, y, yaw = 0) { this.p = [x, y, this.ground.height(x, y)]; this.yaw = yaw; this.v = 0; this.path = null; }
  /** Comes out of the dark somewhere behind or beside its prey, never in sight. */
  lurkNear(q, from, to, rnd) { for (let i = 0; i < 14; i++) { const a = q.yaw + Math.PI + (rnd() - .5) * 3.4, d = from + (to - from) * rnd(), x = q.p[0] + Math.sin(a) * d, y = q.p[1] + Math.cos(a) * d; if (this.K.road) { const n = this.ground.roads.nodes.reduce((b, c) => (Math.abs(Math.hypot(c.x - q.p[0], c.y - q.p[1]) - d) < Math.abs(Math.hypot(b.x - q.p[0], b.y - q.p[1]) - d) ? c : b)); this.put(n.x, n.y, a + Math.PI); return; } this.ground.height(x, y); if (this.ground.hit.over > 6 && !this.ground.blocked?.(x, y)) { this.put(x, y, a + Math.PI); return; } } this.put(q.p[0] - Math.sin(q.yaw) * from, q.p[1] - Math.cos(q.yaw) * from, q.yaw); }
  /** prey: [{ id, p, vel, yaw, speed, lights, high, loud 0..1, out, shy (seconds in which it can't be hurt) }]. Gives what happened: { hit: id } */
  think(dt, prey, rnd) {
    this.t += dt; this.wait -= dt; this.proof -= dt; this.hitWait -= dt; const K = this.K, live = prey.filter((q) => !q.out); let best = null, score = 1e9;
    for (const q of live) { const d = V.dist(q.p, this.p), see = (q.lights ? 95 : 26) * this.sharp, hear = (18 + 85 * q.loud) * this.sharp; q.d = d; const notice = d < Math.max(see, hear) || (this.seen === q.id && d < see * 1.6); if (notice && d < score) { score = d; best = q; } }
    if (this.mood === MOOD.stun) { this.v += (0 - this.v) * ease(dt, .3); if (this.wait <= 0) { this.mood = MOOD.hunt; this.breath = K.puff; } this.go(dt, 0); return null; }
    if (this.mood === MOOD.strike) { const q = live.find((x) => x.id === this.seen); if (q) this.turnTo(dt, q.p[0], q.p[1], 3); this.v += ((q ? Math.min(K.top * 1.15, q.speed + 7) : 4) - this.v) * ease(dt, .15); this.go(dt, this.v); if (this.wait <= 0) { this.mood = MOOD.stun; const near = q && V.dist(q.p, this.p) < (K.reach + 2.6) * Math.max(1, this.size); this.wait = near ? 3.4 : 1.6; if (near && !(q.shy > 0)) return { hit: q.id }; } return null; }
    if (best) { this.seen = best.id; this.lost = 0; if (this.mood !== MOOD.hunt) { this.mood = MOOD.hunt; this.howl = true; } } else { this.lost += dt; if (this.lost > 7 && this.mood === MOOD.hunt) { this.mood = MOOD.lurk; this.seen = null; this.goal = null; } }
    const q = live.find((x) => x.id === this.seen) ?? null; if (this.mood === MOOD.hunt && q) {
      // the high beam in its face stops it for a moment: that's what lights are for
      if (q.high && this.proof <= 0 && q.d < 34) { const dx = this.p[0] - q.p[0], dy = this.p[1] - q.p[1], off = Math.abs(wrap(Math.atan2(dx, dy) - q.yaw)); if (off < .28) { this.blind += dt; if (this.blind > .9) { this.blind = 0; this.proof = 11; this.mood = MOOD.stun; this.wait = 3.2; this.dazzled = true; return { dazzled: q.id }; } } else this.blind = Math.max(0, this.blind - dt); }
      const lead = clamp(q.d / Math.max(8, K.top), 0, 1.6), tx = q.p[0] + q.vel[0] * lead, ty = q.p[1] + q.vel[1] * lead, tired = this.breath <= 0, help = 1 + .28 * clamp((q.d - 45) / 90, 0, 1), most = K.top * this.speed * (tired ? .52 : 1) * help, gain = .4 + 1.2 * this.speed ** 3, top = q.d < 42 ? Math.min(most, Math.max(q.speed + gain, 9 * this.speed)) : most; // close behind you it gains slowly: you hear it breathe, and one mistake is enough
      this.breath += tired ? 0 : q.d < 80 ? -dt : dt * .5; if (tired) { this.rest = (this.rest ?? K.rest) - dt; if (this.rest <= 0) { this.breath = K.puff; this.rest = undefined; } } this.breath = Math.min(this.breath, K.puff);
      if (K.road && q.d > 26) this.follow(dt, q, top); else { this.turnTo(dt, tx, ty, K.turn); const off = Math.abs(wrap(Math.atan2(tx - this.p[0], ty - this.p[1]) - this.yaw)); this.v += (top * (1 - .6 * smooth(.5, 1.8, off)) - this.v) * ease(dt, this.v < top ? 1.1 : .5); this.go(dt, this.v); }
      if (q.d < (K.reach + 2.2) * Math.max(1, this.size) && this.hitWait <= 0 && !(q.shy > 0)) { this.mood = MOOD.strike; this.wait = .42; this.hitWait = 4; } return null;
    }
    // nothing noticed: it roams, drawn towards whoever is there; and if it is too far away it turns up somewhere closer
    const near = live.reduce((a, c) => (!a || c.d < a.d ? c : a), null); if (near) { this.far = near.d > 230 ? this.far + dt : 0; if (this.far > 9) { this.far = 0; this.lurkNear(near, 125, 190, rnd); } } if (!this.goal || Math.hypot(this.goal[0] - this.p[0], this.goal[1] - this.p[1]) < 9 || this.t > (this.until ?? 0)) { this.until = this.t + 14; const a = rnd() * 6.28, d = 30 + rnd() * 60; this.goal = near ? [near.p[0] + Math.sin(a) * d, near.p[1] + Math.cos(a) * d] : [this.p[0] + Math.sin(a) * d, this.p[1] + Math.cos(a) * d]; }
    if (K.road && near) this.follow(dt, near, 9 * this.speed); else { this.turnTo(dt, this.goal[0], this.goal[1], 1.4); this.v += (6.5 * this.speed - this.v) * ease(dt, .8); this.go(dt, this.v); } return null;
  }
  turnTo(dt, x, y, rate) { let a = Math.atan2(x - this.p[0], y - this.p[1]); if (!this.K.over && this.solids && this.v > 2) { const s = Math.sin(this.yaw), c = Math.cos(this.yaw); let push = 0; for (const o of this.solids(this.p[0], this.p[1])) { if (o.r < .09 || o.kind === 2) continue; const dx = o.x - this.p[0], dy = o.y - this.p[1], ahead = dx * s + dy * c, side = dx * c - dy * s; if (ahead > 0 && ahead < 5 + this.v * .3 && Math.abs(side) < o.r + 1) push -= Math.sign(side || 1) * (1 - ahead / (5 + this.v * .3)); } a += clamp(push, -1, 1) * .8; } const d = wrap(a - this.yaw), m = rate * dt * (1 + 2 / (1 + this.v)); this.yaw = wrap(this.yaw + clamp(d, -m, m)); }
  go(dt, v) { const L = this.ground.land, n = this.ground.hit; this.p[0] += Math.sin(this.yaw) * v * dt; this.p[1] += Math.cos(this.yaw) * v * dt; const z = this.ground.height(this.p[0], this.p[1]), w = Math.max(z, L.water !== undefined ? L.water - .3 : -1e9); this.p[2] += (w - this.p[2]) * ease(dt, .06); void n; }
  /** On the roads, from corner to corner: for the one that has wheels. */
  follow(dt, q, top) {
    const R = this.ground.roads; this.plan = (this.plan ?? 0) - dt; if (!this.path?.length || this.plan <= 0) { this.plan = 1.5; const near = (p) => R.nodes.reduce((b, n) => (Math.hypot(n.x - p[0], n.y - p[1]) < Math.hypot(b.x - p[0], b.y - p[1]) ? n : b)).id; this.ground.height(this.p[0], this.p[1]); const h = this.ground.hit, e = h.edge, pts = []; this.ground.height(q.p[0], q.p[1]); const qe = this.ground.hit.edge, qi = this.ground.hit.i, my = e ? this.at(e) : null; const run = (E, i, j) => { const st = i < j ? 4 : -4; for (let k = i; st > 0 ? k <= j : k >= j; k += st) pts.push([E.x[clamp(k, 0, E.n - 1)], E.y[clamp(k, 0, E.n - 1)]]); };
      if (e && qe === e) run(e, my, qi); else if (e && qe) { const ends = [[e.a, my], [e.b, e.n - 1 - my]], r = routes(R, near(q.p)); const to = ends.sort((a, b) => r.far[a[0]] + a[1] * 2 - r.far[b[0]] - b[1] * 2)[0][0]; run(e, my, to === e.a ? 0 : e.n - 1); for (const w of routeTo(r, to).reverse()) { const E = R.edges[w.e]; w.end ? run(E, 0, E.n - 1) : run(E, E.n - 1, 0); } const last = pts[pts.length - 1] ?? this.p, a = Math.hypot(qe.x[0] - last[0], qe.y[0] - last[1]) < Math.hypot(qe.x[qe.n - 1] - last[0], qe.y[qe.n - 1] - last[1]); run(qe, a ? 0 : qe.n - 1, qi); } this.path = pts; }
    while (this.path.length > 1 && Math.hypot(this.path[0][0] - this.p[0], this.path[0][1] - this.p[1]) < 5 + this.v * .32) this.path.shift(); const g = this.path[0] ?? [q.p[0], q.p[1]], off = Math.abs(wrap(Math.atan2(g[0] - this.p[0], g[1] - this.p[1]) - this.yaw)); this.turnTo(dt, g[0], g[1], this.K.turn * 1.6); this.v += (top * (1 - .72 * smooth(.12, .9, off)) - this.v) * ease(dt, this.v < top ? 1.3 : .35); this.go(dt, this.v);
  }
  at(e) { let b = 0, m = 1e18; for (let i = 0; i < e.n; i += 2) { const d = (e.x[i] - this.p[0]) ** 2 + (e.y[i] - this.p[1]) ** 2; if (d < m) { m = d; b = i; } } return b; }
}

/** How it looks, on every computer. */
export class MonsterView {
  constructor(scene, ground, kind, size) {
    this.scene = scene; this.ground = ground; this.kind = kind; this.size = size; this.q = []; this.p = [0, 0, -99]; this.yaw = 0; this.v = 0; this.ph = 0; this.mood = 0; this.jaw = 0; this.strike = 0; this.m = new Float32Array(16); this.t = Math.random() * 9;
    if (kind === 'truck') { this.ride = new Ride(scene, cleanCar({ car: 'Mulehide', colours: { a: '#0b0908', b: '#2a1a12', c: '#17181b' }, finish: 'Rusty', pattern: 'Rust', rim: 'Spikes', rimColour: '#17181b', lampColour: '#ff3a22', tint: 3, plate: '666' }), null); this.ride.lights.high = 1; } else { this.bones = scene.bodies.bonesFor(kind); this.d = scene.bodies.monsters[kind]; this.k = this.d.scale * size; }
  }
  gone() { this.ride?.gone(); }
  heard(s) { const l = this.q[this.q.length - 1]; if (l && s.t <= l.t) return; if (l && Math.hypot(s.p[0] - l.p[0], s.p[1] - l.p[1]) > 25) this.q.length = 0; this.q.push(s); if (this.q.length > 8) this.q.shift(); }
  set(p, yaw, v, mood) { this.now = { p, yaw, v, mood }; }
  update(dt, now, eye) {
    let s = this.now; if (!s) { const q = this.q; if (!q.length) return; const t = now - .14; while (q.length > 2 && q[1].t <= t) q.shift(); const [a, b] = q; if (b && t >= a.t) { const k = clamp((t - a.t) / Math.max(.001, b.t - a.t), 0, 1.4); s = { p: V.mix(a.p, b.p, k), yaw: a.yaw + wrap(b.yaw - a.yaw) * Math.min(k, 1), v: mix(a.v, b.v, Math.min(k, 1)), mood: b.mood }; } else { const l = q[q.length - 1], e = clamp(t - l.t, 0, .4); s = { ...l, p: [l.p[0] + Math.sin(l.yaw) * l.v * e, l.p[1] + Math.cos(l.yaw) * l.v * e, l.p[2]] }; } }
    this.p = s.p; this.v = s.v; this.mood = s.mood; this.yaw = s.yaw; this.t += dt; this.ph += Math.max(s.v, .25) * dt / (this.k ?? 1); this.jaw += ((s.mood >= 1 ? .55 + .45 * Math.sin(this.t * 7) : .1) - this.jaw) * ease(dt, .15); this.strike += ((s.mood === 2 ? 1 : 0) - this.strike) * ease(dt, .09); this.dist = Math.hypot(s.p[0] - eye[0], s.p[1] - eye[1]);
  }
  /** Poses it and adds it to the picture. */
  show(dt) {
    const s = { p: this.p, v: this.v, mood: this.mood }, d = this.dist ?? 1e9, c = Math.cos(this.yaw), n = Math.sin(this.yaw); if (d > this.scene.see * 1.1 || this.p[2] < -90) return;
    if (this.ride) { const r = this.ride, k = this.size, G = this.ground, z = (x, y) => G.height(s.p[0] + (c * x + n * y) * k, s.p[1] + (-n * x + c * y) * k), f = z(0, 1.6), b = z(0, -1.5), pit = Math.atan2(f - b, 3.1 * k), cp = Math.cos(pit), sp = Math.sin(pit), m = r.m; m[0] = c * k; m[1] = -n * k; m[2] = 0; m[4] = n * cp * k; m[5] = c * cp * k; m[6] = sp * k; m[8] = -n * sp * k; m[9] = -c * sp * k; m[10] = cp * k; m[12] = s.p[0]; m[13] = s.p[1]; m[14] = (f + b) / 2 + Math.sin(this.t * 23) * .012; for (const w of r.wheels) w.spin += s.v * dt / .385; r.show(dt, this.t); return; }
    const k = this.k, G = this.ground, floor = d < 60 ? (x, y) => clamp((G.height(s.p[0] + (c * x + n * y) * k, s.p[1] + (-n * x + c * y) * k) - s.p[2]) / k, -.7, .7) : null, B = this.bones, stun = s.mood === 3 ? Math.sin(this.t * 13) * .35 : 0; if (this.kind === 'man') walk(B, this.ph, s.v / k, floor, { wild: clamp(this.jaw + this.strike, 0, 1), long: 1.55, crouch: .25 + .5 * this.strike + (s.mood === 3 ? .6 : 0) }); else if (this.kind === 'legs') crawl(B, this.ph, s.v / k, floor, this.d.feet, { bob: .1 * Math.sin(this.t * 1.7) - (s.mood === 3 ? .5 : 0), strike: this.strike }); else gallop(B, this.ph, s.v / k, floor, { jaw: this.jaw + this.strike, look: stun, rear: this.strike * .55 });
    const m = this.m; m[0] = c * k; m[1] = -n * k; m[4] = n * k; m[5] = c * k; m[10] = k; m[12] = s.p[0]; m[13] = s.p[1]; m[14] = s.p[2]; m[15] = 1; this.scene.bodies.add({ monster: this.kind, bones: B, m, r: 4.5 * k, glow: 7 + 8 * this.jaw });
  }
  /** Where its face is, for whoever has to look at it. */
  get face() { const B = this.bones, h = B ? B.at.head ?? B.at.body : 0, e = this.ride ? [0, 2.6, 1] : h === undefined ? this.d.eye : B.point(h, this.d.eye), k = this.ride ? this.size : this.k, c = Math.cos(this.yaw), n = Math.sin(this.yaw); return [this.p[0] + (c * 0 + n * e[1]) * k, this.p[1] + (-n * 0 + c * e[1]) * k, this.p[2] + e[2] * k]; }
}
export const kindsOf = (r) => { const m = MONSTERS[r.monster] ?? MONSTERS[0], n = r.monsters; return m.kind === 'pack' ? Array(Math.min(9, n * 3)).fill('pack') : Array(n).fill(m.kind); };
