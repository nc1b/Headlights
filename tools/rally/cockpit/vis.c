// Which triangles can be seen in any pose from either seat?   vis poses.bin seats.u8 cabin(soup).f32 out.i32
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define W 1500
#define H 950
typedef struct { float e[3], t[3], th, tv; } Eye; static const Eye EY[2] = { { { .25f, -1, 1.24f }, { -.17f, .685f, .972f }, .90f, .57f }, { { -.365f, -.30f, 1.155f }, { -.365f, 1, .93f }, 1.04f, .66f } };
static void draw(const float *s, int nt, int base, float *z, int *id, const float *R, const float *U, const float *F, const float *E, float kx, float ky) {
  for (int t = 0; t < nt; t++, s += 9) { if (isnan(s[0])) continue; float x[3], y[3], w[3]; int bad = 0; for (int k = 0; k < 3; k++) { float a = s[k * 3] - E[0], b = s[k * 3 + 1] - E[1], c = s[k * 3 + 2] - E[2]; w[k] = a * F[0] + b * F[1] + c * F[2]; if (w[k] < .03f) { bad = 1; break; } x[k] = W * .5f + (a * R[0] + b * R[1] + c * R[2]) / w[k] * kx; y[k] = H * .5f - (a * U[0] + b * U[1] + c * U[2]) / w[k] * ky; } if (bad) continue;
    float A = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (A >= -1e-9f) continue; float iA = 1 / A; int xa = (int)ceilf(fminf(x[0], fminf(x[1], x[2])) - .5f), xb = (int)floorf(fmaxf(x[0], fmaxf(x[1], x[2])) - .5f), ya = (int)ceilf(fminf(y[0], fminf(y[1], y[2])) - .5f), yb = (int)floorf(fmaxf(y[0], fmaxf(y[1], y[2])) - .5f); if (xa < 0) xa = 0; if (ya < 0) ya = 0; if (xb > W - 1) xb = W - 1; if (yb > H - 1) yb = H - 1; float za = 1 / w[0], zb = 1 / w[1], zc = 1 / w[2];
    for (int j = ya; j <= yb; j++) for (int i = xa; i <= xb; i++) { float px = i + .5f, py = j + .5f, a = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) * iA, b = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) * iA, c = 1 - a - b; if (a < 0 || b < 0 || c < 0) continue; float q = a * za + b * zb + c * zc; if (q > z[j * W + i]) { z[j * W + i] = q; id[j * W + i] = base < 0 ? 0 : base + t + 1; } } }
}
int main(int n, char **v) {
  FILE *f = fopen(v[1], "rb"); int np, nt; if (fread(&np, 4, 1, f) != 1 || fread(&nt, 4, 1, f) != 1) return 1; float *P = malloc((size_t)np * nt * 36); if (fread(P, 36, (size_t)np * nt, f) != (size_t)np * nt) return 2; fclose(f); unsigned char *seat = malloc(nt); f = fopen(v[2], "rb"); if (fread(seat, 1, nt, f) != (size_t)nt) return 3; fclose(f); f = fopen(v[3], "rb"); fseek(f, 0, SEEK_END); int nc = ftell(f) / 36; rewind(f); float *C = malloc((size_t)nc * 36); if (fread(C, 36, nc, f) != (size_t)nc) return 4; fclose(f);
  int *out = calloc(nt * 2, 4); for (int e = 0; e < 2; e++) { const Eye *q = &EY[e]; float F[3], R[3], U[3], l = 0; for (int k = 0; k < 3; k++) { F[k] = q->t[k] - q->e[k]; l += F[k] * F[k]; } for (int k = 0; k < 3; k++) F[k] /= sqrtf(l); l = sqrtf(F[0] * F[0] + F[1] * F[1]); R[0] = F[1] / l; R[1] = -F[0] / l; R[2] = 0; U[0] = R[1] * F[2]; U[1] = -R[0] * F[2]; U[2] = R[0] * F[1] - R[1] * F[0]; float kx = W * .5f / q->th, ky = H * .5f / q->tv; float *z0 = calloc(W * H, 4); int *i0 = calloc(W * H, 4); draw(C, nc, -1, z0, i0, R, U, F, q->e, kx, ky);
#pragma omp parallel for schedule(dynamic)
    for (int p = 0; p < np; p++) { float *z = malloc(W * H * 4), *s = malloc((size_t)nt * 36); int *id = malloc(W * H * 4), *cnt = calloc(nt + 1, 4); memcpy(z, z0, W * H * 4); memcpy(id, i0, W * H * 4); memcpy(s, P + (size_t)p * nt * 9, (size_t)nt * 36); for (int t = 0; t < nt; t++) if (!(seat[t] & (1 << e))) s[t * 9] = NAN; draw(s, nt, 0, z, id, R, U, F, q->e, kx, ky); for (int i = 0; i < W * H; i++) if (id[i]) cnt[id[i]]++;
#pragma omp critical
      for (int t = 0; t < nt; t++) if (cnt[t + 1] > out[e * nt + t]) out[e * nt + t] = cnt[t + 1]; free(z); free(s); free(id); free(cnt); } }
  f = fopen(v[4], "wb"); fwrite(out, 4, nt * 2, f); fclose(f); return 0;
}
