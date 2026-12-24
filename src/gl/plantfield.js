// Draws everything that grows: trees and undergrowth as pictures that turn to the eye (flora.js), and as real shapes what has to stand up to a closer look: stones, dead wood, the trunks right beside the road.
import { M, mix } from '../core/math.js';
import { LIGHT } from './light.glsl.js';
import { Scatter, TILE, tileKey } from '../world/plants.js';
import { packFlora } from './flora.js';
import { leafCarpet, LEAF } from './leaves.js';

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
  vec3 sum = mix(uEarth.rgb, uSky.rgb, dome(n.z)) * ao; float nl = dot(n, uSunDir.xyz); sum += uSunCol.rgb * (max(nl, 0.) * mix(1., .75, thin) + thin * max(-nl, 0.) * .55) * (uSunDir.w > .5 && uSunDir.w < 1.5 ? shade : .55 * ao); if (uSunDir.w < 1.5) sum += uSunCol.rgb * vec3(.15, .128, .095) * (1. - .55 * max(n.z, 0.)) * ao; // the ground throws light back
  int k = int(uCount.x); for (int i = 0; i < k; i++) { vec3 L, q = lampAt(i, P, L); float d = dot(n, L); d = mix(max(d, 0.) * .85 + .10, abs(d) * .45 + .38, thin); if (uLampCol[i].w > .5 && uSunDir.w > 1.5) q *= shade; sum += q * d * (.35 + .65 * ao); }
  if (uStem.w > 0.) sum += uStem.w * vec3(.10, .75, .95) * pow(aPos.z, 1.5) * thin * (.7 + .3 * sin(t * .8 + iAt.x * .3));
  float T = exp(-thick(P)); vC = shine(c * sum * T + glow(normalize(P)) * (1. - T) + AIR_LEAF(P)); vLayer = aCol.a * 255.; vT = vec3(aUv, 14. + vLayer); gl_Position = uVP * vec4(P, 1.);
}`;
const PLANT_FS = `uniform sampler2DArray uGroundTex; in vec3 vC; in vec3 vT; flat in float vLayer; out vec4 o; void main() { vec3 c = vC; if (vLayer > .5) { float m = vLayer < 1.5 ? .056 : vLayer < 2.5 ? .363 : vLayer < 3.5 ? .096 : .059; c *= .35 + .65 * min(texture(uGroundTex, vT).g / m, 2.2); } o = vec4(c, 1.); }`;
const SHADE_VS = LIGHT + LEAF_VS + `layout(location=5) in vec3 iAt; layout(location=6) in vec4 iHow; void main() { float turn = iHow.x * 6.2831853, sc = iHow.y * 6.375, cs = cos(turn), sn = sin(turn); vec3 p = (uLo + uSize * aPos.xyz) * sc; p.xy = vec2(cs * p.x - sn * p.y, sn * p.x + cs * p.y); gl_Position = uShadowVP * vec4(iAt - uEye.xyz + p, 1.); }`;
export const SHADE_FS = `out vec4 o; void main() { o = vec4(1.); }`;
// ---- the pictures: they stand upright and turn to the eye. The same light as in native/plants.h
const CARD = LIGHT + `
layout(location=0) in vec2 aAt; layout(location=5) in vec3 iAt; layout(location=6) in vec4 iHow; uniform vec4 uKindA[32]; uniform vec4 uKindB[32]; uniform vec4 uCell[120]; uniform vec4 uKind; uniform vec4 uFall; // A: first picture, how many, width, height; B: foot, tree?; uKind: gone from .. to, crowns, free
void spread(vec2 f, float dist, out vec3 P, out vec2 uv, out float sh, out float tint, out float tree, out float high) {
  int h = int(iHow.w * 255. + .5), tt = int(iHow.x * 255. + .5), z = int(iHow.z * 255. + .5); vec4 A = uKindA[h], B = uKindB[h]; float sc = iHow.y * 6.375 * (1. - smoothstep(uKind.x, uKind.y, dist)), half_ = A.z * .5 * sc; high = A.w * sc; tree = B.y; vec2 side = vec2(f.y, -f.x); float n = A.y, v;
  if (tree > .5) v = floor(mod((atan(f.x, f.y) + float(tt) * .0245437) * .15915494 * n + .5, n)); else v = mod(float(tt), n); vec4 c = uCell[int(A.x + v + .5)]; float flip = (tt & 64) != 0 ? -1. : 1.; uv = c.xy + vec2(flip * aAt.x * .5 + .5, 1. - aAt.y) * c.zw; float gust = uMist.z * (.5 + .5 * sin(uEye.w * .7)), sway = (tree > .5 ? .010 : .028) * (.3 + gust) * high * sin(uEye.w * 1.7 + iAt.x + iAt.y * .7) * aAt.y;
  P = iAt - uEye.xyz + vec3(side * (aAt.x * half_ + sway) - f * (tree > .5 ? A.z * .16 * sc : 0.), B.x * sc) + vec3(uFall.xy * uFall.z, uFall.w) * (aAt.y * high); tint = .80 + .40 * float(z >> 4) / 15.; sh = float(z & 15) * 1.4 / 15.;
}`;
const CARD_VS = CARD + `out vec2 vUv; out vec3 vUp; out vec3 vFr; out vec4 vFog; flat out float vNeedle; out vec2 vLeaf; flat out vec4 vPer; uniform float uTrunks; out float vSide;
void main() {
  vNeedle = uKindB[int(iHow.w * 255. + .5)].z; vec3 rel = iAt - uEye.xyz, P; float dist = length(rel.xy), sh, tint, tree, high; vec2 f = rel.xy / max(dist, .01); spread(f, dist, P, vUv, sh, tint, tree, high); { int h = int(iHow.w * 255. + .5); vec4 A = uKindA[h], cell = uCell[int(A.x + .5)]; float sc = iHow.y * 6.375, flip = (int(iHow.x * 255. + .5) & 64) != 0 ? -1. : 1.; vLeaf = vec2(aAt.x * .5 * A.z, -aAt.y * A.w) * sc / 1.6 + vec2(iHow.x * 7., iHow.x * 13.); float ty = uKindB[h].w; vPer = vec4(vec2(flip / A.z, 1. / A.w) * cell.zw / sc, fract(ty) > .1 && dist > uTrunks ? floor(ty) : ty, dist); vSide = aAt.x * .5 * A.z * sc; } float t = aAt.y * sqrt(aAt.y), top = tree > .5 && high > 4. ? max(sh, uKind.z) : sh, k = tree > .5 ? mix(sh, mix(sh, top, min(high * .06, 1.)), t) : sh * mix(.80, .97, t);
  vUp = uSky.rgb * k * tint; vFr = vec3(0.); float shade = uSunDir.w > .5 && uSunDir.w < 1.5 ? .25 + .75 * shadowAt(P - vec3(f * .5, -.2)) : 1., d = dot(f, uSunDir.xy), e = min(uSunDir.z * 4. + .15, 1.), sa = (.25 + .85 * max(-d, 0.) + .45 * max(d, 0.)) * e * tint * shade, sb = sh * sh, q = tree > .5 ? mix(sb, 1., aAt.y) : sb; vUp += uSunCol.rgb * sa * mix(.45 * sb, .8 * (tree > .5 ? 1. : sb), t); vFr += uSunCol.rgb * sa * q * .6;
  int n = int(uCount.x); for (int i = 0; i < n; i++) { vec3 L, l = lampAt(i, P, L); if (uLampCol[i].w > .5 && uSunDir.w > 1.5) l *= shadowAt(P - vec3(f * .4, 0.)); vFr += l * tint * .62; } float T = exp(-thick(P)); vFog = vec4(glow(normalize(P)) * (1. - T) + airlight(P), T); gl_Position = uVP * vec4(P, 1.); if (dist < 1.1) gl_Position = vec4(2., 2., 2., 1.);
}`;
const CARD_FS = LIGHT + `uniform sampler2D uFlora; uniform sampler2D uFloraLight; uniform mat3 uLeaf; uniform mat3 uNeedle; uniform vec4 uTone; uniform sampler2D uCarpet; in vec2 vLeaf; flat in vec4 vPer; in float vSide; in vec2 vUv; in vec3 vUp; in vec3 vFr; in vec4 vFog; flat in float vNeedle; out vec4 o; // uTone: snow, how dark burnt wood is, own glow
void main() {
  vec2 dd = fwidth(vUv) * vec2(textureSize(uFlora, 0)), at = vUv, per = fwidth(vLeaf); float near = vPer.z > .5 ? smoothstep(.72, .5, max(dd.x, dd.y)) : 0., bright = 1.; if (near > 0.) { vec2 q = vec2((clamp(fract(vLeaf.x), .003, .997) + floor(vPer.z) - 1.) * .5, clamp(fract(vLeaf.y), .003, .997)); vec3 l = textureLod(uCarpet, q, clamp(log2(max(per.x, per.y) * 256.), 0., 4.)).rgb; if (l.b < .24 + .35 * (2.8 - vPer.w)) discard; if (texture(uFloraLight, vUv).b < .3) { if (fract(vPer.z) > .1 && abs(vSide) < .30 && texture(uFlora, vUv).a > .4) discard; } else at += (l.rg * 255. - 128.) / 8. / 160. * vPer.xy * near, bright = mix(1., l.b * 1.99, near); } vec4 a = near > 0. && at != vUv ? textureLod(uFlora, at, 0.) : texture(uFlora, at); float lod = max(0., log2(max(dd.x, dd.y))), al = a.a * (1. + lod * .22);
#ifdef EDGES
  al = clamp((al - .42) / max(fwidth(al), .08) + .5, 0., 1.); if (al < .06) discard;
#else
  if (al < .44) discard;
#endif
  vec3 c = pow(a.rgb, vec3(2.2)) * .7 * bright, l = texture(uFloraLight, at).rgb; l.r = l.r * l.r * .7; l.g *= l.g; vec3 q = max((vNeedle > .5 ? uNeedle : uLeaf) * c, 0.); c = mix(c, q, l.b); c = mix(c, vec3(.60, .64, .70), uTone.x * clamp((l.r - .13) * 5., 0., 1.)); if (uTone.y < .9) c = c * .18 + (c.r + c.g + c.b) * .27; c *= uTone.y; o = vec4(shine((c * (vUp * l.r + vFr * l.g) + c * uTone.z * l.b * vec3(.10, .75, .95)) * vFog.a + vFog.rgb), al);
}`;
const CARD_SHADE_VS = CARD + `out vec2 vUv; uniform vec3 uTo; void main() { vec3 P; float sh, tint, tree, high; spread(normalize(uTo.xy + vec2(1e-4, 0.)), length(iAt.xy - uEye.xy), P, vUv, sh, tint, tree, high); gl_Position = uShadowVP * vec4(P, 1.); }`;
const CARD_SHADE_FS = `uniform sampler2D uFlora; in vec2 vUv; out vec4 o; void main() { if (texture(uFlora, vUv).a < .4) discard; o = vec4(1.); }`;

export class PlantField {
  constructor(gfx, pack, pictures, flora) {
    const gl = gfx.gl; this.gfx = gfx; this.pictures = pictures; this.flora = flora; this.plants = pack.meta.plants; this.vb = gfx.buffer(pack.vb); this.ib = gfx.buffer(pack.ib, true); this.room = 9000; this.inst = gfx.buffer(this.room * 16, false, true); const S = 20;
    this.vao = gfx.array([[0, 4, gl.UNSIGNED_SHORT, true, S, 0, this.vb], [1, 2, gl.BYTE, true, S, 8, this.vb], [2, 2, gl.UNSIGNED_BYTE, true, S, 10, this.vb], [3, 4, gl.UNSIGNED_BYTE, true, S, 12, this.vb], [4, 2, gl.HALF_FLOAT, false, S, 16, this.vb], [5, 3, gl.FLOAT, false, 16, 0, this.inst, 1], [6, 4, gl.UNSIGNED_BYTE, true, 16, 12, this.inst, 1]], this.ib);
    const rows = [0, .05, .14, .35, 1] /* close together at the foot: the light of lamps ends a little above the road */; this.cards = gfx.array([[0, 2, gl.FLOAT, false, 0, 0, gfx.buffer(Float32Array.from(rows.flatMap((y) => [-1, y, 1, y])))], [5, 3, gl.FLOAT, false, 16, 0, this.inst, 1], [6, 4, gl.UNSIGNED_BYTE, true, 16, 12, this.inst, 1]], gfx.buffer(Uint32Array.from([0, 2, 4, 6].flatMap((k) => [k, k + 1, k + 3, k, k + 3, k + 2])), true)); this.tiles = new Map(); this.kinds = []; this.names = new Map();
    if (gfx.own) { this.bufs = [0, 1, 2, 3].map(() => gfx.buffer(4)); gfx.upload(this.bufs[3], new Uint32Array(leafCarpet().buffer)); } else { this.carpet = gfx.texture(LEAF * 2, LEAF, { mips: true }); gfx.fill(this.carpet, leafCarpet(), LEAF * 2, LEAF); gfx.shrink(this.carpet); const { a, light, half: [w, h] } = flora; this.sheet = gfx.texture(a.width, a.height, { mips: true, aniso: 2 }); gfx.fill(this.sheet, a, a.width, a.height); gfx.shrink(this.sheet); this.sheetLight = gfx.texture(w, h, { mips: true }); gfx.fill(this.sheetLight, light, w, h); gfx.shrink(this.sheetLight); }
  }
  compile(defs) { const g = this.gfx; this.pPlant = g.program('plant', PLANT_VS, PLANT_FS, defs); this.pShade = g.program('plant shadow', SHADE_VS, SHADE_FS, defs); this.pCard = g.program('plant card', CARD_VS, CARD_FS, defs + (g.smooth ? '#define EDGES\n' : '')); if (!g.own) this.pCardShade = g.program('plant card shadow', CARD_SHADE_VS, CARD_SHADE_FS, defs); }

  open(ground, tier) { this.falls = [];
    this.tiles.clear(); const land = ground.land; this.land = land; this.kinds = []; this.names.clear(); const F = this.flora.meta.kinds;
    const learn = (list, tall) => { for (const q of list) for (const name of q[0]) { if (this.names.has(name)) continue; const p = this.plants[name], card = F[name]; if (!p && !card) continue; this.names.set(name, this.kinds.length); this.kinds.push({ name, p, card, tall, trunk: !!p?.trunk, red: q[8] === 'red', hard: /boulder|log|stump|root|stick/.test(name), lods: p?.lods ?? [], buckets: [], n: 0, d: null }); } };
    learn(land.trees, true); learn(land.small, false); this.scatter = new Scatter(ground, this.names); this.scatter.blocked = ground.blocked; this.tier = tier; const names = this.kinds.map((k) => k.name);
    if (this.gfx.own) { this.gfx.forget(); const q = packFlora(this.flora, names, land, tier > 0 ? 0 : 1), g = this.gfx; this.kinds.forEach((k, i) => { if (k.trunk && q.kinds[i * 6 + 5]) q.kinds[i * 6 + 5] += .25; }); g.upload(this.bufs[0], q.px); g.upload(this.bufs[1], q.ends); g.upload(this.bufs[2], q.pics); this.table = new Float32Array(384); this.table.set(q.kinds.subarray(0, 384)); }
    else { this.kindA = new Float32Array(128); this.kindB = new Float32Array(128); this.cells = new Float32Array(480); let n = 0; const [W, H] = this.flora.meta.size; names.forEach((name, i) => { const k = F[name]; if (!k || i > 31) return; this.kindA.set([n, k.at.length, k.wide, k.high], i * 4); this.kindB.set([k.low, k.tree, k.leaf === 'needle' ? 1 : 0, k.tree ? (k.leaf === 'none' ? 0 : k.leaf === 'needle' ? 2 : 1) + (this.kinds[i].trunk ? .25 : 0) : 0], i * 4); for (const [page, x, y, w, h] of k.at) if (n < 120) this.cells.set([(x + .5) / W, (page * 2048 + y + .5) / H, (w - 1) / W, (h - 1) / H], n++ * 4); }); }
  }
  colours(at, k) { const gl = this.gfx.gl, L = this.land; gl.uniform3fv(at.uLo, k.p.lo); gl.uniform3fv(at.uSize, k.p.size); gl.uniformMatrix3fv(at.uLeaf, true, L.leaf); const s = /^boulder/.test(k.name) && !k.red && !L.glow ? (L.char ? [.5, .47, .42] : [1.06, 1, .86]) : k.red ? [1.7, .8, .5] : L.char ? [.32, .3, .3] : L.glow ? [.55, .55, .9] : [1, 1, 1]; gl.uniform4f(at.uStem, s[0], s[1], s[2], 0); }

  /** Fills squares with plants, nearest first, for at most `budget` ms. small = how far the small stuff reaches. */
  grow(tiles, eye, small, share, budget) { const t0 = performance.now(); let left = 0; for (const t of tiles) { const key = tileKey(t.tx, t.ty); let q = this.tiles.get(key); if (!q) this.tiles.set(key, q = { trees: null, small: null, solids: null }); if (!q.trees) { if (performance.now() - t0 > budget) { left++; continue; } const r = this.scatter.trees(t.tx, t.ty); q.trees = r.plants; q.solids = r.solids; } if (!q.small && t.dist < small) { if (performance.now() - t0 > budget) { left++; continue; } q.small = this.scatter.small(t.tx, t.ty, share); } } if (this.tiles.size > 1500) { const [ex, ey] = eye, cx = ex / TILE, cy = ey / TILE; for (const k of this.tiles.keys()) if (Math.abs(Math.floor(k / 8192) - 4096 - cx) + Math.abs(k % 8192 - 4096 - cy) > 40) this.tiles.delete(k); } return left; }
  /** What one could run into near a place, whether it can be seen or not: rows of x, y, radius, top, kind. */
  solids(x, y) { const tx = Math.floor(x / TILE), ty = Math.floor(y / TILE), key = tileKey(tx, ty); let q = this.tiles.get(key); if (!q) this.tiles.set(key, q = { trees: null, small: null, solids: null }); if (!q.solids) { const r = this.scatter.trees(tx, ty); q.trees = r.plants; q.solids = r.solids; } return q.solids; }

  /** The car has broken a tree: it goes over, in direction a. o: from solids(). */
  fell(o, a, speed) { const q = this.tiles.get(tileKey(Math.floor(o.x / TILE), Math.floor(o.y / TILE))), g = q?.trees?.find((g) => g.id === o.id); if (!g) return; const i = o.at * 4, row = g.data.slice(i, i + 4); if (!(row[3] >> 8 & 255)) return; g.data[i + 3] = (g.data[i + 3] & 0xffff00ff) >>> 0; this.falls ??= []; if (this.falls.length > 15) this.falls.shift(); this.falls.push({ row, f: new Float32Array(row.buffer), x: o.x, y: o.y, a, speed, t: 0 }); }
  /** Sorts everything visible by kind and level. steps = [trunks as shapes up to here, stones and wood: fine, coarse]. */
  sort(frame, tiles, steps, small, see) {
    const [ex, ey] = frame.eye, fx = frame.axes[1][0], fy = frame.axes[1][1]; for (const k of this.kinds) { k.n = 0; for (const b of k.buckets) if (b) b.n = 0; } const more = (b, d, i) => { if (b.n + 4 > b.d.length) { const n = new Uint32Array(b.d.length * 2); n.set(b.d); b.d = n; } const o = b.n, q = b.d; q[o] = d[i]; q[o + 1] = d[i + 1]; q[o + 2] = d[i + 2]; q[o + 3] = d[i + 3]; b.n += 4; }, cards = (this.cardList ??= { n: 0, d: new Uint32Array(8192) }); cards.n = 0; const put = (k, l, d, i) => more(k.buckets[l] ??= { n: 0, d: new Uint32Array(64) }, d, i);
    const [s0, s1, s2] = steps; this.trunkTo = s0; if (this.table) this.table[383] = s0; const a0 = s0 * s0, a1 = s1 * s1, a2 = s2 * s2, lim = see * see, far = small * small, mid = far * .36;
    for (const t of tiles) { const q = this.tiles.get(tileKey(t.tx, t.ty)); if (!q) continue;
      for (const [list, reach, tall] of [[q.trees, lim, true], [t.dist < small ? q.small : null, far, false]]) if (list) for (const g of list) { const k = this.kinds[g.id], d = g.data, f = g.f ??= new Float32Array(d.buffer), last = k.lods.length - 1; for (let i = 0; i < d.length; i += 4) { const x = f[i] - ex, y = f[i + 1] - ey, r = x * x + y * y; if (r > reach || !(d[i + 3] & 0xff00) || x * fx + y * fy < (tall ? -6 : -2)) continue;
        if (k.card) { if (!tall && r > mid && (d[i + 3] & 1)) continue; more(cards, d, i); if (k.trunk && r < a0) put(k, r < a0 * .2 ? 0 : 1, d, i); } else if (r < a2 * (k.p.height > 1 ? 4 : 1)) put(k, Math.min(last, r < a1 ? 0 : 1), d, i); } } }
    let n = cards.n / 4; for (const k of this.kinds) for (const b of k.buckets) if (b) n += b.n / 4; const gl = this.gfx.gl; gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, this.inst); if (n + 16 > this.room) this.room = Math.ceil(n * 1.4) + 16; gl.bufferData(gl.ARRAY_BUFFER, this.room * 16, gl.DYNAMIC_DRAW); if (!this.scratch || this.scratch.length < this.room * 4) this.scratch = new Uint32Array(this.room * 4);
    let o = 0; for (const k of this.kinds) for (const b of k.buckets) { if (!b || !b.n) continue; b.at = o / 4; this.scratch.set(b.d.subarray(0, b.n), o); o += b.n; } this.cardAt = o / 4; this.cardN = cards.n / 4; this.scratch.set(cards.d.subarray(0, cards.n), o); o += cards.n; const F = this.falls ?? []; if (o + F.length * 4 <= this.scratch.length) for (const q of F) { this.scratch.set(q.row, o); q.at = o / 4; o += 4; } if (o) gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.scratch, 0, o); this.count = o / 4;
  }
  /** Trees that are falling go on: they are pushed along a little, too. */
  step(dt) { for (const q of this.falls ?? []) { if (q.t > 3) continue; q.t += dt; const k = Math.min(1, q.speed * .06) * 1.3 * (1 - Math.exp(-q.t * 5)); q.f[0] = q.x + Math.sin(q.a) * k; q.f[1] = q.y + Math.cos(q.a) * k; } }
  from(at) { const gl = this.gfx.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.inst); gl.vertexAttribPointer(5, 3, gl.FLOAT, false, 16, at * 16); gl.vertexAttribPointer(6, 4, gl.UNSIGNED_BYTE, true, 16, at * 16 + 12); }
  shapes(f) { for (const k of this.kinds) for (const [l, b] of k.buckets.entries()) if (b?.n) { const q = k.lods[l]; f(k, b, q[0], k.trunk ? q[2] : q[1]); } }
  draw(frame, small, see) {
    const g = this.gfx, gl = g.gl, L = this.land; g.bind('uGroundTex', this.pictures.ground); g.state(0); const at = g.use(this.pPlant); gl.bindVertexArray(this.vao); let was = null; this.shapes((k, b, first, count) => { if (was !== k) { was = k; this.colours(at, k); const far = k.tall ? see : small; gl.uniform4f(at.uKind, k.hard || k.trunk ? 0 : .10, far * .8, far, L.snow ?? 0); } this.from(b.at); g.draw(first, count, b.n / 4); });
    if (!this.cardN) return; const c = g.use(this.pCard), crown = L.wood ? 1.15 : 1; if (g.own) { gl.uniform1fv(c.uTable, this.table); gl.uniform4f(c.uKind, see * .9, see * 1.02, crown, this.tier > 0 ? 0 : 1); g.three = this.bufs; }
    else { g.bind('uFlora', this.sheet); g.bind('uFloraLight', this.sheetLight); g.bind('uCarpet', this.carpet); gl.uniform4fv(c.uKindA, this.kindA); gl.uniform4fv(c.uKindB, this.kindB); gl.uniform4fv(c.uCell, this.cells); gl.uniform4f(c.uKind, see * .9, see * 1.02, crown, 0); gl.uniformMatrix3fv(c.uLeaf, true, L.leaf); gl.uniformMatrix3fv(c.uNeedle, true, L.needle); gl.uniform4f(c.uTone, L.snow ?? 0, L.char ? .34 : 1, (L.glow ?? 0) * .10, 0); if (g.smooth) gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); }
    gl.uniform4f(c.uFall, 0, 0, 0, 1); if (!g.own) gl.uniform1f(c.uTrunks, this.trunkTo ?? 0); gl.bindVertexArray(this.cards); this.from(this.cardAt); g.draw(0, 24, this.cardN); for (const q of this.falls ?? []) { if (!(q.at >= 0)) continue; const w = Math.min(1, q.t / (.75 - Math.min(.35, q.speed * .012))), a = 1.44 * w * w; gl.uniform4f(c.uFall, Math.sin(q.a), Math.cos(q.a), Math.sin(a), Math.cos(a)); this.from(q.at); g.draw(0, 24, 1); } if (g.smooth) gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
  }
  /** Trees between a lamp and what it shines on. to: the way of the light. */
  cast(to) { const g = this.gfx, gl = g.gl, at = g.use(this.pShade); g.state(0); gl.bindVertexArray(this.vao); let was = null; this.shapes((k, b, first, count) => { if (!k.tall) return; if (was !== k) { was = k; gl.uniform3fv(at.uLo, k.p.lo); gl.uniform3fv(at.uSize, k.p.size); } this.from(b.at); g.draw(first, count, b.n / 4); }); if (!this.cardN) return; const c = g.use(this.pCardShade); g.bind('uFlora', this.sheet); gl.uniform4fv(c.uKindA, this.kindA); gl.uniform4fv(c.uKindB, this.kindB); gl.uniform4fv(c.uCell, this.cells); gl.uniform4f(c.uKind, 1e4, 1.1e4, 1, 0); gl.uniform3fv(c.uTo, to); gl.uniform4f(c.uFall, 0, 0, 0, 1); gl.bindVertexArray(this.cards); this.from(this.cardAt); g.draw(0, 24, this.cardN); }
}
export const lodSteps = (tier) => [[12, 14, 34], [16, 20, 48], [22, 30, 70], [28, 44, 95]][tier], unit = M.make();
