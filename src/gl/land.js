// Draws the ground in squares of 32 m, finer nearby, and the roads as bands on top of it. Squares are made when they are needed, a few per picture.
import { clamp, smooth, noise, clamp01 } from '../core/math.js';
import { LIGHT } from './light.glsl.js';
import { TILE, tileKey } from '../world/plants.js';

const COMMON_FS = LIGHT + `
#ifdef LITE
#define NOISE2(had, at) had.gbar
#else
#define NOISE2(had, at) texture(uNoise, at)
#endif
uniform sampler2D uNoise; uniform sampler2DArray uGroundTex; uniform float uOpen; uniform float uGlow;
in vec3 vP; in vec3 vN; in vec2 vXY; in vec4 vFog; out vec4 o;
vec3 bump(vec3 N, float h, float k) { vec3 px = dFdx(vP), py = dFdy(vP), a = cross(py, N), b = cross(N, px); float det = dot(px, a); vec3 g = sign(det) * (dFdx(h) * a + dFdy(h) * b); float l = length(g) * k, most = abs(det) * .5; if (l > most) k *= most / l; /* no grain of sand is so steep that it turns black */ return normalize(abs(det) * N - k * g); }
float grain(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
float gSun = 1.; // share of the sun that arrives here (world/shade.js): how long the normal is says it
// light on the ground: rough = how dull, spec = how much of a mirror it is
vec3 lit(vec3 albedo, vec3 N, float ao, float rough, float spec, float mirror) {
  vec3 E = normalize(-vP), sum = mix(uEarth.rgb, uSky.rgb, dome(N.z)) * ao, shiny = vec3(0.); float shade = 1.; if (uSunDir.w > .5) shade = shadowSoft(vP + N * .03);
  float nl = max(dot(N, uSunDir.xyz), 0.) * (uSunDir.w > .5 && uSunDir.w < 1.5 ? mix(shade, gSun, smoothstep(30., 44., length(vP))) : uOpen * gSun); sum += uSunCol.rgb * nl; float p = 2. / (rough * rough * rough * rough + .0005); { vec3 H = normalize(E + uSunDir.xyz); shiny += uSunCol.rgb * nl * pow(max(dot(N, H), 0.), p) * (p + 2.) * .125; }
  int n = int(uCount.x); for (int i = 0; i < n; i++) { vec3 L, c = lampAt(i, vP, L); if (c.r + c.g + c.b < .0004) continue; if (uLampCol[i].w > .5 && uSunDir.w > 1.5) c *= shade; float d = max(dot(N, L), 0.); sum += c * mix(d, .35, .12); if (spec > .01) { vec3 H = normalize(E + L); shiny += c * d * pow(max(dot(N, H), 0.), p) * (p + 2.) * .125; } }
  float f = spec * (.04 + .96 * pow(1. - max(dot(N, E), 0.), 5.)); vec3 R = reflect(-E, N); float open_ = smoothstep(.02, .42, R.z) * uOpen + .16; vec3 up = mix(uFogCol.rgb, uSky.rgb * 1.15, sat(R.z * 1.6)) * open_; return albedo * sum * (1. - f * .5) + shiny * spec * (.04 + f) + up * f * mirror;
}
`;
const GROUND_VS = LIGHT + `
layout(location=0) in float aZ; layout(location=1) in vec4 aN; layout(location=2) in vec4 aW; uniform vec4 uTile; uniform vec2 uCorner; out vec3 vP; out vec3 vN; out vec2 vXY; out vec4 vFog; out vec4 vW; out float vOpen;
void main() { int n = int(uTile.w) + 3, i = gl_VertexID % n, j = gl_VertexID / n; vec2 g = clamp(vec2(float(i - 1), float(j - 1)), 0., uTile.w) * uTile.z; vP = vec3(uTile.xy + g, aZ - uEye.z); vN = aN.xyz; vOpen = aN.w; vW = aW; vXY = uCorner + g; float T = exp(-thick(vP)); vFog = vec4(glow(normalize(vP)) * (1. - T) + AIR_CORNER(vP), T); gl_Position = uVP * vec4(vP, 1.); }`;
const GROUND_FS = COMMON_FS + `
in vec4 vW; in float vOpen; uniform vec4 uLayer; uniform vec4 uMetres; uniform vec3 uTint[4]; uniform float uEmber; uniform vec4 uFar; uniform vec2 uFarAt;
void main() {
  vec2 dx = dFdx(vXY), dy = dFdy(vXY); vec3 c = vec3(0.); float h = 0., all = 0., dist = length(vP); vec4 n2 = texture(uNoise, vXY / 11.3), n1 = NOISE2(n2, vXY / 57.); vec4 w = max(vW + (n2.rgba - .5) * .35 * step(.01, vW), 0.);
#ifdef LITE
  int b = w.y > w.x ? 1 : 0; if (w.z > w[b]) b = 2; if (w.w > w[b]) b = 3; vec4 t = texture(uGroundTex, vec3(vXY / uMetres[b], uLayer[b])); c = t.rgb * uTint[b]; h = t.a; all = 1.; // no graphics card: one look instead of up to four
#else
  for (int i = 0; i < 4; i++) { if (w[i] < float(MINLAYER) * .01) continue; vec2 uv = vXY / uMetres[i]; vec4 t = textureGrad(uGroundTex, vec3(uv, uLayer[i]), dx / uMetres[i], dy / uMetres[i]);
#ifdef FINE
    if (dist > 14.) { vec4 t2 = textureGrad(uGroundTex, vec3(uv * .31 + .37, uLayer[i]), dx / uMetres[i] * .31, dy / uMetres[i] * .31); t = mix(t, t2, smoothstep(14., 40., dist) * .6); }
#endif
    float k = w[i] * (.15 + t.a); k *= k; c += t.rgb * uTint[i] * k; h += t.a * k; all += k; }
#endif
  c /= max(all, 1e-4); h /= max(all, 1e-4); c *= .72 + .56 * n1.r * (.6 + .8 * n2.g); if (uFar.a > 0. && dist > uFarAt.x) c = mix(c, uFar.rgb * (.74 + .52 * n2.a), sat((1. - vW.z) * (1. - vW.w)) * smoothstep(.26, .56, n2.r * .7 + n2.b * .3) * uFar.a * smoothstep(uFarAt.x, uFarAt.y, dist)); vec3 N = normalize(vN); gSun = sat(length(vN) * 2. - 1.);
#ifdef BUMP
  if (dist < 32.) N = bump(N, h * .05, (1. - dist / 32.) * min(1., .0045 / max(length(dx), length(dy)))); // where a pixel covers more than a grain, the next one knows nothing of this one: no slope can be read from the two
#endif
  float wet = uEarth.w * .55; c *= 1. - wet * .45; vec3 col = lit(c, N, vOpen, mix(.85, .5, wet), .5 * wet, .5);
  if (uEmber > 0.) { float e = smoothstep(.70, .86, n2.b) * smoothstep(.45, .7, n1.g) * (1. - h); col += vec3(1.6, .32, .04) * e * uEmber * (.6 + .4 * sin(uEye.w * 1.7 + n2.r * 30.)); } if (uGlow > 0.) col += vec3(.02, .22, .30) * smoothstep(.62, .8, n2.b) * smoothstep(.4, .65, n1.b) * uGlow * h;
  col = col * vFog.a + vFog.rgb + AIR_PIXEL(vP); o = vec4(shine(col) + (grain(gl_FragCoord.xy) - .5) / 255., 1.);
}`;
const ROAD_VS = LIGHT + `
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aSD; layout(location=2) in vec4 aN; uniform vec3 uAt; out vec3 vP; out vec3 vN; out vec2 vXY; out vec4 vFog; out vec4 vSD; out float vHead;
void main() { vP = aPos + uAt; vN = aN.xyz; vHead = aN.w * 3.14159265; vXY = uEye.xy + vP.xy; vSD = aSD; float T = exp(-thick(vP)); vFog = vec4(glow(normalize(vP)) * (1. - T) + AIR_CORNER(vP), T); gl_Position = uVP * vec4(vP, 1.); }`;
const ROAD_FS = COMMON_FS + `
in vec4 vSD; in float vHead; uniform sampler2D uTex; uniform sampler2D uBack; uniform sampler2D uUndo; uniform vec4 uMirror; // uMirror: size of the picture, 1 = there is one
vec3 undo(vec3 y) { ivec3 i = ivec3(min(y, .93) * 255. + .5); /* the brightest colours say nothing any more about how bright they were: red would run away from the others */ vec3 v = vec3(dot(texelFetch(uUndo, ivec2(i.r, 0), 0).rg, vec2(65280., 255.)), dot(texelFetch(uUndo, ivec2(i.g, 0), 0).rg, vec2(65280., 255.)), dot(texelFetch(uUndo, ivec2(i.b, 0), 0).rg, vec2(65280., 255.))) / 65535. * 2.56; return v * v / uSky.w; } uniform vec4 uRoad; uniform vec4 uRoad2; uniform vec3 uRoadTint; // uRoad: layer, metres, tarmac?, lines; uRoad2: width of the soft edge (tarmac: of the shoulder), ruts, 1 = a street of the city: 16 x 32 m as one picture (tools/coast/street.py)
void main() {
  float d = vSD.x, s = vSD.y, half_ = vSD.z, end = vSD.w, dist = length(vP), a = abs(d), wet = uEarth.w, alpha, pool = 0., film, rough, detail; vec4 n1 = texture(uNoise, vXY / 23.), n2; vec3 c, N = normalize(vN); gSun = sat(length(vN) * 2. - 1.); vec2 dx = dFdx(vXY), dy = dFdy(vXY);
  if (uRoad.z > .5) { // tarmac: the road of RallyBench itself, 64 m of it as one picture (tools/road/); alpha = water, up to 140 damp, from 160 on standing in it
    n2 = texture(uNoise, vXY / 1.4); alpha = 1. - smoothstep(-.12, .12, a - half_ - uRoad2.x + ((n1.g - .5) * .9 + (n2.r - .5) * .7) * (1. - uRoad2.z)); if (alpha < .01) discard; bool street = uRoad2.z > .5;
    vec2 at = vec2(sign(d) * (min(a, half_) * (street ? 5. : 2.41) / half_ + max(a - half_, 0.)), s), ga = vec2(dFdx(d), dFdx(s)), gb = vec2(dFdy(d), dFdy(s)); if (end < .02) { at = street ? vec2(abs(fract(vXY.x / 18.4) * 2. - 1.) * 9.2 - 4.6, vXY.y) : vec2(abs(fract(vXY.x / 9.2) * 2. - 1.) * 4.2 - 2.1, vXY.y); ga = dx; gb = dy; } vec2 sc = street ? vec2(.0625, .03125) : vec2(.125, 1. / 64.); vec4 q = textureGrad(uTex, at * sc + vec2(.5, 0.), ga * sc, gb * sc);
    c = q.rgb * q.rgb * .35 * uRoadTint * (.84 + .32 * n1.r); detail = q.g;
#ifdef FINE
    if (dist < 9.) { vec4 t = texture(uGroundTex, vec3(vXY / uRoad.y, uRoad.x)); float k = dot(t.rgb, vec3(.33)) / .115; c *= mix(1., clamp(k, .35, 2.2), smoothstep(9., 3., dist) * .7 * step(a, half_)); }
#endif
    float l = q.a * 408.96 - 153.96, damp = min(l / 140., 1.) * smoothstep(0., .5, wet); pool = smoothstep(144., 158., l - (1. - wet) * 34. + (n1.b - .5) * 24.) * smoothstep(.3, .7, wet); c *= 1. - .52 * damp; c = mix(c, vec3(.012, .011, .009), pool * .62); film = damp; rough = mix(mix(.66, .36, damp), .06, pool);
  } else {
    n2 = NOISE2(n1, vXY / 3.1); float edge = half_ + (n2.r - .5) * .55 + (n1.g - .5) * .4; alpha = 1. - smoothstep(edge - .10 * uRoad2.x, edge + .75 * uRoad2.x, a); if (alpha < .01) discard; vec4 t = textureGrad(uGroundTex, vec3(vXY / uRoad.y, uRoad.x), dx / uRoad.y, dy / uRoad.y);
#ifdef FINE
    { vec4 t2 = textureGrad(uGroundTex, vec3(vXY / uRoad.y * .27, uRoad.x), dx / uRoad.y * .27, dy / uRoad.y * .27); t = mix(t, t2, smoothstep(8., 30., dist) * .55); }
#endif
    c = t.rgb * uRoadTint * (.80 + .40 * n1.r); detail = 1.; float far_ = smoothstep(6., 26., end), lane = half_ * .5, rut = exp(-pow((abs(a - lane) - .72) * 2.4, 2.)) * far_; rough = .72; c *= 1. - .20 * rut * (.6 + .8 * n1.b) * (1. - uRoad2.y); c *= 1. - .35 * smoothstep(half_ - .7, half_ + .2, a + (n2.g - .5) * .6) * (1. - uRoad2.y) * smoothstep(3.5, 9., end); // dirt at the edge, but not across a junction
    if (uRoad2.y > 0.) { c *= 1. - rut * .30 * uRoad2.y; rough -= rut * .32 * uRoad2.y; }
#ifdef BUMP
    if (dist < 14.) N = bump(N, t.a * .010, pow(1. - dist / 14., 1.5));
#endif
    float low = n2.b * .6 + n1.b * .55 - rut * .10; pool = smoothstep(.60, .52, low) * smoothstep(.35, .8, wet) * smoothstep(half_ + .4, half_ - .5, a); film = wet * (.75 + .25 * n2.a); c *= mix(1., mix(.52, .30, pool), film); rough = mix(rough, mix(.40, .06, pool), film);
  }
  // paint, worn where the wheels run
  float paint = 0.; vec3 pc = vec3(.62, .60, .55); if (uRoad.w > .5) { float worn = smoothstep(.10, .30, detail + n1.a * .25 - .05), w = .055, aa = fwidth(d) + .012; float mid = 1. - smoothstep(w, w + aa, a), dash = smoothstep(0., .12, abs(fract(s / 9.) - .5) - .17); if (uRoad.w > 1.5) { mid = max(1. - smoothstep(w, w + aa, abs(a - .12)), 0.); dash = 1.; pc = mix(vec3(.62, .43, .06), pc, step(1., a)); } float side = 1. - smoothstep(w, w + aa, abs(a - half_ + .32)); paint = max(mid * dash, side * .8) * worn * smoothstep(9., 15., end); c = mix(c, pc * (1. - .5 * film), paint * .85); }
  if (pool > .01) { float w = uEye.w; vec2 r = (texture(uNoise, vXY / 1.7 + vec2(w * .05, w * .03)).rg + texture(uNoise, vXY / 1.1 - vec2(w * .04, w * .06)).gb - 1.) * .05 * (.3 + uMist.z); N = normalize(mix(N, normalize(vec3(r, 1.)), pool)); }
  // the wet road mirrors the picture itself: a puddle sharply, a film of water on rough stones as a wide blur of what stands above the road. As in native/sky.h
  float far_ok = 0.; vec3 seen = vec3(0.); if (uMirror.z > .5 && max(film, pool) > .02) {
    vec3 dir = vP / dist; float flat_ = max(length(dir.xy), .01), cs = max(-dir.z, 0.); vec4 q = uVP * vec4(vP + (vec3(dir.xy, -dir.z) + vec3(N.xy * .8 * pool, 0.)) / flat_ * 26., 1.); if (q.w > .1) { vec2 uv = q.xy / q.w * .5 + .5; far_ok = smoothstep(0., .04, uv.x) * smoothstep(1., .96, uv.x); uv.y = clamp(uv.y, gl_FragCoord.y / uMirror.y, .995); float ff = .02 + .44 * pow(1. - cs, 3.), fp = .02 + .98 * pow(1. - cs, 5.), up = .10 / tan(.5 * uMirror.w), j = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5;
      if (film * (1. - pool) > .02) { vec3 s = vec3(0.); for (int i = 0; i < 8; i++) { float k = (float(i) + .5 + j * .6) / 8.; s += undo(texture(uBack, vec2(uv.x + (float(i & 1) - .5 + j * .8) * .012, min(uv.y + k * k * up * 1.4, .995))).rgb); } seen += s / 8. * ff * film * (1. - pool); } if (pool > .02) seen += undo(texture(uBack, uv).rgb) * fp * pool; } }
  vec3 col = lit(c, N, 1., rough, mix(.12 + .88 * film, 1., pool), mix(.6, 1., pool) * (1. - far_ok)) + seen * far_ok; // paint shines back at the lamps
  if (paint > .02) { vec3 L, q = lampAt(0, vP, L); col += pc * q * paint * .5 * max(dot(L, normalize(-vP)), 0.); }
  col = col * vFog.a + vFog.rgb + AIR_PIXEL(vP); o = vec4(shine(col) + (grain(gl_FragCoord.xy) - .5) / 255., alpha);
}`;
const WATER_VS = LIGHT + `layout(location=0) in vec2 aPos; uniform vec4 uAt; out vec3 vP; out vec2 vXY; void main() { vP = vec3(aPos * uAt.w, uAt.z - uEye.z); vXY = uEye.xy + vP.xy; gl_Position = uVP * vec4(vP, 1.); }`;
const WATER_FS = LIGHT + `uniform sampler2D uNoise; uniform vec4 uShore; uniform vec4 uWake[2]; in vec3 vP; in vec2 vXY; out vec4 o; // uShore: where the water begins: x at a place, how it leans, that place; 1 = the sea
void sea() {
  float t = uEye.w, dist = length(vP), d = uShore.x + uShore.y * (vXY.y - uShore.z) - vXY.x; vec4 n0 = texture(uNoise, vXY / 53. + t * vec2(.004, .002)), p = texture(uNoise, vXY / 9. + t * vec2(.016, .004)), q = texture(uNoise, vXY / 3.3 - t * vec2(.020, .013)); vec2 r = ((p.rg + q.gb - 1.) * .24 + (n0.rg - .5) * .10) / (1. + dist * .012); vec3 N = normalize(vec3(r, 1.)), E = -vP / dist; float f = .025 + .975 * pow(1. - max(dot(N, E), 0.), 5.), shallow = exp(-max(d, 0.) / 17.); vec3 R = reflect(-E, N), light = uSky.rgb + uSunCol.rgb * max(uSunDir.z, .12) * .8;
  vec3 c = mix(vec3(.004, .030, .046), vec3(.055, .185, .175), shallow) * light, up = mix(uFogCol.rgb * 1.15, uSky.rgb * 1.1, sat(R.z * 2.2)); float w1 = 1.3 + 1.5 * sin(t * .55 + n0.r * 9.), w2 = 9. + 3. * sin(t * .31 + n0.g * 11.), lace = smoothstep(.34, .62, p.b * .6 + q.a * .5), foam = smoothstep(1.7, .1, abs(d - w1)) * (.45 + .55 * lace) + smoothstep(1.5, .2, abs(d - w2)) * smoothstep(.45, .6, n0.b) * lace + smoothstep(.70, .82, p.r * .5 + q.g * .5) * .35 * smoothstep(10., 40., d); foam = sat(foam) * smoothstep(320., 60., dist);
  vec3 col = mix(c + up * f, vec3(.80) * light, foam * .85); int n = int(uCount.x); for (int i = 0; i < n; i++) { vec3 L, l = lampAt(i, vP, L); col += l * (.012 + foam * .5); col += l * pow(max(dot(N, normalize(E + L)), 0.), 160.) * 4. * f; } col += uSunCol.rgb * pow(max(dot(N, normalize(E + uSunDir.xyz)), 0.), 170.) * 26. * f; float T = exp(-thick(vP)); o = vec4(shine(col * T + glow(-E) * (1. - T) + airlight(vP)), mix(1., .25, smoothstep(1.6, -.4, d)));
}
void main() { if (uShore.w > .5) { sea(); return; } float t = uEye.w, dist = length(vP); vec4 p = texture(uNoise, vXY / 7. + t * vec2(.010, .007)), q = texture(uNoise, vXY / 3.1 - t * vec2(.012, .017)); vec2 r = (p.rg + q.gb - 1.) * .12 / (1. + dist * .02); float foam = 0.;
  if (uWake[1].y > 0.) { vec2 d = vXY - uWake[0].xy; float back = uWake[1].x - dot(d, uWake[0].zw), ac = d.x * uWake[0].w - d.y * uWake[0].z, aa = abs(ac); if (back > -.7 && back < 36. && aa < 13.) { float b = max(back, 0.), arm = aa - (1. + b * .30), fade = exp(b * -.07) * smoothstep(-.7, .5, back) * uWake[1].y, wide = 1. / (1. + b * .10), hump = exp(arm * arm * wide * -1.1) * fade, wave = sin(arm * 4.6 - .6) * exp(arm * arm * wide * wide * -.22) * fade * .42, lace = smoothstep(.30, .66, p.b * .5 + q.a * .62), mid = smoothstep(1.35, .35, aa * wide) * exp(b * -.13) * uWake[1].y * smoothstep(-.2, 1., back); r += vec2(uWake[0].w, -uWake[0].z) * sign(ac) * min(aa * 4., 1.) * wave; float g = texture(uNoise, vXY / .9 + vec2(p.r * .4, -t * .05)).r, much = sat(hump * .55 + mid * .85); foam = much * smoothstep(0., .22, g * .45 + q.a * .55 - (1. - much * .62) + .30 + lace * .10); } }
  vec3 N = normalize(vec3(r, 1.)), E = -vP / dist; float f = .03 + .97 * pow(1. - max(dot(N, E), 0.), 5.); vec3 R = reflect(-E, N), c = vec3(.010, .012, .008) * (uSky.rgb * 1.5 + .02), up = mix(uFogCol.rgb * 1.2, uSky.rgb, sat(R.z * 2.)) * (.25 + .75 * smoothstep(.05, .5, R.z)); c = mix(c, vec3(.73) * (uSky.rgb + uSunCol.rgb * max(uSunDir.z, .12) * .8), foam * .8); up *= 1. - foam * .8;
  int n = int(uCount.x); for (int i = 0; i < n; i++) { vec3 L, q = lampAt(i, vP, L); c += q * (.010 + foam * .4); c += q * pow(max(dot(N, normalize(E + L)), 0.), 220.) * 5. * f; } c += uSunCol.rgb * pow(max(dot(N, normalize(E + uSunDir.xyz)), 0.), 500.) * 60. * f; float T = exp(-thick(vP)); o = vec4(shine((c + up * f) * T + glow(-E) * (1. - T) + airlight(vP)), .93); }`;

