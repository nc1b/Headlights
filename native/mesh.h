// Buffers as the page sends them, and what is made of them at the first use: only the corners that a piece needs, one list per number, ready for four at a time.
typedef struct { int buf, n, type, norm, stride, off, each; } Attr; // type: 0 float, 1 half, 2 u16, 3 s16, 4 u8, 5 s8
typedef struct Mesh { struct Mesh *next; u32 first, count, key; int nv, nt, cap, na; u16 *ix; float *v; u8 *extra; float c[3], r; int part[34]; } Mesh;
typedef struct { Attr a[8]; int ib; Mesh *mesh; } Vao;
#define MOSTID 65536
static struct { u8 *p; u32 n; } bufs[MOSTID];
static Vao *vaos[MOSTID];
static u32 *seen, seenRoom, seenStamp; static u16 *local;

static void bufSet(u32 id, const u8 *src, u32 n) { if (id >= MOSTID) return; if (bufs[id].n < n || bufs[id].n / 2 > n + 65536 || !bufs[id].p) { /* or far too large */ give(bufs[id].p); bufs[id].p = take(n + 16); bufs[id].n = n; } memcpy(bufs[id].p, src, n); }
static void bufPart(u32 id, u32 all_, u32 at, const u8 *src, u32 n) { if (id >= MOSTID || at + n > all_) return; if (bufs[id].n < all_ || bufs[id].n / 2 > all_ + 65536 || !bufs[id].p) { give(bufs[id].p); bufs[id].p = take(all_ + 16); bufs[id].n = all_; } memcpy(bufs[id].p + at, src, n); }
static void bufFree(u32 id) { if (id < MOSTID) { give(bufs[id].p); bufs[id].p = 0; bufs[id].n = 0; } }
static void meshFree(Mesh *m) { while (m) { Mesh *n = m->next; give(m->ix); give(m->v); give(m->extra); give(m); m = n; } }
static void vaoFree(u32 id) { if (id < MOSTID && vaos[id]) { meshFree(vaos[id]->mesh); give(vaos[id]); vaos[id] = 0; } }
INL float halfF(u16 h) { int e = (h >> 10) & 31, m = h & 1023; float f = e ? (1.f + m / 1024.f) * (e >= 15 ? (float)(1 << (e - 15)) : 1.f / (1 << (15 - e))) : m / 16777216.f; return h & 0x8000 ? -f : f; }
static const u8 SIZE[6] = { 4, 2, 2, 2, 1, 1 };
/** One corner's numbers of one kind. */
static void fetchA(const Attr *a, u32 i, float *o) {
  if (a->buf < 0 || a->buf >= MOSTID) { o[0] = o[1] = o[2] = o[3] = 0; return; } const u8 *p = bufs[a->buf].p; int size = SIZE[a->type]; u32 at = (a->stride ? a->stride : a->n * size) * i + a->off; for (int k = 0; k < a->n; k++) { if (!p || at + (k + 1) * size > bufs[a->buf].n) { o[k] = 0; continue; } const u8 *q = p + at + k * size; float v;
    switch (a->type) { case 0: v = *(const float *)q; break; case 1: v = halfF(*(const u16 *)q); break; case 2: v = *(const u16 *)q; if (a->norm) v /= 65535.f; break; case 3: v = *(const s16 *)q; if (a->norm) v = fmax1(v / 32767.f, -1); break; case 4: v = *q; if (a->norm) v /= 255.f; break; default: v = *(const s8 *)q; if (a->norm) v = fmax1(v / 127.f, -1); } o[k] = v; }
}
/** The piece first..first+count of an index list as a mesh with na numbers per corner; `corner` fills them in: (mesh, place in it, number of the corner in the buffer). */
typedef void (*CornerFn)(Mesh *m, int at, u32 i, const Vao *v, const float *u);
static Mesh *meshOf(Vao *v, u32 first, u32 count, int na, CornerFn corner, const float *u, u32 key, int *fresh) {
  Mesh *m = v->mesh; if (fresh) *fresh = 0; for (; m; m = m->next) if (m->first == first && m->count == count) { if (m->key == key) return m; break; }
  if (m) { give(m->ix); give(m->v); give(m->extra); m->ix = 0; m->v = 0; m->extra = 0; } else { m = zero(sizeof(Mesh)); m->next = v->mesh; v->mesh = m; } if (fresh) *fresh = 1; m->first = first; m->count = count; m->key = key; m->na = na;
  const u32 *ib = (const u32 *)bufs[v->ib].p; if (!ib || (first + count) * 4 > bufs[v->ib].n) { m->nv = m->nt = 0; return m; } u32 top = 0; for (u32 i = 0; i < count; i++) if (ib[first + i] > top) top = ib[first + i]; if (top > 0x1ffffff) { m->nv = m->nt = 0; return m; } // no list of ours has that many corners
  if (top >= seenRoom) { give(seen); give(local); seenRoom = top + 4096; seen = zero(seenRoom * 4); local = take(seenRoom * 2); seenStamp = 0; } u32 mark = ++seenStamp; int nv = 0, nt = count / 3; m->ix = take(count * 2 + 16); u32 *from = take(count * 4 + 16);
  for (int t = 0; t < nt; t++) { const u32 *q = ib + first + t * 3; for (int k = 0; k < 3; k++) { u32 i = q[k]; if (seen[i] != mark) { if (nv >= ROOM - 4) { m->ix[t * 3 + k] = 0; continue; } seen[i] = mark; local[i] = nv; from[nv++] = i; } m->ix[t * 3 + k] = local[i]; } }
  m->nv = nv; m->nt = nt; m->cap = (nv + 7) & ~3; m->v = zero((u32)m->cap * na * 4 + 16); for (int i = 0; i < nv; i++) corner(m, i, from[i], v, u); give(from); return m;
}
INL float *col(const Mesh *m, int k) { return m->v + k * m->cap; }
static void ball(Mesh *m) { float lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f }; for (int k = 0; k < 3; k++) { const float *p = col(m, k); for (int i = 0; i < m->nv; i++) { if (p[i] < lo[k]) lo[k] = p[i]; if (p[i] > hi[k]) hi[k] = p[i]; } m->c[k] = m->nv ? (lo[k] + hi[k]) * .5f : 0; } float r = 0; for (int i = 0; i < m->nv; i++) { float d = 0; for (int k = 0; k < 3; k++) { float q = col(m, k)[i] - m->c[k]; d += q * q; } if (d > r) r = d; } m->r = root1(r); }
/** Brings triangles with the same number together; part[k]..part[k + 1] are those with number k. */
static void groupBy(Mesh *m, const u8 *of, int kinds) { int n[34] = { 0 }; for (int t = 0; t < m->nt; t++) n[of[t]]++; int at = 0; for (int k = 0; k <= kinds; k++) { m->part[k] = at; at += k < kinds ? n[k] : 0; } int w[34]; memcpy(w, m->part, sizeof w); u16 *ix = take(m->nt * 6 + 16); for (int t = 0; t < m->nt; t++) { int o = w[of[t]]++; ix[o * 3] = m->ix[t * 3]; ix[o * 3 + 1] = m->ix[t * 3 + 1]; ix[o * 3 + 2] = m->ix[t * 3 + 2]; } give(m->ix); m->ix = ix; }
INL void use(int n, float *p) { VA[n] = p; }
INL void useOwn(int n) { VA[n] = OWN[n]; }
static const Lamp *LL[LAMPS], *LN_[LAMPS], *LF_[LAMPS], *LB[2][LAMPS]; static int LN, LNn, LFn, LBn[2]; // the lamps that matter for what is being drawn; and the same lists for near and for far pixels
static void lampsFor(float x, float y, float z, float r) { float d = root1(x * x + y * y + z * z); LFn = reach(x, y, z, r, LF_, 1); if (d - r > FAR_LAMPS || F.pair < 0) { LNn = LFn; memcpy(LN_, LF_, sizeof LL); } else LNn = reach(x, y, z, r, LN_, 0); LN = LNn; memcpy(LL, LN_, sizeof LL); if (TRILAMPS) { memcpy(LB[0], LN_, sizeof LL); memcpy(LB[1], LF_, sizeof LL); LBn[0] = LNn; LBn[1] = LFn; } }
/** Two lamps at two pixels at once: the light of lamps changes little within four pixels, so its ends will do. */
typedef struct { f4 x, y, z, ir2, fx, fy, fz, rx, ry, rz, ux, uy, uz, high, r, g, b; i4 bulb; int bulbs; } Two;
static Two TN[LAMPS / 2], TF[LAMPS / 2];
static void twoSet(Two *t, const Lamp **l, int n) { static const Lamp none = { .ir2 = 1e9f }; for (int i = 0; i < n; i += 2, t++) { const Lamp *a = l[i], *b = i + 1 < n ? l[i + 1] : &none;
#define T2(k) t->k = (f4){ a->k, a->k, b->k, b->k };
  T2(x) T2(y) T2(z) T2(ir2) T2(fx) T2(fy) T2(fz) T2(rx) T2(ry) T2(rz) T2(ux) T2(uy) T2(uz) T2(high) T2(r) T2(g) T2(b) t->bulb = (i4){ -a->bulb, -a->bulb, -b->bulb, -b->bulb }; t->bulbs = a->bulb | b->bulb; } }
