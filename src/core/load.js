// Takes the game's own data out of the page.
import { pack, picture, bytes, album, shelf } from './pack.js';
import { loadFlora } from '../gl/flora.js';
import { loadVarg } from '../gl/varg.js';
import { loadProps } from '../gl/props.js';
/** What depends on who draws. soft: our own engine. */
export async function grounds(soft) { return { flora: await loadFlora(soft) }; }
/** What grows and lies in the wood, at the coast (tools/coast/green.py), out of scans (scans.py) and in the newer lands (tools/grove/trees.py), as one. */
async function plants() { const all = await Promise.all(['plants.bin', 'green.bin', 'scans.bin', 'grove.bin'].map((f) => pack(f))), vb = new Uint8Array(all.reduce((n, a) => n + a.vb.length, 0)), ib = new Uint32Array(all.reduce((n, a) => n + a.ib.length, 0)), out = {}; let v = 0, m = 0; for (const a of all) { vb.set(a.vb, v); const n = v / 20; for (let i = 0; i < a.ib.length; i++) ib[m + i] = a.ib[i] + n; for (const [k, p] of Object.entries(a.meta.plants)) { for (const l of p.lods) l[0] += m; out[k] = p; } v += a.vb.length; m += a.ib.length; } return { meta: { ...all[0].meta, plants: out }, vb, ib }; }
export async function loadAll(step = () => {}, soft = false) {
  const jobs = { plants: plants(), trollvei: pack('trollvei.bin'), cars: pack('cars.bin'), varg: loadVarg(), film: bytes('film.bin'), people: pack('people.bin'), monsters: pack('monsters.bin'), faces: picture('faces.webp'), beast: picture('beast.webp'), hands: pack('hands.bin'), gun: picture('gun.webp'), hair: picture('hair.webp'), clothes: picture('clothes.webp'), walls: Promise.all(['walls.bin', 'town.bin', 'country.bin'].map(album)).then(shelf), props: loadProps(), ground: album('ground.bin'), road: picture('road.webp'), street: { open: () => picture('street.webp') } /* 34 MB when it is open, and only the city needs it */, puffs: picture('puffs.webp'), helmet: pack('helmet.bin'), shell: picture('helmet.webp'), lie: grounds(soft) }, names = Object.keys(jobs); let done = 0; const out = {}; await Promise.all(names.map(async (n) => { out[n] = await jobs[n]; step(++done / names.length); })); const { lie, ...rest } = out; return { ...rest, ...lie };
}
export const rawFile = bytes;
