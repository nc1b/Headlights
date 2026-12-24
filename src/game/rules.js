// What is played, where, and by which rules. In a room it is the leader who says so; the host's computer keeps it and checks what comes in.
import { numOk, wholeOk, pickOk, cleanWords } from './looks.js';
import { clean6, readCode, ROAD_KINDS } from '../world/code.js';
import { SKIES, LANDS } from '../world/lands.js';
export const MODES = {
  race: { name: 'Race', about: 'First one over the line wins. On loops, laps count.' },
  hunt: { name: 'Monster hunt', about: 'Something is out there. Find the fuel cans, then get to the gate before it gets you.' },
  crew: { name: 'Driver + map', about: 'Two people, one car: one drives and sees no map, the other one has the map and says where to go.' },
  free: { name: 'Free drive', about: 'No clock, no rules. Just the road.' },
};
export const MONSTERS = [
  { name: 'The Stag', about: 'Tall, antlers, gallops through the wood', speed: 1, kind: 'stag' }, { name: 'Long Legs', about: 'Eight legs, walks over the trees', speed: .86, kind: 'legs' }, { name: 'The Hollow Man', about: 'Thin, silent, sprints and gets tired', speed: 1.12, kind: 'man' }, { name: 'The Pack', about: 'Three of them, and they surround you', speed: 1.02, kind: 'pack' }, { name: 'The Wrecker', about: 'A truck with nobody at the wheel', speed: 1.1, kind: 'truck' },
];
export const RULES0 = { mode: 'hunt', code: '057184', cars: 1, laps: 3, rivals: 3, skill: 1, lives: 3, cans: 4, monster: 0, monsters: 1, speed: 1, size: 1, sharp: 1, player: 0, turned: 0, crash: 1, damage: 1, tuning: 0, sameCar: 0, minimap: 1, route: 1, time: 0, catchup: 0, see: 1, fog: 1, hills: 1, plants: 1, grip: 1, gravity: 1, bright: 1, jumps: 1, sky: -1, snowing: 0, traps: 1, words: { title: '', start: '', finish: '', monster: '', boards: ['LAST GAS|40 MILES', 'YOU SHOULD|NOT BE HERE', 'KEEP YOUR|LIGHTS ON'] } };
/** What the leader can turn, for the menu: [key, name, choices as [value, name]] or [key, name, from, to, step, unit]. when: only shown if. */
export const TURN = {
  Rules: [['lives', 'Lives', [[1, '1'], [3, '3'], [5, '5'], [0, 'Endless']], (r) => r.mode === 'hunt' || r.mode === 'crew'], ['cans', 'Fuel cans to find', 1, 10, 1, '', (r) => r.mode === 'hunt' || r.mode === 'crew'], ['laps', 'Laps', 1, 10, 1, '', (r) => ROAD_KINDS[+r.code[2]].shape === 'loop'], ['time', 'Time limit', [[0, 'None'], [180, '3 min'], [300, '5 min'], [600, '10 min']], (r) => r.mode !== 'free'], ['rivals', 'Computer drivers', 0, 5, 1, '', (r) => r.mode === 'race'], ['skill', 'How good they are', [[.75, 'Easy'], [.88, 'Fair'], [1, 'Good'], [1.12, 'Brutal']], (r) => r.mode === 'race'], ['crash', 'Cars bump into each other', [[1, 'Yes'], [0, 'No']]], ['damage', 'Crashes hurt', [[0, 'Never'], [1, 'A little'], [2, 'A lot']]], ['tuning', 'Tuned engines allowed', [[1, 'Yes'], [0, 'No, same for all']]], ['sameCar', 'Everybody in the leader’s car', [[0, 'No'], [1, 'Yes']]], ['minimap', 'Small map while driving', [[1, 'Yes'], [0, 'No']], (r) => r.mode !== 'crew'], ['route', 'Blue line on the map: the way to the next goal', [[1, 'Yes'], [0, 'No, find it yourselves']]], ['catchup', 'Help for whoever is behind', [[0, 'Off'], [1, 'On']], (r) => r.mode === 'race']],
  Monster: [['monster', 'Which one', MONSTERS.map((m, i) => [i, m.name])], ['monsters', 'How many', 0, 6, 1, ''], ['speed', 'How fast', [[.7, 'Slow'], [.88, 'Careful'], [1, 'Fast'], [1.15, 'Faster'], [1.35, 'Unfair']]], ['size', 'How big', .5, 3, .1, '×'], ['sharp', 'Eyes and ears', [[.6, 'Poor'], [1, 'Good'], [1.6, 'Perfect']]], ['player', 'Who is the monster', [[0, 'The computer'], [1, 'One of us'], [2, 'Half of us']]], ['turned', 'Whoever is caught', [[0, 'Tries again'], [1, 'Becomes one too']]], ['traps', 'Closed roads', [[1, 'Yes'], [0, 'No']]]],
  World: [['sky', 'Sky', [[-1, 'From the code'], ...SKIES.map((s, i) => [i, s.name])]], ['snowing', 'Snowfall', [[0, 'No'], [1, 'Yes']]], ['fog', 'Fog', .2, 4, .1, '×'], ['see', 'How far one sees', .6, 1.4, .1, '×'], ['bright', 'Brightness', .6, 2, .1, '×'], ['hills', 'Hills', 0, 3, .1, '×'], ['jumps', 'Bumps and crests', 0, 3, .1, '×'], ['plants', 'How much grows', .2, 1.6, .1, '×'], ['grip', 'Grip', .3, 1.6, .05, '×'], ['gravity', 'Gravity', .2, 2, .05, '×']],
};
const RANGE = {}; for (const l of Object.values(TURN)) for (const [k, , a, b] of l) RANGE[k] = Array.isArray(a) ? a.map((c) => c[0]) : [a, b];
const STEPS = {}; for (const l of Object.values(TURN)) for (const [k, , a, , st] of l) if (!Array.isArray(a)) STEPS[k] = st;
export function cleanRules(r, from = RULES0) {
  const out = { ...from, words: { ...from.words, boards: from.words.boards.slice() } }; if (!r || typeof r !== 'object') return out; if (Object.hasOwn(MODES, r.mode)) out.mode = r.mode; const c = clean6(r.code); if (c) out.code = c;
  for (const [k, l] of Object.entries(RANGE)) { if (r[k] === undefined) continue; const numbers = k in STEPS; out[k] = numbers ? Math.round(numOk(r[k], l[0], l[1], out[k]) / STEPS[k]) * STEPS[k] : pickOk(r[k], l, out[k]); }
  const w = r.words; if (w && typeof w === 'object') { for (const k of ['title', 'start', 'finish', 'monster']) if (typeof w[k] === 'string') out.words[k] = cleanWords(w[k], 22); if (Array.isArray(w.boards)) out.words.boards = w.boards.slice(0, 4).map((t) => cleanWords(t, 48)); } if (out.mode === 'crew' && ROAD_KINDS[+out.code[2]].shape !== 'net') out.code = out.code.slice(0, 2) + '6' + out.code.slice(3); return out;
}
/** The world that the rules ask for: the code says which, the rest is what the leader has turned. */
export function worldOf(r) { const w = readCode(r.code); if (r.sky >= 0) w.sky = r.sky; const s = SKIES[w.sky], L = LANDS[w.land]; return { ...w, wet: L.snow ? 0 : s.wet, snowing: r.snowing || (L.snow && s.rain ? 1 : 0) ? 1 : L.snow ? undefined : 0, ice: r.snowing && !L.snow ? .35 : 0, fog: r.fog, see: r.see, bright: r.bright, hills: r.hills, jumps: r.jumps, plants: r.plants, grip: r.grip, gravity: r.gravity, slick: L.ice ? .48 : 1 }; }
export const wholeNumber = wholeOk;
