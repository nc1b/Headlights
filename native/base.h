// Numbers four at a time, memory, and approximations that are good enough for light. Works with and without the vector unit (-msimd128), and as an ordinary program for the tests.
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16; typedef unsigned int u32; typedef unsigned long long u64; typedef int s32;
typedef float f4 __attribute__((vector_size(16)));
typedef s32 i4 __attribute__((vector_size(16)));
typedef u32 u4 __attribute__((vector_size(16)));
typedef float f4u __attribute__((vector_size(16), aligned(4)));
typedef s32 i4u __attribute__((vector_size(16), aligned(4)));
#define INL static inline __attribute__((always_inline))
#define NOINL static __attribute__((noinline))
#define N_ELEMENTS(a) ((int)(sizeof(a) / sizeof((a)[0])))

INL f4 S(float x) { return (f4){ x, x, x, x }; }
INL i4 I(int x) { return (i4){ x, x, x, x }; }
INL f4 ld(const float *p) { return *(const f4u *)p; }
INL void st(float *p, f4 v) { *(f4u *)p = v; }
INL i4 ldi(const void *p) { return *(const i4u *)p; }
INL void sti(void *p, i4 v) { *(i4u *)p = v; }
#ifdef __wasm_simd128__
#include <wasm_simd128.h>
INL f4 sel(i4 m, f4 a, f4 b) { return (f4)wasm_v128_bitselect((v128_t)a, (v128_t)b, (v128_t)m); }
INL i4 seli(i4 m, i4 a, i4 b) { return (i4)wasm_v128_bitselect((v128_t)a, (v128_t)b, (v128_t)m); }
INL int any(i4 m) { return wasm_v128_any_true((v128_t)m); }
INL int all(i4 m) { return wasm_i32x4_all_true((v128_t)m); }
INL f4 vmin(f4 a, f4 b) { return (f4)wasm_f32x4_pmin((v128_t)a, (v128_t)b); }
INL f4 vmax(f4 a, f4 b) { return (f4)wasm_f32x4_pmax((v128_t)a, (v128_t)b); }
INL f4 root(f4 x) { return (f4)wasm_f32x4_sqrt((v128_t)x); }
INL f4 fl4(f4 x) { return (f4)wasm_f32x4_floor((v128_t)x); }
#else
INL f4 sel(i4 m, f4 a, f4 b) { return (f4)(((i4)a & m) | ((i4)b & ~m)); }
INL i4 seli(i4 m, i4 a, i4 b) { return (a & m) | (b & ~m); }
INL int any(i4 m) { return (m[0] | m[1] | m[2] | m[3]) != 0; }
INL int all(i4 m) { return (m[0] & m[1] & m[2] & m[3]) != 0; }
INL f4 vmin(f4 a, f4 b) { return (f4){ a[0] < b[0] ? a[0] : b[0], a[1] < b[1] ? a[1] : b[1], a[2] < b[2] ? a[2] : b[2], a[3] < b[3] ? a[3] : b[3] }; }
INL f4 vmax(f4 a, f4 b) { return (f4){ a[0] > b[0] ? a[0] : b[0], a[1] > b[1] ? a[1] : b[1], a[2] > b[2] ? a[2] : b[2], a[3] > b[3] ? a[3] : b[3] }; }
INL f4 root(f4 x) { return (f4){ __builtin_sqrtf(x[0]), __builtin_sqrtf(x[1]), __builtin_sqrtf(x[2]), __builtin_sqrtf(x[3]) }; }
INL f4 fl4(f4 x) { return (f4){ __builtin_floorf(x[0]), __builtin_floorf(x[1]), __builtin_floorf(x[2]), __builtin_floorf(x[3]) }; }
#endif
#define CV(x) __builtin_convertvector(x, f4)
INL i4 ri(f4 x) { return (i4)(x + 12582912.f) - 0x4B400000; } // nearest whole number, for |x| < 2^22
INL f4 sat4(f4 x) { return vmin(vmax(x, S(0)), S(1)); }
INL f4 abs4(f4 x) { return (f4)((i4)x & 0x7fffffff); }
INL f4 mix4(f4 a, f4 b, f4 t) { return a + (b - a) * t; }
INL f4 smooth4(float a, float b, f4 x) { f4 t = sat4((x - a) * (1.f / (b - a))); return t * t * (3.f - 2.f * t); }
INL f4 smoothv(f4 a, f4 b, f4 x) { f4 t = sat4((x - a) / (b - a)); return t * t * (3.f - 2.f * t); }
INL f4 step4(float a, f4 x) { return sel(x >= a, S(1), S(0)); }
INL f4 fract4(f4 x) { return x - fl4(x); }
INL float hsum(f4 x) { return x[0] + x[1] + x[2] + x[3]; }
INL float fmin1(float a, float b) { return a < b ? a : b; }
INL float fmax1(float a, float b) { return a > b ? a : b; }
INL float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
INL float mix1(float a, float b, float t) { return a + (b - a) * t; }
INL float smooth1(float a, float b, float x) { float t = clampf((x - a) / (b - a), 0, 1); return t * t * (3.f - 2.f * t); }
INL float root1(float x) { return __builtin_sqrtf(x); }
INL float abs1(float x) { return __builtin_fabsf(x); }
typedef s16 h8 __attribute__((vector_size(16)));
#ifdef __wasm_simd128__
INL h8 lo8(h8 a, h8 b) { return (h8)wasm_i16x8_min((v128_t)a, (v128_t)b); }
INL h8 hi8(h8 a, h8 b) { return (h8)wasm_i16x8_max((v128_t)a, (v128_t)b); }
#else
INL h8 lo8(h8 a, h8 b) { h8 m = a < b; return (a & m) | (b & ~m); }
INL h8 hi8(h8 a, h8 b) { h8 m = a > b; return (a & m) | (b & ~m); }
#endif
INL float floor1(float x) { return __builtin_floorf(x); }
INL int ceili(float x) { return (int)__builtin_ceilf(x); }
INL int floori(float x) { return (int)__builtin_floorf(x); }
INL int imin(int a, int b) { return a < b ? a : b; }
INL int imax(int a, int b) { return a > b ? a : b; }
INL f4 exp4(f4 x) { f4 t = vmin(vmax(x * 1.44269504f, S(-120.f)), S(120.f)), r = t + 12582912.f; i4 i = (i4)r - 0x4B400000; f4 f = t - (r - 12582912.f), p = 1.f + f * (.693147f + f * (.240227f + f * (.0555f + f * .0096f))); return (f4)((i4)p + (i << 23)); }
INL f4 log24(f4 x) { i4 b = (i4)x; f4 e = CV((b >> 23) - 127), m = (f4)((b & 0x7fffff) | 0x3f800000), a = m - 1.f, c = m - 2.f, d = m - 1.5f; return e + a + a * c * (-0.3396731f + d * (0.1525794f + d * (-0.0824939f + d * 0.0453073f))); } // exact where one power of two meets the next
INL f4 pow4(f4 x, f4 p) { return exp4(log24(vmax(x, S(1e-12f))) * (p * .69314718f)); }
INL f4 pow4s(f4 x, float p) { return pow4(x, S(p)); }
INL f4 bell(f4 x) { f4 t = vmax(1.f - x * .0625f, S(0)); t *= t; t *= t; t *= t; return t * t; } // about exp(-x), and nothing from 16 on
INL f4 sin4(f4 x) { x = x * .15915494f; x = x - fl4(x + .5f); f4 y = x * (8.f - 16.f * abs4(x)); return y * (.776f + .224f * abs4(y)); }
INL float sin1(float x) { x *= .15915494f; x -= floor1(x + .5f); float y = x * (8.f - 16.f * abs1(x)); return y * (.776f + .224f * abs1(y)); }
INL float cos1(float x) { return sin1(x + 1.57079633f); }
INL float exp1(float x) { return exp4(S(x))[0]; }
INL float pow1(float x, float p) { return pow4(S(x), S(p))[0]; }
INL float atan21(float y, float x) { float a = abs1(x), b = abs1(y), m = fmin1(a, b) / fmax1(fmax1(a, b), 1e-12f), s = m * m, r = m * (.99997726f + s * (-.33262347f + s * (.19354346f + s * (-.11643287f + s * (.05265332f - s * .01172120f))))); if (b > a) r = 1.57079633f - r; if (x < 0) r = 3.14159265f - r; return y < 0 ? -r : r; }

