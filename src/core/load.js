// Takes the game's own data out of the page.
import { pack, picture, bytes, album } from './pack.js';
import { loadFlora } from '../gl/flora.js';
import { loadVarg } from '../gl/varg.js';
/** What depends on who draws. soft: our own engine. */
export async function grounds(soft) { return { flora: await loadFlora(soft) }; }
export async function loadAll(step = () => {}, soft = false) {
  const jobs = { plants: pack('plants.bin'), trollvei: pack('trollvei.bin'), cars: pack('cars.bin'), varg: loadVarg(), film: bytes('film.bin'), people: pack('people.bin'), monsters: pack('monsters.bin'), faces: picture('faces.webp'), beast: picture('beast.webp'), hands: pack('hands.bin'), gun: picture('gun.webp'), hair: picture('hair.webp'), clothes: picture('clothes.webp'), walls: album('walls.bin'), ground: album('ground.bin'), road: picture('road.webp'), street: picture('street.webp'), helmet: pack('helmet.bin'), shell: picture('helmet.webp'), lie: grounds(soft) }, names = Object.keys(jobs); let done = 0; const out = {}; await Promise.all(names.map(async (n) => { out[n] = await jobs[n]; step(++done / names.length); })); const { lie, ...rest } = out; return { ...rest, ...lie };
}
export const rawFile = bytes;
