// Takes the game's own data out of the page.
import { pack, picture, bytes } from './pack.js';
/** A picture as plain bytes, with its fourth channel untouched. */
async function pixels(name) {
  const b = await picture(name), small = (c) => { try { return c.getContext('webgl2') ?? c.getContext('webgl'); } catch { return null; } }, gl = (typeof OffscreenCanvas === 'function' && small(new OffscreenCanvas(8, 8))) || small(Object.assign(document.createElement('canvas'), { width: 8, height: 8 })); if (!gl) throw new Error('webgl2'); // some browsers have the first kind of canvas, but no WebGL on it
  const t = gl.createTexture(), f = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); const h = 512, out = new Uint8Array(b.width * b.height * 4); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
  for (let y = 0; y < b.height; y += h) { const part = await createImageBitmap(b, 0, y, b.width, h, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, part); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); gl.readPixels(0, 0, b.width, h, gl.RGBA, gl.UNSIGNED_BYTE, out.subarray(y * b.width * 4)); part.close?.(); }
  gl.getExtension('WEBGL_lose_context')?.loseContext(); return { out, width: b.width };
}
export async function loadAll(step = () => {}) {
  const jobs = { plants: pack('plants.bin'), trollvei: pack('trollvei.bin'), cars: pack('cars.bin'), people: pack('people.bin'), monsters: pack('monsters.bin'), faces: picture('faces.webp'), hair: picture('hair.webp'), groundRaw: pixels('ground.webp'), road: picture('road.webp') }, names = Object.keys(jobs); let done = 0; const out = {}; await Promise.all(names.map(async (n) => { out[n] = await jobs[n]; step(++done / names.length); })); out.ground = { width: out.groundRaw.width }; out.groundBytes = out.groundRaw.out; return out;
}
export const rawFile = bytes;
