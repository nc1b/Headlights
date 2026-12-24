// What all surfaces share: the eye, the light of the sky and the lamps. The numbers come in the order of src/gl/frame.js.
#define LAMPS 6
typedef struct { float x, y, z, ir2, fx, fy, fz, rx, ry, rz, ux, uy, uz, high, r, g, b, reach; int bulb, own; } Lamp;
static struct {
  float eye[3], time, sky[3], exposure, earth[3], wet, sun[3], sunMode, sunCol[3], snow, fogCol[3], fog, fogSun[3], low, air, mist, wind, see, water;
  float R[3], D[3], U[3], th, tv, near; // right, ahead, up; half the picture as tangents
  int n, pair; Lamp l[LAMPS], both; // pair: the first of the two headlights of our car; both: the two as one, for whatever is farther away
} F;
#define FAR_LAMPS 14.f
static int W, H, X0, X1, ST; // how wide the whole picture is; how many rows are ours; the columns that are ours; pixels from one row to the next
static u8 *WB; // how much a wet place mirrors: up to 178 a film of water, 255 a puddle; only where FB carries the mark (its highest bit)
static float FINER = 1, FINE1 = 1, FINE2 = 1; // how many points of the fine picture lie side by side in one that is drawn, 1 / that, 1 / that squared: pictures and lines are chosen for the fine one (native/fine.h)
static u32 *MB; static u32 WHO; // how a point has moved, if not like the rest of the world (native/fine.h); only where FB carries that mark (bit 30). The highest 8 bits: which of the things that move by themselves it belongs to; or 255: it came from so far away, 2 x 12 bits, in eighths of a point of the fine picture
static u32 *FB; static float *ZB; // [y * ST + x - X0]; depth is 1 / distance, 0 = nothing there
static float KX, KY, CX, CY, IKX, IKY;
static const f4 RAMP = { 0, 1, 2, 3 };
static const i4 RAMPI = { 0, 1, 2, 3 };

static void readFrame(const float *d) {
  memcpy(F.eye, d + 32, 16); memcpy(F.sky, d + 36, 16); memcpy(F.earth, d + 40, 16); memcpy(F.sun, d + 44, 16); memcpy(F.sunCol, d + 48, 16); memcpy(F.fogCol, d + 52, 16); memcpy(F.fogSun, d + 56, 16); memcpy(&F.air, d + 60, 16);
  F.n = (int)d[160]; if (F.n > LAMPS) F.n = LAMPS; F.water = d[162]; const float *e = d + 164; memcpy(F.R, e, 12); memcpy(F.D, e + 3, 12); memcpy(F.U, e + 6, 12); F.th = e[9]; F.tv = e[10]; F.near = e[11];
  for (int i = 0; i < F.n; i++) { Lamp *l = &F.l[i]; const float *p = d + 64 + i * 4, *f = d + 88 + i * 4, *r = d + 112 + i * 4, *c = d + 136 + i * 4; l->x = p[0]; l->y = p[1]; l->z = p[2]; l->ir2 = p[3]; l->fx = f[0]; l->fy = f[1]; l->fz = f[2]; l->bulb = f[3] > .5f; l->rx = r[0]; l->ry = r[1]; l->rz = r[2]; l->high = r[3]; l->r = c[0]; l->g = c[1]; l->b = c[2]; l->own = c[3] > .5f; l->ux = l->ry * l->fz - l->rz * l->fy; l->uy = l->rz * l->fx - l->rx * l->fz; l->uz = l->rx * l->fy - l->ry * l->fx; l->reach = p[3] > 0 ? 1.f / root1(p[3]) : 1e6f; }
  F.pair = -1; for (int i = 0; i + 1 < F.n; i++) { const Lamp *a = &F.l[i], *b = &F.l[i + 1]; if (!a->own || !b->own || a->bulb || b->bulb || a->high != b->high || abs1(a->fx - b->fx) + abs1(a->fy - b->fy) + abs1(a->fz - b->fz) > .01f) continue; F.pair = i; F.both = *a; F.both.x = (a->x + b->x) * .5f; F.both.y = (a->y + b->y) * .5f; F.both.z = (a->z + b->z) * .5f; F.both.r += b->r; F.both.g += b->g; F.both.b += b->b; break; }
}
static void aim(int w, int h) { W = w; H = h; KX = w * .5f / F.th; KY = h * .5f / F.tv; CX = w * .5f; CY = h * .5f; IKX = 1.f / KX; IKY = 1.f / KY; }

