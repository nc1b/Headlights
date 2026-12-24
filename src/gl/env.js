// What the paint mirrors: a small picture of the world all round the car, taken anew one side at a time.
import { M } from '../core/math.js';
import { lodSteps } from './plantfield.js';
const FACES = [[[1, 0, 0], [0, -1, 0]], [[-1, 0, 0], [0, -1, 0]], [[0, 1, 0], [0, 0, 1]], [[0, -1, 0], [0, 0, -1]], [[0, 0, 1], [0, -1, 0]], [[0, 0, -1], [0, -1, 0]]];
export class Env {
  constructor(gfx, size) {
    const gl = gfx.gl, n = this.n = size, t = this.tex = gl.createTexture(); this.gfx = gfx; t.kind = gl.TEXTURE_CUBE_MAP; gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(t.kind, t); gl.texStorage2D(t.kind, 1 + Math.log2(n), gl.RGBA8, n, n); gl.texParameteri(t.kind, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(t.kind, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(t.kind, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(t.kind, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const d = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, n, n); this.fbo = FACES.map((_, i) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_CUBE_MAP_POSITIVE_X + i, t, 0); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); return f; }); gl.bindFramebuffer(gl.FRAMEBUFFER, null); this.next = 0; this.fresh = true; this.view = M.make();
  }
  /** Draws `count` sides of the world around `eye`; the first time all six. */
  take(scene, eye, light, count) {
    const gl = this.gfx.gl; if (this.fresh) { count = 6; this.fresh = false; }
    for (let k = 0; k < count; k++) { const i = this.next; this.next = (i + 1) % 6; drawSide(scene, i, eye, light, () => { gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo[i]); gl.viewport(0, 0, this.n, this.n); this.gfx.state(0, '', true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); }); }
    gl.activeTexture(gl.TEXTURE0 + 15); gl.bindTexture(gl.TEXTURE_CUBE_MAP, this.tex); gl.generateMipmap(gl.TEXTURE_CUBE_MAP);
  }
}
/** The world seen from `eye` through one side of a cube. begin: makes the place ready where it goes. */
export function drawSide(scene, i, eye, light, begin) {
  const F = scene.frame, see = Math.min(scene.see, 130), [f, u] = FACES[i]; F.look(eye, f, u, Math.PI / 2, 1, .3, see * 1.5, light.time); light.set(F); const tiles = scene.land.plan(F, see, 0, 0), [, , s2] = lodSteps(0); scene.plants.sort(F, tiles, [0, 0, Math.min(s2, 15)], 0, see); scene.gfx.bind('uShadowMap', scene.noShadow); F.upload(0, 1);
  begin(); scene.plants.draw(F, 0, see); scene.things.solid(F, scene); scene.land.draw(F, tiles, 1); scene.sky.draw(F, scene.air, null, 0); scene.land.drawRoads(F, see, 1);
}
