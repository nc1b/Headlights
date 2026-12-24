// How many pixels of every triangle can be seen from outside, over many directions.   see soup.f32 out.i32
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define N 1500
int main(int c, char **v) { (void)c; FILE *f = fopen(v[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f) / 36; rewind(f); float *P = malloc(n * 36); if (fread(P, 36, n, f) != (size_t)n) return 1; fclose(f); int *best = calloc(n, 4); const float R = 2.5f, C[3] = { 0, .08f, .8f };
#pragma omp parallel
  { float *z = malloc(N * N * 4); int *id = malloc(N * N * 4), *cnt = malloc(n * 4);
#pragma omp for schedule(dynamic)
    for (int q = 0; q < 92; q++) { float el = q < 32 ? 3 : q < 60 ? 20 : q < 80 ? 42 : q < 91 ? 65 : 89, az = q * 2.399963f; if (q < 32) az = q * 6.2831853f / 32; el *= .0174533f; float d[3] = { -sinf(az) * cosf(el), -cosf(az) * cosf(el), -sinf(el) }, r[3] = { -d[1], d[0], 0 }, l = sqrtf(r[0] * r[0] + r[1] * r[1]); r[0] /= l; r[1] /= l; float u[3] = { r[1] * d[2] - r[2] * d[1], r[2] * d[0] - r[0] * d[2], r[0] * d[1] - r[1] * d[0] }; for (int i = 0; i < N * N; i++) { z[i] = 1e9f; id[i] = -1; }
      for (long t = 0; t < n; t++) { float x[3], y[3], w[3]; for (int k = 0; k < 3; k++) { const float *p = P + t * 9 + k * 3; float a = p[0] - C[0], b = p[1] - C[1], e = p[2] - C[2]; x[k] = ((a * r[0] + b * r[1] + e * r[2]) / R * .5f + .5f) * N; y[k] = (.5f - (a * u[0] + b * u[1] + e * u[2]) / R * .5f) * N; w[k] = a * d[0] + b * d[1] + e * d[2]; } float A = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (A >= 0) continue; /* only fronts */ float iA = 1 / A; int xa = fmaxf(0, ceilf(fminf(x[0], fminf(x[1], x[2])) - .5f)), xb = fminf(N - 1, floorf(fmaxf(x[0], fmaxf(x[1], x[2])) - .5f)), ya = fmaxf(0, ceilf(fminf(y[0], fminf(y[1], y[2])) - .5f)), yb = fminf(N - 1, floorf(fmaxf(y[0], fmaxf(y[1], y[2])) - .5f)); for (int Y = ya; Y <= yb; Y++) for (int X = xa; X <= xb; X++) { float px = X + .5f, py = Y + .5f, a = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) * iA, b = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) * iA, e = 1 - a - b; if (a < 0 || b < 0 || e < 0) continue; float D = a * w[0] + b * w[1] + e * w[2]; int i = Y * N + X; if (D < z[i]) { z[i] = D; id[i] = t; } } }
      memset(cnt, 0, n * 4); for (int i = 0; i < N * N; i++) if (id[i] >= 0) cnt[id[i]]++;
#pragma omp critical
      for (long t = 0; t < n; t++) if (cnt[t] > best[t]) best[t] = cnt[t]; } }
  f = fopen(v[2], "wb"); fwrite(best, 4, n, f); fclose(f); return 0; }
