// From many coarse pictures to a fine one. The world is drawn with few points, and every picture is shifted by another part of a point. Here they are added up in the full size of the window:
// the last fine picture is moved to where everything is now, what can no longer be true is taken back, and the new points go in where they belong. (Graphics cards call this temporal super-resolution.)
typedef u8 b16 __attribute__((vector_size(16)));
#ifdef __wasm_simd128__
INL b16 loB(b16 a, b16 b) { return (b16)wasm_u8x16_min((v128_t)a, (v128_t)b); }
INL b16 hiB(b16 a, b16 b) { return (b16)wasm_u8x16_max((v128_t)a, (v128_t)b); }
INL b16 midB(b16 a, b16 b) { return (b16)wasm_u8x16_avgr((v128_t)a, (v128_t)b); }
INL b16 plusB(b16 a, b16 b) { return (b16)wasm_u8x16_add_sat((v128_t)a, (v128_t)b); }
INL b16 lessB(b16 a, b16 b) { return (b16)wasm_u8x16_sub_sat((v128_t)a, (v128_t)b); }
INL h8 lowB(b16 a) { return (h8)wasm_u16x8_extend_low_u8x16((v128_t)a); }
INL h8 highB(b16 a) { return (h8)wasm_u16x8_extend_high_u8x16((v128_t)a); }
INL b16 packB(h8 a, h8 b) { return (b16)wasm_u8x16_narrow_i16x8((v128_t)a, (v128_t)b); }
INL h8 partB(h8 a, h8 b) { return (h8)wasm_i16x8_q15mulr_sat((v128_t)a, (v128_t)b); }
INL int bitsB(b16 a) { return wasm_i8x16_bitmask((v128_t)(a != 0)); }
#elif defined(__SSE4_1__) /* the test program */
#include <smmintrin.h>
INL b16 loB(b16 a, b16 b) { return (b16)_mm_min_epu8((__m128i)a, (__m128i)b); }
INL b16 hiB(b16 a, b16 b) { return (b16)_mm_max_epu8((__m128i)a, (__m128i)b); }
INL b16 midB(b16 a, b16 b) { return (b16)_mm_avg_epu8((__m128i)a, (__m128i)b); }
INL b16 plusB(b16 a, b16 b) { return (b16)_mm_adds_epu8((__m128i)a, (__m128i)b); }
INL b16 lessB(b16 a, b16 b) { return (b16)_mm_subs_epu8((__m128i)a, (__m128i)b); }
INL h8 lowB(b16 a) { return (h8)_mm_cvtepu8_epi16((__m128i)a); }
INL h8 highB(b16 a) { return (h8)_mm_unpackhi_epi8((__m128i)a, _mm_setzero_si128()); }
INL b16 packB(h8 a, h8 b) { return (b16)_mm_packus_epi16((__m128i)a, (__m128i)b); }
INL h8 partB(h8 a, h8 b) { return (h8)_mm_mulhrs_epi16((__m128i)a, (__m128i)b); }
INL int bitsB(b16 a) { return _mm_movemask_epi8((__m128i)(a != 0)); }
#else
INL b16 loB(b16 a, b16 b) { b16 m = (b16)(a < b); return (a & m) | (b & ~m); }
INL b16 hiB(b16 a, b16 b) { b16 m = (b16)(a > b); return (a & m) | (b & ~m); }
INL b16 midB(b16 a, b16 b) { return (a | b) - ((a ^ b) >> 1); }
INL b16 plusB(b16 a, b16 b) { b16 s = a + b; return s | (b16)(s < a); }
INL b16 lessB(b16 a, b16 b) { b16 s = a - b; return s & (b16)(a > b); }
INL h8 lowB(b16 a) { h8 o; for (int i = 0; i < 8; i++) o[i] = a[i]; return o; }
INL h8 highB(b16 a) { h8 o; for (int i = 0; i < 8; i++) o[i] = a[i + 8]; return o; }
INL b16 packB(h8 a, h8 b) { b16 o; for (int i = 0; i < 8; i++) { o[i] = a[i] < 0 ? 0 : a[i] > 255 ? 255 : a[i]; o[i + 8] = b[i] < 0 ? 0 : b[i] > 255 ? 255 : b[i]; } return o; }
INL h8 partB(h8 a, h8 b) { h8 o; for (int i = 0; i < 8; i++) o[i] = (s16)((a[i] * b[i] + 0x4000) >> 15); return o; }
INL int bitsB(b16 a) { int o = 0; for (int i = 0; i < 16; i++) o |= (a[i] != 0) << i; return o; }
#endif
INL b16 ldb(const u32 *p) { return (b16)ldi(p); }

enum { RIM = 64, LOOKS = 8, MOVERS = 200, WIDEST = 4112 };
#ifndef MOSTN
#define MOSTN 6.f /* so many points at most does a place remember; more, and changes of light would lag behind */
#endif
#ifndef LEASTN
#define LEASTN 2.f /* and so many where the picture rushes by: there every move costs a little sharpness */
#endif
#ifndef BESIDE
#define BESIDE .9f /* what lies beside a car moves along with it until the car is gone; then its colours must go quickly */
#endif
#ifndef RUSH
#define RUSH 1.f

