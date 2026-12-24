// Takes the game's own data out of the page.
import { pack, picture, bytes } from './pack.js';
import { loadFlora } from '../gl/flora.js';
import { loadVarg } from '../gl/varg.js';
/** A picture as plain bytes, with its fourth channel untouched. */
async function pixels(name) {
  const b = await picture(name), small = (c) => { try { return c.getContext('webgl2') ?? c.getContext('webgl'); } catch { return null; } }, gl = (typeof OffscreenCanvas === 'function' && small(new OffscreenCanvas(8, 8))) || small(Object.assign(document.createElement('canvas'), { width: 8, height: 8 })); if (!gl) throw new Error('webgl2'); // some browsers have the first kind of canvas, but no WebGL on it
  const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); const h = 512, out = new Uint8Array(b.width * b.height * 4); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
  for (let y = 0; y < b.height; y += h) { const part = await createImageBitmap(b, 0, y, b.width, h, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, part); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.readPixels(0, 0, b.width, h, gl.RGBA, gl.UNSIGNED_BYTE, out.subarray(y * b.width * 4)); part.close?.(); }
  gl.getExtension('WEBGL_lose_context')?.loseContext(); return { out, width: b.width };
}
/** The same without WebGL: the fourth channel lies beside the colours (tools/convert/flat.py). */
async function flat(name) { const b = await picture(name), c = document.createElement('canvas'), w = b.width / 2, h = b.height; c.width = b.width; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(b, 0, 0); const s = g.getImageData(0, 0, b.width, h).data, out = new Uint8Array(w * h * 4); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w * 2 + x) * 4, o = (y * w + x) * 4; out[o] = s[i]; out[o + 1] = s[i + 1]; out[o + 2] = s[i + 2]; out[o + 3] = s[i + w * 4]; } return { out, width: w, height: h }; }
/** Pictures of ground and road. soft: a small one of the ground for our own drawing engine. */
export async function grounds(soft) { const [g, road, street] = await Promise.all([soft ? flat('ground-flat.webp') : pixels('ground.webp'), picture('road.webp'), picture('street.webp')]); return { ground: { width: g.width }, groundBytes: g.out, road, street, flora: await loadFlora(soft) }; }
export async function loadAll(step = () => {}, soft = false) {
  const jobs = { plants: pack('plants.bin'), trollvei: pack('trollvei.bin'), cars: pack('cars.bin'), varg: loadVarg(), film: bytes('film.bin'), people: pack('people.bin'), monsters: pack('monsters.bin'), faces: picture('faces.webp'), beast: picture('beast.webp'), hands: pack('hands.bin'), gun: picture('gun.webp'), hair: picture('hair.webp'), clothes: picture('clothes.webp'), walls: flat('facades-flat.webp'), helmet: pack('helmet.bin'), shell: picture('helmet.webp'), lie: grounds(soft) }, names = Object.keys(jobs); let done = 0; const out = {}; await Promise.all(names.map(async (n) => { out[n] = await jobs[n]; step(++done / names.length); })); const { lie, ...rest } = out; return { ...rest, ...lie };
}
export const rawFile = bytes;
