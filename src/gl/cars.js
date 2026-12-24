// Cars: lacquer with metal flakes under a clear coat, chrome, glass, lamps, wheels. All of it mirrors the live picture that env.js takes.
import { M, V, clamp } from '../core/math.js';
import { LIGHT } from './light.glsl.js';
import { SHADE_FS } from './plantfield.js';
import { paintSheet, paintPlate } from './marks.js';

export const ENV = `
uniform samplerCube uEnv;
vec3 unshine(vec3 y) { y = min(pow(y, vec3(2.2)), vec3(.985)); vec3 a = 2.51 - 2.43 * y, b = .03 - .59 * y; return (-b + sqrt(b * b + .56 * a * y)) / (2. * a) / uSky.w; } // back from what a screen shows to light
vec3 env(vec3 r, float rough) { return unshine(textureLod(uEnv, r, rough * 6.).rgb); }
`;
const CAR_VS = LIGHT + `
layout(location=0) in vec3 aPos; layout(location=1) in vec2 aMat; layout(location=2) in vec4 aN; uniform mat4 uModel; uniform vec4 uSize; uniform vec4 uMat[20]; uniform vec4 uMatB[20];
out vec3 vP; out vec3 vN; out vec3 vO; out vec3 vON; out vec4 vFog; out float vAo; flat out vec4 vA; flat out vec4 vB; flat out int vM;
void main() { vO = aPos * uSize.xyz; vON = aN.xyz; vP = (uModel * vec4(vO, 1.)).xyz; vN = mat3(uModel) * aN.xyz; int m = int(aMat.x + .5); vM = m; vA = uMat[m]; vB = uMatB[m]; vAo = aMat.y / 255.; float T = exp(-thick(vP)); vFog = vec4(glow(normalize(vP)) * (1. - T) + airlight(vP), T); gl_Position = uVP * vec4(vP, 1.); }`;
// vA: colour, roughness; vB: metal, clear coat, own light, 1 = the sheet is laid on
const CAR_FS = LIGHT + ENV + `
in vec3 vP; in vec3 vN; in vec3 vO; in vec3 vON; in vec4 vFog; in float vAo; flat in vec4 vA; flat in vec4 vB; flat in int vM; uniform sampler2D uDecal; uniform sampler2D uNoise; uniform vec4 uSheet[5]; uniform vec4 uFinish; uniform vec4 uTyre; uniform vec3 uBand; uniform vec4 uCare; out vec4 o; // uFinish: metal, flakes, roughness, colour shift; uCare: dirt, wet, damage, see-through pass; uTyre: half width, radius, rim, kind of band
float h3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }
void main() {
  vec3 N = normalize(vN), E = normalize(-vP), c = vA.rgb; if (dot(N, E) < 0. && uCare.w < .5) N = normalize(N - E * dot(N, E) * 1.02); float rough = vA.a, metal = vB.x, coat = vB.y, ao = vAo, flake = 0., dist = length(vP);
  if (vB.w > .5) { // lacquer, and what is painted on it
    vec3 a = abs(vON); vec2 uv; if (a.z > a.x * 1.05 && a.z > a.y * .9) uv = uSheet[2].xy + uSheet[2].zw * vO.yx; else if (a.x > a.y * .75) { vec4 q = vO.x > 0. ? uSheet[0] : uSheet[1]; uv = q.xy + q.zw * vO.yz; } else { vec4 q = vO.y > 0. ? uSheet[3] : uSheet[4]; uv = q.xy + q.zw * vO.xz; }
    vec4 d = texture(uDecal, uv); metal = uFinish.x; rough = uFinish.z; vec3 base = c; if (uFinish.w > 0.) base = mix(base, base.gbr * 1.15, uFinish.w * pow(1. - max(dot(N, E), 0.), 1.4)); c = mix(base, d.rgb * d.rgb, d.a); float gap = d.a * step(dot(d.rgb, vec3(1.)), .12); metal *= 1. - d.a * .6; rough = mix(rough, .75, gap); coat *= 1. - gap; ao *= 1. - gap * .5;
    float grain = length(fwidth(vO)) * 620.; if (uFinish.y > 0. && grain < 2.6) { vec3 g = floor(vO * 620.); float r = h3(g); vec3 fn = normalize(N + (vec3(h3(g + 7.), h3(g + 13.), h3(g + 29.)) - .5) * .85); flake = step(.55, r) * pow(max(dot(fn, E), 0.), 6.) * uFinish.y * smoothstep(2.6, .9, grain) * (1. - d.a); N = normalize(mix(N, fn, flake * .05)); }
  } else if (vM == 18) { // rubber: vO is in the wheel's own space
    float r = length(vO.yz), a = atan(vO.z, vO.y), x = vO.x; if (abs(x) < uTyre.x * .86 && r > uTyre.y * .955) { float k = abs(fract(a * 11.5 + abs(x) * 9.) - .5), g = min(abs(abs(x) - uTyre.x * .30), abs(x)); ao *= .45 + .55 * smoothstep(.0, .010, g - .004) * smoothstep(.06, .13, k); } else { float t = (r - uTyre.z) / (uTyre.y - uTyre.z); if (uTyre.w > .5) { float w = uTyre.w > 1.5 ? smoothstep(.07, .0, abs(t - .50) - .028) : smoothstep(.40, .36, abs(t - .44) * 2.); c = mix(c, uBand, w * .92); } ao *= .75 + .25 * smoothstep(0., .02, abs(t - .72)); }
  }
  float grime = texture(uNoise, vO.yz * .33 + vO.x * .21).r, low = smoothstep(.95, .12, vO.z) * step(float(vM), 17.5); float dirt = sat(uCare.x * (low * 1.25 + .15) * (.35 + grime * 1.1) - .12); if (vM != 18 && vM < 90) { c = mix(c, vec3(.085, .068, .048), dirt * .92); rough = mix(rough, .85, dirt); coat *= 1. - dirt * .95; metal *= 1. - dirt; flake *= 1. - dirt; } if (uCare.y > 0. && vM != 9 && vM != 10) { rough *= 1. - .35 * uCare.y; coat = max(coat, .35 * uCare.y * (1. - dirt)); }
  // ---- light
  vec3 R = reflect(-E, N); float nv = max(dot(N, E), 0.), under = smoothstep(-.35, .15, R.z) * .75 + .25; vec3 f0 = mix(vec3(.04), c, metal), sum = mix(uEarth.rgb, uSky.rgb, N.z * .5 + .5) * ao, spec = vec3(0.); float shade = uSunDir.w > .5 ? shadowSoft(vP + N * .05) : 1.;
  float a1 = rough * rough, p1 = 2. / (a1 * a1 + .0004), nl = max(dot(N, uSunDir.xyz), 0.) * (uSunDir.w > .5 && uSunDir.w < 1.5 ? shade : .8); sum += uSunCol.rgb * nl; { float h = max(dot(N, normalize(E + uSunDir.xyz)), 0.); spec += uSunCol.rgb * nl * (pow(h, p1) * (p1 + 2.) * .125 * f0 + coat * .05 * pow(h, 900.) * 110. + flake * f0 * 5. * pow(h, 8.)); }
  int n = int(uCount.x); for (int i = 0; i < n; i++) { vec3 L, q = lampAt(i, vP, L); if (q.r + q.g + q.b < .0004) continue; if (uLampCol[i].w > .5) { if (uSunDir.w > 1.5) q *= shade; } float d = max(dot(N, L), 0.), h = max(dot(N, normalize(E + L)), 0.); sum += q * d * (.4 + .6 * ao); spec += q * d * (pow(h, p1) * (p1 + 2.) * .125 * f0 + coat * .05 * pow(h, 700.) * 90. + flake * f0 * 6. * pow(h, 6.)); }
  vec3 col = c * sum * (1. - metal * .82); float seen = mix(ao, 1., .25); col += env(R, clamp(rough * 1.05, .0, 1.)) * (f0 + (max(vec3(1. - rough), f0) - f0) * pow(1. - nv, 5.)) * seen * under * (metal > .02 ? 1. : .55); float F = coat * (.045 + .955 * pow(1. - nv, 5.)); vec3 lac = env(R, .03) * seen * under; col = col * (1. - F) + lac * F + spec;
  if (flake > 0.) col += c * env(N, .8) * flake * .55; float a = 1.;
  if (vM == 2) { float f = .06 + .94 * pow(1. - abs(dot(N, E)), 4.); vec3 g = env(R, .0) * f * 1.1 + spec * .7; a = clamp(uCare.z + f * .8, 0., 1.); col = vA.rgb * sum * a + g; }
  else if (vB.z > 0.) { // lamps: a reflector behind a lens
    vec2 q = vO.xz * 62.; float cell = .72 + .28 * cos(q.x * 1.7) * cos(q.y * .9); col += vA.rgb * vB.z * cell * (.45 + .55 * nv); }
  col = col * vFog.a + vFog.rgb * (vM == 2 ? a : 1.); o = vec4(shine(col), a); if (vM == 2) o.rgb *= mix(1., 1., a);
}`;
const CAST_VS = LIGHT + `layout(location=0) in vec3 aPos; uniform mat4 uModel; uniform vec4 uSize; void main() { gl_Position = uShadowVP * vec4((uModel * vec4(aPos * uSize.xyz, 1.)).xyz, 1.); }`;
// the dark patch below: without it a car seems to float
const BLOT_VS = LIGHT + `layout(location=0) in vec2 aAt; uniform mat4 uModel; uniform vec4 uSize; out vec2 vQ; out vec3 vP; void main() { vQ = aAt * 1.45; vP = (uModel * vec4(vQ.x * uSize.x, uSize.w + vQ.y * uSize.y, .02, 1.)).xyz; gl_Position = uVP * vec4(vP, 1.); gl_Position.z -= .0006 * gl_Position.w; }`;
const BLOT_FS = LIGHT + `in vec2 vQ; in vec3 vP; uniform vec4 uSize; out vec4 o; void main() { vec2 q = abs(vQ) - vec2(.80, .90); vec2 m = max(q, 0.) * vec2(1.4, 2.6); float d = length(m); float a = exp(-d * d * 9.) * .88 * exp(-thick(vP)); o = vec4(0., 0., 0., a * uSize.z); }`;
const FLARE_VS = LIGHT + `layout(location=0) in vec2 aAt; uniform vec4 uAt; uniform vec4 uTint; out vec2 vQ; void main() { vQ = aAt; vec3 P = uAt.xyz; float d = length(P); P *= 1. - min(.35 / max(d, .5), .4); vec3 r = normalize(cross(P, vec3(0., 0., 1.))), u = cross(r, normalize(P)); P += (r * aAt.x + u * aAt.y) * uAt.w; gl_Position = uVP * vec4(P, 1.); }`;
const FLARE_FS = LIGHT + `in vec2 vQ; uniform vec4 uTint; out vec4 o; void main() { float r = length(vQ), a = pow(max(1. - r, 0.), 3.) * .55 + .9 * exp(-r * r * 60.); float s = exp(-abs(vQ.y) * 26.) * pow(max(1. - abs(vQ.x), 0.), 3.) * .30 * uTint.w; o = vec4(uTint.rgb * (a + s), 1.); }`;

