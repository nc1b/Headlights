// The drawing engine for computers whose browser gives a page no 3D (no graphics card, or the school has switched it off): everything that src/gl/ asks a graphics card for, worked out by the processor alone.
// Several copies of it run side by side, each in a thread of its own, each for some columns of the picture. The page sends a list of orders (src/soft/gfx.js), this file carries them out.
// Built by native/build.sh into assets/engine.wasm.
#define OUT __attribute__((visibility("default")))
#include "base.h"
#include "light.h"
#include "tex.h"
#include "raster.h"
#include "mesh.h"
#include "shade.h"
#include "sky.h"
#include "fine.h"
#include "land.h"
#include "plants.h"
#include "cars.h"
#include "bodies.h"
#include "things.h"
#include "bits.h"

enum { OP_END, OP_BUFFER, OP_FREEBUF, OP_VAO, OP_FREEVAO, OP_TEX, OP_FILL, OP_MIPS, OP_NONE, OP_FREETEX, OP_FRAME, OP_VIEW, OP_DRAW, OP_RESOLVE, OP_SIDE, OP_PART, OP_FILLPART, OP_FORGET, OP_MASK, OP_HIDE, OP_FILM, OP_WHOLE, OP_CRISP, OP_SHADE, OP_SUN, OP_KINDS, OP_WALLS };
enum { NOTHING, GROUND, ROAD, WATER, PLANT, REAL, CARD, CAR, BLOT, FLARE, BODY, THING, BEAM, BITS, DROPS };
static u8 *orders; static u32 ordersRoom, viewRoom; static int ready;

