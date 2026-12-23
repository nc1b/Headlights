// Every code of six digits is a world. The first digit is the land, the second the sky, the third the roads, the last three which one of a thousand it is.
// Whoever types the same code has the same world, without any connection: the map reader needs nothing but the code.
export const LAND = 0, SKY = 1, ROADS = 2;
export const ROAD_KINDS = [
  { name: 'Trollvei 84', about: 'The real thing: the 1.6 km stage of RallyBench', shape: 'troll' },
  { name: 'Sprint', about: 'A short stage, about 2 km', shape: 'stage', long: 2000, twist: .55 },
  { name: 'Long stage', about: 'About 6 km from start to finish', shape: 'stage', long: 6000, twist: .5 },
  { name: 'Hairpins', about: 'Up the hill, one hairpin after the other', shape: 'stage', long: 3000, twist: 1 },
  { name: 'Circuit', about: 'A loop with laps, tight', shape: 'loop', size: 300, twist: .8 },
  { name: 'Speedway', about: 'A long, fast loop with laps', shape: 'loop', size: 560, twist: .3 },
  { name: 'Crossroads', about: 'A small net of roads', shape: 'net', nx: 4, ny: 3, gap: 230, extra: .5 },
  { name: 'Backroads', about: 'A big net of roads, easy to get lost', shape: 'net', nx: 5, ny: 5, gap: 220, extra: .4 },
  { name: 'The maze', about: 'Tight, with many dead ends', shape: 'net', nx: 7, ny: 6, gap: 130, extra: .12 },
  { name: 'Twin valleys', about: 'Two nets with few ways across', shape: 'net', nx: 6, ny: 4, gap: 210, extra: .55, split: true },
];
export const isNet = (w) => ROAD_KINDS[w.roads].shape === 'net';
export const clean6 = (s) => { const c = String(s ?? '').replace(/\D/g, ''); return c.length === 6 ? c : null; };
export const readCode = (code) => ({ code, land: +code[0], sky: +code[1], roads: +code[2], seed: +code.slice(3) });
export const makeCode = (w) => `${w.land}${w.sky}${w.roads}${String(w.seed).padStart(3, '0')}`;
export const spaced = (code) => `${code.slice(0, 3)} ${code.slice(3)}`;
export const chanceCode = (kinds) => { const r = crypto.getRandomValues(new Uint32Array(4)), k = kinds ?? [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]; return `${r[0] % 10}${r[1] % 10}${k[r[2] % k.length]}${String(r[3] % 1000).padStart(3, '0')}`; };
