// Draws everything that grows: nearby as leaves, farther away with fewer and larger ones, and beyond that as pictures that are taken of each kind when a world is opened.
import { M, mix } from '../core/math.js';
import { LIGHT } from './light.glsl.js';
import { Scatter, TILE, tileKey } from '../world/plants.js';

const LEAF_VS = `
layout(location=0) in vec4 aPos; layout(location=1) in vec2 aNrm; layout(location=2) in vec2 aAo; layout(location=3) in vec4 aCol; layout(location=4) in vec2 aUv;
uniform vec3 uLo; uniform vec3 uSize; uniform mat3 uLeaf; uniform vec4 uStem; uniform vec4 uKind; // uKind: sways, shrinks away between these two distances, share of snow
vec3 paintOf(vec3 n, float tint, out float thin) { vec3 c = toLinear(aCol.rgb); thin = smoothstep(.04, .3, aAo.y); vec3 leaf = max(uLeaf * c, 0.) * (.78 + .44 * tint); c = mix(c * uStem.rgb, leaf, thin); return mix(c, vec3(.62, .66, .74), uKind.w * smoothstep(.1, .75, n.z) * (.45 + .55 * aAo.x)); }
`;
const PLANT_VS = LIGHT + LEAF_VS + `
#ifdef LITE
#define AIR_LEAF(p) vec3(0.)
#else
#define AIR_LEAF(p) airlight(p)
#endif
layout(location=5) in vec3 iAt; layout(location=6) in vec4 iHow; out vec3 vC; out vec3 vT; flat out float vLayer;
void main() {
  vec3 rel = iAt - uEye.xyz; float turn = iHow.x * 6.2831853, sc = iHow.y * 6.375, dist = length(rel.xy); sc *= 1. - smoothstep(uKind.y, uKind.z, dist); float cs = cos(turn), sn = sin(turn);
  vec3 p = (uLo + uSize * aPos.xyz) * sc, n = oct(aNrm); p.xy = vec2(cs * p.x - sn * p.y, sn * p.x + cs * p.y); n.xy = vec2(cs * n.x - sn * n.y, sn * n.x + cs * n.y);
  float t = uEye.w, gust = uMist.z * (.5 + .5 * sin(t * .7 + iAt.x * .05 + iAt.y * .03)); vec2 sway = vec2(sin(t * 1.9 + iAt.x + p.z * .6), cos(t * 1.5 + iAt.y * 1.3 + p.z * .5)) * aPos.w * aPos.w * uKind.x * (.25 + gust); p.xy += sway;
  vec3 P = rel + p; float thin; vec3 c = paintOf(n, iHow.z, thin); float ao = aAo.x, shade = 1.; if (uSunDir.w > .5) shade = shadowAt(P + n * .06);
  vec3 sum = mix(uEarth.rgb, uSky.rgb, n.z * .5 + .5) * ao; float nl = dot(n, uSunDir.xyz); sum += uSunCol.rgb * (max(nl, 0.) * mix(1., .75, thin) + thin * max(-nl, 0.) * .55) * (uSunDir.w > .5 && uSunDir.w < 1.5 ? shade : .55 * ao);
  int k = int(uCount.x); for (int i = 0; i < k; i++) { vec3 L, q = lampAt(i, P, L); float d = dot(n, L); d = mix(max(d, 0.) * .85 + .10, abs(d) * .45 + .38, thin); if (uLampCol[i].w > .5 && uSunDir.w > 1.5) q *= shade; sum += q * d * (.35 + .65 * ao); }
  if (uStem.w > 0.) sum += uStem.w * vec3(.10, .75, .95) * pow(aPos.z, 1.5) * thin * (.7 + .3 * sin(t * .8 + iAt.x * .3));
  float T = exp(-thick(P)); vC = shine(c * sum * T + glow(normalize(P)) * (1. - T) + AIR_LEAF(P)); vLayer = aCol.a * 255.; vT = vec3(aUv, 14. + vLayer); gl_Position = uVP * vec4(P, 1.);
}`;
const PLANT_FS = `uniform sampler2DArray uGroundTex; in vec3 vC; in vec3 vT; flat in float vLayer; out vec4 o; void main() { vec3 c = vC; if (vLayer > .5) { float m = vLayer < 1.5 ? .056 : vLayer < 2.5 ? .363 : vLayer < 3.5 ? .096 : .059; c *= .35 + .65 * min(texture(uGroundTex, vT).g / m, 2.2); } o = vec4(c, 1.); }`;
const SHADE_VS = LIGHT + LEAF_VS + `layout(location=5) in vec3 iAt; layout(location=6) in vec4 iHow; void main() { float turn = iHow.x * 6.2831853, sc = iHow.y * 6.375, cs = cos(turn), sn = sin(turn); vec3 p = (uLo + uSize * aPos.xyz) * sc; p.xy = vec2(cs * p.x - sn * p.y, sn * p.x + cs * p.y); gl_Position = uShadowVP * vec4(iAt - uEye.xyz + p, 1.); }`;
export const SHADE_FS = `out vec4 o; void main() { o = vec4(1.); }`;
// ---- pictures of plants: 8 sides each. Colour times coverage; and normal, light from the sky, thinness
const TAKE_VS = LIGHT + LEAF_VS + `uniform vec4 uView; out vec3 vC; out vec4 vN; void main() { vec3 p = uLo + uSize * aPos.xyz, n = oct(aNrm); float cs = uView.x, sn = uView.y; p.xy = vec2(cs * p.x - sn * p.y, sn * p.x + cs * p.y); n.xy = vec2(cs * n.x - sn * n.y, sn * n.x + cs * n.y); float thin; vC = sqrt(paintOf(n, .5, thin)); vN = vec4(n.x * .5 + .5, n.z * .5 + .5, aAo.x, thin); if (n.y > 0.) vN.x = vN.x; gl_Position = vec4(p.x / uView.z, (p.z - uLo.z) / uView.w * 2. - 1., p.y / uView.z * .5, 1.); }`;
const TAKE_FS = `in vec3 vC; in vec4 vN; layout(location=0) out vec4 a; layout(location=1) out vec4 b; void main() { a = vec4(vC, 1.); b = vN; }`;
const CARD_VS = LIGHT + `
layout(location=0) in vec2 aAt; layout(location=5) in vec3 iAt; layout(location=6) in vec4 iHow; uniform vec4 uRect[32]; uniform vec4 uDim[32]; uniform vec4 uKind; out vec2 vUv; out vec3 vSum; out vec3 vL; out vec3 vLc; out vec4 vFog; out vec2 vR; out float vTint;
void main() {
  int k = int(iHow.w * 255. + .5); vec4 r = uRect[k], d = uDim[k]; vec3 rel = iAt - uEye.xyz; float sc = iHow.y * 6.375, dist = length(rel.xy); sc *= 1. - smoothstep(uKind.y, uKind.z, dist); vec2 f = rel.xy / max(dist, .01), side = vec2(f.y, -f.x);
  vec3 P = rel + vec3(side * aAt.x * d.x * sc, (d.z + aAt.y * d.y) * sc) - vec3(f * d.x * .3 * sc, 0.); float az = atan(f.x, f.y) + iHow.x * 6.2831853, v = floor(mod(az / 6.2831853 * 8. + .5, 8.)); // from which side we see it
  vUv = r.xy + vec2((v + aAt.x * .5 + .5) * r.z, aAt.y * r.w); vR = side; vTint = .78 + .44 * iHow.z; vec3 mid = rel + vec3(0., 0., d.y * .45 * sc); vSum = vec3(0.); vL = vec3(0.); vLc = vec3(0.); int n = int(uCount.x); float best = 0.; for (int i = 0; i < n; i++) { vec3 L, q = lampAt(i, P, L); if (uLampCol[i].w > .5 && uSunDir.w > 1.5) q *= shadowAt(rel + vec3(0., 0., (d.z + (.12 + aAt.y * .6) * d.y) * sc)); float w = q.r + q.g + q.b; vLc += q; vL += L * w; best += w; } vL = best > 0. ? vL / best : vec3(0., 0., 1.);
  float T = exp(-thick(P)); vFog = vec4(glow(normalize(P)) * (1. - T) + airlight(P), T); gl_Position = uVP * vec4(P, 1.);
}`;
const CARD_FS = LIGHT + `
uniform sampler2D uImpA; uniform sampler2D uImpB; in vec2 vUv; in vec3 vL; in vec3 vLc; in vec4 vFog; in vec2 vR; in float vTint; out vec4 o;
void main() {
  vec4 a = texture(uImpA, vUv); if (a.a < .42) discard; vec4 b = texture(uImpB, vUv) / a.a; vec3 c = a.rgb / a.a; c *= c * vTint; vec2 q = b.xy * 2. - 1.; float y = sqrt(max(1. - dot(q, q), 0.)); vec3 n = vec3(vR * q.x + vec2(-vR.y, vR.x) * y, q.y); n.xy = vR * q.x - vec2(-vR.y, vR.x) * -y; float thin = b.w, ao = b.z;
  vec3 s = mix(uEarth.rgb, uSky.rgb, n.z * .5 + .5) * ao; float nl = dot(n, uSunDir.xyz); s += uSunCol.rgb * (max(nl, 0.) + thin * max(-nl, 0.) * .5) * (.45 + .4 * ao); s += vLc * (abs(dot(n, vL)) * .5 + .3) * (.4 + .6 * ao); o = vec4(shine(c * s * vFog.a + vFog.rgb), 1.);
}`;

