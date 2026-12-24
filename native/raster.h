// Triangles: corners go in, spans of four pixels come out. What a pixel looks like is decided by the function that is handed in.
#define MOSTA 14
#define ROOM 66000
static float *VR, *VU, *VW, *VX, *VY, *VZ, *VA[MOSTA], *OWN[MOSTA], CUT[MOSTA][8]; // corners: right, up, ahead of the eye; place on the screen; 1 / distance; and whatever goes with them (VA may point into a mesh, or to OWN)
static float nearCut;
#ifdef TIMES
static unsigned long long nTri, nPaint, nGroup, nLane;
#define COUNT(x) x
#else
#define COUNT(x)
#endif
static void rasterInit(void) { float **l[] = { &VR, &VU, &VW, &VX, &VY, &VZ }; for (int i = 0; i < 6; i++) *l[i] = take((ROOM + 64) * 4); for (int i = 0; i < MOSTA; i++) OWN[i] = VA[i] = take((ROOM + 64) * 4); }
typedef struct { float dx[MOSTA], dy[MOSTA], zx, zy; } Slope; // how everything changes from pixel to pixel
typedef C4 (*PixFn)(const f4 *a, f4 w, int x, int y, i4 *m, const Slope *s);
typedef void (*TriFn)(int, int, int);
enum { SOLID, EDGE, OVER, ADD, DARKEN, WET }; // WET: like SOLID, and a mark that this place mirrors, how much into WB

/** Four corners at once from places relative to the eye. */
INL void corner4(int o, f4 x, f4 y, f4 z) { f4 r = x * F.R[0] + y * F.R[1] + z * F.R[2], u = x * F.U[0] + y * F.U[1] + z * F.U[2], w = x * F.D[0] + y * F.D[1] + z * F.D[2], iw = 1.f / sel(abs4(w) < 1e-6f, S(1e-6f), w); st(VR + o, r); st(VU + o, u); st(VW + o, w); st(VX + o, CX + r * iw * KX); st(VY + o, CY - u * iw * KY); st(VZ + o, iw); }
/** From a pixel back to the place in the world (relative to the eye). */
static float rayX, rayY, rayZ; // the ray through the middle of the row
INL void rowOf(int y) { float u = (CY - (y + .5f)) * IKY; rayX = u * F.U[0] + F.D[0]; rayY = u * F.U[1] + F.D[1]; rayZ = u * F.U[2] + F.D[2]; }
INL void placeOf(int x, int y, f4 w, f4 *X, f4 *Y, f4 *Z) { (void)y; f4 r = S((x + .5f - CX) * IKX) + RAMP * IKX; *X = (r * F.R[0] + rayX) * w; *Y = (r * F.R[1] + rayY) * w; *Z = (r * F.R[2] + rayZ) * w; }