#endif
#ifndef KEEN
#define KEEN .7f
#endif
#ifndef PEAK
#define PEAK .85f
#endif
#ifndef DOUBT
#define DOUBT 400.f
#endif
#ifndef SOFTN
#define SOFTN 2.f /* up to so many remembered points a new one goes in softly: in quick motion the coarse grid would be seen along every edge */
#endif
#ifndef HARDN
#define HARDN 5.f /* and from so many on as it is */
#endif
#ifndef SOFTW
#define SOFTW 2.5f
#endif
#ifndef SOFTK
#define SOFTK 1.f /* how many hard ones a soft one is worth afterwards */
#endif
typedef struct { float R[3], U[3], D[3], eye[3], th, tv, time; u32 n; } Look; // where one looked from
typedef struct { u32 *px; u32 room, n; int x0, x1, wide, high; } Past; // a fine picture, or our columns of it: which number it had, columns, size of the whole
typedef struct { float x[4], y[4], d[4]; } Way; // from a place in this picture to the same thing in an older one: what x, y, 1 and 1 / distance add to its place there
typedef struct { u32 key; float M[16], at[3], go[3]; int from; } Mover; // something that moves by itself: what it is, how it stands (seen from the eye), where in the world, how far it came since the last picture, which one it was there
static struct { int W, H, x0, x1, cut; u32 n; float jx, jy; } Fine; static int sharpen; // how much sharper it goes to the screen, 0 .. 127
static Look looks[LOOKS]; static const Look *lastLook; /* from where the last picture was seen, if there is one */ static Past own[2], rim[2][2]; static int ownAt; static u32 *shown, *edges; static u32 shownRoom, edgesRoom, rimRoom[2][2];
static float *ZP; static u32 zbRoom, zpRoom; static struct { int w, h, x0, st, nextW, nextH, nextX0, nextSt; float jx, jy, nextJx, nextJy; } Before; // how far everything was in the last coarse picture, and how that lay
static Mover movers[2][MOVERS]; static int moversN[2], moversAt; static u8 taken[MOVERS];
static h8 cubicX[33][2], cubicY[33][4], cubicL[33][4]; static int cubicOk;
static int fineAt[WIDEST], fineBy[WIDEST]; static float fineD[WIDEST], fineW[WIDEST];
static float rowZ[WIDEST], rowX[WIDEST], rowY[WIDEST]; static int rowI[WIDEST], rowB[WIDEST]; static u32 rowLo[WIDEST], rowHi[WIDEST];