/** Drawn as leaves: 0 to 2 from near to far, 4 = the finest of small things right in front of you. 3 are the pictures. */
const LEVELS = [4, 0, 1, 2];
export class PlantField {
  constructor(gfx, pack, pictures) {
    const gl = gfx.gl; this.gfx = gfx; this.pictures = pictures; this.plants = pack.meta.plants; this.vb = gfx.buffer(pack.vb); this.ib = gfx.buffer(pack.ib, true); this.room = 9000; this.inst = gfx.buffer(this.room * 16, false, true); const S = 20;
    this.vao = gfx.array([[0, 4, gl.UNSIGNED_SHORT, true, S, 0, this.vb], [1, 2, gl.BYTE, true, S, 8, this.vb], [2, 2, gl.UNSIGNED_BYTE, true, S, 10, this.vb], [3, 4, gl.UNSIGNED_BYTE, true, S, 12, this.vb], [4, 2, gl.HALF_FLOAT, false, S, 16, this.vb], [5, 3, gl.FLOAT, false, 16, 0, this.inst, 1], [6, 4, gl.UNSIGNED_BYTE, true, 16, 12, this.inst, 1]], this.ib);
    this.solo = gfx.array([[0, 4, gl.UNSIGNED_SHORT, true, S, 0, this.vb], [1, 2, gl.BYTE, true, S, 8, this.vb], [2, 2, gl.UNSIGNED_BYTE, true, S, 10, this.vb], [3, 4, gl.UNSIGNED_BYTE, true, S, 12, this.vb], [4, 2, gl.HALF_FLOAT, false, S, 16, this.vb]], this.ib);
    const rows = [0, .05, .14, .35, 1] /* close together at the foot: the light of lamps ends a little above the road */; this.cards = gfx.array([[0, 2, gl.FLOAT, false, 0, 0, gfx.buffer(Float32Array.from(rows.flatMap((y) => [-1, y, 1, y])))], [5, 3, gl.FLOAT, false, 16, 0, this.inst, 1], [6, 4, gl.UNSIGNED_BYTE, true, 16, 12, this.inst, 1]], gfx.buffer(Uint32Array.from([0, 2, 4, 6].flatMap((k) => [k, k + 1, k + 3, k, k + 3, k + 2])), true)); this.tiles = new Map(); this.kinds = []; this.names = new Map();
  }
  compile(defs) { const g = this.gfx; this.pPlant = g.program('plant', PLANT_VS, PLANT_FS, defs); this.pShade = g.program('plant shadow', SHADE_VS, SHADE_FS, defs); this.pTake = g.program('plant picture', TAKE_VS, TAKE_FS, defs); this.pCard = g.program('plant card', CARD_VS, CARD_FS, defs); }

