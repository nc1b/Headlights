// What all shaders share: the eye, the light of sky and lamps, shadows, fog. The uniform block has the same order in src/gl/frame.js.
// Everything is drawn relative to the eye ("rel" = place in the world minus the eye), so that nothing trembles far away from the middle of the world.
export const LAMPS = 6;
export const FRAME = `
layout(std140) uniform Frame {
  mat4 uVP; mat4 uShadowVP;
  vec4 uEye;      // place of the eye; w = seconds
  vec4 uSky;      // light from above; w = exposure
  vec4 uEarth;    // light from below; w = wetness of the ground 0..1
  vec4 uSunDir;   // towards the sun or moon; w = whose shadows there are: 0 nobody's, 1 the sun's, 2 those of our lamps
  vec4 uSunCol;   // w = snow lying on things 0..1
  vec4 uFogCol;   // w = density
  vec4 uFogSun;   // glow around the sun or moon; w = how much denser the fog is near the ground
  vec4 uMist;     // light of lamps in the fog; height of ground mist; wind; how far things are drawn
  vec4 uLampPos[${LAMPS}];   // relative to the eye; w = 1 / reach^2
  vec4 uLampFwd[${LAMPS}];   // w = 0 car lamp, 1 bulb that shines all round
  vec4 uLampRight[${LAMPS}]; // w = high beam 0..1
  vec4 uLampCol[${LAMPS}];   // w = 1 if it casts the shadows
  vec4 uCount;    // number of lamps; quality 0..3; height of the water; 1 = a picture for the paint to mirror
};
`;
/** Bent metal: up to eight blows, each pushes in what lies around it (place and radius; direction and depth), and crumples it. As dented() in native/cars.h. */
export const BENT = `uniform vec4 uDentP[8]; uniform vec4 uDentN[8];
void bend(int count, inout vec3 p, inout vec3 n) { vec3 q = p; for (int i = 0; i < count; i++) { vec3 d = q - uDentP[i].xyz; float r = uDentP[i].w, t = 1. - dot(d, d) / (r * r); if (t <= 0.) continue; vec3 N = uDentN[i].xyz; float deep = uDentN[i].w, f = sin(q.x * 37. + q.z * 29.) * sin(q.y * 41. - q.z * 23.); p += N * (deep * t * t * (1. + .30 * f)); n += d * (4. * deep * t / (r * r)) * dot(N, n) + vec3(sin(q.y * 53. + q.z * 31.), sin(q.z * 47. + q.x * 33.), sin(q.x * 43. + q.y * 37.)) * .42 * t * min(1., deep * 6.); } n = normalize(n); }
`;
export const LIGHT = FRAME + `
uniform sampler2DShadow uShadowMap; uniform sampler3D uFilm;
float sat(float x) { return clamp(x, 0., 1.); }
// share of the sky's light on a surface that looks up so far: in the wood much less comes from the sides than from above
float dome(float z) { float h = max(z * .5 + .5, 0.); return h * sqrt(h); }
vec3 toLinear(vec3 c) { return c * (c * (c * .305306011 + .682171111) + .012522878); }
// how bright a car lamp is in a direction; a = sideways and upwards, as tangents. Low beam: cut off above the horizon, a little higher on the right
float beam(vec2 a, float high) {
  float cut = smoothstep(.045, -.02, a.y - max(a.x, 0.) * .10);
  float low = (6.5 * exp(-(a.x * a.x * 9. + (a.y + .030) * (a.y + .030) * 560.)) + 1.5 * exp(-(a.x * a.x * 3.2 + (a.y + .075) * (a.y + .075) * 90.)) + .42 * exp(-(a.x * a.x * 1.2 + (a.y + .17) * (a.y + .17) * 14.))) * (cut * .97 + .03);
  float far_ = 11. * exp(-(a.x * a.x * 26. + a.y * a.y * 190.)) + 1.1 * exp(-(a.x * a.x * 3. + a.y * a.y * 16.));
  return low + far_ * high;
}
// light of lamp i at P (relative to the eye); L = way to the lamp
vec3 lampAt(int i, vec3 P, out vec3 L) {
  vec3 d = uLampPos[i].xyz - P; float r2 = dot(d, d); L = d * inversesqrt(r2 + 1e-6); float f = sat(1. - r2 * uLampPos[i].w); if (f <= 0.) return vec3(0.); f *= f; if (uLampFwd[i].w > .5) return uLampCol[i].rgb * f / (r2 + .35); f /= r2 + 14.; // softer up close than a point would be
  vec3 fw = uLampFwd[i].xyz, ri = uLampRight[i].xyz; float z = -dot(L, fw); if (z < .12) return vec3(0.); vec2 a = vec2(-dot(L, ri), -dot(L, cross(ri, fw))) / z; return uLampCol[i].rgb * f * beam(a, uLampRight[i].w);
}
float shadowAt(vec3 P) { // one look; the card itself mixes four neighbours
  vec4 q = uShadowVP * vec4(P, 1.); if (q.w <= 0.) return 1.; vec3 p = q.xyz / q.w * .5 + .5; if (p.x <= 0. || p.y <= 0. || p.x >= 1. || p.y >= 1. || p.z >= 1.) return 1.; return textureLod(uShadowMap, vec3(p.xy, p.z), 0.);
}
#ifdef SOFT
float shadowSoft(vec3 P) { vec4 q = uShadowVP * vec4(P, 1.); if (q.w <= 0.) return 1.; vec3 p = q.xyz / q.w * .5 + .5; if (p.x <= 0. || p.y <= 0. || p.x >= 1. || p.y >= 1. || p.z >= 1.) return 1.; vec2 e = .8 / vec2(textureSize(uShadowMap, 0)); return .25 * (textureLod(uShadowMap, vec3(p.xy + e * vec2(-1., -.4), p.z), 0.) + textureLod(uShadowMap, vec3(p.xy + e * vec2(.4, -1.), p.z), 0.) + textureLod(uShadowMap, vec3(p.xy + e * vec2(1., .4), p.z), 0.) + textureLod(uShadowMap, vec3(p.xy + e * vec2(-.4, 1.), p.z), 0.)); }
#else
#define shadowSoft shadowAt
#endif
// ---- fog: what gets through, and what it adds
float thick(vec3 P) { // how much fog lies between the eye and P: thinner higher up
  float len = length(P), k = uFogSun.w, h0 = max(uEye.z - uCount.z, -4.) * k, dh = P.z * k; float e = exp(-h0); float s = abs(dh) < .001 ? e : e * (1. - exp(-dh)) / dh; return len * uFogCol.w * mix(1., min(s, 4.), step(.0001, k));
}
vec3 glow(vec3 dir) { float m = max(dot(dir, uSunDir.xyz), 0.); return uFogCol.rgb + uFogSun.rgb * (m * m * m * .35 + pow(m, 40.) * .65); }
// light of our own lamps, scattered by the fog between the eye and P: a few steps along the ray
vec3 airlight(vec3 P) {
  vec3 sum = vec3(0.); if (uMist.x <= 0.) return sum; float len = length(P); vec3 dir = P / max(len, .001); int n = int(uCount.x);
  for (int i = 0; i < n; i++) {
    if (uLampCol[i].w < .5 && i > 1) continue; vec3 o = uLampPos[i].xyz; float b = dot(o, dir), d2 = max(dot(o, o) - b * b, 0.) + 7., d = sqrt(d2), far_ = min(len, b + 34.); if (far_ <= 0.) continue;
    // the integral of 1 / (distance^2 + 7) along the ray, times how the beam looks at the places that count
    float a0 = atan(-b / d), a1 = atan((far_ - b) / d); float all = (a1 - a0) / d; if (uLampFwd[i].w > .5) { sum += uLampCol[i].rgb * all * .25; continue; }
    float w = 0.; vec3 fw = uLampFwd[i].xyz, ri = uLampRight[i].xyz, up = cross(ri, fw);
    for (int k = 0; k < AIRSTEPS; k++) { float t = b + d * tan(mix(a0, a1, (float(k) + .5) / float(AIRSTEPS))); vec3 q = dir * t - o; float z = dot(q, fw); if (z > .02) { vec2 a = vec2(dot(q, ri), dot(q, up)) / z; w += min(beam(a, uLampRight[i].w), 3.); } }
    sum += uLampCol[i].rgb * all * w / float(AIRSTEPS);
  }
  return sum * uMist.x;
}
#ifdef AIRPIX
#define AIR_PIXEL(p) airlight(p)
#define AIR_CORNER(p) vec3(0.)
#else
#define AIR_PIXEL(p) vec3(0.)
#define AIR_CORNER(p) airlight(p)
#endif
vec3 shine(vec3 c) { // from light to what a screen shows: the film (src/core/film.js), a cube of colours looked up at the fourth root. What the paint mirrors stays light: its root / 8
  if (uCount.w > .5) return sqrt(clamp(c * .125, 0., 1.)); return texture(uFilm, sqrt(sqrt(max(c * uSky.w, 0.))) * (31. / 32. / 1.6) + .5 / 32.).rgb;
}
vec3 oct(vec2 e) { vec3 v = vec3(e, 1. - abs(e.x) - abs(e.y)); if (v.z < 0.) v.xy = (1. - abs(v.yx)) * vec2(v.x >= 0. ? 1. : -1., v.y >= 0. ? 1. : -1.); return normalize(v); }
`;
