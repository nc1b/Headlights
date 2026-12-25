// Takes the game's own data out of the page.
import { pack, picture, bytes, album } from './pack.js';
import { loadFlora } from '../gl/flora.js';
import { loadVarg } from '../gl/varg.js';
import { loadProps } from '../gl/props.js';
/** What depends on who draws. soft: our own engine. */
export async function grounds(soft) { return { flora: await loadFlora(soft) }; }
/** The plants of the wood and those of the coast as one. */
async function plants() { const [a, b] = await Promise.all([pack('plants.bin'), pack('green.bin')]), vb = new Uint8Array(a.vb.length + b.vb.length), ib = new Uint32Array(a.ib.length + b.ib.length), n = a.vb.length / 20, m = a.ib.length; vb.set(a.vb); vb.set(b.vb, a.vb.length); ib.set(a.ib); for (let i = 0; i < b.ib.length; i++) ib[m + i] = b.ib[i] + n; for (const p of Object.values(b.meta.plants)) for (const l of p.lods) l[0] += m; return { meta: { ...a.meta, plants: { ...a.meta.plants, ...b.meta.plants } }, vb, ib }; }
export async function loadAll(step = () => {}, soft = false) {
  const jobs = { plants: plants(), trollvei: pack('trollvei.bin'), cars: pack('cars.bin'), varg: loadVarg(), film: bytes('film.bin'), people: pack('people.bin'), monsters: pack('monsters.bin'), faces: picture('faces.webp'), beast: picture('beast.webp'), hands: pack('hands.bin'), gun: picture('gun.webp'), hair: picture('hair.webp'), clothes: picture('clothes.webp'), walls: album('walls.bin'), props: loadProps(), ground: album('ground.bin'), road: picture('road.webp'), street: picture('street.webp'), helmet: pack('helmet.bin'), shell: picture('helmet.webp'), lie: grounds(soft) }, names = Object.keys(jobs); let done = 0; const out = {}; await Promise.all(names.map(async (n) => { out[n] = await jobs[n]; step(++done / names.length); })); const { lie, ...rest } = out; return { ...rest, ...lie };
}
export const rawFile = bytes;
