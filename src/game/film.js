// Short films in between: how it begins, the first time it comes for you, how you get out, and how you don't. The world and its people are the real ones; only the camera is somewhere else, and sometimes a monster stands in for the one that hunts.
import { V, clamp, smooth, mix } from '../core/math.js';
import { MonsterView, MOOD } from './monsters.js';
import { MONSTERS } from './rules.js';
const soft = (a, b, x) => smooth(a, b, x), hand = (t, k = 1) => [Math.sin(t * 1.7) * .012 * k + Math.sin(t * 3.1 + 2) * .006 * k, Math.sin(t * 1.3 + 1) * .010 * k, Math.sin(t * 2.3 + 4) * .008 * k]; // nobody holds a camera quite still

export class Film {
  /** shots: [{ long, begin, view(k 0 .. 1, t) → { eye, at, fov } }]; then: what happens when it is over. */
  constructor(m, name, shots, { then = null, slow = 1, bars = true } = {}) { this.m = m; this.name = name; this.shots = shots; this.then = then; this.slow = slow; this.bars = bars; this.i = 0; this.t = 0; this.all = 0; this.done = false; this.lights = []; this.text = this.sub = ''; this.actor = null; shots[0].begin?.(this); this.look(0); }
  get long() { return this.shots.reduce((n, s) => n + s.long, 0); }
  look(dt) { const s = this.shots[this.i], v = s.view(clamp(this.t / s.long, 0, 1), this.t, this), G = this.m.ground, eye = v.eye.slice(); eye[2] = Math.max(eye[2], G.height(eye[0], eye[1]) + (s.low ?? .28)); const h = hand(this.all, v.shake ?? 1), fwd = V.norm(V.add(V.norm(V.sub(v.at, eye)), h)); this.view = { eye, fwd, up: v.up ?? [0, 0, 1], fov: v.fov ?? .8, near: .06 }; this.actor?.update(dt, 0, v.eyes ?? eye); }
  /** Once per picture, before it is drawn. */
  update(dt) { if (this.done) return; this.t += dt; this.all += dt; while (this.t >= this.shots[this.i].long) { this.t -= this.shots[this.i].long; this.shots[this.i].end?.(this); if (++this.i >= this.shots.length) { this.i--; this.finish(); return; } this.lights = []; this.shots[this.i].begin?.(this); } this.look(dt); }
  finish() { if (this.done) return; this.done = true; this.actor?.gone(); for (const s of this.shots) s.undo?.(this); this.then?.(); }
  /** Somebody to play the monster. */
  cast(p, yaw, mood = MOOD.lurk, v = 0) { const m = this.m, k = MONSTERS[m.rules.monster]?.kind ?? 'stag', a = this.actor = new MonsterView(m.scene, m.ground, k, m.rules.size); a.t = 2; this.play(p, yaw, v, mood); return a; }
  play(p, yaw, v, mood) { this.actor?.set([p[0], p[1], this.m.ground.height(p[0], p[1])], yaw, v, mood); }
  /** The head of whoever plays the monster. */
  get face() { return this.actor.face; }
}
const place = (r, x, y, z = 0) => { const s = Math.sin(r.yaw), c = Math.cos(r.yaw), p = r.place; return [p[0] + c * x + s * y, p[1] - s * x + c * y, p[2] + z]; };
/** A place in the road ahead of this car, some way off: [place, the direction in which the car is]. */
function ahead(m, r, far) { const G = m.ground, p = r.place; G.height(p[0], p[1]); const e = G.hit.edge; if (!e) return null; const s0 = G.hit.i * e.ds, q0 = G.onRoad(e, clamp(s0, 0, e.long), 0), way = Math.sin(r.yaw) * Math.sin(q0.head) + Math.cos(r.yaw) * Math.cos(q0.head) >= 0 ? 1 : -1, s = s0 + way * far, q = G.onRoad(e, e.loop ? (s + e.long) % e.long : clamp(s, 3, e.long - 3), .9); return Math.hypot(q.x - p[0], q.y - p[1]) < 14 ? null : [[q.x, q.y, 0], Math.atan2(p[0] - q.x, p[1] - q.y)]; }
const dim = (m, p, a, k = 1) => { // moonlight from behind, a little from the side of the camera
  const day = m.air.dark ? 1 : 2.6, at = (d, s, z) => [p[0] + Math.sin(a) * d + Math.cos(a) * s, p[1] + Math.cos(a) * d - Math.sin(a) * s, m.ground.height(p[0], p[1]) + z], L = (q, col, reach) => ({ p: q, fwd: [0, 1, 0], right: [1, 0, 0], col: col.map((x) => x * k), reach, bulb: true }); return [L(at(-2.6, 2.0, 4.8), m.air.dark ? [2.6, 3.6, 6.0] : [0, 0, 0], 11), L(at(3.6, -2.4, 1.9), [10, 9.4, 8.6].map((x) => x * day), 12)]; };

