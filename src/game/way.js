// Finding the way: over open roads, counted in metres of driving; what to do at the next junction, and what a co-driver would say.
import { wrap, clamp } from '../core/math.js';
import { routes, paceNotes } from '../world/roads.js';
const GRADE = ['', 'hairpin', 'two', 'three', 'four', 'five', 'six'], up = (s) => s[0].toUpperCase() + s.slice(1);
/** What turning round on the road is worth, in metres; and how far from its middle a junction ends. */
export const TURN = 90, CORNER = 19;
/** Gives every open way out of a junction a name that no other one has. exits: [{ a: radians, + = right, shut, from: the road one comes from }] */
export function nameExits(exits) {
  const open = exits.filter((x) => !x.shut && !x.from).sort((p, q) => p.a - q.a); for (const x of exits) { x.name = x.from ? 'Turn around' : ''; x.word = x.from ? 'back' : 'on'; } if (open.length === 1) { const x = open[0]; x.name = Math.abs(x.a) < .35 ? 'Straight on' : `Follow the road ${x.a > 0 ? 'right' : 'left'}`; x.word = Math.abs(x.a) < .35 ? 'on' : x.a > 0 ? 'right' : 'left'; return; }
  const near = open.filter((x) => Math.abs(x.a) < .8), mid = near.reduce((b, x) => (!b || Math.abs(x.a) < Math.abs(b.a) ? x : b), null); let fork = []; if (mid && Math.abs(mid.a) < .5) { fork = near.filter((x) => x === mid || Math.abs(x.a - mid.a) < .75); if (fork.length === 1) { mid.name = 'Straight on'; mid.word = 'on'; } else fork.forEach((x, i) => { x.name = i === 0 ? 'Keep left' : i === fork.length - 1 ? 'Keep right' : 'Straight on'; x.word = i === 0 ? 'left' : i === fork.length - 1 ? 'right' : 'on'; }); } else fork = [];
  for (const side of [-1, 1]) { const w = side > 0 ? 'right' : 'left', l = open.filter((x) => !fork.includes(x) && (x.a > 0 ? 1 : -1) === side).sort((p, q) => Math.abs(p.a) - Math.abs(q.a)); l.forEach((x, i) => { x.name = l.length === 1 ? (Math.abs(x.a) > 2.1 ? `Sharp ${w}` : up(w)) : l.length === 2 ? `${i ? 'Sharp' : 'Slight'} ${w}` : i === 0 ? `Slight ${w}` : i === l.length - 1 ? `Sharp ${w}` : up(w); x.word = w; }); }
}
export class Way {
  constructor(ground, things) { this.g = ground; this.R = ground.roads; this.things = things; this.net = this.R.shape === 'net'; this.to = null; this.spoken = new Set(); this.notes = this.R.edges.map((e) => paceNotes(e)); this.from = new Map(); this.kept = null; this.backT = 0; }
  far(node) { let r = this.from.get(node); if (!r) this.from.set(node, r = routes(this.R, node, (e) => e.closed)); return r; }
  /** For a goal: how far it is from every junction, and which road to take there. A goal can stand beside a junction or somewhere along a road. */
  table(to) {
    if (to.e === undefined || to.s === undefined) return this.far(to.node); const key = `${to.e}/${Math.round(to.s)}`; let T = this.from.get(key); if (T) return T; const e = this.R.edges[to.e], A = this.far(e.a), B = this.far(e.b), viaA = (n) => A.far[n] + to.s <= B.far[n] + e.long - to.s;
    T = { far: this.R.nodes.map((n) => Math.min(A.far[n.id] + to.s, B.far[n.id] + e.long - to.s)), back: this.R.nodes.map(({ id: n }) => (viaA(n) ? (n === e.a ? { node: e.b, e: e.id, end: 1, last: true } : A.back[n]) : n === e.b ? { node: e.a, e: e.id, end: 0, last: true } : B.back[n])) }; this.from.set(key, T); return T;
  }
  /** All roads from a junction to the goal: [{ e, end: at which end one leaves it }] */
  walk(T, n) { const l = []; for (let w = T.back[n]; w && l.length < 200; w = T.back[w.node]) { l.push(w); if (w.last) break; } return l; }
  whole(goal) { if (!goal) return null; let node = goal.node; if (node === undefined) node = this.R.nodes.reduce((b, n) => (Math.hypot(n.x - goal.x, n.y - goal.y) < Math.hypot(b.x - goal.x, b.y - goal.y) ? n : b)).id; return { ...goal, node }; }
  /** Sets where to go: { node } or { e, s } or a place { x, y }. */
  aim(goal) { this.to = this.whole(goal); this.kept = null; }
  /** Place on the net: edge, metres along it, which way one looks, and metres right of the middle of the road. */
  here(x, y, yaw) { this.g.height(x, y); const h = this.g.hit, e = h.edge; if (!e) return null; const head = e.head[h.i], fwd = Math.abs(wrap(yaw - head)) < Math.PI / 2; return { e, s: h.s, over: h.over, fwd, head: fwd ? head : wrap(head + Math.PI), x, y, off: ((x - e.x[h.i]) * Math.cos(head) - (y - e.y[h.i]) * Math.sin(head)) * (fwd ? 1 : -1) }; }
  /** The shortest way from here over open roads: { dist, cost (with turning round), back, toB, direct (on this very road) } */
  plan(q, goal = this.to) {
    const to = goal === this.to ? goal : this.whole(goal); if (!to || !q) return null; const e = q.e; let best = null; const take = (toB, dist, direct) => { const back = toB !== q.fwd, cost = dist + (back ? TURN : 0); if (Number.isFinite(dist) && (!best || cost < best.cost)) best = { dist, cost, back, toB, direct, to }; };
    if (!this.net) { const d = to.s - q.s; if (to.s === undefined) return null; if (e.loop) { const f = (d % e.long + e.long) % e.long; take(true, f, true); take(false, e.long - f, true); } else take(d > 0, Math.abs(d), true); return best; } const r = this.table(to);
    if (to.e === e.id && to.s !== undefined) take(to.s > q.s, Math.abs(to.s - q.s), true); take(true, e.long - q.s + r.far[e.b], false); take(false, q.s + r.far[e.a], false); return best;
  }
  /** Which goal is nearest to drive to: { i, cost } */
  nearest(q, goals, skip = []) { let b = -1, m = Infinity; goals.forEach((g, i) => { if (skip.includes(i)) return; const c = this.plan(q, g)?.cost ?? Infinity; if (b < 0 || c < m) { m = c; b = i; } }); return { i: b, cost: m }; }
  /** Where to start so that the first goal lies ahead: out of the first place on the road that leads to the nearest one. The same on every computer. */
  begin(goals) { return this.net ? this.out(this.things.from, goals) ?? this.things.start : this.things.start; }
  /** The road out of a junction that leads to the nearest of the goals: { e, s, back } */
  out(node, goals) { let best = null, m = Infinity; for (const w of this.R.nodes[node].ways) { const e = this.R.edges[w.e]; if (e.closed) continue; const s = w.end ? e.long - 12 : 12; for (const g of goals) { const p = this.plan({ e, s, fwd: !w.end }, g); if (p && !p.back && p.cost < m) { m = p.cost; best = { e, s, back: !!w.end }; } } } return best; }
  /** Metres to the goal over open roads. */
  left(q) { return this.plan(q)?.dist ?? Infinity; }
  /** The ways out of a junction for somebody who comes along edge e: angles, names, which one is right. */
  exits(node, e, toB, go) { const inc = toB ? e.head[e.n - 1] : e.head[0] + Math.PI, end = toB ? 1 : 0, l = this.R.nodes[node].ways.map((w) => ({ e: w.e, end: w.end, a: wrap(w.head - inc), shut: !!this.R.edges[w.e].closed && w.e !== go, from: w.e === e.id && w.end === end, go: w.e === go })); nameExits(l); return l; }
  /** What to do at the next junction: { dist, turn (radians, + = right), back (one goes the wrong way), node, exits, text } */
  next(q) {
    if (!this.net) return null; const p = this.plan(q); if (!p) return null; const T = this.table(p.to); let e = q.e, toB = p.toB, end = toB ? e.b : e.a, dist = toB ? e.long - q.s : q.s, step = T.back[end]; const there = { dist: p.dist, all: p.dist, arrive: true, back: p.back, node: p.to.node }; if (p.direct || !step) return there;
    while (this.R.nodes[end].ways.length === 2 && step.e !== e.id) { e = this.R.edges[step.e]; toB = !!step.end; if (step.last) return there; dist += e.long; end = step.node; step = T.back[end]; if (!step) return there; } // only a bend, nothing to decide
    const exits = this.exits(end, e, toB, step.e), go = exits.find((x) => x.go); return { dist, all: p.dist, turn: go?.a ?? 0, back: p.back, node: end, exits, go, text: go?.name ?? 'Turn around', ways: this.R.nodes[end].ways.length };
  }
  /** The roads from here to the goal as parts for car/ai.js. */
  parts(q) { const p = this.plan(q); if (!p) return null; const r = this.table(p.to), e = q.e, out = [{ edge: e, back: !p.toB }]; if (!p.direct) for (const w of this.walk(r, p.toB ? e.b : e.a)) out.push({ edge: this.R.edges[w.e], back: !w.end }); return out; }
  /** The same as lines for the map: [edge, from metre, to metre] */
  line(q) { const p = this.plan(q); if (!p) return []; const e = q.e; if (p.direct) return [[e, q.s, p.to.s]]; const r = this.table(p.to), out = [[e, q.s, p.toB ? e.long : 0]]; for (const w of this.walk(r, p.toB ? e.b : e.a)) { const f = this.R.edges[w.e]; if (w.last) { out.push([f, w.end ? 0 : f.long, p.to.s]); break; } out.push([f, w.end ? 0 : f.long, w.end ? f.long : 0]); } return out; }
  /** The sign that stands there until it is done: { text, icon, exits, grade, dist (metres), node, all (metres to the goal), then, back } or null. Once per picture. */
  guide(q, dt, speed) { return this.net ? this.junction(q, dt) : this.wrongWay(q, dt) ?? this.corner(q, speed); }
  /** On a road without junctions there is only one mistake to make. oneWay: laps count forwards only. */
  wrongWay(q, dt) { const back = q && (this.to ? this.plan(q)?.back : this.oneWay && !q.fwd); this.backT = back ? this.backT + dt : 0; return this.backT > 1.5 ? { text: 'Turn around', icon: 'back', back: true, dist: 0, all: this.to ? this.left(q) : 0 } : null; }
  junction(q, dt) {
    if (!q || !this.to) return this.kept = null; const k = this.kept, N = k && k.node !== undefined && !k.arrive ? this.R.nodes[k.node] : null; if (N && !k.back && !k.around && Math.hypot(q.x - N.x, q.y - N.y) < CORNER) { k.dist = 0; k.in = true; return k; } // in the middle of it the nearest road says nothing
    const n = this.next(q); if (!n) return this.kept = null; this.backT = n.back ? this.backT + dt : 0; if (n.back && this.backT < .8 && k && !k.back) return k; // sliding round a corner is not going the wrong way
    if (n.back) return this.kept = { text: 'Turn around', icon: 'back', back: true, dist: 0, all: n.all, node: n.node }; if (n.arrive) return this.kept = { text: this.to.gate ? 'To the gate' : 'Straight to it', icon: 'goal', arrive: true, dist: n.dist, all: n.all, node: n.node };
    const around = !!n.go?.from; return this.kept = { text: n.text, icon: around ? 'back' : 'way', around, exits: n.exits, word: n.go?.word ?? 'back', dist: n.dist, all: n.all, node: n.node };
  }
  noteText(k, dir) { if (k.crest) return k.big ? 'Jump' : 'Crest'; const side = k.side * dir > 0 ? 'right' : 'left'; return k.grade === 1 ? `Hairpin ${side}` : `${up(side)} ${GRADE[k.grade]}${k.long ? ' long' : ''}${k.tight && dir > 0 ? ' tightens' : ''}`; }
  noteIcon(k, dir) { const side = k.side * dir > 0 ? 'right' : 'left'; return k.crest ? 'crest' : k.grade === 1 ? `pin-${side}` : side; }
  /** The corner one is in, or the next one; and the one after it, if it follows closely. */
  corner(q, speed) {
    if (!q) return null; const e = q.e, dir = q.fwd ? 1 : -1, L = this.notes[e.id], look = 70 + speed * 4.6, m = L.length; if (!m) return null; let best = null, after = null; for (let j = 0; j < m; j++) { const k = L[dir > 0 ? j : m - 1 - j]; let a = ((dir > 0 ? k.s : k.end) - q.s) * dir, b = ((dir > 0 ? k.end : k.s) - q.s) * dir; if (e.loop) { if (b < -e.long / 2) { a += e.long; b += e.long; } } if (b < (k.crest ? 0 : 4) || a > look + 90) continue; if (!best || a < best.a) { after = best; best = { k, a, b }; } else if (!after || a < after.a) after = { k, a, b }; }
    if (!best || best.a > look) return null; return { text: this.noteText(best.k, dir), icon: this.noteIcon(best.k, dir), grade: best.k.grade, dist: Math.max(0, best.a), key: `${dir}/${best.k.s | 0}`, then: after && after.a - best.b < 55 ? this.noteText(after.k, dir) : '' };
  }
  /** Words of a co-driver, if there is something to say. g: what guide() says */
  speak(q, speed, g) {
    if (!q) return null; if (this.net) { if (!g) return null; if (g.back) return this.once(`back${q.e.id}`, 'Turn around', 7); if (g.arrive) return g.dist < 150 ? this.once(`arr${this.to.node}`, 'It is right ahead') : null; const key = `${g.node}/${q.e.id}`; if (g.dist < Math.max(48, speed * 3.4)) { this.spoken.add(`f${key}`); return this.once(`t${key}`, g.text); } if (g.dist < 420 && g.dist > Math.max(48, speed * 3.4) + 70) return this.once(`f${key}`, `In ${Math.round(g.dist / 50) * 50} metres, ${g.text[0].toLowerCase()}${g.text.slice(1)}, sign ${g.node + 1}`); return null; }
    if (g?.back) return this.once(`back${q.e.id}`, 'Turn around', 7); if (!g || g.dist > 35 + speed * 3.1) return null; return this.once(`n${q.e.loop ? Math.floor(this.turns ?? 0) : 0}/${g.key}`, g.text);
  }
  once(key, v, again = 0) { const t = performance.now() / 1000; if (again) { if ((this.agains ??= {})[key] > t) return null; this.agains[key] = t + again; return v; } if (this.spoken.has(key)) return null; this.spoken.add(key); return v; }
  forget() { this.spoken.clear(); this.agains = {}; }
}
/** A driver that goes where one tells it: at the next junction the way that the last word meant. */
export class Obedient {
  constructor(way) { this.way = way; this.word = 'on'; } tell(w) { this.word = w; }
  /** hint: the edge that is right, if the word leaves two open. */
  choose(e, back, hint) {
    const R = this.way.R, end = back ? e.a : e.b, l = this.way.exits(end, e, !back, -1), open = l.filter((x) => !x.from && !x.shut), want = { on: 0, left: -1.45, right: 1.45, back: Math.PI }[this.word] ?? 0, by = open.filter((x) => x.word === this.word); let best = by.find((x) => x.e === hint) ?? null, m = 1e9;
    if (!best) for (const x of by.length ? by : open.length ? open : l) { const d = Math.abs(wrap(x.a - want)); if (d < m) { m = d; best = x; } } this.word = 'on'; return best ? { edge: R.edges[best.e], back: !!best.end } : null;
  }
}
export const clampWay = clamp;