static void setup(void) {
  ready = 1; for (int i = 0; i < 256; i++) { float s = i / 255.f, l = s <= .04045f ? s / 12.92f : pow1((s + .055f) / 1.055f, 2.4f); toRoot[i] = (u8)(root1(l) * 255.f + .5f); }
  white1.w = white1.h = white1.n = white1.levels = 1; white1.layer = 1; white1.at = onlyAt; white1.px = whitePx; rasterInit(); grainInit(); skyInit(); envInit(); layers = take(ROOM);
}
/** w, h: the whole picture in our points. x0 .. x1: the columns that we draw. fineIs: see fineBegin(). */
static void view(int w, int h, int x0, int x1, const u32 *fineIs) {
  aim(w, h); fineBegin(fineIs); if (Fine.W) { float *z = ZP; const u32 r = zpRoom; ZP = ZB; ZB = z; zpRoom = zbRoom; zbRoom = r; Before.w = Before.nextW; Before.h = Before.nextH; Before.x0 = Before.nextX0; Before.st = Before.nextSt; Before.jx = Before.nextJx; Before.jy = Before.nextJy; Before.nextW = w; Before.nextH = h; Before.nextX0 = x0; Before.nextSt = x1 - x0; Before.nextJx = Fine.jx; Before.nextJy = Fine.jy; } X0 = x0; X1 = x1; ST = x1 - x0; const u32 n = ST * H; if (n > viewRoom) { give(FB); give(WB); give(MB); FB = take(n * 4 + TAIL * 4 + 64); WB = take(n + 64); MB = take(n * 4 + 64); viewRoom = n; } if (n > zbRoom) { give(ZB); ZB = take(n * 4 + 64); zbRoom = n; }
  memset(ZB, 0, n * 4); memset(FB, 0, n * 4); memset(topOf, 0, sizeof topOf); mirrorOn = w > 64; nearCut = F.near; waterAt = -1e9f; wedgeSet(x0, x1); if (w > 64) houses = 0; /* not for the small pictures that the paint shows */
}
static u8 *mask; static int maskW, maskH; // what the cockpit covers
static u32 inSight; // how many points were left to draw
/** Takes away what the cockpit covers. */
static void hide(void) {
  for (int i = 0; i < 2048; i++) topOf[i] = 0; inSight = ST * H; if (!mask) return; inSight = 0;
  for (int y = 0; y < H; y++) {
    float *z = ZB + y * ST; const u8 *a = mask + imax(y - 1, 0) * maskH / H * maskW, *b = mask + imin(((y + 2) * maskH - 1) / H, maskH - 1) * maskW; // one more all around, because the picture is shifted by parts of a point
    for (int x = 0; x < ST; x++) { const int p = imax(x + X0 - 1, 0) * maskW / W, q = imin(((x + X0 + 2) * maskW - 1) / W, maskW - 1); if (a[p] & a[q] & b[p] & b[q]) z[x] = 1e9f; } int n = 0; for (int x = 0; x < ST; x++) n += z[x] < 1e8f; inSight += n;
  }
  const int mid = imin(imax((int)CY, 0), H); for (int x = 0; x < ST; x += 4) { int y = mid; while (y > 0 && ZB[(y - 1) * ST + x] < 1e8f) y--; if ((x >> 2) < 2048) topOf[x >> 2] = y; }
}
/** Something stands in the shade: only this share of the sun reaches it (src/world/shade.js). -1: back in the open. */
static void shaded(float k) { static float all[3]; if (k < 0) { memcpy(F.sunCol, all, 12); return; } memcpy(all, F.sunCol, 12); for (int i = 0; i < 3; i++) F.sunCol[i] *= k; }
static void draw(const u32 *o) { // program, corners, first, count, copies, side + 1, edges only?, first copy, four pictures, numbers
  u32 prog = o[0], first = o[2], count = o[3], copies = o[4], from = o[7]; int side = (int)o[5] - 1, extra = o[6]; const u32 *tex = o + 8; const float *u = (const float *)(o + 13); Vao *v = o[1] < MOSTID ? vaos[o[1]] : 0; const u8 *inst = 0; u32 stride = prog == BITS ? 36 : 16;
  if (prog == PLANT || prog == CARD || prog == BITS) { if (!v) return; int b = v->a[prog == BITS ? 1 : 5].buf; if (b < 0 || b >= MOSTID || !bufs[b].p) return; if ((from + copies) * stride > bufs[b].n) return; inst = bufs[b].p + from * stride; }
  switch (prog) {
    case GROUND: if (v) drawGround(v, first, count, u, tex); break;
    case ROAD: if (v) drawRoad(v, first, count, u, tex, extra); break;
    case WATER: drawWater(u, tex); break;
    case PLANT: drawPlants(v, first, count, inst, copies, u, tex); break;
    case CARD: drawCards(inst, copies, u, tex); break;
    case REAL: if (v) { WHO = (u32)moved((o[1] * 31 + prog) * 1000003u + first, u) << 24; shaded(SU.on ? 1.f : u[103]); drawReal(v, first, count, u, tex, side); shaded(-1); WHO = 0; } break;
    case CAR: if (v) { WHO = extra ? 0 : (u32)moved((o[1] * 31 + prog) * 1000003u + first, u) << 24; shaded(SU.on ? 1.f : u[288]); drawCar(v, first, count, u, tex, side, extra); shaded(-1); WHO = 0; } break;
    case BLOT: drawBlot(u); break;
    case FLARE: drawFlare(u); break;
    case BODY: if (v) { WHO = (u32)moved((o[1] * 31 + prog) * 1000003u + first, u) << 24; shaded(sunOn(u[12], u[13], u[14] + 1.1f, u[427])); drawBody(v, first, count, u, tex); shaded(-1); WHO = 0; } break;
    case THING: if (v) drawThing(v, first, count, u, tex, side); break;
    case BEAM: drawBeam(u); break;
    case BITS: drawBits(inst, copies, u, tex); break;
    case DROPS: drawDrops(count / 6, u); break;
  }
}
#ifdef TIMES // only in the native program: where does the time go?
#include <x86intrin.h>
static unsigned long long spent[16], calls[16], cnt[16][4], least[16]; static void drawT(const u32 *o) { unsigned long long t = __rdtsc(), a = nTri, b = nPaint, c = nGroup, d = nLane; draw(o); int k = o[0]; spent[k] += __rdtsc() - t; calls[k]++; cnt[k][0] += nTri - a; cnt[k][1] += nPaint - b; cnt[k][2] += nGroup - c; cnt[k][3] += nLane - d; }
#define draw drawT
#endif
/** Room for the next list of orders. */
OUT u8 *need(u32 bytes) { if (!ready) setup(); if (bytes > ordersRoom || (ordersRoom > 3000000 && bytes < ordersRoom / 8)) { /* a long list of pictures is rare: its room is not kept */ give(orders); ordersRoom = bytes + bytes / 4; orders = take(ordersRoom + 64); } return orders; }
#ifdef TIMES
#define TIMED(k, x) { unsigned long long t = __rdtsc(); x; spent[k] += __rdtsc() - t; calls[k]++; }
#else
#define TIMED(k, x) x
#endif
OUT void run(u32 bytes) {
  const u32 *o = (const u32 *)orders, *end = o + bytes / 4; while (o < end) switch (*o++) {
    case OP_BUFFER: bufSet(o[0], (const u8 *)(o + 2), o[1]); o += 2 + ((o[1] + 3) >> 2); break;
    case OP_FREEBUF: bufFree(o[0]); o++; break;
    case OP_VAO: { u32 id = o[0]; int n = o[2]; if (id < MOSTID) { vaoFree(id); Vao *v = vaos[id] = zero(sizeof(Vao)); v->ib = o[1]; for (int i = 0; i < 8; i++) v->a[i].buf = -1; for (int i = 0; i < n; i++) { const u32 *q = o + 3 + i * 8; if (q[0] < 8) { Attr *a = &v->a[q[0]]; a->buf = q[1]; a->n = q[2]; a->type = q[3]; a->norm = q[4]; a->stride = q[5]; a->off = q[6]; a->each = q[7]; } } } o += 3 + n * 8; break; }
    case OP_FREEVAO: vaoFree(o[0]); o++; break;
    case OP_TEX: if (o[0] < 4096) { texFree(o[0]); texNew(o[0], o[1], o[2], o[3], o[4], o[5]); } o += 6; break;
    case OP_FILL: if (o[0] < 4096) texFill(o[0], o[1], o + 3); o += 3 + o[2]; break;
    case OP_MIPS: if (o[0] < 4096 && texs[o[0]]) texShrink(texs[o[0]]); o++; break;
    case OP_FREETEX: if (o[0] < 4096) texFree(o[0]); o++; break;
    case OP_FRAME: readFrame((const float *)o); shadeEye(); o += 176; break;
    case OP_VIEW: view(o[0], o[1], o[2], o[3], o + 4); inSight = 0; o += 10; break;
    case OP_CRISP: sharpen = (int)o[0]; o++; break;
    case OP_SHADE: TIMED(3, shadeDraw(o)); o += 7 + o[3] * 15 + o[4] * 4 + (o[5] + o[6]) * 7; break;
    case OP_SUN: if (((const float *)o)[1] != SU.kx || ((const float *)o)[2] != SU.ky) wallsForget(); shadeSet(o); shadeEye(); o += 16; break;
    case OP_WALLS: wallsSet(o); o += 5 + o[0] * 6; break;
    case OP_KINDS: memcpy(SKB, o, 12); memcpy(SK, o + 3, sizeof SK); o += 3 + 384; break;
    case OP_DRAW: draw(o); o += 13 + o[12]; break;
    case OP_RESOLVE: TIMED(0, resolve(o[1] ? (const float *)(o + 5) : 0, o, o[2])); if (!o[2]) { TIMED(15, finish()); FB[ST * H + BOTH] = inSight ? inSight : (u32)(ST * H); } o += 5 + o[1]; break;
    case OP_SIDE: envFold(o[0]); o++; break;
    case OP_PART: bufPart(o[0], o[1], o[2], (const u8 *)(o + 4), o[3]); o += 4 + ((o[3] + 3) >> 2); break;
    case OP_FILLPART: if (o[0] < 4096) texPart(o[0], o[1], o[2], o + 4, o[3]); o += 4 + o[3]; break;
    case OP_FORGET: if (o[0] < MOSTID && vaos[o[0]]) { meshFree(vaos[o[0]]->mesh); vaos[o[0]]->mesh = 0; } o++; break;
    case OP_MASK: give(mask); mask = 0; maskW = o[0]; maskH = o[1]; if (o[2] && o[2] >= o[0] * o[1]) { mask = take(o[2] + 16); memcpy(mask, o + 3, o[2]); } o += 3 + ((o[2] + 3) >> 2); break;
    case OP_HIDE: hide(); break;
    case OP_WHOLE: memcpy(whole, o, sizeof whole); o += BOTH; break;
    case OP_FILM: give(cube); cubeN = o[0]; cube = take(cubeN * cubeN * cubeN * 4 + 16); memcpy(CF, o + 2, 24); memcpy(cube, o + 8, cubeN * cubeN * cubeN * 4); cubeK = (cubeN - 1) / *(const float *)(o + 1); o += 8 + cubeN * cubeN * cubeN; break;
    default: return;
  }
}
/** Forgets everything: another scene begins, from the start of the memory. A pointer that is forgotten here would later be given back, although its place belongs to somebody else by then: test/engine.mjs looks for such. */
OUT void wipe(void) {
#ifndef GUARDED
#ifdef __wasm__
  heapEnd = 0;
#endif
  wide = 0; smallAt = smallEnd = 0; memset(holes, 0, sizeof holes);
#endif
  memset(texs, 0, sizeof texs); memset(bufs, 0, sizeof bufs); memset(vaos, 0, sizeof vaos); memset(&envT, 0, sizeof envT); FB = 0; ZB = 0; WB = 0; memset(&late, 0, sizeof late); grey = 0; greyRoom = 0; viewRoom = 0; orders = 0; ordersRoom = 0; seen = 0; local = 0; seenRoom = 0; layers = 0; boneOf = 0; muchOf = 0; airN = 0; envHave = 0; ready = 0; mask = 0; cube = 0; zc = 0; zcRoom = 0; memset(whole, 0, sizeof whole); MB = 0; ZP = 0; zbRoom = zpRoom = 0; memset(&Before, 0, sizeof Before); memset(&Fine, 0, sizeof Fine); memset(own, 0, sizeof own); SU.on = 0; memset(&WL, 0, sizeof WL); memset(wallLit, 0, sizeof wallLit); wallMade = 0; for (int i = 0; i < 3; i++) { SM[i].h = 0; SM[i].x1 = SM[i].x0; } memset(rim, 0, sizeof rim); memset(rimRoom, 0, sizeof rimRoom); memset(looks, 0, sizeof looks); memset(moversN, 0, sizeof moversN); shown = edges = 0; shownRoom = edgesRoom = 0; cubicOk = specks = 0;
}
OUT u32 *depths(void) { return (u32 *)ZB; }
/** For the tests: how many bytes are in use. What a world took it has to give back, or the memory of a small computer is full after an evening. */
OUT u32 inUse(void) {
#if defined(__wasm__) && !defined(GUARDED)
  u32 left = smallEnd - smallAt; for (Hole *h = wide; h; h = h->next) left += h->size; for (int i = 0; i < 64; i++) for (Hole *h = holes[i]; h; h = h->next) left += ((4 + i % 4) << (i / 4)) + 15 & ~15u; return heapEnd - (((u32)&__heap_base + 63) & ~63u) - left;
#else
  return 0;
#endif
}
#ifndef __wasm__
#include <stdio.h>
#include <time.h>
__attribute__((noinline)) void last(u32 bytes) { run(bytes); __asm__ volatile(""); }
int main(int n, char **v) { // engine-native stream... : carries out recorded lists; the last one is timed and saved as a picture
  double t = 0; int rounds = 1; for (int i = 1; i < n; i++) { if (v[i][0] == '-') { rounds = atoi(v[i] + 1); continue; } FILE *f = fopen(v[i], "rb"); if (!f) return 1; fseek(f, 0, SEEK_END); u32 size = ftell(f); rewind(f); u8 *p = need(size); if (fread(p, 1, size, f) != size) return 1; fclose(f); 
#ifdef TIMES
    if (i == n - 1) { run(size); memset(spent, 0, sizeof spent); memset(calls, 0, sizeof calls); memset(cnt, 0, sizeof cnt); }
#endif
    for (int r = 0; r < (i == n - 1 ? rounds : 1); r++) { struct timespec a, b; clock_gettime(CLOCK_MONOTONIC, &a); if (i == n - 1) last(size); else run(size); clock_gettime(CLOCK_MONOTONIC, &b); 
#ifdef TIMES
      if (i == n - 1) { static unsigned long long was[16]; for (int k = 0; k < 16; k++) { unsigned long long d = spent[k] - was[k]; was[k] = spent[k]; if (!least[k] || d < least[k]) least[k] = d; } }
#endif
      t += i == n - 1 ? (b.tv_sec - a.tv_sec) * 1e3 + (b.tv_nsec - a.tv_nsec) / 1e6 : 0; } }
  { double all_ = 0; (void)all_;
#ifdef TIMES
    for (int k = 0; k < 16; k++) all_ += least[k] / 1e6;
#endif
    printf("%d x %d, %.2f ms on average, %.1f M cycles at best\n", ST, H, t / rounds, all_); }
#ifdef TIMES
  for (int i = 0; i < 16; i++) spent[i] = least[i] * rounds;
  { static const char *N[] = { "resolve", "ground", "road", "water", "plant", "real car", "card", "car", "blot", "flare", "body", "thing", "beam", "bits", "drops", "finish" }; for (int i = 0; i < 16; i++) if (calls[i]) printf("  %-8s %5llu calls %8.3f M cycles %7llu triangles %6llu painted %6llu groups %7llu pixels %6.0f cycles/group\n", N[i], calls[i] / rounds, spent[i] / 1e6 / rounds, cnt[i][0] / rounds, cnt[i][1] / rounds, cnt[i][2] / rounds, cnt[i][3] / rounds, cnt[i][2] ? (double)spent[i] / cnt[i][2] : 0.); }
#endif
  FILE *f = fopen("out.ppm", "wb"); fprintf(f, "P6 %d %d 255\n", ST, H); for (int i = 0; i < ST * H; i++) fwrite(FB + i, 1, 3, f); fclose(f); return 0;
}
#endif