static void twosFor(void) { twoSet(TN, LN_, LNn); twoSet(TF, LF_, LFn); }
/** Once a triangle of the ground, a road or a house turns out to be visible: which of the lamps around its mesh reach it at all? Out goes what is too far away, behind the wall, turned the other way, or adds less than a hundredth to the light of the sky. TRILAMPS: 1 = the lists alone, 2 = by twos as well; TRIN: which way a wall faces, if it is flat. */
static const float *TRIN; static float faint; static void triLamps(int how, const float *n, float wet) { TRILAMPS = how; TRIN = n; faint = wet > .02f ? 0 /* there even a faint one gleams */ : .012f * (F.sky[0] + F.sky[1] + F.sky[2]) * (1.f / 3.f); }
static void lampsTri(int a, int b, int c) {
  if (!(LBn[0] | LBn[1])) return; const int v[3] = { a, b, c }; float p[3][3], lo[3] = { 1e9f, 1e9f, 1e9f }, hi[3] = { -1e9f, -1e9f, -1e9f }, near2 = 0; for (int i = 0; i < 3; i++) for (int k = 0; k < 3; k++) { const float q = p[i][k] = VR[v[i]] * F.R[k] + VU[v[i]] * F.U[k] + VW[v[i]] * F.D[k]; lo[k] = fmin1(lo[k], q); hi[k] = fmax1(hi[k], q); } for (int k = 0; k < 3; k++) { const float q = fmax1(fmax1(lo[k], -hi[k]), 0); near2 += q * q; }
  float n[3] = { 0, 0, 0 }, side = 0; if (TRIN) { for (int k = 0; k < 3; k++) side -= TRIN[k] * p[0][k]; const float s_ = side < 0 ? -1.f : 1.f; for (int k = 0; k < 3; k++) n[k] = TRIN[k] * s_; }
  for (int q = 0; q < 2; q++) { const Lamp **out = q ? LF_ : LN_; int m = 0; for (int i = 0; i < LBn[q]; i++) { const Lamp *l = LB[q][i]; const float at[3] = { l->x, l->y, l->z }, f[3] = { l->fx, l->fy, l->fz }; float d2 = 0, up_ = 0, ahead = -1e9f; for (int k = 0; k < 3; k++) { const float e = fmax1(fmax1(lo[k] - at[k], at[k] - hi[k]), 0); d2 += e * e; up_ += n[k] * (at[k] - p[0][k]); } const float w = 1.f - d2 * l->ir2; if (w <= 0 || (TRIN && up_ <= 0)) continue;
      if (l->bulb) { if (w * w / (d2 + .35f) * fmax1(l->r, fmax1(l->g, l->b)) < faint) continue; } else { for (int j = 0; j < 3; j++) { float e = 0; for (int k = 0; k < 3; k++) e += (p[j][k] - at[k]) * f[k]; ahead = fmax1(ahead, e); } if (ahead <= 0) continue; } out[m++] = l; } if (q) LFn = m; else LNn = m; }
  if (near2 > FAR_LAMPS * FAR_LAMPS) { LN = LFn; memcpy(LL, LF_, sizeof LL); } else { LN = LNn; memcpy(LL, LN_, sizeof LL); } if (TRILAMPS > 1) twosFor();
}
#define ENDS(v) __builtin_shufflevector(v, v, 0, 3, 0, 3)
INL void lampsAtEnds(int far_, f4 X, f4 Y, f4 Z, f4 nx, f4 ny, f4 nz, f4 *sr, f4 *sg, f4 *sb) {
  int n = far_ ? LFn : LNn; if (!n) return; const Two *t = far_ ? TF : TN; X = ENDS(X); Y = ENDS(Y); Z = ENDS(Z); nx = ENDS(nx); ny = ENDS(ny); nz = ENDS(nz); f4 R = S(0), G_ = R, B = R; int on = 0;
  for (int i = 0; i < n; i += 2, t++) { f4 dx = t->x - X, dy = t->y - Y, dz = t->z - Z, r2 = dx * dx + dy * dy + dz * dz, f = vmax(1.f - r2 * t->ir2, S(0)); if (!any(f > 0.f)) continue; f4 k = 1.f / root(r2 + 1e-6f); dx *= k; dy *= k; dz *= k; f *= f; f4 z = -(dx * t->fx + dy * t->fy + dz * t->fz); i4 m = z > .12f; f4 e = S(0);
    if (any(m)) { f4 iz = -1.f / vmax(z, S(.12f)), ax = (dx * t->rx + dy * t->ry + dz * t->rz) * iz, ay = (dx * t->ux + dy * t->uy + dz * t->uz) * iz, x2 = ax * ax, cut = smooth4(.045f, -.02f, ay - vmax(ax, S(0)) * .10f), a = ay + .030f, b = ay + .075f, c = ay + .17f, y2 = ay * ay; e = (6.5f * bell(x2 * 9.f + a * a * 560.f) + 1.5f * bell(x2 * 3.2f + b * b * 90.f) + .42f * bell(x2 * 1.2f + c * c * 14.f)) * (cut * .97f + .03f) + (11.f * bell(x2 * 26.f + y2 * 190.f) + 1.1f * bell(x2 * 3.f + y2 * 16.f)) * t->high; e = sel(m, f / (r2 + 14.f) * e, S(0)); }
    if (t->bulbs) e = sel(t->bulb, f / (r2 + .35f), e); e *= vmax(nx * dx + ny * dy + nz * dz, S(0)) * .88f + .042f; on = 1; R += e * t->r; G_ += e * t->g; B += e * t->b; }
  if (!on) return; const f4 ramp = { 0, 1.f / 3.f, 2.f / 3.f, 1 };
#define SPREAD(v) (v = v + __builtin_shufflevector(v, v, 2, 3, 0, 1), __builtin_shufflevector(v, v, 0, 0, 0, 0) + (__builtin_shufflevector(v, v, 1, 1, 1, 1) - __builtin_shufflevector(v, v, 0, 0, 0, 0)) * ramp)
  *sr += SPREAD(R); *sg += SPREAD(G_); *sb += SPREAD(B);
}
INL f4 hmaxOf(i4 m, f4 w) { f4 a = sel(m, w, S(0)); a = vmax(a, __builtin_shufflevector(a, a, 2, 3, 0, 1)); return vmax(a, __builtin_shufflevector(a, a, 1, 0, 3, 2)); }