// ---- memory
#ifdef __wasm__
void *memset(void *d, int c, __SIZE_TYPE__ n) { u8 *p = d; while (n && ((__SIZE_TYPE__)p & 3)) { *p++ = c; n--; } u32 w = (u8)c * 0x01010101u; for (; n >= 4; n -= 4, p += 4) *(volatile u32 *)p = w; while (n--) *p++ = c; return d; }
void *memcpy(void *d, const void *s, __SIZE_TYPE__ n) { u8 *a = d; const u8 *b = s; for (; n >= 16; n -= 16, a += 16, b += 16) sti(a, ldi(b)); while (n--) { *a++ = *b++; __asm__ volatile(""); } return d; }
void *memmove(void *d, const void *s, __SIZE_TYPE__ n) { u8 *a = d; const u8 *b = s; if (a <= b || a >= b + n) return memcpy(d, s, n); while (n--) { a[n] = b[n]; __asm__ volatile(""); } return d; }
extern u8 __heap_base; static u32 heapEnd; // up to here it is in our lists
/** Adds to the end of the memory: at least n more; how much it was goes into *got. */
static u8 *grown(u32 n, u32 *got) { if (!heapEnd) { heapEnd = ((u32)&__heap_base + 63) & ~63u; const u32 left = ((u32)__builtin_wasm_memory_size(0) << 16) - heapEnd; if (left >= n) { u8 *p = (u8 *)heapEnd; heapEnd += left; *got = left; return p; } } u32 pages = (n >> 16) + 33; if (__builtin_wasm_memory_grow(0, pages) == (__SIZE_TYPE__)-1) { pages = (n >> 16) + 1; if (__builtin_wasm_memory_grow(0, pages) == (__SIZE_TYPE__)-1) __builtin_trap(); } const u32 now = (u32)__builtin_wasm_memory_size(0) << 16; u8 *p = (u8 *)heapEnd; *got = now - heapEnd; heapEnd = now; return p; }
#else
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
static u8 *grown(u32 n, u32 *got) { static u8 *all, *end; if (!all) { all = end = mmap(0, 1ull << 32, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0); } n = (n + 0x3fffff) & ~0x1fffffu; u8 *p = end; end += n; *got = n; return p; }
#endif
#ifdef GUARDED // every piece on its own, so that the address sanitizer sees what goes over its edge
static void *take(u32 n) { return aligned_alloc(64, (n + 127) & ~63u); }
static void give(void *p) { free(p); }
#else
/* Large pieces lie in the order of their addresses in one list; neighbours that are both free become one again. Without that every new world would need fresh room, because its pictures are a little larger or smaller than those of the last one. */
#define LARGE 16384
typedef struct Hole { struct Hole *next; u32 size; } Hole;
static Hole *holes[64], *wide; static u8 *smallAt, *smallEnd; // small pieces by size, four sizes per doubling; large ones; where the next small one comes from
static void putBack(Hole *h) { Hole **at = &wide, *was = 0; while (*at && *at < h) { was = *at; at = &was->next; } h->next = *at; *at = h; if (h->next && (u8 *)h + h->size == (u8 *)h->next) { h->size += h->next->size; h->next = h->next->next; } if (was && (u8 *)was + was->size == (u8 *)h) { was->size += h->size; was->next = h->next; } }
static u8 *large(u32 room) { Hole **best = 0; for (int go = 0; go < 2; go++) { u32 least = 0xffffffffu; for (Hole **at = &wide; *at; at = &(*at)->next) if ((*at)->size >= room && (*at)->size < least) { best = at; least = (*at)->size; if (least == room) break; } if (best) break; u32 got; Hole *h = (Hole *)grown(room, &got); h->size = got; putBack(h); } Hole *h = *best; if (h->size - room >= LARGE) { Hole *rest = (Hole *)((u8 *)h + room); rest->size = h->size - room; rest->next = h->next; *best = rest; } else { room = h->size; *best = h->next; } ((u32 *)h)[0] = 255; ((u32 *)h)[1] = room; return (u8 *)h; }
static u32 roomOf(u32 n, int *bin) { n += 16; if (n < 64) n = 64; int k = 29 - __builtin_clz(n - 1); u32 q = ((n - 1) >> k) - 3; *bin = k * 4 + q; return (4 + q) << k; }
static void *take(u32 n) { if (n > LARGE - 16) return large((n + 16 + 63) & ~63u) + 16; int bin; const u32 room = (roomOf(n, &bin) + 15) & ~15u; Hole *h = holes[bin]; u8 *p; if (h) { holes[bin] = h->next; p = (u8 *)h; } else { if (!smallAt || smallAt + room > smallEnd) { smallAt = large(1 << 18); smallEnd = smallAt + ((u32 *)smallAt)[1]; smallAt += 64; } p = smallAt; smallAt += room; } *(int *)p = bin; return p + 16; }
static void give(void *q) { if (!q) return; u8 *p = (u8 *)q - 16; const int bin = *(int *)p; Hole *h = (Hole *)p; if (bin == 255) { h->size = ((u32 *)p)[1]; putBack(h); return; } h->next = holes[bin]; holes[bin] = h; }
#endif
static void *zero(u32 n) { void *p = take(n); memset(p, 0, n); return p; }