/** How bright a car lamp is in a direction: sideways and upwards, as tangents. */
INL f4 beam4(f4 ax, f4 ay, float high) {
  f4 x2 = ax * ax, cut = smooth4(.045f, -.02f, ay - vmax(ax, S(0)) * .10f), a = ay + .030f, b = ay + .075f, c = ay + .17f;
  f4 low = (6.5f * bell(x2 * 9.f + a * a * 560.f) + 1.5f * bell(x2 * 3.2f + b * b * 90.f) + .42f * bell(x2 * 1.2f + c * c * 14.f)) * (cut * .97f + .03f), y2 = ay * ay;
  return low + (11.f * bell(x2 * 26.f + y2 * 190.f) + 1.1f * bell(x2 * 3.f + y2 * 16.f)) * high;
}
/** Strength of a lamp at a place (relative to the eye), and the way to it. */
INL f4 lampAt(const Lamp *l, f4 X, f4 Y, f4 Z, f4 *Lx, f4 *Ly, f4 *Lz) {
  f4 dx = l->x - X, dy = l->y - Y, dz = l->z - Z, r2 = dx * dx + dy * dy + dz * dz, f = vmax(1.f - r2 * l->ir2, S(0)), k = 1.f / root(r2 + 1e-6f); *Lx = dx *= k; *Ly = dy *= k; *Lz = dz *= k; if (!any(f > 0.f)) return S(0); f *= f;
  if (l->bulb) return f / (r2 + .35f); f4 z = -(dx * l->fx + dy * l->fy + dz * l->fz); i4 m = z > .12f; if (!any(m)) return S(0); f4 iz = -1.f / vmax(z, S(.12f)); return sel(m, f / (r2 + 14.f) * beam4((dx * l->rx + dy * l->ry + dz * l->rz) * iz, (dx * l->ux + dy * l->uy + dz * l->uz) * iz, l->high), S(0));
}
/** Which lamps can reach a ball at all? */
static int reach(float x, float y, float z, float r, const Lamp **list, int merge) { int n = 0; for (int i = 0; i < F.n; i++) { const Lamp *l = &F.l[i]; if (merge && F.pair >= 0) { if (i == F.pair) l = &F.both; else if (i == F.pair + 1) continue; } float dx = x - l->x, dy = y - l->y, dz = z - l->z, d = root1(dx * dx + dy * dy + dz * dz); if (d - r > l->reach) continue; if (!l->bulb && dx * l->fx + dy * l->fy + dz * l->fz < -r) continue; list[n++] = l; } return n; }

/** Offsets that hide the edges of pixels: looks smooth and costs next to nothing. The same irregular grain as in the film below, because the eye finds every regular grid at once. dithX: the column that is being worked on. */
static float GRAIN[64][68]; static int dithX, grainAt; /* another place in the grain for every picture: added up it is as smooth as mixing would be */
INL f4 dith(int y) { return *(const f4u *)(GRAIN[(y + grainAt * 23) & 63] + ((dithX + grainAt * 41) & 63)); }
INL f4 dith2(int y) { return *(const f4u *)(GRAIN[(y + 37 + grainAt * 11) & 63] + ((dithX + 20 + grainAt * 29) & 63)); }