/** What goes with the corners is only worked out once a pixel of the triangle turns out to be visible: most small triangles are hidden or fall between the pixels. */
static float SINK = 0; // pushes away by so many pixels' worth of depth
static float LIFT = 1.f; // brings what lies flat on something else a hair closer
typedef struct { Slope s; f4 ramp[MOSTA]; float a0[MOSTA], ax, ay; int ready; } Tri;
INL void slopes(Tri *t, const int N, const int persp, int a, int b, int c, float ex, float ey, float gx, float gy, float iD) { const float up_ = LIFT; float za = VZ[a] * up_, zb = VZ[b] * up_, zc = VZ[c] * up_; for (int n = 0; n < N; n++) { float p = VA[n][a], q = VA[n][b], r = VA[n][c]; if (persp) { p *= za; q *= zb; r *= zc; } t->a0[n] = p; q -= p; r -= p; t->s.dx[n] = (q * gy - r * ey) * iD; t->s.dy[n] = (r * ex - q * gx) * iD; t->ramp[n] = RAMP * t->s.dx[n]; } t->ready = 1; }
INL void triIn(PixFn fn, const int N, const int persp, const int mode, int a, int b, int c) {
  COUNT(nPaint++;) int k; if (VY[b] < VY[a]) { k = a; a = b; b = k; } if (VY[c] < VY[b]) { k = b; b = c; c = k; if (VY[b] < VY[a]) { k = a; a = b; b = k; } } // from top to bottom
  float ax = VX[a], ay = VY[a], bx = VX[b], by = VY[b], cx = VX[c], cy = VY[c]; int y0 = ceili(fmax1(ay, 0) - .5f), y2 = ceili(fmin1(cy, H) - .5f), ym = ceili(clampf(by, -1, H + 1) - .5f); if (y0 >= y2) return;
  float ex = bx - ax, ey = by - ay, gx = cx - ax, gy = cy - ay, D = ex * gy - gx * ey; if (abs1(D) < 1e-7f) return; float iD = 1.f / D; Tri t; t.ready = 0; const float up_ = LIFT; float za = VZ[a] * up_, zb = VZ[b] * up_, zc = VZ[c] * up_; const float zx = t.s.zx = ((zb - za) * gy - (zc - za) * ey) * iD, zy = t.s.zy = ((zc - za) * ex - (zb - za) * gx) * iD; za -= SINK * (abs1(zx) + abs1(zy)); const f4 zr = RAMP * zx, z4 = S(zx * 4.f);
  float sl = gx / gy, su = ey > 1e-6f ? ex / ey : 0, sd = cy - by > 1e-6f ? (cx - bx) / (cy - by) : 0; const float lo = X0 - 1, hi = X1 + 1; f4 A[MOSTA], V[MOSTA];
  for (int y = y0; y < y2; y++) {
    float yc = y + .5f, l = ax + (yc - ay) * sl, r = y < ym ? ax + (yc - ay) * su : bx + (yc - by) * sd; if (D < 0) { float q = l; l = r; r = q; } int xs = ceili(clampf(l, lo, hi) - .5f), xe = ceili(clampf(r, lo, hi) - .5f); if (xs < X0) xs = X0; if (xe > X1) xe = X1; if (xs >= xe) continue;
    int x = xs & ~3, live = 0; float py = yc - ay, px = x + .5f - ax; f4 z = S(za + zy * py + zx * px) + zr; float *zp = ZB + y * ST - X0; u32 *cp = FB + y * ST - X0; i4 X = I(x) + RAMPI;
    for (; x < xe; x += 4, X += 4, z += z4) {
      i4 m = (X >= xs) & (X < xe) & (z > ld(zp + x)); if (!any(m)) { if (live) for (int n = 0; n < N; n++) A[n] += t.s.dx[n] * 4.f; continue; } COUNT(nGroup++; nLane -= m[0] + m[1] + m[2] + m[3];)
      if (!live) { live = 1; if (!t.ready) slopes(&t, N, persp, a, b, c, ex, ey, gx, gy, iD); float fx = x + .5f - ax; for (int n = 0; n < N; n++) A[n] = S(t.a0[n] + t.s.dy[n] * py + t.s.dx[n] * fx) + t.ramp[n]; if (persp || mode != SOLID) rowOf(y); }
      f4 w = persp ? 1.f / vmax(z, S(1e-5f)) : S(0); for (int n = 0; n < N; n++) V[n] = persp ? A[n] * w : A[n]; dithX = x; C4 q = fn(V, w, x, y, &m, &t.s);
      if (mode == SOLID || mode == WET) { i4 v = pack(q.r, q.g, q.b); if (mode == WET) { i4 k = ri(sat4(q.a) * 255.f); u8 *wp = WB + y * ST - X0 + x; v |= (k > 0) & (i4)I((int)0x80000000); for (int i = 0; i < 4; i++) if (m[i]) wp[i] = (u8)k[i]; } if (mode == SOLID && WHO) { v |= I(0x40000000); u32 *ip = MB + y * ST - X0 + x; sti(ip, seli(m, I((int)WHO), ldi(ip))); } sti(cp + x, seli(m, v, ldi(cp + x))); st(zp + x, sel(m, z, ld(zp + x))); }
      else if (mode == EDGE) { i4 o = ldi(cp + x); C4 d = unpack(o); sti(cp + x, seli(m, pack(mix4(d.r, q.r, q.a), mix4(d.g, q.g, q.a), mix4(d.b, q.b, q.a)), o)); }
      else { i4 o = ldi(cp + x); f4 R = CV(o & 255), G = CV((o >> 8) & 255), B = CV((o >> 16) & 255), k1 = mode == ADD ? S(1) : 1.f - q.a; const f4 top = S(255); R = vmin(R * k1 + q.r * 255.f, top); G = vmin(G * k1 + q.g * 255.f, top); B = vmin(B * k1 + q.b * 255.f, top); sti(cp + x, seli(m, ri(R) | (ri(G) << 8) | (ri(B) << 16) | (o & (i4)I((int)0xff000000)), o)); }
      for (int n = 0; n < N; n++) A[n] += t.s.dx[n] * 4.f;
    }
  }
}
#define PAINTER(name, fn, N, persp, mode) NOINL void name(int a, int b, int c) { triIn(fn, N, persp, mode, a, b, c); }

