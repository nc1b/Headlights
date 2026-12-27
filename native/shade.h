// Shadows with edges: three maps of the world as the sun (or the moon) sees it. All places on one line towards the sun have the same spot on a map: where that line meets the plane at z0. The spot keeps how high up, in 1 / 64 m above z0, something stands on that line; whoever is lower lies in its shadow.
// 0: what stands still, 8 spots a metre, 128 m around us; 1: the same, 2 spots a metre, 512 m; 2: what moves, made anew for every picture. Maps 0 and 1 are carpets that are rolled along: squares of 128 x 128 spots are drawn when somebody comes near them (src/soft/shade.js) and take the place of one that is as far behind.
enum { SHT = 128 };
typedef struct { u16 *h; int n, bits; float per; int x0, y0, x1, y1; } ShMap; // x0 .. y1: the spots that can be relied on
static ShMap SM[3] = { { 0, 1024, 10, 8.f }, { 0, 1024, 10, 2.f }, { 0, 512, 9, 8.f } };
static struct { int on; float kx, ky, z0, hx, hy, k, ox, oy, oz; } SU; // kx, ky: how far a shadow moves for each metre of height; hx, hy, k: the same as direction and length; ox .. oz: the eye on the maps
static void shadeEye(void) { SU.oz = F.eye[2] - SU.z0; SU.ox = F.eye[0] - SU.kx * SU.oz; SU.oy = F.eye[1] - SU.ky * SU.oz; }
INL i4 onMap(const ShMap *s, f4 a, f4 b) { return (a > (float)(s->x0 + 1)) & (a < (float)(s->x1 - 1)) & (b > (float)(s->y0 + 1)) & (b < (float)(s->y1 - 1)); }
/** Share of the light that gets past: four spots around a place, each of them yes or no, mixed. */
INL f4 shadeTaps(const ShMap *s, f4 a, f4 b, f4 z) {
  const int n = s->n - 1, sh = s->bits; a -= .5f; b -= .5f; const f4 fa = fl4(a), fb = fl4(b), ta = a - fa, tb = b - fb; const i4 i = ri(fa), j = ri(fb), i0 = i & n, i1 = (i + 1) & n, j0 = (j & n) << sh, j1 = ((j + 1) & n) << sh, p = j0 + i0, q = j0 + i1, r = j1 + i0, t = j1 + i1; const u16 *h = s->h;
#define SPOTS(k) sel(z >= CV(((i4){ h[k[0]], h[k[1]], h[k[2]], h[k[3]] })), S(1), S(0))
  const f4 u = mix4(SPOTS(p), SPOTS(q), ta), v = mix4(SPOTS(r), SPOTS(t), ta); return mix4(u, v, tb);
}
/** How much of the sun arrives at four places (relative to the eye). was: what the corners know (src/world/shade.js), for whatever lies beyond the maps; movers: ask the third map, too; dist: how far away the farthest of them is. */
INL f4 sunAt(f4 X, f4 Y, f4 Z, i4 m, f4 was, float dist, const int movers) {
  if (!SU.on) return was; const f4 u = X - Z * SU.kx + SU.ox, v = Y - Z * SU.ky + SU.oy, z = (Z + SU.oz + .06f) * 64.f; f4 a = u * 8.f, b = v * 8.f, s; const i4 out = ~m; const int close = dist < 52.f; if (close && all(onMap(&SM[0], a, b) | out)) s = shadeTaps(&SM[0], a, b, z); else { const f4 c = u * 2.f, d = v * 2.f; const i4 on = onMap(&SM[1], c, d); if (!all(on | out)) return was; s = shadeTaps(&SM[1], c, d, z + 6.f); }
  if (movers && close && SM[2].x1 > 0) { const i4 on = onMap(&SM[2], a, b); if (any(on & m)) s = sel(on, vmin(s, shadeTaps(&SM[2], a - (float)SM[2].x0, b - (float)SM[2].y0, z)), s); } return s;
}
/** The same for one place, softly: for things that get one share as a whole. */
static float sunOn(float X, float Y, float Z, float was) { if (!SU.on) return was; const float r = .45f; const f4 dx = { -r, r, -r, r }, dy = { -r, -r, r, r }; return hsum(sunAt(X + dx, Y + dy, S(Z), I(-1), S(was), 1.f, 0)) * .25f; }

