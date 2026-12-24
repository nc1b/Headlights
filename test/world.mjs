// The same six digits have to give the same world on every computer, for ever; and every world has to be playable.
import { createHash } from 'node:crypto';
import { world, ok, finish } from './kit.mjs';
import { Way } from '../src/game/way.js';
import { furnish, treasure } from '../src/world/things.js';
import { ROAD_KINDS } from '../src/world/code.js';
const print_ = (g, t) => { const h = createHash('sha256'), f = new Float64Array(3); for (const e of g.roads.edges) for (let i = 0; i < e.n; i += 7) { f[0] = Math.round(e.x[i] * 100); f[1] = Math.round(e.y[i] * 100); f[2] = Math.round(g.height(e.x[i] + 9, e.y[i] - 7) * 100); h.update(new Uint8Array(f.buffer)); } h.update(g.roads.edges.map((e) => (e.closed ? 1 : 0)).join('')); for (const c of treasure(g, t, 5, 0)) h.update(`${c.x.toFixed(1)},${c.y.toFixed(1)}`); return h.digest('hex').slice(0, 12); };
// If one of these changes, friends with an older file see another world under the same code: then VERSION in src/net/rooms.js has to go up.
const KNOWN = { '007184': '', '016321': '', '232500': '', '374111': '', '589777': '', '991042': '' };
import fs from 'node:fs'; const file = new URL('./worlds.json', import.meta.url), have = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file)) : {}; for (const c of Object.keys(KNOWN)) { const g = world(c), t = furnish(g), p = print_(g, t); if (process.argv.includes('--write')) have[c] = p; else ok(`world ${c} is what it was`, have[c] === p, have[c] === p ? '' : `${have[c]} -> ${p}`); } if (process.argv.includes('--write')) { fs.writeFileSync(file, JSON.stringify(have, null, 1) + '\n'); console.log('written'); process.exit(0); }
let nets = 0, bad = [], slow = 0; const N = 60; for (let i = 0; i < N; i++) {
  const code = `${i % 10}${(i * 7) % 10}${i % 10 < 6 ? i % 10 : 6 + (i >> 2) % 4}${String((i * 137) % 1000).padStart(3, '0')}`, t0 = performance.now(), g = world(code), t = furnish(g), ms = performance.now() - t0; slow = Math.max(slow, ms); const R = g.roads, say = (s) => bad.push(`${code} ${s}`); if (!t.start || !t.finish) say('no start or finish'); if (R.edges.some((e) => e.long > 100 && [...e.x, ...e.y].some((v) => !Number.isFinite(v)))) say('broken road');
  if (R.shape !== ROAD_KINDS[+code[2]].shape) say('wrong kind of roads'); if (R.shape !== 'net') continue; nets++; const w = new Way(g, t), q = { e: t.start.e, s: t.start.s, fwd: !t.start.back }; if (t.start.e.closed || t.finish.e.closed) say('start or finish is closed'); for (const c of [...treasure(g, t, 10, i), { node: t.to, e: t.finish.e.id, s: t.finish.s }]) { w.aim(c); const p = w.parts(q); if (!Number.isFinite(w.left(q)) || !p?.length) say(`no way to ${c.node}`); else if (p.some((x) => x.edge.closed)) say(`closed road on the way to ${c.node}`); }
}
ok(`${N} worlds, ${nets} of them nets: every goal can be reached over open roads`, !bad.length, bad.slice(0, 5).join('; ')); ok('no world takes long to build', slow < 700, `${slow.toFixed(0)} ms at most`); finish();