NOINL int cutNear(int a, int b, int c, int N) { // what lies behind the eye goes; returns the number of corners, which start at ROOM
  int v[3] = { a, b, c }, n = 0; for (int i = 0; i < 3; i++) { int p = v[i], q = v[(i + 1) % 3]; float wp = VW[p], wq = VW[q]; if (wp >= nearCut) { int o = ROOM + n++; VR[o] = VR[p]; VU[o] = VU[p]; VW[o] = wp; for (int k = 0; k < N; k++) CUT[k][o - ROOM] = VA[k][p]; } if ((wp >= nearCut) != (wq >= nearCut)) { int o = ROOM + n++; float t = (nearCut - wp) / (wq - wp); VR[o] = mix1(VR[p], VR[q], t); VU[o] = mix1(VU[p], VU[q], t); VW[o] = nearCut; for (int k = 0; k < N; k++) CUT[k][o - ROOM] = mix1(VA[k][p], VA[k][q], t); } }
  for (int i = 0; i < n; i++) { int o = ROOM + i; float iw = 1.f / VW[o]; VX[o] = CX + VR[o] * iw * KX; VY[o] = CY - VU[o] * iw * KY; VZ[o] = iw; } return n;
}
INL int boxOut(int a, int b, int c) { float x0 = VX[a], x1 = VX[b], x2 = VX[c], lo = fmin1(x0, fmin1(x1, x2)), hi = fmax1(x0, fmax1(x1, x2)); if (hi <= X0 || lo >= X1) return 1; float y0 = VY[a], y1 = VY[b], y2 = VY[c], top = fmin1(y0, fmin1(y1, y2)), low = fmax1(y0, fmax1(y1, y2)); if (low <= 0 || top >= H) return 1; return ceili(lo - .5f) >= ceili(hi - .5f) || ceili(top - .5f) >= ceili(low - .5f); }
/** side: 0 both, 1 only fronts, -1 only backs. */
INL void tri(TriFn f, const int N, int side, int a, int b, int c) {
  COUNT(nTri++;)
  float wa = VW[a], wb = VW[b], wc = VW[c]; int in = (wa >= nearCut) + (wb >= nearCut) + (wc >= nearCut); if (!in) return;
  if (in < 3) { int n = cutNear(a, b, c, N); float *keep[MOSTA]; for (int k = 0; k < N; k++) { keep[k] = VA[k]; VA[k] = CUT[k] - ROOM; } for (int i = 2; i < n; i++) { int p = ROOM, q = ROOM + i - 1, r = ROOM + i; if (side) { float A = (VX[q] - VX[p]) * (VY[r] - VY[p]) - (VX[r] - VX[p]) * (VY[q] - VY[p]); if (side > 0 ? A >= 0 : A <= 0) continue; } if (!boxOut(p, q, r)) f(p, q, r); } for (int k = 0; k < N; k++) VA[k] = keep[k]; return; }
  if (side) { float A = (VX[b] - VX[a]) * (VY[c] - VY[a]) - (VX[c] - VX[a]) * (VY[b] - VY[a]); if (side > 0 ? A >= 0 : A <= 0) return; } if (!boxOut(a, b, c)) f(a, b, c);
}

// ---- what can be seen from here at all: our columns as a wedge
static struct { float x[4], y[4], z[4]; } wedge;
static void wedgeSet(int x0, int x1) { float l = (x0 - CX) * IKX, r = (x1 - CX) * IKX, above = CY * IKY, below = (H - CY) * IKY, n; const float *p[4]; (void)p; float a[4][3]; for (int i = 0; i < 3; i++) { a[0][i] = F.R[i] - F.D[i] * l; a[1][i] = F.D[i] * r - F.R[i]; a[2][i] = F.D[i] * above - F.U[i]; a[3][i] = F.U[i] + F.D[i] * below; } for (int k = 0; k < 4; k++) { n = 1.f / root1(a[k][0] * a[k][0] + a[k][1] * a[k][1] + a[k][2] * a[k][2]); wedge.x[k] = a[k][0] * n; wedge.y[k] = a[k][1] * n; wedge.z[k] = a[k][2] * n; } }
INL int inWedge(float x, float y, float z, float r) { return !any(ld(wedge.x) * x + ld(wedge.y) * y + ld(wedge.z) * z < -r); }