// ---- drawing on the maps
static struct { u16 *at; int st, w, h; float per, x0, y0; int thin; } SQ; // the piece that is being drawn: its first spot, from line to line, size; spots a metre; where it begins
/** a, b, c: spot, spot, height. Which side it turns to the sun is seen from which way round it goes. Sides that look at the sun are lowered a little, more the steeper they are, so that nothing throws a shadow on itself. */
static void shadeTri(const float *a, const float *b, const float *c) {
  const float lo = fmin1(a[1], fmin1(b[1], c[1])), hi = fmax1(a[1], fmax1(b[1], c[1])), le = fmin1(a[0], fmin1(b[0], c[0])), rg = fmax1(a[0], fmax1(b[0], c[0])); if (hi <= 0 || lo >= SQ.h || rg <= 0 || le >= SQ.w) return; const int y0 = imax(ceili(lo - .5f), 0), y1 = imin(ceili(hi - .5f), SQ.h); if (y0 >= y1) return;
  const float ex = b[0] - a[0], ey = b[1] - a[1], gx = c[0] - a[0], gy = c[1] - a[1], D = ex * gy - gx * ey, A = abs1(D); if (A < 1e-4f) return; { const float hx = c[0] - b[0], hy = c[1] - b[1], l = fmax1(ex * ex + ey * ey, fmax1(gx * gx + gy * gy, hx * hx + hy * hy)); if (A * A < l * (SQ.thin ? .30f : .10f)) return; } // thinner than a wire: it would only leave dots
  const float iD = 1.f / D, zx = ((b[2] - a[2]) * gy - (c[2] - a[2]) * ey) * iD, zy = ((c[2] - a[2]) * ex - (b[2] - a[2]) * gx) * iD, sink = D > 0 ? fmin1((abs1(zx) + abs1(zy)) * 1.1f + 2.f, 128.f) : 1.f, top = fmax1(a[2], fmax1(b[2], c[2])) - sink, base = a[2] - sink - a[0] * zx - a[1] * zy;
  const float *p[3] = { a, b, c }; for (int i = 0; i < 2; i++) for (int j = 0; j < 2 - i; j++) if (p[j][1] > p[j + 1][1]) { const float *q = p[j]; p[j] = p[j + 1]; p[j + 1] = q; }
  const float sl = (p[2][0] - p[0][0]) / (p[2][1] - p[0][1]), su = p[1][1] - p[0][1] > 1e-5f ? (p[1][0] - p[0][0]) / (p[1][1] - p[0][1]) : 0, sd = p[2][1] - p[1][1] > 1e-5f ? (p[2][0] - p[1][0]) / (p[2][1] - p[1][1]) : 0;
  for (int y = y0; y < y1; y++) { const float yc = y + .5f; float l = p[0][0] + (yc - p[0][1]) * sl, r = yc < p[1][1] ? p[0][0] + (yc - p[0][1]) * su : p[1][0] + (yc - p[1][1]) * sd; if (l > r) { const float q = l; l = r; r = q; } const int xs = imax(ceili(clampf(l, -1, SQ.w + 1) - .5f), 0), xe = imin(ceili(clampf(r, -1, SQ.w + 1) - .5f), SQ.w); if (xs >= xe) continue; u16 *o = SQ.at + y * SQ.st; float z = base + zy * yc + zx * (xs + .5f); for (int x = xs; x < xe; x++, z += zx) { const float q = z < top ? z : top; const int k = q < 0 ? 0 : q > 65535.f ? 65535 : (int)q; if (k > o[x]) o[x] = (u16)k; } }
}
INL void shadeSpot(float x, float y, float z, float *o) { const float h = z - SU.z0; o[0] = (x - SU.kx * h) * SQ.per - SQ.x0; o[1] = (y - SU.ky * h) * SQ.per - SQ.y0; o[2] = h * 64.f; }
/** Triangles whose corners are floats, or whole numbers of 16 bits that go from -1 to 1. M: turn and size (9), and place (3). */
static void shadeMesh(const Vao *v, u32 first, u32 count, const float *M) {
  const Attr *a = &v->a[0]; const int small = a->type == 3; if ((a->type && !small) || a->n < 3 || a->buf < 0 || a->buf >= MOSTID || v->ib >= MOSTID || !bufs[a->buf].p || !bufs[v->ib].p || (first + count) * 4 > bufs[v->ib].n) return; const u32 *ix = (const u32 *)bufs[v->ib].p + first, size = small ? 6 : 12, stride = a->stride ? a->stride : size, most = bufs[a->buf].n; const u8 *p = bufs[a->buf].p + a->off;
  for (u32 i = 0; i + 2 < count; i += 3) { float o[3][3]; for (int k = 0; k < 3; k++) { const u32 at = ix[i + k] * stride; if (at + a->off + size > most) return; float w[3]; const float *q = w; if (small) for (int j = 0; j < 3; j++) w[j] = ((const s16 *)(p + at))[j] * (1.f / 32767.f); else q = (const float *)(p + at); shadeSpot(q[0] * M[0] + q[1] * M[3] + q[2] * M[6] + M[9], q[0] * M[1] + q[1] * M[4] + q[2] * M[7] + M[10], q[0] * M[2] + q[1] * M[5] + q[2] * M[8] + M[11], o[k]); } shadeTri(o[0], o[1], o[2]); }
}
static void shadeBox(const float *b) { // x, y, z, half width, half depth, yaw, height
  const float c = cos1(b[5]), s = sin1(b[5]); float o[8][3]; for (int i = 0; i < 8; i++) { const float r = (i & 1 ? 1 : -1) * b[3], f = (i & 2 ? 1 : -1) * b[4]; shadeSpot(b[0] + r * c + f * s, b[1] - r * s + f * c, b[2] + (i & 4 ? b[6] : 0), o[i]); }
  static const u8 Q[6][4] = { { 0, 1, 5, 4 }, { 3, 2, 6, 7 }, { 1, 3, 7, 5 }, { 2, 0, 4, 6 }, { 4, 5, 7, 6 }, { 1, 0, 2, 3 } }; for (int i = 0; i < 6; i++) { shadeTri(o[Q[i][0]], o[Q[i][1]], o[Q[i][2]]); shadeTri(o[Q[i][0]], o[Q[i][2]], o[Q[i][3]]); }
}
/** Something round between two places: arms, legs, whatever has bones. p: place, place, how thick. */
static void shadeRod(const float *p) { float a[3], b[3], q[4][3]; shadeSpot(p[0], p[1], p[2], a); shadeSpot(p[3], p[4], p[5], b); float dx = b[0] - a[0], dy = b[1] - a[1], l = root1(dx * dx + dy * dy); const float r = p[6] * SQ.per; if (l < .01f) { dx = 1; dy = 0; l = 1; } dx *= r / l; dy *= r / l; for (int k = 0; k < 2; k++) { q[0][k] = a[k] - (k ? dy : dx); q[1][k] = q[0][k]; q[2][k] = b[k] + (k ? dy : dx); q[3][k] = q[2][k]; } q[0][0] += dy; q[0][1] -= dx; q[1][0] -= dy; q[1][1] += dx; q[2][0] -= dy; q[2][1] += dx; q[3][0] += dy; q[3][1] -= dx; q[0][2] = q[1][2] = a[2]; q[2][2] = q[3][2] = b[2]; shadeTri(q[0], q[2], q[1]); shadeTri(q[0], q[3], q[2]); }
/** Plants (and people who stand still) are pictures: held up to the sun they throw a shadow with every leaf in it. inst: a row as in drawCards; u: its table of kinds. */
typedef struct { int off, w, h, rows, from; } Pic; // where it begins, its size, where the first and last point of each line are noted, lines at the top that are missing in this size
INL const u32 *picAt(const Tex *t, const Pic *p) { return t->px + t->at[p->off >> 20] + (p->off & 0xfffff) - p->from * p->w; } // they lie on pages of 4 MB (src/gl/flora.js): 27 MB in one piece would find no room
static float SK[384]; static u32 SKB[3];
static void shadeCard(const u8 *inst) {
  if (SKB[0] >= 4096 || !texs[SKB[0]] || SKB[2] >= MOSTID || !bufs[SKB[2]].p) return; const Pic *pic = (const Pic *)bufs[SKB[2]].p;
  const float *at = (const float *)inst, *k = SK + (inst[15] & 63) * 6; const int n = (int)k[1]; if (n <= 0) return; const float sc = inst[13] * .025f, half = k[2] * .5f * sc, high = k[3] * sc, foot = at[2] + k[4] * sc - SU.z0, fx = -SU.hx, fy = -SU.hy, sx = fy, sy = -fx; if (sc < .02f || SU.k < .02f) return; int v; if (k[5] > 0) { float az = (atan21(fx, fy) + inst[12] * (6.2831853f / 256.f)) * (1.f / 6.2831853f) * n + .5f; az -= n * floor1(az / n); v = (int)az; if (v >= n) v = n - 1; } else v = inst[12] % n;
  const Pic *P = pic + ((int)k[0] + v) * 5; float r = P[0].h / (high * SU.k * SQ.per + 1.f); int l = 0; while (l < 4 && r > 1.6f && (k[5] <= 0 || l < 3)) { l++; r *= .5f; } P += l; if (P->w < 2 || P->h < 2) return; const u32 *px = picAt(texs[SKB[0]], P); const int flip = k[5] < 3.5f ? inst[12] >> 6 & 1 : 0;
  const float q0x = (at[0] - SU.kx * foot) * SQ.per - SQ.x0, q0y = (at[1] - SU.ky * foot) * SQ.per - SQ.y0, H_ = half * SQ.per, L_ = high * SU.k * SQ.per, xs[4] = { -sx * H_, sx * H_, -sx * H_ - SU.hx * L_, sx * H_ - SU.hx * L_ }, ys[4] = { -sy * H_, sy * H_, -sy * H_ - SU.hy * L_, sy * H_ - SU.hy * L_ }; float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; for (int i = 0; i < 4; i++) { x0 = fmin1(x0, xs[i]); x1 = fmax1(x1, xs[i]); y0 = fmin1(y0, ys[i]); y1 = fmax1(y1, ys[i]); }
  const int ya = imax(ceili(clampf(q0y + y0, -1, SQ.h + 1) - .5f), 0), yb = imin(ceili(clampf(q0y + y1, -1, SQ.h + 1) - .5f), SQ.h), xa = imax(ceili(clampf(q0x + x0, -1, SQ.w + 1) - .5f), 0), xb = imin(ceili(clampf(q0x + x1, -1, SQ.w + 1) - .5f), SQ.w); if (ya >= yb || xa >= xb) return;
  const float du = sx * .5f / H_ * P->w * (flip ? -1.f : 1.f), dv = SU.hx / L_ * P->h, mid = .5f * P->w, zv = -high / P->h * 64.f; const float base = (foot + high) * 64.f; // a line of the picture is a height
  for (int y = ya; y < yb; y++) { const float dy = y + .5f - q0y, dx = xa + .5f - q0x; float a = mid + (dx * sx + dy * sy) * .5f / H_ * P->w * (flip ? -1.f : 1.f), b = P->h + (dx * SU.hx + dy * SU.hy) / L_ * P->h; u16 *o = SQ.at + y * SQ.st; for (int x = xa; x < xb; x++, a += du, b += dv) { if (a < 0 || b < 0) continue; const int i = (int)a, j = (int)b; if (i >= P->w || j >= P->h || j < P->from) continue; if (!(px[j * P->w + i] >> 31)) continue; const float z = base + zv * (b); const int q = (int)z; if (q > o[x]) o[x] = (u16)(q > 65535 ? 65535 : q); } }
}
/** o: which map, square (for the third map: its first spot), how many meshes, cards, boxes, rods; then all of them. */
static void shadeDraw(const u32 *o) {
  const int which = o[0], tx = (int)o[1], ty = (int)o[2]; ShMap *s = &SM[which > 2 ? 2 : which]; if (!s->h) s->h = zero((u32)s->n * s->n * 2); SQ.per = s->per; SQ.st = s->n; SQ.thin = which == 1;
  if (which < 2) { SQ.w = SQ.h = SHT; SQ.x0 = tx * SHT; SQ.y0 = ty * SHT; SQ.at = s->h + ((ty * SHT) & (s->n - 1)) * s->n + ((tx * SHT) & (s->n - 1)); } else { SQ.w = SQ.h = s->n; SQ.x0 = tx; SQ.y0 = ty; SQ.at = s->h; } for (int y = 0; y < SQ.h; y++) memset(SQ.at + y * SQ.st, 0, SQ.w * 2);
  const u32 *p = o + 7; for (u32 i = 0; i < o[3]; i++, p += 15) if (p[0] < MOSTID && vaos[p[0]]) shadeMesh(vaos[p[0]], p[1], p[2], (const float *)(p + 3)); for (u32 i = 0; i < o[4]; i++, p += 4) shadeCard((const u8 *)p); for (u32 i = 0; i < o[5]; i++, p += 7) shadeBox((const float *)p); for (u32 i = 0; i < o[6]; i++, p += 7) shadeRod((const float *)p);
}
/** o: on?, how far a shadow moves for each metre of height (2), z0, then for each map which spots can be relied on. */
static void shadeSet(const u32 *o) { const float *f = (const float *)o; SU.on = (int)o[0]; SU.kx = f[1]; SU.ky = f[2]; SU.z0 = f[3]; SU.k = root1(f[1] * f[1] + f[2] * f[2]); SU.hx = f[1] / fmax1(SU.k, 1e-6f); SU.hy = f[2] / fmax1(SU.k, 1e-6f); for (int i = 0; i < 3; i++) { const int *q = (const int *)o + 4 + i * 4; SM[i].x0 = q[0]; SM[i].y0 = q[1]; SM[i].x1 = q[2]; SM[i].y1 = q[3]; if (!SM[i].h) { SM[i].x1 = SM[i].x0; if (i < 2) SU.on = 0; } } }