/** Finishes: metal, flakes, roughness of the coloured layer, colour that shifts with the angle, clear coat. */
export const FINISHES = { Gloss: [.0, 0, .42, 0, 1], Metallic: [.62, .8, .36, 0, 1], Pearl: [.42, 1, .38, .55, 1], Candy: [.92, .5, .22, .12, 1], Matte: [.0, 0, .72, 0, .06], Satin: [.35, 0, .46, 0, .25], Chrome: [1, 0, .035, 0, .4], Rusty: [.05, 0, .8, 0, .10] };
export const css = (s) => { const h = /^#?([0-9a-f]{6})$/i.exec(s)?.[1] ?? '888888'; return [0, 2, 4].map((i) => ((parseInt(h.slice(i, i + 2), 16) / 255 + .055) / 1.055) ** 2.4); };
const TINTS = [.10, .32, .62, .86]; // how dark the windows are

function tyre(gfx, half, R, rim, seg) { // a lathe: from the bead over the side wall and the tread to the other side
  const gl = gfx.gl, P = [[-.74, rim], [-.96, rim + (R - rim) * .30], [-1.0, rim + (R - rim) * .58], [-.94, R * .965], [-.84, R * .992], [0, R], [.84, R * .992], [.94, R * .965], [1.0, rim + (R - rim) * .58], [.96, rim + (R - rim) * .30], [.74, rim]], n = P.length, d = new ArrayBuffer(n * (seg + 1) * 12), s = new Int16Array(d), u = new Uint8Array(d), i8 = new Int8Array(d), S = R * 1.02, ix = [];
  for (let k = 0; k <= seg; k++) { const a = k / seg * Math.PI * 2, c = Math.cos(a), q = Math.sin(a); for (let i = 0; i < n; i++) { const o = (k * n + i), [x, r] = P[i], p = P[Math.max(0, i - 1)], e = P[Math.min(n - 1, i + 1)]; let nx = -(e[1] - p[1]), nr = (e[0] - p[0]) * half; const l = Math.hypot(nx, nr) || 1; nx /= l; nr /= l; s[o * 6] = x * half / S * 32767; s[o * 6 + 1] = r * c / S * 32767; s[o * 6 + 2] = r * q / S * 32767; u[o * 12 + 6] = 18; u[o * 12 + 7] = i === 0 || i === n - 1 ? 90 : 235; i8[o * 12 + 8] = nx * 127; i8[o * 12 + 9] = nr * c * 127; i8[o * 12 + 10] = nr * q * 127; } }
  for (let k = 0; k < seg; k++) for (let i = 0; i < n - 1; i++) { const a = k * n + i, b = a + n; ix.push(a, b, a + 1, a + 1, b, b + 1); } const vb = gfx.buffer(new Uint8Array(d)); return { vao: gfx.array([[0, 3, gl.SHORT, true, 12, 0, vb], [1, 2, gl.UNSIGNED_BYTE, false, 12, 6, vb], [2, 4, gl.BYTE, true, 12, 8, vb]], gfx.buffer(Uint32Array.from(ix), true)), n: ix.length, scale: S };
}

export class CarView {
  constructor(gfx, pack, pictures) {
    const gl = gfx.gl; this.gfx = gfx; this.pictures = pictures; this.cars = pack.meta.cars; this.rims = pack.meta.rims; this.mats = pack.meta.mats; const vb = gfx.buffer(pack.vb), ib = gfx.buffer(pack.ib, true); this.vao = gfx.array([[0, 3, gl.SHORT, true, 12, 0, vb], [1, 2, gl.UNSIGNED_BYTE, false, 12, 6, vb], [2, 4, gl.BYTE, true, 12, 8, vb]], ib);
    this.quad = gfx.array([[0, 2, gl.FLOAT, false, 0, 0, gfx.buffer(Float32Array.from([-1, -1, 1, -1, 1, 1, -1, 1]))]], gfx.buffer(Uint32Array.from([0, 1, 2, 0, 2, 3]), true)); this.tyres = new Map(); this.list = []; this.skins = new Set(); this.m = M.make(); this.w = M.make(); this.a = new Float32Array(80); this.b = new Float32Array(80); this.flares = [];
  }
  compile(defs) { const g = this.gfx; this.pCar = g.program('car', CAR_VS, CAR_FS, defs); this.pCast = g.program('car shadow', CAST_VS, SHADE_FS, defs); this.pBlot = g.program('car patch', BLOT_VS, BLOT_FS, defs); this.pFlare = g.program('flare', FLARE_VS, FLARE_FS, defs); }
  /** A car as somebody made it: its sheet of paint is drawn once. look: see game/looks.js */
  skin(look, tier) { const gfx = this.gfx, gl = gfx.gl, car = this.cars[look.car] ?? Object.values(this.cars)[0], { canvas, rects } = paintSheet(car, look, tier), t = gfx.texture(canvas.width, canvas.height, { mips: true, aniso: tier > 1 ? 4 : 1 }); gfx.fill(t, canvas); gfx.shrink(t); const pl = paintPlate(look.plate, look.plateStyle), p = gfx.texture(256, 64, { mips: true }); gfx.fill(p, pl); gfx.shrink(p); const s = { look, car, sheet: t, rects, plate: p, drop: () => { gl.deleteTexture(t); gl.deleteTexture(p); this.skins.delete(s); } }; this.skins.add(s); return s; }
  tyre(w, k, seg = 36) { const key = `${w.r},${w.w},${k},${seg}`; let t = this.tyres.get(key); if (!t) this.tyres.set(key, t = tyre(this.gfx, w.w / 2, w.r, w.r * k, seg)); return t; }
  /** What stands or drives in the next picture: { skin, m (world matrix), wheels: [{ steer, spin, up }], lights: { head, tail, brake, left, right, back, extra }, dirt, seen } */
  add(c) { this.list.push(c); }
  clear() { this.list.length = 0; }

  colours(at, c) { // materials by number, as in tools/cars/build.py
    const gl = this.gfx.gl, L = c.skin.look, a = this.a, b = this.b, set = (i, rgb, rough, metal = 0, coat = 0, glow_ = 0, sheet = 0) => { a[i * 4] = rgb[0]; a[i * 4 + 1] = rgb[1]; a[i * 4 + 2] = rgb[2]; a[i * 4 + 3] = rough; b[i * 4] = metal; b[i * 4 + 1] = coat; b[i * 4 + 2] = glow_; b[i * 4 + 3] = sheet; }, l = c.lights ?? {}, F = FINISHES[L.finish] ?? FINISHES.Gloss, paint = css(L.colours.a), hc = css(L.lampColour ?? '#ffe9c4'), head = l.head ?? 0, blink = l.blink ? 1 : 0;
    set(0, paint, F[2], F[0], F[4], 0, 1); const rim = css(L.rimColour ?? '#c9ccd0'), rc = L.rimFinish === 'Chrome'; set(1, rim, rc ? .06 : .30, rc ? 1 : .75, rc ? 0 : .5); set(2, [.010, .013, .014], .02, 0, 1); set(3, [.016, .016, .018], .46, 0, .10); set(4, [.80, .80, .82], .055, 1, 0); set(5, head > 0 ? hc : [.75, .76, .78], .10, head > 0 ? 0 : .7, 1, head * 9); const red = (l.tail ? 1.1 : 0) + (l.brake ? 6 : 0); set(6, [.46, .012, .010], .22, .15, 1, red); set(7, [.62, .20, .012], .22, .15, 1, blink * 5); set(8, [.70, .71, .72], .2, .3, 1, l.back ? 4 : 0); const ins = css(L.inside ?? '#1a1a1c'); set(9, ins.map((x) => x * .8), .75); set(10, css(L.seats ?? '#3a2a20'), .62, 0, .06); set(11, [.010, .010, .011], .55, 0, .05); set(12, [.010, .010, .010], .9); set(13, l.extra ? hc : [.7, .7, .62], .12, .5, 1, l.extra ? 9 : 0); set(14, [.6, .6, .55], .4, 0, .3); set(15, [.72, .50, .04], .5, 0, .3); set(16, [.17, .075, .025], .42, 0, .5); set(17, [.26, .23, .17], .85); set(18, [.017, .017, .018], .82); gl.uniform4fv(at.uMat, a); gl.uniform4fv(at.uMatB, b); gl.uniform4f(at.uFinish, F[0], F[1], F[2], F[3]); gl.uniform4f(at.uCare, c.dirt ?? 0, c.wet ?? 0, TINTS[L.tint ?? 1] ?? .32, 0); gl.uniform4fv(at.uSheet, c.skin.rects); this.gfx.bind('uDecal', c.skin.sheet);
  }
  place(c, F) { const e = F.eye, m = this.m; m.set(c.m); m[12] = c.m[12] - e[0]; m[13] = c.m[13] - e[1]; m[14] = c.m[14] - e[2]; return m; }
  wheel(c, i, m) { // wheels 0..3: front left, front right, rear left, rear right
    const w = c.skin.car.wheels[i >> 1], q = c.wheels?.[i] ?? {}, left = !(i & 1), a = q.spin ?? 0, s = q.steer ?? 0, cs = Math.cos(s), sn = Math.sin(s), ca = Math.cos(a), sa = Math.sin(a), k = left ? -1 : 1, camber = (c.skin.look.camber ?? 0) * k, x = [cs * k, -sn * k, 0], f0 = [sn, cs, 0], u0 = [camber, 0, 1], y = [f0[0] * ca - u0[0] * sa, f0[1] * ca, -sa], z = [f0[0] * sa + u0[0] * ca, f0[1] * sa, ca]; M.axes(this.w, x, y, z, [(left ? -1 : 1) * (w.x + (c.skin.look.wide ?? 0)), w.y, w.r + (q.up ?? 0)]); M.mul(this.w, m, this.w); return w;
  }
  body(c, F, glassy) {
    const g = this.gfx, gl = g.gl, at = g.use(this.pCar), m = this.place(c, F), car = c.skin.car, l = car.lods[c.lod], S = car.scale; this.colours(at, c); gl.uniform4f(at.uSize, S, S, S, 0); gl.uniformMatrix4fv(at.uModel, false, m); gl.bindVertexArray(this.vao);
    if (glassy) { if (l[2]) { g.state(1, 'over', false); g.draw(l[0] + l[1], l[2]); } return; } g.state(1, '', true); g.draw(l[0], l[1]); const rimName = this.rims[c.skin.look.rim] ? c.skin.look.rim : Object.keys(this.rims)[0], R = this.rims[rimName], k = c.skin.look.rimSize ?? .66, band = c.skin.look.band ?? 0; gl.uniform3fv(at.uBand, css(c.skin.look.bandColour ?? '#e9e6dc'));
    if (c.lod < 2 || c.near) for (let i = 0; i < 4; i++) { const w = this.wheel(c, i, m), left = !(i & 1), t = this.tyre(w, k, c.lod ? 24 : 36), rl = R.lods[c.lod ? 1 : 0], rs = R.scale * w.r * k; gl.uniformMatrix4fv(at.uModel, false, this.w); g.state(left ? -1 : 1, '', true); gl.uniform4f(at.uTyre, w.w / 2, w.r, w.r * k, band); gl.uniform4f(at.uSize, t.scale, t.scale, t.scale, 0); gl.bindVertexArray(t.vao); g.draw(0, t.n); gl.bindVertexArray(this.vao); gl.uniform4f(at.uSize, R.scale * w.w * .78, rs, rs, 0); g.draw(rl[0], rl[1]); }
    else for (let i = 0; i < 4; i++) { const w = this.wheel(c, i, m), t = this.tyre(w, .3, 12); gl.uniformMatrix4fv(at.uModel, false, this.w); g.state(0, '', true); gl.uniform4f(at.uTyre, w.w / 2, w.r, w.r * .3, 0); gl.uniform4f(at.uSize, t.scale, t.scale, t.scale, 0); gl.bindVertexArray(t.vao); g.draw(0, t.n); }
  }
  sort(F, see, steps) { const near = []; for (const c of this.list) { const d = V.dist([c.m[12], c.m[13], c.m[14]], F.eye); c.lod = c.best || d < steps[0] ? 0 : d < steps[1] ? 1 : 2; c.dist = d; if (d < see * 1.3 && F.sees(c.m[12] - F.eye[0], c.m[13] - F.eye[1], c.m[14] - F.eye[2] + .8, c.skin.car.box[1] + 1)) near.push(c); } near.sort((a, b) => a.dist - b.dist); return near; }
  solid(F, scene) { if (!this.list.length) return; const g = this.gfx; this.now = this.sort(F, scene.see, scene.T.cars ?? (scene.lite ? [3, 16] : [13, 42])); g.bind('uEnv', scene.env.tex); g.bind('uNoise', this.pictures.noise); for (const c of this.now) if (!c.hidden) this.body(c, F, false); }
  glass(F, scene) {
    if (!this.list.length) return; const g = this.gfx, gl = g.gl, p = g.use(this.pBlot); g.state(0, 'mix', false); gl.bindVertexArray(this.quad); for (const c of this.now) if (!c.flying) { const b = c.skin.car.box; gl.uniformMatrix4fv(p.uModel, false, this.place(c, F)); gl.uniform4f(p.uSize, b[2], (b[1] - b[0]) / 2, 1, (b[0] + b[1]) / 2); g.draw(0, 6); }
    g.bind('uEnv', scene.env.tex); g.bind('uNoise', this.pictures.noise); for (const c of [...this.now].reverse()) if (!c.hidden) this.body(c, F, true);
  }
  /** Lamps that shine at the eye. */
  light(F) {
    const g = this.gfx, gl = g.gl; let on = null; const spot = (c, p, dir, rgb, size, streak, k = 1) => { const m = c.m, w = M.point(m, p), rel = V.sub(w, F.eye), d = V.len(rel), n = M.turn(m, dir), f = clamp(-V.dot(rel, n) / (d || 1), 0, 1); if (f <= .02 || !F.sees(...rel, size)) return; if (!on) { on = g.use(this.pFlare); g.state(0, 'add', false); gl.bindVertexArray(this.quad); } const q = k * f * f * Math.exp(-d * F.d[55] * .8); gl.uniform4f(on.uAt, ...rel, size * (.5 + .5 * f) * (1 + d * .012)); gl.uniform4f(on.uTint, rgb[0] * q, rgb[1] * q, rgb[2] * q, streak); g.draw(0, 6); };
    for (const c of this.now ?? []) { const s = c.skin.car.spots, l = c.lights ?? {}; if (!s?.head || c.hidden) continue; const hc = css(c.skin.look.lampColour ?? '#ffe9c4'); for (const x of [-1, 1]) { const h = s.head, t = s.tail; if (l.head) spot(c, [h[0] * x, h[1], h[2]], [0, 1, 0], hc, .9 + (l.high ? .6 : 0), 1, .9); if (l.tail || l.brake) spot(c, [t[0] * x, t[1], t[2]], [0, -1, 0], [1, .05, .03], l.brake ? .55 : .3, .3, l.brake ? .7 : .28); if (l.blink && (x < 0 ? l.left : l.right)) spot(c, [t[0] * x, t[1], t[2]], [0, -1, 0], [1, .42, .04], .4, .2, .6); } }
  }
  cast(F) { const g = this.gfx, gl = g.gl, at = g.use(this.pCast); g.state(0, '', true); for (const c of this.list) { if (c.noShadow) continue; const car = c.skin.car, l = car.lods[1]; gl.bindVertexArray(this.vao); gl.uniform4f(at.uSize, car.scale, car.scale, car.scale, 0); const m = this.place(c, F); gl.uniformMatrix4fv(at.uModel, false, m); g.draw(l[0], l[1]); for (let i = 0; i < 4; i++) { const w = this.wheel(c, i, m), t = this.tyre(w, .3); gl.uniformMatrix4fv(at.uModel, false, this.w); gl.uniform4f(at.uSize, t.scale, t.scale, t.scale, 0); gl.bindVertexArray(t.vao); g.draw(0, t.n); } } }
}
