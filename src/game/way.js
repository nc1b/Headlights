// Finding the way: how far it still is, which way to turn at the next junction, and what a co-driver would say.
import { wrap, clamp } from '../core/math.js';
import { routes, routeTo, paceNotes } from '../world/roads.js';
const GRADE = ['', 'hairpin', 'two', 'three', 'four', 'five', 'six'];
export class Way {
  constructor(ground, things) { this.g = ground; this.R = ground.roads; this.things = things; this.net = this.R.shape === 'net'; this.to = null; this.spoken = new Set(); this.notes = this.R.edges.map((e) => paceNotes(e)); this.from = new Map(); }
  far(node) { let r = this.from.get(node); if (!r) this.from.set(node, r = routes(this.R, node, (e) => e.closed)); return r; }
  /** Sets where to go: { node } or { e, s } or a place { x, y }. */
  aim(goal) { if (!goal) { this.to = null; return; } let node = goal.node; if (node === undefined) node = this.R.nodes.reduce((b, n) => (Math.hypot(n.x - goal.x, n.y - goal.y) < Math.hypot(b.x - goal.x, b.y - goal.y) ? n : b)).id; this.to = { ...goal, node }; }
  /** Place on the net: edge, metres along it, and which way one looks. */
  here(x, y, yaw) { this.g.height(x, y); const h = this.g.hit, e = h.edge; if (!e) return null; return { e, s: h.s, over: h.over, fwd: Math.abs(wrap(yaw - e.head[h.i])) < Math.PI / 2 }; }
  /** Metres to the goal over open roads. */
  left(q) { if (!this.to || !q) return Infinity; const r = this.far(this.to.node); if (this.to.e === q.e.id && this.to.s !== undefined) return Math.abs(this.to.s - q.s); return Math.min(r.far[q.e.a] + q.s, r.far[q.e.b] + q.e.long - q.s); }
  /** What to do at the next junction: { dist, turn (radians, + = right), back (one goes the wrong way), node } */
  next(q) {
    if (!this.net || !this.to || !q) return null; const r = this.far(this.to.node), e = q.e, da = r.far[e.a] + q.s, db = r.far[e.b] + e.long - q.s; if (this.to.e === e.id && this.to.s !== undefined) { const ahead = (this.to.s > q.s) === q.fwd; return { dist: Math.abs(this.to.s - q.s), arrive: true, back: !ahead }; } const toB = db < da, back = toB !== q.fwd, end = toB ? e.b : e.a, dist = toB ? e.long - q.s : q.s, step = r.back[end]; if (!step) return { dist, arrive: true, back, node: end };
    const out = this.R.nodes[end].ways.find((w) => w.e === step.e), inc = toB ? e.head[e.n - 1] : e.head[0] + Math.PI; return { dist, turn: out ? wrap(out.head - inc) : 0, back, node: end, ways: this.R.nodes[end].ways.length };
  }
  /** The roads from here to the goal as parts for car/ai.js. */
  parts(q) { if (!this.to || !q) return null; const r = this.far(this.to.node), e = q.e, toB = r.far[e.b] + e.long - q.s < r.far[e.a] + q.s, end = toB ? e.b : e.a, out = [{ edge: e, back: !toB }]; for (const w of routeTo(r, end).reverse()) out.push({ edge: this.R.edges[w.e], back: !w.end }); return out; }
  /** Words of a co-driver, if there is something to say: { text, icon } */
  speak(q, speed) {
    if (!q) return null; if (this.net) { const n = this.next(q); if (!n) return null; if (n.back) return this.once(`back${q.e.id}`, { text: 'Turn around', icon: 'back' }, 6); if (n.arrive) return n.dist < 120 ? this.once(`arr${this.to.node}`, { text: 'It is right ahead', icon: 'goal' }) : null; const t = n.turn, w = Math.abs(t) < .45 ? 'Straight on' : Math.abs(t) > 2.6 ? 'Turn around' : `${Math.abs(t) > 1.9 ? 'Sharp ' : ''}${t > 0 ? 'right' : 'left'}`, icon = Math.abs(t) < .45 ? 'on' : t > 0 ? 'right' : 'left', near = Math.max(55, speed * 4); if (n.dist < near) return this.once(`t${n.node}/${q.e.id}`, { text: n.ways > 2 ? `${w[0].toUpperCase()}${w.slice(1)}` : `Follow the road ${t > 0 ? 'right' : 'left'}`, icon }); return null; }
    const e = q.e, dir = q.fwd ? 1 : -1, look = 35 + speed * 3.1, L = this.notes[e.id]; for (let i = 0; i < L.length; i++) { const k = L[dir > 0 ? i : L.length - 1 - i], s0 = dir > 0 ? k.s : k.end; let d = (s0 - q.s) * dir; if (e.loop && d < -e.long / 2) d += e.long; if (d < 0 || d > look) continue; const lap = e.loop ? Math.floor((this.turns ?? 0)) : 0, key = `n${lap}/${dir}/${k.s | 0}`; if (this.spoken.has(key)) continue; if (k.crest) return this.once(key, { text: k.big ? 'Jump' : 'Crest', icon: 'crest' }); const side = k.side * dir > 0 ? 'right' : 'left', text = k.grade === 1 ? `Hairpin ${side}` : `${side[0].toUpperCase()}${side.slice(1)} ${GRADE[k.grade]}${k.long ? ' long' : ''}${k.tight && dir > 0 ? ' tightens' : ''}`; return this.once(key, { text, icon: k.grade === 1 ? `pin-${side}` : side, grade: k.grade }); } return null;
  }
  once(key, v, again = 0) { const t = performance.now() / 1000; if (again) { if ((this.agains ??= {})[key] > t) return null; this.agains[key] = t + again; return v; } if (this.spoken.has(key)) return null; this.spoken.add(key); return v; }
  forget() { this.spoken.clear(); }
}
/** A driver that goes where one tells it: at each junction the way that fits the last word best. */
export class Obedient { constructor(way) { this.way = way; this.word = 'on'; this.parts = []; } tell(w) { this.word = w; } choose(e, back) { const R = this.way.R, end = back ? e.a : e.b, node = R.nodes[end], inc = back ? e.head[0] + Math.PI : e.head[e.n - 1], want = { on: 0, left: -1.45, right: 1.45, back: Math.PI }[this.word] ?? 0; let best = null, m = 1e9; for (const w of node.ways) { const same = w.e === e.id; if (same && this.word !== 'back' && node.ways.length > 1) continue; const d = Math.abs(wrap(wrap(w.head - inc) - want)) + (R.edges[w.e].closed && this.word === 'on' ? 1.2 : 0); if (d < m) { m = d; best = w; } } if (this.word !== 'on') this.word = 'on'; return best ? { edge: R.edges[best.e], back: !!best.end } : null; } }
export const clampWay = clamp;
