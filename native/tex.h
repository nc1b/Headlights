// Pictures with all their smaller versions, and ways to look at them.
typedef struct { int w, h, n, levels, linear; u32 *px; u32 off[14], layer; } Tex; // off: where each size starts; layer: pixels of one layer with all its sizes
static Tex *texs[4096]; static Tex white1;
static u32 whitePx[2] = { 0xffffffff, 0xffffffff };
static u8 toRoot[256]; // sRGB to the root of light, so that a pixel times itself is light

static void texNew(u32 id, int w, int h, int n, int mips, int linear) {
  Tex *t = texs[id] = zero(sizeof(Tex)); t->w = w; t->h = h; t->n = n; t->linear = linear; int a = w, b = h; u32 at = 0; for (;;) { t->off[t->levels++] = at; at += a * b; if (!mips || (a == 1 && b == 1) || t->levels >= 13) break; a = a > 1 ? a >> 1 : 1; b = b > 1 ? b >> 1 : 1; } t->layer = at; t->px = zero(at * n * 4 + 16);
}
static void texFree(u32 id) { Tex *t = texs[id]; if (t) { give(t->px); give(t); texs[id] = 0; } }
static void texPart(u32 id, int layer, u32 at, const u32 *src, u32 n) { Tex *t = texs[id]; if (!t || layer < 0 || layer >= t->n || at + n > (u32)(t->w * t->h)) return; u32 *d = t->px + (u32)layer * t->layer + at; if (t->linear) for (u32 i = 0; i < n; i++) { u32 v = src[i]; d[i] = toRoot[v & 255] | toRoot[(v >> 8) & 255] << 8 | toRoot[(v >> 16) & 255] << 16 | (v & 0xff000000u); } else memcpy(d, src, n * 4); }
static void texFill(u32 id, int layer, const u32 *src) { if (texs[id]) texPart(id, layer, 0, src, texs[id]->w * texs[id]->h); }
static void texShrink(Tex *t) {
  for (int l = 0; l < t->n; l++) { u32 *p = t->px + (u32)l * t->layer; int w = t->w, h = t->h; for (int k = 1; k < t->levels; k++) { const u32 *s = p + t->off[k - 1]; u32 *d = p + t->off[k]; int a = w > 1 ? w >> 1 : 1, b = h > 1 ? h >> 1 : 1, ox = w > 1, oy = h > 1; for (int y = 0; y < b; y++) for (int x = 0; x < a; x++) { const u32 *q = s + (y << oy) * w + (x << ox); u32 c0 = q[0], c1 = q[ox], c2 = q[oy * w], c3 = q[oy * w + ox]; u32 rb = (c0 & 0xff00ff) + (c1 & 0xff00ff) + (c2 & 0xff00ff) + (c3 & 0xff00ff) + 0x20002, ga = ((c0 >> 8) & 0xff00ff) + ((c1 >> 8) & 0xff00ff) + ((c2 >> 8) & 0xff00ff) + ((c3 >> 8) & 0xff00ff) + 0x20002; d[y * a + x] = ((rb >> 2) & 0xff00ff) | (((ga >> 2) & 0xff00ff) << 8); } w = a; h = b; } }
}
INL const Tex *texOf(u32 id) { const Tex *t = id < 4096 ? texs[id] : 0; return t ? t : &white1; }
INL u4 fetch(const u32 *p, i4 k) { return (u4){ p[k[0]], p[k[1]], p[k[2]], p[k[3]] }; }
INL C4 bytes4(u4 t) { const float k = 1.f / 255.f; return (C4){ CV((i4)(t & 255u)) * k, CV((i4)((t >> 8) & 255u)) * k, CV((i4)((t >> 16) & 255u)) * k, CV((i4)(t >> 24)) * k }; }
/** Which size fits, if one of our points covers this many (squared) pixels of the picture. */
INL int levelOf(float r2, int most) { union { float f; int i; } u = { r2 * FINE2 }; int e = ((u.i >> 23) - 126) >> 1; return e < 0 ? 0 : e > most ? most : e; }
/** Nearest pixel of a repeating picture whose sides are powers of two. */
INL u4 tileAt(const Tex *t, const u32 *px, int l, f4 u, f4 v, int y) { int w = t->w >> l, h = t->h >> l; if (w < 1) w = 1; if (h < 1) h = 1; i4 a = ri(u * (float)w - .5f + dith(y)) & (w - 1), b = ri(v * (float)h - .5f + dith2(y)) & (h - 1); return fetch(px + t->off[l], b * w + a); }
/** Four neighbours mixed; repeating or stopping at the edges. */
INL C4 mixAt(const Tex *t, const u32 *px, int l, f4 u, f4 v, int repeat) {
  int w = t->w >> l, h = t->h >> l; if (w < 1) w = 1; if (h < 1) h = 1; f4 x = u * (float)w - .5f, y = v * (float)h - .5f, fx = fl4(x), fy = fl4(y); i4 a = ri(fx), b = ri(fy), c = a + 1, d = b + 1; if (repeat == 2) { const i4 r = I(h - 1), o = I(0); a &= w - 1; c &= w - 1; b = seli(b < o, o, seli(b > r, r, b)); d = seli(d < o, o, seli(d > r, r, d)); } /* only around */ else if (repeat) { a &= w - 1; c &= w - 1; b &= h - 1; d &= h - 1; } else { i4 q = I(w - 1), r = I(h - 1), o = I(0); a = seli(a < o, o, seli(a > q, q, a)); c = seli(c < o, o, seli(c > q, q, c)); b = seli(b < o, o, seli(b > r, r, b)); d = seli(d < o, o, seli(d > r, r, d)); }
  i4 wx = ri((x - fx) * 16.f), wy = ri((y - fy) * 16.f), w3 = wx * wy, w1 = (wx << 4) - w3, w2 = (wy << 4) - w3, w0 = 256 - w1 - w2 - w3; const u32 *p = px + t->off[l]; b *= w; d *= w; u4 t0 = fetch(p, b + a), t1 = fetch(p, b + c), t2 = fetch(p, d + a), t3 = fetch(p, d + c);
  u4 m = (u4){ 0xff00ff, 0xff00ff, 0xff00ff, 0xff00ff }, rb = (t0 & m) * (u4)w0 + (t1 & m) * (u4)w1 + (t2 & m) * (u4)w2 + (t3 & m) * (u4)w3, ga = ((t0 >> 8) & m) * (u4)w0 + ((t1 >> 8) & m) * (u4)w1 + ((t2 >> 8) & m) * (u4)w2 + ((t3 >> 8) & m) * (u4)w3; const float k = 1.f / 65280.f; return (C4){ CV((i4)(rb & 0xffffu)) * k, CV((i4)(ga & 0xffffu)) * k, CV((i4)(rb >> 16)) * k, CV((i4)(ga >> 16)) * k };
}