  open(ground, tier) {
    this.tiles.clear(); const land = ground.land; this.land = land; this.kinds = []; this.names.clear(); this.tall = [];
    const learn = (list, tall) => { for (const q of list) for (const k of q[0]) { const p = this.plants[k]; if (!p) continue; const bare = q[8] === 'bare', name = bare ? k + ':bare' : k; if (this.names.has(name)) continue; this.names.set(name, this.kinds.length); const tree = p.height > 1.9 && !/boulder|log|stump|root/.test(k); this.kinds.push({ name, p, bare, tree, tall, red: q[8] === 'red', cool: /spruce|pine|cactus/.test(k), hard: /boulder|log|stump|root|stick/.test(k), frond: /bracken|fern/.test(k), lods: p.lods, buckets: [] }); } };
    learn(land.trees, true); learn(land.small, false); this.scatter = new Scatter(ground, this.names); this.scatter.blocked = ground.blocked; this.fine = tier > 0; this.photograph(tier);
  }
  colours(at, k) { const gl = this.gfx.gl, L = this.land; gl.uniform3fv(at.uLo, k.p.lo); gl.uniform3fv(at.uSize, k.p.size); gl.uniformMatrix3fv(at.uLeaf, true, k.cool ? L.needle : L.leaf); const s = k.red ? [1.7, .8, .5] : L.char ? [.32, .3, .3] : L.glow ? [.55, .55, .9] : [1, 1, 1]; gl.uniform4f(at.uStem, s[0], s[1], s[2], (L.glow ?? 0) * (/mushroom/.test(k.name) ? 1.5 : k.tree ? .035 : .10)); }
  photograph(tier) { // of every tall kind, from eight sides
    const g = this.gfx, gl = g.gl, list = this.kinds.filter((k) => k.tree); this.pics?.forEach((t) => gl.deleteTexture(t)); this.pics = null; if (!list.length) return; const cw = tier === 0 ? 64 : tier === 1 ? 96 : 128, ch = cw * 2, W = cw * 16, H = ch * Math.ceil(list.length / 2), mk = () => g.texture(W, H, { mips: true }), a = mk(), b = mk(), depth = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, depth); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, W, H);
    const f = g.target([a, b]); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); g.state(0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const at = g.use(this.pTake); gl.bindVertexArray(this.solo); this.rect = new Float32Array(128); this.dim = new Float32Array(128);
    list.forEach((k, i) => {
      const { lo, size } = k.p, half = Math.max(Math.hypot(lo[0], lo[1]), Math.hypot(lo[0] + size[0], lo[1] + size[1]), Math.hypot(lo[0], lo[1] + size[1]), Math.hypot(lo[0] + size[0], lo[1])) * .86, x0 = (i % 2) * 8 * cw, y0 = Math.floor(i / 2) * ch, lod = k.lods[Math.min(1, k.lods.length - 1)], id = this.kinds.indexOf(k); this.colours(at, k); gl.uniform4f(at.uKind, 0, 0, 0, this.land.snow ?? 0);
      for (let v = 0; v < 8; v++) { const t = v / 8 * 2 * Math.PI; gl.viewport(x0 + v * cw + 1, y0 + 1, cw - 2, ch - 2); gl.uniform4f(at.uView, Math.cos(t), Math.sin(t), half, size[2]); g.draw(lod[0], k.bare ? lod[2] : lod[1]); } this.rect.set([x0 / W, y0 / H, cw / W, ch / H], id * 4); this.dim.set([half, size[2], lo[2], 0], id * 4); k.card = true;
    });
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); gl.deleteRenderbuffer(depth); g.shrink(a); g.shrink(b); this.pics = [a, b];
  }

  /** Fills squares with plants, nearest first, for at most `budget` ms. small = how far the small stuff reaches. */
  grow(tiles, eye, small, share, budget) { const t0 = performance.now(); let left = 0; for (const t of tiles) { const key = tileKey(t.tx, t.ty); let q = this.tiles.get(key); if (!q) this.tiles.set(key, q = { trees: null, small: null, solids: null }); if (!q.trees) { if (performance.now() - t0 > budget) { left++; continue; } const r = this.scatter.trees(t.tx, t.ty); q.trees = r.plants; q.solids = r.solids; } if (!q.small && t.dist < small) { if (performance.now() - t0 > budget) { left++; continue; } q.small = this.scatter.small(t.tx, t.ty, share); } } if (this.tiles.size > 1500) { const [ex, ey] = eye, cx = ex / TILE, cy = ey / TILE; for (const k of this.tiles.keys()) if (Math.abs(Math.floor(k / 8192) - 4096 - cx) + Math.abs(k % 8192 - 4096 - cy) > 40) this.tiles.delete(k); } return left; }
  /** What one could run into near a place, whether it can be seen or not: rows of x, y, radius, top, kind. */
  solids(x, y) { const tx = Math.floor(x / TILE), ty = Math.floor(y / TILE), key = tileKey(tx, ty); let q = this.tiles.get(key); if (!q) this.tiles.set(key, q = { trees: null, small: null, solids: null }); if (!q.solids) { const r = this.scatter.trees(tx, ty); q.trees = r.plants; q.solids = r.solids; } return q.solids; }

  /** Sorts everything visible by kind and level. steps = distances at which trees change (near, middle, far, picture). */
  sort(frame, tiles, steps, small, see) {
    const [ex, ey] = frame.eye, fx = frame.axes[1][0], fy = frame.axes[1][1]; for (const k of this.kinds) for (const b of k.buckets) if (b) b.n = 0; const put = (k, l, d, i) => { let b = k.buckets[l]; if (!b) b = k.buckets[l] = { n: 0, d: new Uint32Array(256) }; if (b.n + 4 > b.d.length) { const n = new Uint32Array(b.d.length * 2); n.set(b.d); b.d = n; } const o = b.n, q = b.d; q[o] = d[i]; q[o + 1] = d[i + 1]; q[o + 2] = d[i + 2]; q[o + 3] = d[i + 3]; b.n += 4; };
    const [s0, s1, s2] = steps, a0 = s0 * s0, a1 = s1 * s1, a2 = s2 * s2, lim = see * see;
    for (const t of tiles) { const q = this.tiles.get(tileKey(t.tx, t.ty)); if (!q) continue;
      if (q.trees) for (const g of q.trees) { const k = this.kinds[g.id], d = g.data, f = g.f ??= new Float32Array(d.buffer), last = k.lods.length - 1, big = k.tree; for (let i = 0; i < d.length; i += 4) { const x = f[i] - ex, y = f[i + 1] - ey, r = x * x + y * y; if (r > lim || x * fx + y * fy < -12) continue; let l = r < a0 ? 0 : r < a1 ? 1 : r < a2 ? 2 : 3; if (l === 3) { if (!big) { if (r > a2 * 4 && k.p.height < 1.4) continue; l = last; } else { put(k, 3, d, i); continue; } } put(k, l > last ? last : l, d, i); } }
      if (q.small && t.dist < small) { const m0 = small * .22, m1 = small * .5, b0 = m0 * m0, b1 = m1 * m1, b2 = small * small; for (const g of q.small) { const k = this.kinds[g.id], fine = this.fine && k.p.fine ? (small * (k.frond ? .27 : .13)) ** 2 : 0, d = g.data, f = g.f ??= new Float32Array(d.buffer), last = k.lods.length - 1; for (let i = 0; i < d.length; i += 4) { const x = f[i] - ex, y = f[i + 1] - ey, r = x * x + y * y; if (r > b2 || x * fx + y * fy < -3) continue; const l = r < fine ? 4 : r < b0 ? 0 : r < b1 ? 1 : 2; put(k, l !== 4 && l > last ? last : l, d, i); } } } }
    let n = 0; for (const k of this.kinds) for (const b of k.buckets) if (b) n += b.n / 4; const gl = this.gfx.gl; gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, this.inst); if (n > this.room) this.room = Math.ceil(n * 1.4); gl.bufferData(gl.ARRAY_BUFFER, this.room * 16, gl.DYNAMIC_DRAW); if (!this.scratch || this.scratch.length < this.room * 4) this.scratch = new Uint32Array(this.room * 4);
    let o = 0; for (const k of this.kinds) for (const l of LEVELS) { const b = k.buckets[l]; if (!b || !b.n) continue; b.at = o / 4; this.scratch.set(b.d.subarray(0, b.n), o); o += b.n; } this.cardAt = o / 4; for (const k of this.kinds) { const b = k.buckets[3]; if (b?.n) { this.scratch.set(b.d.subarray(0, b.n), o); o += b.n; } } this.cardN = o / 4 - this.cardAt; if (o) gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.scratch, 0, o); this.count = o / 4;
  }
  from(at) { const gl = this.gfx.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.inst); gl.vertexAttribPointer(5, 3, gl.FLOAT, false, 16, at * 16); gl.vertexAttribPointer(6, 4, gl.UNSIGNED_BYTE, true, 16, at * 16 + 12); }
  draw(frame, small, see) {
    const g = this.gfx, gl = g.gl; g.bind('uGroundTex', this.pictures.ground); g.state(0); const at = g.use(this.pPlant); gl.bindVertexArray(this.vao);
    for (const k of this.kinds) { let on = false; for (const l of LEVELS) { const b = k.buckets[l]; if (!b?.n) continue; if (!on) { on = true; this.colours(at, k); const far = k.tall ? see : small; gl.uniform4f(at.uKind, k.hard ? 0 : k.tree ? .35 : .10, far * .8, far, this.land.snow ?? 0); } this.from(b.at); const q = l === 4 ? k.p.fine : k.lods[l]; g.draw(q[0], k.bare ? q[2] : q[1], b.n / 4); } }
    if (this.cardN && this.pics) { const c = g.use(this.pCard); g.bind('uImpA', this.pics[0]); g.bind('uImpB', this.pics[1]); gl.uniform4fv(c.uRect, this.rect); gl.uniform4fv(c.uDim, this.dim); gl.uniform4f(c.uKind, 0, see * .9, see * 1.02, 0); gl.bindVertexArray(this.cards); this.from(this.cardAt); g.draw(0, 24, this.cardN); }
  }
  /** Trees between a lamp and what it shines on. */
  cast(reach) { const g = this.gfx, gl = g.gl, at = g.use(this.pShade); g.state(0); gl.bindVertexArray(this.vao); for (const k of this.kinds) { if (!k.tall) continue; let on = false; for (let l = 0; l < 3; l++) { const b = k.buckets[l]; if (!b?.n) continue; if (!on) { on = true; gl.uniform3fv(at.uLo, k.p.lo); gl.uniform3fv(at.uSize, k.p.size); } this.from(b.at); const q = k.lods[Math.min(l + 1, k.lods.length - 1)]; g.draw(q[0], k.bare ? q[2] : q[1], b.n / 4); } } }
}
export const lodSteps = (tier) => [[0, 13, 34], [13, 26, 48], [27, 46, 72], [40, 66, 95]][tier].map((x) => mix(x, x, 0)), unit = M.make();