const CALM = new Float32Array(8), NOTHING = new Float32Array(4), SIZES = [32, 16, 8, 4, 2]; // squares along one side of a tile
export class LandView {
  constructor(gfx, pictures) {
    const gl = gfx.gl; this.gfx = gfx; this.pictures = pictures; this.tiles = new Map(); this.pool = []; this.waste = []; this.ground = null;
    this.index = SIZES.map((n) => { const m = n + 3, ix = []; for (let j = 0; j < m - 1; j++) for (let i = 0; i < m - 1; i++) { const a = j * m + i, b = a + 1, c = a + m, d = c + 1; if ((i + j) & 1) ix.push(a, b, c, b, d, c); else ix.push(a, b, d, a, d, c); } return { buf: gfx.buffer(Uint32Array.from(ix), true), n: ix.length }; });
    this.flat = gfx.array([[0, 2, gl.FLOAT, false, 0, 0, gfx.buffer(Float32Array.from([-1, -1, 1, -1, 1, 1, -1, 1]))]], gfx.buffer(Uint32Array.from([0, 1, 2, 0, 2, 3]), true));
  }
  compile(defs) { const g = this.gfx; this.pGround = g.program('ground', GROUND_VS, GROUND_FS, defs); this.pRoad = g.program('road', ROAD_VS, ROAD_FS, defs); this.pWater = g.program('water', WATER_VS, WATER_FS, defs); }
  /** Another world. */
  open(ground) { this.close(); this.ground = ground; this.land = ground.land; const R = this.land.road; this.wide = R.crack ? R.edge + .75 : .8; this.dip = R.crack && R.edge > .3 ? .01 : .05; this.bands = ground.roads.edges.map((e) => this.band(e)).flat(); for (const n of ground.roads.nodes) this.bands.push(this.disc(n)); }
  close() { const gl = this.gfx.gl; for (const t of this.tiles.values()) this.drop(t); this.tiles.clear(); for (const b of this.bands ?? []) { gl.deleteVertexArray(b.vao); for (const x of b.buf) gl.deleteBuffer(x); } this.bands = []; }
  drop(t) { const gl = this.gfx.gl; for (const m of t.mesh) if (m) { gl.deleteVertexArray(m.vao); gl.deleteBuffer(m.buf); } }

