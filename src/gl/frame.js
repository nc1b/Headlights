// The numbers that every shader sees in one picture: eye, light, fog, lamps, shadows. Same order as FRAME in light.glsl.js.
import { M, V, axesOf } from '../core/math.js';
import { LAMPS } from './light.glsl.js';
const AT = { vp: 0, shadow: 16, eye: 32, sky: 36, earth: 40, sunDir: 44, sunCol: 48, fogCol: 52, fogSun: 56, mist: 60, pos: 64, fwd: 64 + LAMPS * 4, right: 64 + LAMPS * 8, col: 64 + LAMPS * 12, count: 64 + LAMPS * 16 }, SIZE = 68 + LAMPS * 16;

export class Frame {
  constructor(gfx) { this.gfx = gfx; const gl = gfx.gl; this.d = new Float32Array(SIZE); this.ubo = gl.createBuffer(); gl.bindBuffer(gl.UNIFORM_BUFFER, this.ubo); gl.bufferData(gl.UNIFORM_BUFFER, this.d.byteLength, gl.DYNAMIC_DRAW); gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, this.ubo); this.view = M.make(); this.lens = M.make(); this.vp = M.make(); this.eye = [0, 0, 0]; this.axes = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; this.planes = []; this.lamps = 0; }
  put(name, a, w) { const o = AT[name]; this.d[o] = a[0]; this.d[o + 1] = a[1]; this.d[o + 2] = a[2]; this.d[o + 3] = w ?? a[3] ?? 0; }
  /** Where one looks from and to; fov = height of the picture in radians. */
  look(eye, fwd, up, fov, aspect, near, far, time) {
    const [x, y, z] = axesOf(fwd, up); this.eye = eye; this.axes = [x, y, z]; M.view(this.view, x, y, z); M.lens(this.lens, fov, aspect, near, far); M.mul(this.vp, this.lens, this.view); this.d.set(this.vp, AT.vp); this.put('eye', eye, time); this.far = far; this.near = near; this.fov = fov; this.aspect = aspect;
    const v = Math.tan(fov / 2), h = v * aspect, side = (a, b) => V.norm(V.add(V.mul(y, a), b)); this.planes = [side(h, x), side(h, V.mul(x, -1)), side(v, z), side(v, V.mul(z, -1))].map((n) => V.norm(n)); // normals point inside; all four go through the eye
  }
  /** Can any part of a ball be seen? Place relative to the eye. */
  sees(x, y, z, r) { for (const p of this.planes) if (p[0] * x + p[1] * y + p[2] * z < -r) return false; return true; }
  light(L) { this.put('sky', L.up, L.exposure); this.put('earth', L.down, L.wet); this.put('sunDir', L.sunDir, L.shadows ?? 0); this.put('sunCol', L.sunCol, L.snow ?? 0); this.put('fogCol', L.fogCol, L.fog); this.put('fogSun', L.fogSun, L.low ?? 0); this.put('mist', [L.air, L.mist ?? 0, L.wind ?? 0], L.see); this.lamps = 0; this.water = L.water ?? -500; }
  /** p, fwd, right in the world; reach in metres; kind 0 = car lamp, 1 = bulb. The first one or two cast the shadows. */
  lamp(p, fwd, right, col, reach, { high = 0, bulb = false, shadow = false } = {}) { const i = this.lamps; if (i >= LAMPS) return; this.lamps++; const d = this.d, e = this.eye; d.set([p[0] - e[0], p[1] - e[1], p[2] - e[2], 1 / (reach * reach)], AT.pos + i * 4); d.set([...fwd, bulb ? 1 : 0], AT.fwd + i * 4); d.set([...right, high], AT.right + i * 4); d.set([...col, shadow ? 1 : 0], AT.col + i * 4); }
  shadow(m) { this.d.set(m, AT.shadow); }
  upload(quality, raw = 0) { this.put('count', [this.lamps, quality, this.water], raw); if (this.gfx.own) { this.gfx.frame(this); return; } const gl = this.gfx.gl; gl.bindBuffer(gl.UNIFORM_BUFFER, this.ubo); gl.bufferSubData(gl.UNIFORM_BUFFER, 0, this.d); }
}
