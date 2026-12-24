"""The cloth of the people -> assets/clothes.webp.      python3 tools/people/cloth.py <unpacked pack> <folder that make.py wrote the patterns into> <font.ttf> assets [--look file]
Patterns, folds and seams of the everyday clothes: MakeHuman's free models (CC0). The race suit is painted here, after the one that the driver of RallyBench wears (CC BY 4.0, @matthewabides).
A point says how much of three colours it has: red = the colour of this piece, green = the second colour one has chosen, blue = white. Each as the root of (share / 1.6). So everything can have any colours, and light on folds is part of it.
From the left: race suit (1024 x 1024); sweater and jacket, below T-shirt and overalls (512 x 512 each)."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
PACK, RAW, FONT, OUT = sys.argv[1:5]; F = np.float32
unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def spread(d, K): # what lies on each point of the pattern: place, direction of the surface, how it runs on to the right and up
    P, T, U, vt = d['P'].astype(F), d['T'], d['U'], d['vt'].astype(F); fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P); [np.add.at(N, T[:, k], fn) for k in range(3)]; N = unit(N); q = np.stack([vt[:, 0] % 1.0000001, 1 - vt[:, 1] % 1.0000001], 1) * K
    pos, nor, tu, tv, who = np.zeros((K, K, 3), F), np.zeros((K, K, 3), F), np.zeros((K, K, 3), F), np.zeros((K, K, 3), F), np.full((K, K), -1, np.int32)
    for i, (t, u) in enumerate(zip(T, U)):
        a, b, c = q[u]; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-6: continue
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1, K - 1); X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / D; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / D; w0 = 1 - w1 - w2; m = (w0 >= -.02) & (w1 >= -.02) & (w2 >= -.02)
        if not m.any(): continue
        yy, xx = np.nonzero(m); yy += y0; xx += x0; w = np.stack([w0[m], w1[m], w2[m]], 1).astype(F); pos[yy, xx] = w @ P[t]; nor[yy, xx] = w @ N[t]; who[yy, xx] = i; e1, e2 = P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]; tu[yy, xx] = (e1 * (c[1] - a[1]) - e2 * (b[1] - a[1])) / D; tv[yy, xx] = -(e2 * (b[0] - a[0]) - e1 * (c[0] - a[0])) / D
    return dict(pos=pos, nor=unit(nor), tu=tu, tv=tv, on=who >= 0, who=who)


LIGHT = lambda n: .40 + .60 * (.5 + .5 * n[..., 2]) ** 1.15 # from above mostly
def picture(name, k, K): return np.asarray(Image.open(f'{PACK}/clothes/{name}/{name}_{k}.png').convert('RGB').resize((K, K), Image.LANCZOS)).astype(F) / 255
def fold(m, n, deep): # n: the direction of the surface with its folds; hollows get less light, edges are worn
    a = unit(m['tu']); b = unit(m['tv']); q = n - m['nor']; x, y = (q * a).sum(-1), (q * b).sum(-1); K = len(x); s = K / 512; c = nd.gaussian_filter(np.gradient(x, axis=1) - np.gradient(y, axis=0), 1.6 * s) * s; return np.clip(LIGHT(n) / LIGHT(m['nor']), .35, 1.7) * np.clip(1 + deep * c, .4, 1.6)
def bumps(m, name, K, much=1.): t = picture(name, 'normal', K) * 2 - 1; return unit(unit(m['tu']) * t[..., :1] * much + unit(m['tv']) * t[..., 1:2] * much + m['nor'] * np.maximum(t[..., 2:], .2))
def grey(c): return (c ** 2.2) @ np.array([.3, .6, .1], F)
def parts(d, on, who): # which pieces of the pattern hang together
    p = np.arange(len(d['vt']))
    def f(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for a, b, c in d['U']: r = f(a); p[f(b)] = r; p[f(c)] = r
    o = np.array([f(a) for a in d['U'][:, 0]]); return np.where(on, o[who], -1)


def store(rgb, on, size): # smaller, and run on over the edges of the pieces, so that nothing foreign shows at a seam
    i = nd.distance_transform_edt(~on, return_distances=False, return_indices=True); rgb = rgb[i[0], i[1]]; k = len(rgb) // size; rgb = rgb.reshape(size, k, size, k, 3).mean((1, 3)); return np.sqrt(np.clip(rgb / 1.6, 0, 1))


def everyday(name, src, size=512):
    K = size * 2; d = np.load(f'{RAW}/{name}.npz', allow_pickle=True); m = spread(d, K); c = picture(src, 'diffuse', K); ao = picture(src, 'ao', K)[..., 0]; ch = parts(d, m['on'], m['who']); g = grey(c); trim = step(.10, .30, c[..., 0] - c[..., 2]) if name in ('sweater', 'shirt') else np.zeros_like(g)
    if name in ('sweater', 'shirt'): # the mark of MakeHuman on the chest goes: cloth from below it
        y, x = np.mgrid[0:K, 0:K] / K; z = np.hypot(x - .556, y - .168) < .064; o = int(.135 * K); yy, xx = np.nonzero(z); g[yy, xx] = g[yy + o, xx]; trim[yy, xx] = 0
    w = np.zeros_like(g)
    for k in np.unique(ch[m['on']]): q = ch == k; lo = q & (trim < .1); w[q] = np.clip(g[q] / (np.median(g[lo if lo.any() else q]) + .004), .25, 2.2) ** .75
    s = fold(m, bumps(m, src, K, 1.35), 5.) * (.40 + .60 * np.clip(ao * 1.05, 0, 1)); one = np.where(trim > .3, np.clip(g / .30, .5, 1.3), 1); return store(np.dstack([w * (1 - trim) * s, trim * one * s, np.zeros_like(s)]), m['on'], size)


# ---- the race suit
def noise(x, y, seed): # smooth, about -1 .. 1, one bump per unit
    r = np.random.default_rng(seed).random((64, 64)).astype(F) * 2 - 1; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: r[(j + b) % 64, (i + a) % 64]; return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
ridge = lambda n: 1 - np.abs(n) * 2 # sharp crests, like cloth that is pushed together
def words(t, px=200, wide=1.): f = ImageFont.truetype(FONT, px); b = f.getbbox(t); im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), t, 255, font=f); return np.asarray(im.resize((round(im.width * wide), im.height))).astype(F) / 255
def stamp(im, s, t, high): # im on a place given in metres: s to the right, t up, its middle at 0
    h, w = im.shape; x = (s / high * h + w / 2); y = (h / 2 - t / high * h); return nd.map_coordinates(im, [y, x], order=1, cval=0, prefilter=False)


def suit(size=1024):
    K = size * 2; d = np.load(f'{RAW}/race.npz', allow_pickle=True); J = dict(zip(d['bones'].tolist(), d['joints'].astype(F))); m = spread(d, K); on = m['on']; p, n = m['pos'], m['nor']; x, y, z = p[..., 0], p[..., 1], p[..., 2]; ch = parts(d, on, m['who']); side = np.sign(x); ax = np.abs(x); hip, neck = J['pelvis'][2], J['neck'][2]
    kind = np.zeros((K, K), int) # 1 trunk, 2 sleeve, 3 leg
    for k in np.unique(ch[on]): q = ch == k; kind[q] = 3 if z[q].mean() < hip else 2 if ax[q].mean() > .27 else 1
    sleeve, leg, trunk = kind == 2, kind == 3, kind == 1; waist = np.percentile(z[leg], 99.7) - .020; front = trunk & (n[..., 1] > 0); back = trunk & ~front
    # along and around arms and legs
    def limb(a, b): A, B = J[a].copy(), J[b].copy(); A[0], B[0] = abs(A[0]), abs(B[0]); l = np.linalg.norm(B - A); e = (B - A) / l; q = np.dstack([ax, y, z]) - A; t = q @ e; r = q - t[..., None] * e; return t, l, r, e
    def turn(r, e): u = np.array([0, 0, 1], F) - e[2] * e; u /= np.linalg.norm(u); return np.arctan2(r @ np.cross(e, u) * np.sign(np.cross(e, u)[1]), r @ u) # 0 = outside, + = to the front
    t1, l1, r1, e1 = limb('armL', 'foreL'); t2, l2, r2, e2 = limb('foreL', 'handL'); k = step(-.05, .05, (t1 - l1 + t2) / 2); ta, la = t1 * (1 - k) + (l1 + t2) * k, l1 + l2; ra = r1 * (1 - k[..., None]) + r2 * k[..., None]; rho = np.linalg.norm(ra, axis=-1) + 1e-6; q1, q2 = turn(r1, e1), turn(r2, e2); q2 = q1 + (q2 - q1 + np.pi) % (2 * np.pi) - np.pi; pa = (q1 * (1 - k) + q2 * k + np.pi) % (2 * np.pi) - np.pi
    tl, ll, rl, el = limb('thighL', 'footL'); out = np.array([1, 0, 0], F) - el[0] * el; out /= np.linalg.norm(out); rhl = np.linalg.norm(rl, axis=-1) + 1e-6; pl = np.arctan2(rl[..., 1], rl @ out)
    # folds: heights in metres
    h = np.zeros((K, K), F); el_ = np.exp(-((ta / la - .50) / .13) ** 2); cu = np.exp(-((ta / la - .97) / .10) ** 2); sh = np.exp(-((ta / la - .05) / .14) ** 2)
    a1 = ridge(noise(ta * 34 + .9 * np.cos(pa - 1.2) * 2, pa * 1.1 + side * 7, 3)); a2 = ridge(noise(ta * 17 + pa * 1.4, pa * .9 + side * 5 + 9, 4)); h = np.where(sleeve, .0034 * a1 * (.18 + .9 * el_ + .9 * cu) + .0055 * a2 * (.35 + .7 * el_ + .5 * sh), h)
    be = np.exp(-np.abs(z - waist) / .075); t1 = ridge(noise(x * 30 + noise(x * 5, z * 6, 8) * 1.2, z * 5 + 3 * front, 5)); t2 = ridge(noise(ax * 13 + z * 11, z * 4 - ax * 5 + 6 * front, 6)); arm = np.exp(-np.hypot(ax - .20, z - (neck - .20)) / .13); t3 = noise(x * 7 + 3 * front, z * 6, 7); h = np.where(trunk, .0040 * t1 * be + .0060 * t2 * (.30 + .9 * arm) + .0060 * t3, h)
    kn = np.exp(-((tl / ll - .50) / .10) ** 2); an = np.exp(-((tl / ll - .97) / .09) ** 2); l1 = ridge(noise(tl * 22 + 1.2 * np.cos(pl), pl * 1.0 + side * 4, 11)); h = np.where(leg, .0050 * l1 * (.10 + .55 * kn + 1.1 * an), h); h = nd.gaussian_filter(h, K / 1024 * 1.1)
    lu, lv = (np.linalg.norm(m[k], axis=-1, keepdims=True) + 1e-9 for k in ('tu', 'tv')); hu, hv = np.gradient(h, axis=1)[..., None], -np.gradient(h, axis=0)[..., None]; edge = nd.binary_erosion(on, iterations=4)[..., None]; g = (hu * m['tu'] / lu ** 2 + hv * m['tv'] / lv ** 2) * edge
    jeans = bumps(m, 'male_casualsuit02', K, .95); N = unit(np.where(leg[..., None], jeans, n) - np.clip(g, -.9, .9) * 1.5); ao = picture('male_casualsuit02', 'ao', K)[..., 0]; ao = np.where(leg, ao + (1 - ao) * step(waist - .26, waist - .14, z), ao); s = fold(m, N, 4.2) * (.50 + .50 * np.clip(ao * 1.05, 0, 1)); fine = 1 + .16 * noise(x * 420 + y * 300, z * 420, 21) + .10 * noise(x * 60 + y * 40, z * 52, 22) + .08 * noise(x * 9 + 5 * y, z * 8, 23); s = s * fine
    a, t, w = np.ones((K, K), F), np.zeros((K, K), F), np.zeros((K, K), F) # own colour, second colour, white
    px = lambda v: np.maximum(np.abs(v) * 0 + .0011, 0) # softness of drawn edges in metres
    band = lambda v, half: 1 - step(half - .0009, half + .0009, np.abs(v))
    def paint(k, ca, ct, cw): nonlocal a, t, w; a, t, w = a * (1 - k) + ca * k, t * (1 - k) + ct * k, w * (1 - k) + cw * k
    def seam(v, m_): k = band(v, .0016) * m_; paint(k * .75, .35, 0, 0); k = np.exp(-(np.abs(v) / .006) ** 2) * m_ * .18; paint(k, .4, 0, 0) # a line, and the cloth sinks a little towards it
    def stripe(v, m_, half=.0165): paint(band(v, half + .0062) * m_, 0, 0, .80); paint(band(v, half) * m_, 0, 1, 0); paint(band(np.abs(v) - half - .0062, .0011) * m_, .3, 0, 0)
    # seams first, then what is sewn on
    yoke = trunk & (z > neck - .085); seam(z - (neck - .085), trunk); seam(ax - (.205 - .10 * np.clip((z - (neck - .20)) / .2, -1, 1) ** 2), trunk & (z > neck - .30)); paint((yoke * (.30 + .25 * (np.abs(((x + z) * 38) % 1 - .5) < .06) + .25 * (np.abs(((x - z) * 38) % 1 - .5) < .06))).astype(F), .55, 0, 0)
    stripe((pa + .05) * rho, sleeve & (ta < la * .985)); top = trunk & (z > neck - .12) & (ax > .075); stripe(y - (J['armL'][1] + .004), top); stripe((pl - .06) * rhl, leg & (z < waist))
    seam((pa - 2.6) * rho, sleeve); seam((np.abs(pl) - np.pi) * rhl * np.sign(pl), leg); seam(ta - la * .30, sleeve & (np.abs(pa) > .55)); seam(ta - la * .66, sleeve & (np.abs(pa) > .55))
    for v in (.44, .58): seam(tl - ll * v, leg & (np.abs(pl) > .30) & (np.abs(pl - 1.57) < 1.35))
    seam(tl - ll * .12 - (pl - .9) * .06, leg & (pl > .35) & (pl < 1.7)); pocket = leg & (tl > ll * .20) & (tl < ll * .36) & (np.abs(pl - .95) * rhl < .062); seam(np.maximum(np.abs((pl - .95) * rhl) - .062, np.abs(tl - ll * .28) - ll * .08), leg & (np.abs(pl - .95) * rhl < .075)); seam(tl - ll * .225, pocket)
    # zip with its cover, collar, belt, cuffs
    paint(band(x, .021) * front * (z > waist), .82, 0, 0); seam(np.abs(x) - .021, front & (z > waist)); paint(band(x, .0022) * front * (z > waist), .15, 0, .10); paint((band(x, .005) * band(z - (neck - .055), .011) * front).astype(F), 0, 0, .55)
    col = trunk & (z > neck - .030); paint(col.astype(F) * .9, .42, 0, 0); paint(band(z - (neck - .030), .0035) * trunk, 0, 1, 0)
    belt = band(z - waist, .022) * (trunk | leg); paint(belt, .40, 0, 0); paint(band(np.abs(z - waist) - .019, .0016) * (trunk | leg), .75, 0, 0); buckle = band(x - .02, .030) * band(z - waist, .017) * (front | (leg & (n[..., 1] > 0))); paint(buckle, .12, 0, 0); paint(stamp(words('VARG'), .02 - x, z - waist, .012) * buckle, 0, 0, .8)
    rib = .55 + .25 * (np.abs((ta * 150) % 1 - .5) < .25); paint(step(la * .940, la * .944, ta) * sleeve, 1, 0, 0); a = np.where(sleeve & (ta > la * .944), rib, a); t = np.where(sleeve & (ta > la * .944), 0, t); w = np.where(sleeve & (ta > la * .944), 0, w); paint(band(tl - ll * .985, .010) * leg, .55, 0, 0); seam(tl - ll * .965, leg)
    # badges: white with black, dark with white, the second colour with white
    def badge(text, s_, t_, m_, high, back_, ink, wide=1., rim=True):
        im = words(text, wide=wide); asp = im.shape[1] / im.shape[0]; H = high; Lh = H * .56; Lw = Lh * asp; W = Lw + H * .55; k = band(s_, W / 2) * band(t_, H / 2) * m_; paint(k, *back_); k2 = np.maximum(band(np.abs(s_) - W / 2 + .0016, .0009) * band(t_, H / 2), band(np.abs(t_) - H / 2 + .0016, .0009) * band(s_, W / 2)) * m_; paint(k2 * rim, *[v * .45 for v in back_]); paint(stamp(im, s_, t_, Lh) * m_, *ink)
    WHITE, BLACK, DARK, SECOND = (0, 0, .80), (0, 0, .015), (.18, 0, 0), (0, 1, 0)
    over = sleeve & (np.abs(pa) < 1.6) # along the arm, tops of the letters to the front on the right side and to the back on the left one
    badge('KESTREL', ta - la * .215, side * (pa - .66) * rho, over & (pa > .1), .030, WHITE, BLACK); badge('KESTREL', ta - la * .215, side * (pa + .74) * rho, over & (pa < -.1), .030, WHITE, BLACK); badge('FJELL RADIO', ta - la * .77, side * (pa - .84) * rho, over & (pa > .1), .025, SECOND, WHITE, .9)
    c = neck - .150; badge('NORDLYS', -(x + .092), z - c, front, .038, WHITE, BLACK, .92); badge('HALDEN', -(x - .092), z - c, front, .038, SECOND, WHITE); badge('ISBRE', -(x - .092), z - c + .040, front, .030, WHITE, BLACK); badge('TROLLVEI 84', -(x + .092), z - c + .040, front, .030, DARK, WHITE, .9)
    paint(stamp(words('VARG', wide=1.12), x, z - (neck - .175), .072) * back, 0, 0, .82); paint(stamp(words('RALLY TEAM'), x, z - (neck - .240), .024) * back, 0, 0, .82); paint(band(z - (neck - .275), .0045) * band(x, .118) * back, 0, 1, 0)
    rgb = np.dstack([a * s, t * s, w * np.clip(s, .45, 1.25)]); return store(rgb, on, size)


sheet = np.zeros((1024, 2048, 3), F); sheet[:, :1024] = suit(); print('suit', flush=True)
for n, src, X, Y in (('sweater', 'male_casualsuit02', 1024, 0), ('jacket', 'male_casualsuit05', 1536, 0), ('shirt', 'male_casualsuit04', 1024, 512), ('overalls', 'male_worksuit01', 1536, 512)): sheet[Y:Y + 512, X:X + 512] = everyday(n, src); print(n, flush=True)
im = Image.fromarray((sheet * 255 + .5).astype(np.uint8)); im.save(f'{OUT}/clothes.webp', quality=80, method=6, use_sharp_yuv=True); import os; print('clothes.webp', os.path.getsize(f'{OUT}/clothes.webp') // 1000, 'kB')
if '--look' in sys.argv: im.save(sys.argv[sys.argv.index('--look') + 1], quality=90)