/** How it begins. secs: how long there is until the countdown. */
export function opening(m, secs) {
  const r = m.lead, k = clamp(secs / 9.2, .55, 1.1), hunted = m.hunted, name = m.rules.words.title || (hunted ? m.rules.words.monster || MONSTERS[m.rules.monster].name : ''), L = r.lights, was = { head: L.head, tail: L.tail, flick: r.flick }, spot = hunted ? ahead(m, r, 34) : null, tall = { stag: 3.1, man: 2.2, pack: .9, legs: 2.6, truck: 1.4 }[MONSTERS[m.rules.monster]?.kind] ?? 3; const side = Math.random() < .5 ? 1 : -1;
  const shots = [{ long: 3.4 * k, low: 3, begin: (f) => { L.head = 0; L.tail = 1; f.text = m.land.name; f.sub = `World ${m.rules.code.slice(0, 3)} ${m.rules.code.slice(3)}`; }, view: (q) => { const e = soft(0, 1, q); return { eye: place(r, side * mix(5.5, 3.2, e), mix(-31, -10.5, e), mix(14.5, 4.2, e)), at: place(r, 0, mix(9, 2, e), mix(1.5, .8, e)), fov: .80 }; } },
    { long: 2.5 * k, low: .25, begin: (f) => { f.text = f.sub = ''; }, view: (q, t) => { if (q > .34 && !L.head) { L.head = was.head || 1; L.tail = 1; m.on.sound?.('switch'); } return { eye: place(r, side * mix(1.9, 1.35, q), r.box[1] + mix(2.9, 2.3, q), .42), at: place(r, side * .15, r.box[1] - .9, .74), fov: .86 }; }, undo: () => { L.head = was.head; L.tail = was.tail; r.flick = was.flick; } }];
  if (spot) { const [p, a] = spot, far = (d, w) => [p[0] - Math.sin(a) * d + Math.cos(a) * w, p[1] - Math.cos(a) * d - Math.sin(a) * w, 0], z = m.ground.height(p[0], p[1]), away = { pack: 3.6, legs: 7.6, truck: 6.4 }[MONSTERS[m.rules.monster].kind] ?? 5.0; shots.push({ long: 3.3 * k, begin: (f) => { L.head = L.tail = 1; f.text = name.toUpperCase(); f.cast(p, a, MOOD.lurk); f.lights = dim(m, p, a + Math.PI - side * .7, .95); f.said = false; }, /* it looks at your car; then at us */ view: (q, t, f) => { const up = q > .20; f.play(p, a + side * 2.35 * soft(.44, .82, q), 0, up ? MOOD.stare : MOOD.lurk); if (up && !f.said) { f.said = true; m.on.cry?.(f.actor, 'moan'); } f.actor.stared = Math.max(0, t - 1.4) * 2.4; const c = far(mix(away * 1.15, away * .9, q) * m.rules.size, side * mix(1.3, .7, q)); return { eye: [c[0], c[1], m.ground.height(c[0], c[1]) + .45], at: [p[0], p[1], z + mix(tall * .5, tall * .92, soft(.15, .7, q)) * m.rules.size], fov: mix(.90, .78, q) }; } }); }
  return new Film(m, 'opening', shots);
}
/** The first time it comes for you. Time nearly stands still meanwhile (only when nobody else plays). */
export function reveal(m, v, then) {
  const r = m.lead, side = Math.random() < .5 ? 1 : -1, big = (v.k ?? 1) * (v.kind === 'pack' ? .55 : v.kind === 'legs' ? 1.25 : 1), a = () => Math.atan2(r.place[0] - v.p[0], r.place[1] - v.p[1]), off = (d, s, z) => { const q = a(); return [v.p[0] + Math.sin(q) * d + Math.cos(q) * s, v.p[1] + Math.cos(q) * d - Math.sin(q) * s, v.p[2] + z]; };
  return new Film(m, 'reveal', [{ long: .95, begin: (f) => { f.text = ''; f.lights = dim(m, v.p, a(), 1.2); }, view: (q) => ({ eye: off(mix(3.6, 3.0, q) * big, side * 1.7 * big, .5), at: V.add(v.face, [0, 0, -.25 * big]), fov: .84, eyes: r.place }) }, { long: .85, begin: (f) => { f.lights = dim(m, v.p, a(), .7); }, view: (q) => ({ eye: off(mix(-4.6, -3.9, q) * big, -side * 1.8 * big, mix(2.6, 2.3, q) * big), at: V.add(r.place, [0, 0, 1]), fov: .72 }) }], { slow: .10, then });
}
/** Out through the gate; it stops there and looks after you. */
export function escape(m, then) {
  const r = m.lead, f0 = m.finish, q = m.ground.onRoad(f0.e, f0.s, 0), into = Math.sin(r.yaw) * Math.sin(q.head) + Math.cos(r.yaw) * Math.cos(q.head) < 0 ? q.head + Math.PI : q.head, at = (d, s) => [q.x + Math.sin(into) * d + Math.cos(into) * s, q.y + Math.cos(into) * d - Math.sin(into) * s, 0], side = Math.random() < .5 ? 1 : -1, z = m.ground.height(q.x, q.y), hunted = m.hunted;
  const shots = [{ long: 2.3, view: (k) => ({ eye: V.add(at(13, side * 5.5), [0, 0, z + 1.1]), at: V.add(r.place, [0, 0, .7]), fov: mix(.75, .55, k) }) }]; if (hunted) shots.push({ long: 3.9, begin: (f) => { f.cast(at(-26, side * .8), into, MOOD.hunt, 14); f.lights = dim(m, at(-3, 0), into, 1.4); f.said = false; }, view: (k, t, f) => { const d = -26 + 23 * soft(0, .42, k), stop = k > .40; f.play(at(d, side * .8), into, stop ? 0 : 14 * (1 - k), stop ? MOOD.stare : MOOD.hunt); if (stop) f.actor.stared = (t - 1.6) * 3.4; if (k > .58 && !f.said) { f.said = true; m.on.cry?.(f.actor, 'cry'); } return { eye: V.add(at(5.2, -side * 2.0), [0, 0, z + .8]), at: V.add(at(d, side * .8), [0, 0, z + mix(1.6, 2.7, soft(.4, .8, k)) * m.rules.size]), fov: mix(.9, .74, k) }; } }); return new Film(m, 'escape', shots, { then });
}
/** The last life is gone: it stands by the car. */
export function taken(m, then) {
  const r = m.lead ?? m.wrecked, side = Math.random() < .5 ? 1 : -1, p = place(r, side * (r.box[2] + 1.5), .5), y = Math.atan2(r.place[0] - p[0], r.place[1] - p[1]);
  return new Film(m, 'taken', [{ long: 4.6, begin: (f) => { f.cast(p, y, MOOD.lurk); f.lights = dim(m, p, y + 2.4, 1.1); f.said = false; f.text = 'IT GOT YOU'; }, view: (k, t, f) => { r.flick = t < 2.3 ? (Math.sin(t * 41) * Math.sin(t * 13) > .1 ? .9 : .12) : 0; const e = soft(0, 1, k); f.play(p, y + 1.5 * soft(.55, .85, k) * side, 0, k > .30 ? MOOD.stare : MOOD.lurk); f.actor.stared = Math.max(0, t - 2.4) * 2.6; if (k > .62 && !f.said) { f.said = true; m.on.cry?.(f.actor, 'moan'); } const eye = place(r, side * mix(5.2, 7.2, e), mix(4.2, 6.6, e), mix(1.0, 4.4, e)); return { eye, at: place(r, side * .8, .3, mix(1.0, 1.7, e)), fov: .82 }; }, undo: () => { r.flick = 1; } }], { then });
}
