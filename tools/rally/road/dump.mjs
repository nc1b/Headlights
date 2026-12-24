// openness of the wood, the road's masks, and the textures of the road
import fs from 'node:fs'; import path from 'node:path'; const A = process.env.RALLY + '/public/assets';
const { load } = await import('./vpk.mjs').catch(() => ({})); if (!load) { console.log('no load.mjs'); process.exit(); }
const O = 'raw'; const l = load(`${A}/stage/light.pack`); fs.writeFileSync(`${O}/open.u8`, Buffer.from(l.get('open').buffer));
const r = load(`${A}/stage/road.pack`); console.log('road', JSON.stringify(r.meta).slice(0, 900)); console.log(Object.entries(r.arrays).map(([k, a]) => k + ':' + JSON.stringify(a).slice(0, 160)));
for (const k of Object.keys(r.arrays)) { const a = r.get(k); fs.writeFileSync(`${O}/road_${k}.bin`, Buffer.from(a.buffer, a.byteOffset, a.byteLength)); } fs.writeFileSync(`${O}/road.json`, JSON.stringify(r.meta));