typedef struct { f4 r, g, b, a; } C4;
/** Light is kept in 3 x 10 bits, as its root: dark places need the finer steps. */
INL i4 pack(f4 r, f4 g, f4 b) { r = root(vmin(vmax(r, S(0)) * .125f, S(1))) * 1023.f; g = root(vmin(vmax(g, S(0)) * .125f, S(1))) * 1023.f; b = root(vmin(vmax(b, S(0)) * .125f, S(1))) * 1023.f; return ri(r) | (ri(g) << 10) | (ri(b) << 20); }
INL C4 unpack(i4 c) { const float k = 2.8284271f / 1023.f; f4 r = CV(c & 1023) * k, g = CV((c >> 10) & 1023) * k, b = CV((c >> 20) & 1023) * k; return (C4){ r * r, g * g, b * b, S(1) }; }
/** Share of the sky's light on a surface that looks up so far: from the sides much less comes in the wood than from above. */
INL f4 dome(f4 nz) { f4 h = vmax(nz * .5f + .5f, S(0)); return h * root(h); }
INL float dome1(float nz) { float h = fmax1(nz * .5f + .5f, 0); return h * root1(h); }
// ---- the film (src/core/film.js): a cube of colours, looked up at the fourth root of the light. Between its points we jump to and fro at random, which costs nothing
static u32 *cube; static int cubeN; static float cubeK, CF[6];
static void grainInit(void) { static float w[64][64], q[64][64], v[4096]; static u16 at[4096]; u32 r = 7; for (int i = 0; i < 4096; i++) { r = r * 1664525u + 1013904223u; w[i >> 6][i & 63] = (r >> 8) / 16777216.f; } for (int k = 0; k < 6; k++) { for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) { float s = -w[y][x]; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) s += w[(y + j) & 63][(x + i) & 63]; q[y][x] = w[y][x] + (w[y][x] - s * .125f) * .35f; } for (int i = 0; i < 4096; i++) { v[i] = q[i >> 6][i & 63]; at[i] = i; } for (int gap = 2048; gap; gap >>= 1) for (int i = gap; i < 4096; i++) { u16 a = at[i]; int j = i; while (j >= gap && v[at[j - gap]] > v[a]) { at[j] = at[j - gap]; j -= gap; } at[j] = a; } for (int i = 0; i < 4096; i++) w[at[i] >> 6][at[i] & 63] = i / 4096.f; } for (int y = 0; y < 64; y++) for (int x = 0; x < 68; x++) GRAIN[y][x] = w[y][x & 63] - .5f; }
/** How grey becomes bright on the film, 0..255; s: root of light times exposure. */
INL f4 greys(f4 s) { s = vmin(s, S(2.56f)); return 255.f * s * (CF[0] + s * (CF[1] + s * CF[2])) / (1.f + s * (CF[3] + s * (CF[4] + s * CF[5]))); }
/** r, g, b: roots of light times exposure; d: grain, +-.5. The cube holds only what colours add to the greys, so jumping between its points can't be seen. */
INL i4 develop(f4 r, f4 g, f4 b, f4 d) {
  const f4 o = S(0), n = S(cubeN - 1), k = S(cubeK), e = S(1.f / .9f), w = d - 64.f; i4 i = ri(vmin(vmax(root(r) * k + d, o), n)), j = ri(vmin(vmax(root(g) * k + d, o), n)), h = ri(vmin(vmax(root(b) * k + d, o), n)), q = (h * cubeN + j) * cubeN + i, v = { (int)cube[q[0]], (int)cube[q[1]], (int)cube[q[2]], (int)cube[q[3]] };
  const f4 top = S(255); i4 R = ri(vmin(vmax(greys(r) + CV(v & 255) * e + w, o), top)), G_ = ri(vmin(vmax(greys(g) + CV((v >> 8) & 255) * e + w, o), top)), B = ri(vmin(vmax(greys(b) + CV((v >> 16) & 255) * e + w, o), top)); return R | (G_ << 8) | (B << 16) | (i4)I((int)0xff000000);
}
/** One colour as light -> 0..1 on the screen. */
static void show3(const float *c, float *o) { if (!cube) { o[0] = o[1] = o[2] = 0; return; } i4 q = develop(S(root1(fmax1(c[0], 0) * F.exposure)), S(root1(fmax1(c[1], 0) * F.exposure)), S(root1(fmax1(c[2], 0) * F.exposure)), S(0)); for (int k = 0; k < 3; k++) o[k] = (q[0] >> (k * 8) & 255) * (1.f / 255.f); }
INL f4 fogOf(f4 len, f4 Pz) { f4 d = len * F.fog; if (F.low > .0001f) { float k = F.low, h0 = fmax1(F.eye[2] - F.water, -4.f) * k, e = exp1(-h0); f4 dh = Pz * k, s = sel(abs4(dh) < .001f, S(e), e * (1.f - exp4(-dh)) / sel(abs4(dh) < .001f, S(1), dh)); d *= vmin(s, S(4)); } return d; }
INL f4 glowOf(f4 m) { m = vmax(m, S(0)); f4 m2 = m * m, m4 = m2 * m2, m8 = m4 * m4, m16 = m8 * m8; return m2 * m * .35f + m16 * m16 * m8 * .65f; }