  make(tx, ty, level) { // heights, normals and what the ground is made of
    const n = SIZES[level], m = n + 3, step = TILE / n, G = this.ground, L = this.land, x0 = tx * TILE, y0 = ty * TILE, w = n + 3, H = new Float32Array(w * w), over = new Float32Array(w * w); let lo = 1e9, hi = -1e9;
    for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) { const z = G.height(x0 + (i - 1) * step, y0 + (j - 1) * step); H[j * w + i] = z; over[j * w + i] = G.hit.over; if (z < lo) lo = z; if (z > hi) hi = z; }
    const data = new ArrayBuffer(m * m * 12), f = new Float32Array(data), s = new Int8Array(data), u = new Uint8Array(data), sd = this.ground.seed, wood = Math.min(1, L.wood ?? 0);
    for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) {
      const a = clamp(i, 1, n + 1), b = clamp(j, 1, n + 1), q = b * w + a, k = (j * m + i) * 3, z = H[q], o = over[q], x = x0 + (a - 1) * step, y = y0 + (b - 1) * step, nx = -(H[q + 1] - H[q - 1]) / (2 * step), ny = -(H[q + w] - H[q - w]) / (2 * step), l = 1 / Math.sqrt(nx * nx + ny * ny + 1);
      const under = 1 - smooth(-.6, .35 + step * .6, o - (L.road.street ? L.road.edge - .2 : 0)); f[k] = z - under * (.05 + step * .11) - (i !== a || j !== b ? .6 + step * .5 : 0); const Q = G.shade, lum = 63.5 + (Q ? 63.5 * Q.at(x, y, z) : 63.5) /* how long the normal is says how much of the sun arrives */, near = Q ? Q.open(x, y) : 1; s[k * 4 + 4] = nx * l * lum; s[k * 4 + 5] = ny * l * lum; s[k * 4 + 6] = l * lum; s[k * 4 + 7] = 127 * near * G.dusk(o, 5.2) * (1 - .30 * wood * smooth(1, 4, o));
      const patch = clamp01(noise(x / 17, y / 17, sd + 3) * 1.6 + .25) * (L.city ? .4 : 1), verge = L.coast ? 1 - smooth(2.0, 2.9, o) /* as far as the kerb: src/world/coast.js */ : 1 - smooth(.3, 2.0, o + noise(x / 2.3, y / 2.3, sd + 4) * .8), steep = smooth(.75, .55, l) + clamp01(noise(x / 41, y / 41, sd + 5) * 2.4 - 1) * .8; const w2 = verge, w3 = clamp01(steep) * (1 - w2), w1 = patch * (1 - w2) * (1 - w3), w0 = Math.max(0, 1 - w1 - w2 - w3); if (G.shore) { /* sand, wet where the waves reach */ const d = G.shore(y) - x, sand = smooth(-.6, 1.2, d + noise(x / 1.9, y / 1.9, sd + 6) * .8); u[k * 4 + 8] = w0 * (1 - sand) * 255; u[k * 4 + 9] = w1 * (1 - sand) * 255; u[k * 4 + 10] = Math.max(w2, w3) * (1 - sand) * 255; u[k * 4 + 11] = sand * 255; if (sand > .5) s[k * 4 + 7] = 127 * near * (1 - .42 * smooth(.62, .18, z - L.water + noise(x / 7, y / 7, sd + 7) * .12)); continue; } u[k * 4 + 8] = w0 * 255; u[k * 4 + 9] = w1 * 255; u[k * 4 + 10] = w2 * 255; u[k * 4 + 11] = w3 * 255;
    }
    const gl = this.gfx.gl, buf = this.gfx.buffer(new Uint8Array(data)), vao = this.gfx.array([[0, 1, gl.FLOAT, false, 12, 0, buf], [1, 4, gl.BYTE, true, 12, 4, buf], [2, 4, gl.UNSIGNED_BYTE, true, 12, 8, buf]], this.index[level].buf); return { vao, buf, lo, hi, level };
  }
  band(e) { // one road, cut into pieces of 32 rows
    const G = this.ground, out = [], C = [-1.35, -1, -.55, 0, .55, 1, 1.35], half = e.half, cols = C.length, piece = 32, gl = this.gfx.gl;
    for (let i0 = 0; i0 < e.n - 1; i0 += piece) {
      const i1 = Math.min(i0 + piece, e.n - 1), rows_ = i1 - i0 + 1, at = [e.x[i0], e.y[i0], e.z[i0]], d = new ArrayBuffer(rows_ * cols * 32), f = new Float32Array(d), s = new Int8Array(d); let r = 0;
      for (let i = 0; i < rows_; i++) for (let c = 0; c < cols; c++) {
        const q = i0 + i, off = C[c] < -1.1 ? -half - this.wide : C[c] > 1.1 ? half + this.wide : C[c] * half, x = e.x[q] + Math.cos(e.head[q]) * off, y = e.y[q] - Math.sin(e.head[q]) * off, z = G.height(x, y), n = G.normal(x, y, .8), k = (i * cols + c) * 8, sd = q * e.ds; f[k] = x - at[0]; f[k + 1] = y - at[1]; f[k + 2] = z - at[2] + .02 - (Math.abs(C[c]) > 1.1 ? this.dip : 0); f[k + 3] = off; f[k + 4] = sd; f[k + 5] = half; f[k + 6] = e.loop ? 40 : Math.min(sd, e.long - sd, 40); const lum = 63.5 + 63.5 * (G.shade ? G.shade.at(x, y, z) : 1); s[k * 4 + 28] = n[0] * lum; s[k * 4 + 29] = n[1] * lum; s[k * 4 + 30] = n[2] * lum; s[k * 4 + 31] = e.head[q] / Math.PI * 127; r = Math.max(r, Math.hypot(f[k], f[k + 1], f[k + 2]));
      }
      const ix = []; for (let i = 0; i < rows_ - 1; i++) for (let c = 0; c < cols - 1; c++) { const a = i * cols + c; ix.push(a, a + 1, a + cols + 1, a, a + cols + 1, a + cols); } out.push(this.piece(new Uint8Array(d), ix, at, r, gl));
    } return out;
  }
  piece(bytes, ix, at, r, gl) { const vb = this.gfx.buffer(bytes), ib = this.gfx.buffer(Uint32Array.from(ix), true); return { vao: this.gfx.array([[0, 3, gl.FLOAT, false, 32, 0, vb], [1, 4, gl.FLOAT, false, 32, 12, vb], [2, 4, gl.BYTE, true, 32, 28, vb]], ib), buf: [vb, ib], n: ix.length, at, r }; }
  disc(node) { // where roads meet or end
    const G = this.ground, e = G.roads.edges[node.ways[0].e], alone = node.ways.length === 1 && G.roads.shape === 'net', wide = this.wide, R = (alone ? 6.2 : e.half) + wide, rings = 4, seg = 20, n = 1 + rings * seg, d = new ArrayBuffer(n * 32), f = new Float32Array(d), s = new Int8Array(d);
    for (let i = 0; i < n; i++) { const ring = i ? Math.floor((i - 1) / seg) + 1 : 0, a = i ? ((i - 1) % seg) / seg * 6.2831853 : 0, r = R * ring / rings, x = node.x + Math.sin(a) * r, y = node.y + Math.cos(a) * r, z = G.height(x, y), m = G.normal(x, y, .8), k = i * 8; f[k] = x - node.x; f[k + 1] = y - node.y; f[k + 2] = z - node.z + .012 - (ring === rings ? this.dip : 0); f[k + 3] = r; f[k + 4] = 0; f[k + 5] = R - wide; f[k + 6] = 0; const lum = 63.5 + 63.5 * (G.shade ? G.shade.at(x, y, z) : 1); s[k * 4 + 28] = m[0] * lum; s[k * 4 + 29] = m[1] * lum; s[k * 4 + 30] = m[2] * lum; }
    const ix = []; for (let q = 0; q < seg; q++) { const p = (q + 1) % seg; ix.push(0, 1 + p, 1 + q); for (let r = 0; r < rings - 1; r++) { const a = 1 + r * seg + q, b = 1 + r * seg + p; ix.push(a, b, b + seg, a, b + seg, a + seg); } } return this.piece(new Uint8Array(d), ix, [node.x, node.y, node.z], R + 1, this.gfx.gl);
  }

  /** Which squares are needed around the eye; makes up to `budget` milliseconds of new ones and returns those that can be seen. */
  plan(frame, see, tier, budget) {
    const [ex, ey, ez] = frame.eye, list = [], r = Math.ceil(see / TILE) + 1, cx = Math.floor(ex / TILE), cy = Math.floor(ey / TILE), t0 = performance.now(), todo = []; this.stamp = (this.stamp ?? 0) + 1;
    for (let ty = cy - r; ty <= cy + r; ty++) for (let tx = cx - r; tx <= cx + r; tx++) {
      const x = (tx + .5) * TILE - ex, y = (ty + .5) * TILE - ey, dist = Math.max(0, Math.hypot(x, y) - TILE * .7); if (dist > see) continue; const key = tileKey(tx, ty); let t = this.tiles.get(key); if (!t) this.tiles.set(key, t = { tx, ty, mesh: [null, null, null, null, null], x: (tx + .5) * TILE, y: (ty + .5) * TILE, road: !!this.ground.near((tx + .5) * TILE, (ty + .5) * TILE) }); t.stamp = this.stamp; t.dist = dist;
      let want = dist < 26 + tier * 6 && t.road && tier > 0 ? 0 : dist < 52 + tier * 14 ? 1 : dist < 110 + tier * 20 ? 2 : dist < 210 ? 3 : 4; if (tier === 0 && want < 2 && dist > 34) want = 2; if (!t.mesh[want]) todo.push([dist, t, want]); let have = -1; for (let k = 0; k < 5; k++) if (t.mesh[k] && (have < 0 || Math.abs(k - want) < Math.abs(have - want))) have = k; if (have < 0) continue; const m = t.mesh[have], z = (m.lo + m.hi) / 2 - ez; t.use = m; if (frame.sees(x, y, z, TILE * .72 + (m.hi - m.lo) / 2)) list.push(t);
    }
    todo.sort((a, b) => a[0] - b[0]); let made = 0; for (const [, t, want] of todo) { if (made && performance.now() - t0 > budget) break; t.mesh[want] = this.make(t.tx, t.ty, want); made++; } this.left = todo.length - made; if (this.tiles.size > 900) for (const [k, t] of this.tiles) if (t.stamp < this.stamp - 240) { this.drop(t); this.tiles.delete(k); } list.sort((a, b) => a.dist - b.dist); return list;
  }
  setup(at, open_) { const gl = this.gfx.gl; if (at.uOpen) gl.uniform1f(at.uOpen, open_); if (at.uGlow) gl.uniform1f(at.uGlow, this.land.glow ?? 0); }
  draw(frame, tiles, open_ = 1) {
    const g = this.gfx, gl = g.gl, L = this.land, P = this.pictures, e = frame.eye; g.bind('uNoise', P.noise); g.bind('uGroundTex', P.ground); g.state(1);
    const a = g.use(this.pGround); this.setup(a, open_); gl.uniform4fv(a.uLayer, L.layers.map((k) => Math.max(0, P.slots.indexOf(k)))); gl.uniform4fv(a.uMetres, L.tiles); gl.uniform3fv(a.uTint, L.tints.flat()); gl.uniform1f(a.uEmber, L.embers ? 1 : 0); gl.uniform4fv(a.uFar, L.far ?? NOTHING); gl.uniform2f(a.uFarAt, (this.small ?? 40) * .55, (this.small ?? 40) * 1.02); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 2);
    for (const t of tiles) { const m = t.use, n = SIZES[m.level]; gl.uniform4f(a.uTile, t.tx * TILE - e[0], t.ty * TILE - e[1], TILE / n, n); gl.uniform2f(a.uCorner, t.tx * TILE, t.ty * TILE); gl.bindVertexArray(m.vao); g.draw(0, this.index[m.level].n); } gl.disable(gl.POLYGON_OFFSET_FILL);
  }
  /** Where there is water, the roads leave their depth behind: many of them lie above it. */
  drawRoads(frame, see, open_ = 1, mirror = null) {
    const g = this.gfx, gl = g.gl, R = this.land.road, e = frame.eye, b = g.use(this.pRoad); g.bind('uNoise', this.pictures.noise); g.bind('uGroundTex', this.pictures.ground); g.bind('uTex', this.pictures.road); g.state(1, 'mix', this.land.water !== undefined); this.setup(b, open_); gl.uniform4f(b.uRoad, Math.max(0, this.pictures.slots.indexOf(R.layer)), R.tile, R.crack, this.ground.world.roads === 0 && !this.land.city ? 0 : R.lines); gl.uniform4f(b.uRoad2, R.edge, R.ruts ?? (R.dirt > .5 ? .7 : 0), R.street ?? 0, 0); gl.uniform3fv(b.uRoadTint, R.tint); if (b.uMirror) { gl.uniform4f(b.uMirror, mirror?.w ?? 1, mirror?.h ?? 1, mirror ? 1 : 0, frame.fov); if (!mirror) g.bind('uBack', this.pictures.noise); }
    for (const p of this.bands) { const x = p.at[0] - e[0], y = p.at[1] - e[1], z = p.at[2] - e[2]; if (Math.hypot(x, y) > see + p.r || !frame.sees(x, y, z, p.r)) continue; gl.uniform3f(b.uAt, x, y, z); gl.bindVertexArray(p.vao); g.draw(0, p.n); }
    if (this.land.water !== undefined) { const w = g.use(this.pWater); g.state(0, 'mix', false); gl.uniform4f(w.uAt, 0, 0, this.land.water, this.ground.shore ? 1500 : see * 1.2); const sh = this.ground.shore ? this.ground.waterline(e[1]) : [0, 0, 0]; gl.uniform4f(w.uShore, sh[0], sh[1], sh[2], this.ground.shore ? 1 : 0); gl.uniform4fv(w.uWake, this.wake ?? CALM); gl.bindVertexArray(this.flat); g.draw(0, 6); } g.state(1);
  }
}