static float halton(u32 i, u32 b) { float f = 1, r = 0; for (; i; i /= b) { f /= b; r += f * (i % b); } return r; }
static void cubicInit(void) { cubicOk = 1; for (int i = 0; i <= 32; i++) { const float f = i / 32.f, f2 = f * f, f3 = f2 * f, w[4] = { -KEEN * (f3 - 2.f * f2 + f), (2.f - KEEN) * f3 - (3.f - KEEN) * f2 + 1.f, -(2.f - KEEN) * f3 + (3.f - 2.f * KEEN) * f2 + KEEN * f, -KEEN * (f2 - f3) }; int q[4], s = 0, r[4], t = 0; for (int k = 0; k < 4; k++) { q[k] = (int)floor1(w[k] * 128.f + .5f); s += q[k]; r[k] = (int)floor1(w[k] * 16384.f + .5f); t += r[k]; } q[f < .5f ? 1 : 2] += 128 - s; r[f < .5f ? 1 : 2] += 16384 - t; for (int k = 0; k < 8; k++) { cubicX[i][0][k] = (s16)q[k >> 2]; cubicX[i][1][k] = (s16)q[2 + (k >> 2)]; { int c[4], v = 0; for (int e = 0; e < 4; e++) { c[e] = (int)floor1(w[e] * 64.f + .5f); v += c[e]; } c[f < .5f ? 1 : 2] += 64 - v; for (int e = 0; e < 4; e++) cubicL[i][e][k] = (s16)c[e]; } for (int j = 0; j < 4; j++) cubicY[i][j][k] = (s16)r[j]; } } }
/** A picture begins that will become a fine one. o: size of the fine picture, our columns of it, its number, 1 = nothing of the last one is to be kept. The numbers of the frame and the size of the coarse one are known already. */
static void fineBegin(const u32 *o) {
  Fine.W = (int)o[0]; Fine.H = (int)o[1]; Fine.x0 = (int)o[2]; Fine.x1 = (int)o[3]; Fine.n = o[4]; Fine.cut = (int)o[5]; Fine.jx = Fine.jy = 0; FINER = Fine.W ? fmax1((float)Fine.W / W, 1.f) : 1.f; FINE1 = 1.f / FINER; FINE2 = FINE1 * FINE1; if (!Fine.W) return; if (!cubicOk) cubicInit();
  const u32 k = Fine.n % 32 + 1; Fine.jx = halton(k, 2) - .5f; Fine.jy = halton(k, 3) - .5f; CX += Fine.jx; CY += Fine.jy; grainAt = (int)(Fine.n & 0xffff);
  Look *l = &looks[Fine.n % LOOKS]; memcpy(l->R, F.R, 12); memcpy(l->U, F.U, 12); memcpy(l->D, F.D, 12); memcpy(l->eye, F.eye, 12); l->th = F.th; l->tv = F.tv; l->time = F.time; l->n = Fine.n; { const Look *q = &looks[(Fine.n - 1) % LOOKS]; lastLook = q->n == Fine.n - 1 && q->n && Fine.cut != 1 ? q : 0; } moversAt ^= 1; moversN[moversAt] = 0; memset(taken, 0, sizeof taken);
}
/** Something is about to be drawn that may move by itself. Which one was it in the last picture? Returns its number here, or 0 if it stands still like the rest of the world. */
static int moved(u32 key, const float *M) {
  if (!Fine.W || moversN[moversAt] >= MOVERS) return 0; const int me = moversN[moversAt]++; Mover *m = &movers[moversAt][me]; const Mover *old = movers[moversAt ^ 1]; m->key = key; m->from = -1; memcpy(m->M, M, 64); float best = 9.f; for (int k = 0; k < 3; k++) { m->at[k] = M[12 + k] + F.eye[k]; m->go[k] = 0; }
  for (int j = 0; j < moversN[moversAt ^ 1]; j++) { const Mover *q = old + j; if (q->key != key || taken[j]) continue; const float x = q->at[0] + q->go[0] - m->at[0], y = q->at[1] + q->go[1] - m->at[1], z = q->at[2] + q->go[2] - m->at[2], d = x * x + y * y + z * z; if (d < best) { best = d; m->from = j; } }
  if (m->from < 0) return 0; const Mover *q = old + m->from; taken[m->from] = 1; float turn = 0, far_ = 0; for (int k = 0; k < 3; k++) { m->go[k] = m->at[k] - q->at[k]; far_ += abs1(m->go[k]); } for (int k = 0; k < 12; k++) turn += abs1(M[k] - q->M[k]); return far_ < 2e-3f && turn < 1e-3f ? 0 : me + 1;
}
/** l: this picture, p: the older one; Q: how the thing has turned since (rows of a 3 x 3 matrix), T: and moved. */
static void wayTo(Way *w, const Look *l, const Look *p, const float (*Q)[3], const float *T) {
  const float sx = 2.f * l->th / Fine.W, sy = 2.f * l->tv / Fine.H, kx = Fine.W * .5f / p->th, ky = Fine.H * .5f / p->tv; float a[3][4], b[3][4]; for (int k = 0; k < 3; k++) { a[k][0] = l->R[k] * sx; a[k][1] = -l->U[k] * sy; a[k][2] = l->D[k] - l->R[k] * l->th + l->U[k] * l->tv; }
  for (int k = 0; k < 3; k++) { for (int i = 0; i < 3; i++) b[k][i] = Q ? Q[k][0] * a[0][i] + Q[k][1] * a[1][i] + Q[k][2] * a[2][i] : a[k][i]; b[k][3] = T[k]; }
  for (int i = 0; i < 4; i++) { const float r = p->R[0] * b[0][i] + p->R[1] * b[1][i] + p->R[2] * b[2][i], u = p->U[0] * b[0][i] + p->U[1] * b[1][i] + p->U[2] * b[2][i], d = p->D[0] * b[0][i] + p->D[1] * b[1][i] + p->D[2] * b[2][i]; w->d[i] = d; w->x[i] = d * Fine.W * .5f + r * kx; w->y[i] = d * Fine.H * .5f - u * ky; }
}
/** What stands still moves only because the eye does. */
static void wayStill(Way *w, const Look *l, const Look *p) { const float T[3] = { l->eye[0] - p->eye[0], l->eye[1] - p->eye[1], l->eye[2] - p->eye[2] }; wayTo(w, l, p, 0, T); }
static void wayMoving(Way *w, const Look *l, const Look *p, const Mover *m) {
  const Mover *o = &movers[moversAt ^ 1][m->from]; float Q[3][3], T[3], s[3]; for (int c = 0; c < 3; c++) { const float *v = m->M + c * 4; s[c] = 1.f / fmax1(v[0] * v[0] + v[1] * v[1] + v[2] * v[2], 1e-12f); } for (int r = 0; r < 3; r++) for (int c = 0; c < 3; c++) Q[r][c] = o->M[r] * m->M[c] * s[0] + o->M[4 + r] * m->M[4 + c] * s[1] + o->M[8 + r] * m->M[8 + c] * s[2];
  for (int r = 0; r < 3; r++) T[r] = o->M[12 + r] - (Q[r][0] * m->M[12] + Q[r][1] * m->M[13] + Q[r][2] * m->M[14]); wayTo(w, l, p, Q, T);
}
/** One line of the coarse picture: how near each point is (at its edges: the nearest thing beside it, so that edges move with what is in front), how that changes, whose it is, and between which colours everything around it lies. */
static void rowsOf(int j) {
  static float z3[3][WIDEST + 16]; static u32 c3[3][WIDEST + 16], m3[3][WIDEST + 16]; static float vz[WIDEST + 16]; static int vi[WIDEST + 16]; static u32 vl[WIDEST + 16], vh[WIDEST + 16]; const f4 none = S(0);
  for (int k = 0; k < 3; k++) { const int q = imin(imax(j + k - 1, 0), H - 1); float *z = z3[k] + 4; u32 *c = c3[k] + 4, *m = m3[k] + 4; const float *zs = ZB + q * ST; for (int x = 0; x < ST; x += 4) { const f4 v = ld(zs + x); st(z + x, sel(v < 1e8f, v, none)); } memcpy(c, FB + q * ST, ST * 4); memcpy(m, MB + q * ST, ST * 4); z[-1] = z[0]; z[ST] = z[ST - 1]; c[-1] = c[0]; c[ST] = c[ST - 1]; m[-1] = m[0]; m[ST] = m[ST - 1]; }
  const float *A = z3[0] + 4, *B = z3[1] + 4, *C = z3[2] + 4; const u32 *a = c3[0] + 4, *b = c3[1] + 4, *c = c3[2] + 4, *ma = m3[0] + 4, *mb = m3[1] + 4, *mc = m3[2] + 4; float *Vz = vz + 4; int *Vi = vi + 4; u32 *Vl = vl + 4, *Vh = vh + 4;
  for (int x = -4; x <= ST; x += 4) { const f4 za = ld(A + x), zb = ld(B + x), zc_ = ld(C + x); f4 z = zb; i4 i = ldi(mb + x); i4 m = za > z; z = sel(m, za, z); i = seli(m, ldi(ma + x), i); m = zc_ > z; z = sel(m, zc_, z); i = seli(m, ldi(mc + x), i); st(Vz + x, z); sti(Vi + x, i); const b16 p = ldb(a + x), q = ldb(b + x), r = ldb(c + x); sti(Vl + x, (i4)loB(loB(p, q), r)); sti(Vh + x, (i4)hiB(hiB(p, q), r)); }
  for (int x = 0; x < ST; x += 4) {
    const f4 z = ld(B + x), l = ld(Vz + x - 1), r = ld(Vz + x + 1), zl = ld(B + x - 1), zr = ld(B + x + 1), zu = ld(A + x), zd = ld(C + x), t = z * .07f; f4 n = ld(Vz + x); i4 i = ldi(Vi + x), m = l > n; n = sel(m, l, n); i = seli(m, ldi(Vi + x - 1), i); m = r > n; n = sel(m, r, n); i = seli(m, ldi(Vi + x + 1), i);
    const i4 rimmed = n > z * 1.09f, flat = ~rimmed & (abs4(zr - z) < t) & (abs4(z - zl) < t), even = ~rimmed & (abs4(zd - z) < t) & (abs4(z - zu) < t); st(rowZ + x, sel(rimmed, n, z)); sti(rowI + x, seli(rimmed, i, ldi(mb + x))); { const i4 id = (i4)((u4)i >> 24); sti(rowB + x, rimmed & (id > 0) & (id < 255)); /* beside something that moves by itself */ } st(rowX + x, sel(flat, (zr - zl) * .5f, none)); st(rowY + x, sel(even, (zd - zu) * .5f, none));
    sti(rowLo + x, (i4)loB(loB(ldb(Vl + x - 1), ldb(Vl + x)), ldb(Vl + x + 1))); sti(rowHi + x, (i4)hiB(hiB(ldb(Vh + x - 1), ldb(Vh + x)), ldb(Vh + x + 1)));
  }
}
/** Sixteen points around a place, weighed so that the picture stays as sharp as it was, however often it is moved. The colour lies in the lower half. */
INL h8 cubicAt(const u32 *p, int wide, int fx, int fy) {
  const h8 u = cubicX[fx][0], v = cubicX[fx][1], *w = cubicY[fy]; const b16 a = ldb(p), b = ldb(p + wide), c = ldb(p + wide * 2), d = ldb(p + wide * 3); const h8 s = partB(lowB(a) * u + highB(a) * v, w[0]) + partB(lowB(b) * u + highB(b) * v, w[1]) + partB(lowB(c) * u + highB(c) * v, w[2]) + partB(lowB(d) * u + highB(d) * v, w[3]); return ((s >> 1) + (__builtin_shufflevector(s, s, 4, 5, 6, 7, 4, 5, 6, 7) >> 1) + 16) >> 5; /* halves: beside very bright places the sum would not fit, and white would turn black */
}
/** The same where part of the sixteen is missing: the last column or row that there is stands in for them. */
static h8 cubicEdge(const Past *q, int stride, int ix, int iy, int fx, int fy) { u32 t[16]; for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) t[j * 4 + i] = q->px[imin(imax(iy - 1 + j, 0), q->high - 1) * stride + imin(imax(ix - 1 + i, q->x0), q->x1 - 1) - q->x0]; return cubicAt(t, 4, fx, fy); }
INL int strideOf(const Past *q) { return (q->x1 - q->x0 + 3) & ~3; }
static const Past *rimOf(int side, const Look **look) { const Past *best = 0; for (int k = 0; k < 2; k++) { const Past *q = &rim[side][k]; if (!q->n || q->n >= Fine.n || Fine.n - q->n > LOOKS - 2 || q->high != Fine.H || q->wide != Fine.W || (best && q->n < best->n)) continue; const Look *l = &looks[q->n % LOOKS]; if (l->n != q->n) continue; best = q; *look = l; } return best; }
static u32 eS[3][WIDEST]; static int eSof[3]; /* lines of the coarse picture, blended from left to right, and which ones */ static float eX[WIDEST], eY[WIDEST], eXd[WIDEST], eYd[WIDEST], eN[WIDEST]; static u32 eL[WIDEST], eH[WIDEST], eC[WIDEST]; // one line of the coarse picture, spread out to the width of the fine one
static float lineX[WIDEST], lineY[WIDEST], lineN[WIDEST]; static u32 lineH[WIDEST]; static int lineF[WIDEST]; static u8 lineK[WIDEST / 4 + 1]; // one line of the fine picture on its way
static float rowN[WIDEST], rowMx[WIDEST], rowMy[WIDEST], rowXx[WIDEST], rowXy[WIDEST], rowYx[WIDEST], rowYy[WIDEST]; static s16 speck[16][272]; static int specks; static Way ways[MOVERS + 1];
/** Where was it? For four points at X (of the fine picture), Y, so near (z = 1 / distance), of whose motion mw tells. */
INL void whence(f4 X, float Y, f4 z, i4 mw, float bx, float by, float bd, f4 *px, f4 *py, f4 *pd) {
  const Way *w = &ways[0]; if (!any(mw)) { const f4 d = bd + X * w->d[0] + z * w->d[3], q = 1.f / vmax(d, S(1e-4f)); *pd = d; *px = (bx + X * w->x[0] + z * w->x[3]) * q; *py = (by + X * w->y[0] + z * w->y[3]) * q; return; }
  const i4 id = (i4)((u4)mw >> 24); if (all(id == 255)) { *px = X + CV((mw << 20) >> 20) * .125f; *py = Y + CV((mw << 8) >> 20) * .125f; *pd = bd + X * w->d[0] + z * w->d[3]; return; }
  for (int k = 0; k < 4; k++) { const float x = X[k], q = z[k]; if (id[k] == 255) { (*px)[k] = x + ((mw[k] << 20) >> 20) * .125f; (*py)[k] = Y + ((mw[k] << 8) >> 20) * .125f; (*pd)[k] = bd + x * w->d[0] + q * w->d[3]; continue; } const Way *v = &ways[id[k] > 0 && id[k] <= moversN[moversAt] && movers[moversAt][id[k] - 1].from >= 0 ? id[k] : 0]; const float d = v->d[0] * x + v->d[1] * Y + v->d[2] + v->d[3] * q, e = 1.f / fmax1(d, 1e-4f); (*pd)[k] = d; (*px)[k] = (v->x[0] * x + v->x[1] * Y + v->x[2] + v->x[3] * q) * e; (*py)[k] = (v->y[0] * x + v->y[1] * Y + v->y[2] + v->y[3] * q) * e; }
}
/** Where did the points of a coarse line come from (so far, and how that changes to the right and downwards), and how much may be remembered of them? Little where the picture rushes by, nothing where something nearer stood a moment ago: that place has only just come into sight. */
static void rowKeeps(int j) {
  const Way *w = &ways[0]; const float kx = (float)Fine.W / W, ky = (float)Fine.H / H, Y = (j + .5f - Fine.jy) * ky, bx = w->x[1] * Y + w->x[2], by = w->y[1] * Y + w->y[2], bd = w->d[1] * Y + w->d[2], zx = (float)Before.w / Fine.W, zy = (float)Before.h / Fine.H, zjx = Before.jx - Before.x0, zjy = Before.jy; const int seen_ = ZP && Before.w && Before.st > 0; const f4 zst = S(Before.st), zh = S(Before.h), none = S(0), rush = S(RUSH * 1280.f / Fine.W);
  const float Yd = Y + ky, bx2 = w->x[1] * Yd + w->x[2], by2 = w->y[1] * Yd + w->y[2], bd2 = w->d[1] * Yd + w->d[2]; for (int x = 0; x < ST; x += 4) { const f4 X = (S(x + X0 + .5f - Fine.jx) + RAMP) * kx, z = ld(rowZ + x); const i4 mw = ldi(rowI + x); f4 px, py, pd, qx_, qy_, qd; whence(X, Y, z, mw, bx, by, bd, &px, &py, &pd); const f4 mx = px - X, my = py - Y; f4 n = sel(pd > .01f, vmin(vmax(MOSTN - (abs4(mx) + abs4(my)) * rush, S(LEASTN)), sel(ldi(rowB + x), S(BESIDE), S(1e3f))), none); st(rowMx + x, mx); st(rowMy + x, my);
    if (all((i4)((u4)mw >> 24) == 255)) { st(rowXx + x, none); st(rowXy + x, none); st(rowYx + x, none); st(rowYy + x, none); } else { whence(X + kx, Y, z + ld(rowX + x), mw, bx, by, bd, &qx_, &qy_, &qd); st(rowXx + x, qx_ - X - kx - mx); st(rowXy + x, qy_ - Y - my); whence(X, Yd, z + ld(rowY + x), mw, bx2, by2, bd2, &qx_, &qy_, &qd); st(rowYx + x, qx_ - X - mx); st(rowYy + x, qy_ - Yd - my); }
    if (seen_) { const f4 qx = fl4(px * zx + zjx), qy = fl4(py * zy + zjy); const i4 in = (qx >= none) & (qx < zst) & (qy >= none) & (qy < zh), a = ri(qy) * Before.st + ri(qx); if (any(in)) { const f4 stood = { in[0] ? ZP[a[0]] : 0, in[1] ? ZP[a[1]] : 0, in[2] ? ZP[a[2]] : 0, in[3] ? ZP[a[3]] : 0 }; n = sel(stood > z / vmax(pd, S(.01f)) * 1.12f + .006f, none, n); } } st(rowN + x, n); }
}
static void speckInit(void) { specks = 1; for (int y = 0; y < 16; y++) for (int x = 0; x < 272; x++) speck[y][x] = (s16)((GRAIN[y * 3][(x >> 2) & 63] + .5f) * 127.f); }
/** Four neighbours in one go: they come from four neighbours, moved by the same fraction of a point. */
INL b16 cubic4(const u32 *p, int wide, int fx, int fy) {
  const h8 *u = cubicL[fy], *v = cubicL[fx], half = (h8){ 32, 32, 32, 32, 32, 32, 32, 32 }; const b16 a0 = ldb(p), a1 = ldb(p + 4), b0 = ldb(p + wide), b1 = ldb(p + wide + 4), c0 = ldb(p + wide * 2), c1 = ldb(p + wide * 2 + 4), d0 = ldb(p + wide * 3), d1 = ldb(p + wide * 3 + 4);
  const h8 A = (lowB(a0) * u[0] + lowB(b0) * u[1] + lowB(c0) * u[2] + lowB(d0) * u[3] + half) >> 6, B = (highB(a0) * u[0] + highB(b0) * u[1] + highB(c0) * u[2] + highB(d0) * u[3] + half) >> 6, C = (lowB(a1) * u[0] + lowB(b1) * u[1] + lowB(c1) * u[2] + lowB(d1) * u[3] + half) >> 6, D = (highB(a1) * u[0] + highB(b1) * u[1] + highB(c1) * u[2] + highB(d1) * u[3] + half) >> 6;
#define NEXT(a, b) __builtin_shufflevector(a, b, 4, 5, 6, 7, 8, 9, 10, 11)
  const h8 AB = NEXT(A, B), BC = NEXT(B, C), CD = NEXT(C, D); return packB((A * v[0] + AB * v[1] + B * v[2] + BC * v[3] + half) >> 6, (B * v[0] + BC * v[1] + C * v[2] + CD * v[3] + half) >> 6);
}
#define PAIR(a, b) __builtin_shufflevector(a, b, 0, 1, 2, 3, 8, 9, 10, 11)
/** Stairs made straight: where light and dark meet along a slanted line, the coarse picture has steps. How long is this step, and where on it are we? So much of the neighbour across the line belongs in here. (After FXAA by Timothy Lottes.) */
enum { STEPS_ = 9 }; static u8 *grey; static u32 greyRoom; static int greyOk, houses; // houses: some are in this picture; woods have no straight lines
static void greyMake(void) { const u32 n = (u32)ST * H; if (n > greyRoom) { give(grey); greyRoom = n; grey = take(n + 64); } for (u32 i = 0; i < n; i += 4) { const u4 p = (u4)ldi(FB + i), v = ((p & 255) + ((p >> 7) & 510) + ((p >> 16) & 255)) >> 2; const b16 q = (b16)v, o = __builtin_shufflevector(q, q, 0, 4, 8, 12, 0, 4, 8, 12, 0, 4, 8, 12, 0, 4, 8, 12); *(u32 *)(grey + i) = ((u4)o)[0]; } greyOk = 1; }
static u32 straight(int x, int y) {
  const u8 *g = grey + y * ST + x; const int s = ST, M = g[0], N = g[-s], S_ = g[s], W_ = g[-1], E = g[1], NW = g[-s - 1], NE = g[-s + 1], SW = g[s - 1], SE = g[s + 1]; const int flat = __builtin_abs(N + S_ - 2 * M) * 2 + __builtin_abs(NE + SE - 2 * E) + __builtin_abs(NW + SW - 2 * W_), tall = __builtin_abs(E + W_ - 2 * M) * 2 + __builtin_abs(NE + NW - 2 * N) + __builtin_abs(SE + SW - 2 * S_), level = flat >= tall; // a line that runs from left to right, or from top to bottom?
  const int a = level ? N : W_, b = level ? S_ : E, da = __builtin_abs(a - M), db = __builtin_abs(b - M), one = da >= db, up_ = level ? s : 1, on = level ? 1 : s, to = one ? -up_ : up_, d = one ? da : db, mid = (one ? a : b) + M, lim = d >> 1; if (d < 8) return FB[y * ST + x];
  const int most0 = level ? x : y, most1 = level ? ST - 1 - x : H - 1 - y; int p = 1, q = 1, e0 = 0, e1 = 0; for (; p <= STEPS_ && p <= most0; p++) { e0 = g[-p * on] + g[-p * on + to] - mid; if (__builtin_abs(e0) >= lim) break; } for (; q <= STEPS_ && q <= most1; q++) { e1 = g[q * on] + g[q * on + to] - mid; if (__builtin_abs(e1) >= lim) break; }
  const int near = p < q ? p : q, end = p < q ? e0 : e1; int k = 0; if ((M * 2 - mid < 0) != (end < 0)) k = 64 - 128 * near / (p + q); if (k <= 0) return FB[y * ST + x];
  const u32 A = FB[y * ST + x], B = FB[y * ST + x + to]; const u32 rb = ((A & 0xff00ff) * (128 - k) + (B & 0xff00ff) * k) >> 7 & 0xff00ff, gg = ((A >> 8 & 255) * (128 - k) + (B >> 8 & 255) * k) >> 7; return (A & 0xff000000) | rb | gg << 8;
}
static const u32 *straightRow(int j, int old) {
  static u32 o[WIDEST]; const u32 *c = FB + j * ST; if (!houses || j < 1 || j > H - 2) return c; memcpy(o, c, ST * 4); if (!greyOk) greyMake(); const u8 *g = grey + j * ST; const b16 least = (b16)I(0x28282828); for (int x = 1; x + 1 < ST; x += 16) { const b16 m = (b16)ldi(g + x), n = (b16)ldi(g + x - ST), s = (b16)ldi(g + x + ST), w = (b16)ldi(g + x - 1), e = (b16)ldi(g + x + 1), hi = hiB(hiB(hiB(n, s), hiB(w, e)), m), lo = loB(loB(loB(n, s), loB(w, e)), m), over = lessB(lessB(hi, lo), hiB(least, (b16)(((u4)hi >> 3) & 0x1f1f1f1f))); for (u32 b = bitsB(over); b; b &= b - 1) { const int k = x + __builtin_ctz(b); if (k + 1 < ST && !(old && rowN[k] >= 3.4f) /* more is remembered there: it needs no help */) o[k] = straight(k, j); } } return o;
}
/** Line j of the coarse picture, blended to the width of the fine one. */
static const u32 *softRow(int j, int OS, int old) {
  const int k = j % 3; u32 *o = eS[k]; if (eSof[k] == j) return o; eSof[k] = j; const u32 *c = straightRow(j, old); for (int x = 0; x < OS; x += 4) { const int *i = fineAt + x; const f4 du = ld(fineD + x); const i4 a = ldi(i), b = ldi(fineBy + x), f = ri(abs4(du) * 128.f); const b16 A = (b16)(i4){ (int)c[a[0]], (int)c[a[1]], (int)c[a[2]], (int)c[a[3]] }, B = (b16)(i4){ (int)c[b[0]], (int)c[b[1]], (int)c[b[2]], (int)c[b[3]] }; const h8 F = (h8)f, f0 = __builtin_shufflevector(F, F, 0, 0, 0, 0, 2, 2, 2, 2), f1 = __builtin_shufflevector(F, F, 4, 4, 4, 4, 6, 6, 6, 6), a0 = lowB(A), a1 = highB(A); sti(o + x, (i4)packB(a0 + (((lowB(B) - a0) * f0) >> 7), a1 + (((highB(B) - a1) * f1) >> 7))); } return o;
}
/** The coarse picture is done: on with it to the fine one. */
OUT void fine(void) {
  if (!Fine.W) return; const int ow = Fine.x1 - Fine.x0, OH = Fine.H, OS = (ow + 3) & ~3; const u32 room = (u32)OS * OH * 4 + 64; if (ow <= 0 || OS + 4 > WIDEST || ST + 8 > WIDEST) return; Past *was = &own[ownAt], *now = &own[ownAt ^ 1]; if (!specks) speckInit();
  if (now->room < room) { give(now->px); now->px = take(room); now->room = room; } if (shownRoom < room + TAIL * 4) { give(shown); shownRoom = room + TAIL * 4; shown = take(shownRoom); } now->n = Fine.n; now->x0 = Fine.x0; now->x1 = Fine.x1; now->wide = Fine.W; now->high = OH;
  const Look *l = &looks[Fine.n % LOOKS], *p = &looks[was->n % LOOKS], *rl[2] = { 0, 0 }; const float ex = l->eye[0] - p->eye[0], ey = l->eye[1] - p->eye[1], ez = l->eye[2] - p->eye[2]; const int old = was->n && Fine.cut != 1 && was->high == OH && was->wide == Fine.W && p->n == was->n && ex * ex + ey * ey + ez * ez < 64.f && l->D[0] * p->D[0] + l->D[1] * p->D[1] + l->D[2] * p->D[2] > .5f;
  Way side[2]; const Past *rims[2] = { 0, 0 }; if (old) { wayStill(&ways[0], l, p); for (int i = 0; i < moversN[moversAt]; i++) if (movers[moversAt][i].from >= 0) wayMoving(&ways[i + 1], l, p, &movers[moversAt][i]); for (int s = 0; s < 2; s++) { rims[s] = rimOf(s, &rl[s]); if (rims[s]) wayStill(&side[s], l, rl[s]); } }
  const float sx = (float)W / Fine.W, sy = (float)H / OH, gx = Fine.W / (float)W * PEAK, gy = OH / (float)H * PEAK; /* how quickly a point counts less the farther it is from the middle of the place */
  for (int x = 0; x < OS; x += 4) { const f4 v = (S(Fine.x0 + x + .5f) + RAMP) * sx + (Fine.jx - X0); const i4 i = ri(vmin(vmax(fl4(v), S(0)), S(ST - 1))); const f4 d = vmin(vmax(v - CV(i) - .5f, S(-.5f)), S(.5f)), e = d * gx; sti(fineAt + x, i); sti(fineBy + x, ri(vmin(vmax(CV(i) + sel(d < 0.f, S(-1), S(1)), S(0)), S(ST - 1)))); st(fineD + x, d); st(fineW + x, vmax(exp4(-e * e), S(.004f))); }
  eSof[0] = eSof[1] = eSof[2] = -1; greyOk = 0; int at = -1; const int ws = strideOf(was), wx0 = was->x0, wx1 = was->x1; const f4 left = S(wx0 + 1.f), right = S(wx1 - 6.f), under = S(OH - 2.f), one = S(1.f), keep = S(MOSTN / 255.f), kept = S(255.f / MOSTN);
  for (int oy = 0; oy < OH; oy++) {
    const float V = (oy + .5f) * sy + Fine.jy; const int j = imin(imax((int)floor1(V), 0), H - 1); const float dv = clampf(V - j - .5f, -.5f, .5f), wy = exp1(-dv * gy * dv * gy), Y = oy + .5f; const u32 *cur = FB + j * ST;
    if (j != at) { at = j; rowsOf(j); if (old) rowKeeps(j); for (int x = 0; x < OS; x += 4) { const int *i = fineAt + x; const int a = i[0], b = i[1], c = i[2], d = i[3]; const f4 du = ld(fineD + x), X = S(Fine.x0 + x) + RAMP; if (old) { st(eX + x, X + (f4){ rowMx[a], rowMx[b], rowMx[c], rowMx[d] } + (f4){ rowXx[a], rowXx[b], rowXx[c], rowXx[d] } * du); st(eY + x, (f4){ rowMy[a], rowMy[b], rowMy[c], rowMy[d] } + (f4){ rowXy[a], rowXy[b], rowXy[c], rowXy[d] } * du); st(eXd + x, (f4){ rowYx[a], rowYx[b], rowYx[c], rowYx[d] }); st(eYd + x, (f4){ rowYy[a], rowYy[b], rowYy[c], rowYy[d] }); } st(eN + x, (f4){ rowN[a], rowN[b], rowN[c], rowN[d] }); sti(eL + x, (i4){ (int)rowLo[a], (int)rowLo[b], (int)rowLo[c], (int)rowLo[d] }); sti(eH + x, (i4){ (int)rowHi[a], (int)rowHi[b], (int)rowHi[c], (int)rowHi[d] }); sti(eC + x, (i4){ (int)cur[a], (int)cur[b], (int)cur[c], (int)cur[d] }); } }
    const u32 *cur2 = FB + imin(imax(j + (dv < 0 ? -1 : 1), 0), H - 1) * ST; u32 *out = now->px + oy * OS; const s16 *noise = speck[(oy * 5 + grainAt * 3) & 15] + ((grainAt * 9) & 15) * 4;
    if (old) { // in four rounds over the line: where was it, what was there, is that still true, and in with the new points. (All at once each step would have to wait for the one before.)
      for (int ox = 0, g = 0; ox < ow; ox += 4, g++) {
        const f4 px = ld(eX + ox) + ld(eXd + ox) * dv, py = ld(eY + ox) + ld(eYd + ox) * dv + S((float)oy); const f4 fx = fl4(px), fy = fl4(py); const i4 inside = (fx >= left) & (fx < right) & (fy >= one) & (fy < under), a = ri(fx) - RAMPI, bad = ~inside | (a != __builtin_shufflevector(a, a, 0, 0, 0, 0)); st(lineX + ox, px); st(lineY + ox, py);
        const f4 half = S(.5f), yy = (py + __builtin_shufflevector(py, py, 3, 2, 1, 0)) * half, xx = (px + __builtin_shufflevector(px, px, 3, 2, 1, 0)) * half - 1.5f, y0 = fl4(yy); const i4 q = __builtin_shufflevector(ri(y0), a, 0, 4, 0, 4), f = __builtin_shufflevector(ri((xx - CV(a)) * 32.f), ri((yy - y0) * 32.f), 0, 4, 0, 4); lineK[g] = !any(bad) && abs1(fy[0] - fy[3]) < 1.5f ? 0 : all(inside) ? 1 : 2; sti(lineF + g * 4, __builtin_shufflevector(q, f, 0, 1, 4, 5));
      }
      const b16 small = (b16)I(0x00050505); const u32 *P = was->px; for (int ox = 0, g = 0; ox < ow; ox += 4, g++) {
        const int *q = lineF + g * 4; if (!lineK[g]) { const u32 *t = P + (q[0] - 1) * ws + q[1] - wx0 - 1; const b16 wide_ = lessB(ldb(eH + ox), ldb(eL + ox)); /* where all around has the same colour there is nothing to keep sharp */ sti(lineH + ox, (i4)(any((i4)lessB(wide_, small) & 0xffffff) && (q[2] | q[3]) ? cubic4(t, ws, imin(imax(q[2], 0), 32), imin(imax(q[3], 0), 32)) : ldb(t + ws + 1))); continue; }
        const f4 px = ld(lineX + ox), py = ld(lineY + ox); if (lineK[g] == 1) { const f4 fx = fl4(px), fy = fl4(py); const i4 A = ri(fx) - wx0, B = ri(fy), u = ri((px - fx) * 32.f), v = ri((py - fy) * 32.f); const h8 q0 = cubicAt(P + (B[0] - 1) * ws + A[0] - 1, ws, u[0], v[0]), q1 = cubicAt(P + (B[1] - 1) * ws + A[1] - 1, ws, u[1], v[1]), q2 = cubicAt(P + (B[2] - 1) * ws + A[2] - 1, ws, u[2], v[2]), q3 = cubicAt(P + (B[3] - 1) * ws + A[3] - 1, ws, u[3], v[3]); sti(lineH + ox, (i4)packB(PAIR(q0, q1), PAIR(q2, q3))); continue; }
        h8 o[4]; for (int k = 0; k < 4; k++) { float x = px[k], y = py[k]; o[k] = (h8){ 0 }; if (y < -1.f || y > OH) continue; const Past *R_ = was; if (x < wx0 - .5f || x > wx1 - .5f) { /* a neighbour drew it, and maybe that was one picture earlier still */ const int e = x > wx0, c = fineAt[ox + k], id = (int)((u32)rowI[c] >> 24); R_ = rims[e]; if (!R_) continue; const Way *v = &side[e]; const float X = Fine.x0 + ox + k + .5f, z = rowZ[c] + rowX[c] * fineD[ox + k] + rowY[c] * dv, d = v->d[0] * X + v->d[1] * Y + v->d[2] + v->d[3] * z; if (d < .02f || (id && id < 255)) continue; x = (v->x[0] * X + v->x[1] * Y + v->x[2] + v->x[3] * z) / d - .5f; y = (v->y[0] * X + v->y[1] * Y + v->y[2] + v->y[3] * z) / d - .5f; if (x < R_->x0 - 1.f || x > R_->x1 + 1.f || y < -1.f || y > OH) continue; } const float gx_ = floor1(x), gy_ = floor1(y); o[k] = cubicEdge(R_, strideOf(R_), (int)gx_, (int)gy_, (int)((x - gx_) * 32.f + .5f), (int)((y - gy_) * 32.f + .5f)); }
        sti(lineH + ox, (i4)packB(PAIR(o[0], o[1]), PAIR(o[2], o[3])));
      }
#ifdef TESTOLD
      if (Fine.cut == 2) { memcpy(out, lineH, ow * 4); continue; } /* only for a test: what is remembered, moved to where it should be now */
#endif
      for (int ox = 0; ox < ow; ox += 4) { const b16 h = ldb(lineH + ox), c = loB(hiB(h, ldb(eL + ox)), ldb(eH + ox)); const i4 off = (i4)(lessB(h, c) | lessB(c, h)); /* never beyond the colours that are around here now; and if it was, something has changed: then what we remember counts less */ st(lineN + ox, vmin(CV((i4)((u4)h >> 24)) * keep, ld(eN + ox)) * vmax(one - CV((off & 255) + ((off >> 8) & 255) + ((off >> 16) & 255)) * (1.f / DOUBT), S(0))); sti(lineH + ox, (i4)c); }
    } else { memcpy(lineH, eC, ow * 4); memset(lineN, 0, ow * 4 + 16); }

    const u32 *s0 = 0, *s1 = 0; const h8 vv = (h8){ 1, 1, 1, 1, 1, 1, 1, 1 } * (s16)(abs1(dv) * 128.f);
    for (int ox = 0; ox < ow; ox += 4) {
      f4 w = vmax(ld(fineW + ox) * wy, S(.004f)); const f4 nn = ld(lineN + ox); b16 cc = ldb(eC + ox); const b16 h = ldb(lineH + ox);
      f4 more_ = w; if (any(nn < HARDN)) { const f4 t = sat4((HARDN - nn) * (1.f / (HARDN - SOFTN))); { 
        if (!s0) { s0 = softRow(j, OS, old); s1 = softRow(imin(imax(j + (dv < 0 ? -1 : 1), 0), H - 1), OS, old); } const b16 A = ldb(s0 + ox), B = ldb(s1 + ox); const h8 a0 = lowB(A), a1 = highB(A), b0 = a0 + (((lowB(B) - a0) * vv) >> 7), b1 = a1 + (((highB(B) - a1) * vv) >> 7), F = (h8)ri(t * 127.f), f0 = __builtin_shufflevector(F, F, 0, 0, 0, 0, 2, 2, 2, 2), f1 = __builtin_shufflevector(F, F, 4, 4, 4, 4, 6, 6, 6, 6), c0 = lowB(cc), c1 = highB(cc); cc = packB(c0 + (((b0 - c0) * f0) >> 7), c1 + (((b1 - c1) * f1) >> 7)); more_ = w + (SOFTK - w) * t; w += (SOFTW - w) * t; } }
      const f4 m = nn + w; const h8 a = (h8)ri(w / m * 127.f), a0 = __builtin_shufflevector(a, a, 0, 0, 0, 0, 2, 2, 2, 2), a1 = __builtin_shufflevector(a, a, 4, 4, 4, 4, 6, 6, 6, 6), h0 = lowB(h), h1 = highB(h); const s16 *g = noise + ((ox & 31) << 2);
      const h8 o0 = h0 + (((lowB(cc) - h0) * a0 + (h8)ldi(g)) >> 7), o1 = h1 + (((highB(cc) - h1) * a1 + (h8)ldi(g + 8)) >> 7); sti(out + ox, ((i4)packB(o0, o1) & 0xffffff) | (ri(vmin(nn + more_, S(MOSTN)) * kept) << 24));
    }
  }
  ownAt ^= 1; const b16 solid = (b16)(i4)I((int)0xff000000), zero_ = (b16)I(0), eps = (b16)I(0x00060606); const int much = sharpen; // what goes to the screen is a trace sharper, but never beyond its neighbours
  for (int y = 0; y < OH; y++) { const u32 *m = now->px + y * OS, *u = y ? m - OS : m, *d = y + 1 < OH ? m + OS : m; u32 *o = shown + y * OS; if (!much) { for (int x = 0; x < OS; x += 4) sti(o + x, (i4)(ldb(m + x) | solid)); continue; }
    for (int x = 0; x < OS; x += 4) { const b16 q = ldb(m + x), a = ldb(u + x), b = ldb(d + x), l_ = x ? ldb(m + x - 1) : (b16)(i4){ (int)m[0], (int)m[0], (int)m[1], (int)m[2] }, r = x + 4 < OS ? ldb(m + x + 1) : (b16)(i4){ (int)m[x + 1], (int)m[x + 2], (int)m[x + 3], (int)m[x + 3] }, mid = midB(midB(a, b), midB(l_, r)), up = lessB(q, mid), dn = lessB(mid, q), u1 = much > 64 ? up : midB(up, zero_), d1 = much > 64 ? dn : midB(dn, zero_), v = lessB(plusB(q, u1), d1), lo = lessB(loB(loB(loB(a, b), loB(l_, r)), q), eps), hi = plusB(hiB(hiB(hiB(a, b), hiB(l_, r)), q), eps); sti(o + x, (i4)(loB(hiB(v, lo), hi) | solid)); } }
  memcpy(shown + OS * OH, FB + ST * H, TAIL * 4);
}
OUT u32 *strip(void) { return Fine.W ? shown : FB; }
/** What a neighbour needs of ours, 0 = the left one, 1 = the right one: a header (number, first column, columns, height, size of the whole) and the columns at that end. */
OUT u32 *edge(u32 right) {
  const Past *q = &own[ownAt]; if (!q->n || !Fine.W) return 0; const int s = strideOf(q), wide = imin(q->x1 - q->x0, RIM) & ~3, x0 = right ? q->x1 - wide : q->x0; const u32 room = (u32)(wide * q->high + 8) * 4; if (wide < 8) return 0; if (edgesRoom < room) { give(edges); edges = take(room); edgesRoom = room; }
  edges[0] = q->n; edges[1] = (u32)x0; edges[2] = (u32)wide; edges[3] = (u32)q->high; edges[4] = (u32)q->wide; for (int y = 0; y < q->high; y++) memcpy(edges + 8 + y * wide, q->px + y * s + x0 - q->x0, wide * 4); return edges;
}
/** Room for what a neighbour has sent, 0 = from the left; n: its number (two are kept, because the neighbour may be ahead of us). */
OUT u32 *beside(u32 right, u32 n, u32 bytes) { Past *q = &rim[right & 1][n & 1]; u32 *r = &rimRoom[right & 1][n & 1]; if (*r < bytes) { if (q->px) give(q->px - 8); q->px = (u32 *)take(bytes + 16) + 8; *r = bytes; } q->n = 0; return q->px - 8; }
/** It has arrived. */
OUT void arrived(u32 right, u32 n) { Past *q = &rim[right & 1][n & 1]; const u32 *h = q->px - 8; q->n = h[0]; q->x0 = (int)h[1]; q->x1 = (int)(h[1] + h[2]); q->high = (int)h[3]; q->wide = (int)h[4]; }
