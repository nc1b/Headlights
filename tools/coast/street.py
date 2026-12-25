"""The street of the coast city -> assets/street.webp: 16 m wide and 32 m long, 2048 x 4096, goes on without an end.      python3 -I tools/coast/street.py <folder with scans: ph/, acg/> assets [look.jpg]
Put together from scans of real roads (ambientcg.com and polyhaven.com, CC0): their patches, cracks and covers, bleached by the sun; darker where oil drips, polished where wheels run; concrete gutters, worn corners between the places for parked cars. Colour: root of (light / .35); alpha = 96 + how much water x 159 / 255, as in road.webp (tools/rally/road/)."""
import pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
LIB, OUT = map(pathlib.Path, sys.argv[1:3]); W, H, M = 2048, 4096, 128; rnd = np.random.default_rng(11)
lin = lambda im: (np.asarray(im.convert('RGB')).astype(np.float32) / 255) ** 2.2
def scan(name, kind='Color'): d = LIB / 'acg' / name; return Image.open(next(iter(sorted(d.glob(f'*_{kind}.jpg'))))) if d.exists() else Image.open(LIB / 'ph' / name / {'Color': 'diff.jpg'}[kind])
def blur(a, r): # around the edges
    for ax in (0, 1):
        for _ in range(3): c = np.cumsum(np.concatenate([np.take(a, range(-r, 0), ax), a, np.take(a, range(0, r + 1), ax)], ax), ax, dtype=np.float64); n = a.shape[ax]; a = ((np.take(c, range(2 * r, 2 * r + n), ax) - np.take(c, range(0, n), ax)) / (2 * r)).astype(np.float32)
    return a
def waves(cx, cy, k=4): # smooth noise that fits at the ends, 0 .. 1
    out = np.zeros((H, W), np.float32); amp = 1.
    for i in range(k): g = rnd.random((cy << i, cx << i)).astype(np.float32); y = np.arange(H) * (cy << i) / H; x = np.arange(W) * (cx << i) / W; p, q = y.astype(int), x.astype(int); u, v = y - p, x - q; u = (u * u * (3 - 2 * u))[:, None].astype(np.float32); v = (v * v * (3 - 2 * v))[None].astype(np.float32); f = lambda j, l: g[(p + j) % (cy << i)][:, (q + l) % (cx << i)]; out += amp * ((f(0, 0) * (1 - v) + f(0, 1) * v) * (1 - u) + (f(1, 0) * (1 - v) + f(1, 1) * v) * u); amp *= .55
    return (out - out.min()) / (out.max() - out.min())
x = (np.arange(W) + .5) / M - 8; a = np.abs(x)[None, :].astype(np.float32); y = (np.arange(H) + .5) / M; bell = lambda m, w: np.exp(-((a - m) / w) ** 2)
big, mid, fine, tiny = waves(2, 4), waves(6, 12), waves(24, 48), waves(96, 192, 3)

def piece(name, box=None, metres=8, flip=0): # one scan as light, all of the same brightness, patches and all
    im = scan(name); w, h = im.size; im = im.crop([int(q * w) for q in box]) if box else im; n = metres * M; im = im.resize((n, n), Image.LANCZOS); im = im.transpose(Image.FLIP_LEFT_RIGHT) if flip & 1 else im; im = im.transpose(Image.FLIP_TOP_BOTTOM) if flip & 2 else im; c = lin(im); l = c.mean(2, keepdims=True); return c / np.median(l)
def lay(layers): # squares of 8 m from different roads; where two meet a jagged seam runs, as between two days of work
    out = np.zeros((H, W, 3), np.float32); best = np.full((H, W), -9., np.float32); Y, X = np.mgrid[0:H, 0:W].astype(np.float32) / M
    for (cx, cy), c in layers:
        dx = np.abs((X - cx + 8) % 16 - 8); dy = np.abs((Y - cy + 16) % 32 - 16); s = -np.maximum(dx, dy) + (mid - .5) * 1.1 + (fine - .5) * .22; q = s > best; t = np.clip((s - best) * 9 + .5, 0, 1)[..., None]; n = c.shape[0]; iy = ((Y - cy) * M).astype(int) % n; ix = ((X - cx) * M).astype(int) % n; v = c[iy, ix]; out = np.where((best > -8)[..., None], out * (1 - t) + v * t, v); best = np.maximum(best, s); del q
    return out
inner = (.025, 0, .975, 1); c = lay([((4, 4), piece('Road013C')), ((12, 4), piece('Road010C', inner)), ((4, 12), piece('Road012C')), ((12, 12), piece('Road013C', flip=3)), ((4, 20), piece('Road010B', inner, flip=2)), ((12, 20), piece('Road012C', flip=1)), ((4, 28), piece('Road015B', flip=1)), ((12, 28), piece('Road010C', inner, flip=3))])
g = piece('asphalt_02', metres=2); g /= blur(g.mean(2, keepdims=True), 60); grain = np.tile(g, (H // g.shape[0], W // g.shape[1], 1)); grain = 1 + (np.clip(grain, .35, 2.2) - 1) * .55 # real stones, close up
low = blur(c.mean(2, keepdims=True), 260); c = c / low ** .85; c = c.mean(2, keepdims=True) * .7 + c * .3; c = np.clip(c, .35, 1.45) ** .74; col = np.array([.152, .150, .146], np.float32) * c * grain * (.84 + .34 * big + .14 * (mid - .5))[..., None]
col *= (1 - .24 * bell(2.5, .42) * (.5 + .8 * mid) + .11 * (bell(1.62, .34) + bell(3.38, .34)))[..., None]; col *= (1 - .15 * (1 / (1 + np.exp(-(a - 5.05) * 9))) * (.6 + .6 * big))[..., None] # oil, wheels, where cars stand

def drawn(f, soft=0): # something drawn, three times one above the other so that it goes on
    im = Image.new('L', (W, H * 3), 0); q = ImageDraw.Draw(im); [f(q, k * H) for k in range(3)]; im = im.filter(ImageFilter.GaussianBlur(soft)) if soft else im; return np.asarray(im)[H:2 * H].astype(np.float32) / 255
n = 190; px = (8 + rnd.choice([-6.2, 6.2, -2.5, 2.5], n) + rnd.normal(0, .35, n)) * M; py = rnd.random(n) * H; pr = rnd.gamma(1.8, 7., n); pv = rnd.uniform(40, 220, n)
drops = drawn(lambda q, o: [q.ellipse((X - r, o + Y - r * 1.2, X + r, o + Y + r * 1.2), fill=int(v)) for X, Y, r, v in zip(px, py, pr, pv)], 7); drops = np.clip(drops * (.35 + 1.3 * fine), 0, 1); col *= (1 - .55 * drops)[..., None]
def tar(seed, n, step, side, wide): # poured into the cracks: it runs along them, never straight, never of one width
    def f(q, o):
        r = np.random.default_rng(seed)
        for _ in range(n):
            X, Y = r.uniform(.8, 15.2) * M, r.random() * H; along = r.random() < .7; way = r.choice([-1, 1]); turn = 0
            for _ in range(int(r.integers(50, 190))): turn = turn * .93 + r.normal(0, side); X0, Y0 = X, Y; X += turn if along else step * way; Y += step if along else turn; w = r.uniform(*wide); q.line([(X0, Y0 + o), (X, Y + o)], fill=255, width=int(w)); q.ellipse((X - w / 2, Y + o - w / 2, X + w / 2, Y + o + w / 2), fill=255)
    return f
t = drawn(tar(5, 4, 5, 1.5, (3, 8)), 1.3); t = np.clip(t * 1.4 * (.2 + 1.1 * tiny), 0, .85)[..., None]; col = col * (1 - t) + np.array([.030, .030, .032]) * (.6 + .8 * grain) * t
crack = scan('asphalt_02').convert('L').resize((3 * M, 3 * M), Image.LANCZOS); crack = np.asarray(crack).astype(np.float32); crack = np.clip((blur(crack[..., None], 24)[..., 0] - crack - 22) / 40, 0, 1)
for X, Y, k in ((1.2, 2, 0), (8.8, 9, 1), (3.0, 15, 2), (10.5, 21.5, 0), (5.2, 27, 3), (12.4, 3.5, 2)): q = crack[::-1 if k & 1 else 1, ::-1 if k & 2 else 1]; i = (np.arange(3 * M) + int(Y * M)) % H; j = (np.arange(3 * M) + int(X * M)) % W; f = np.minimum(1, np.minimum(np.arange(3 * M), np.arange(3 * M)[::-1]) / 60); col[np.ix_(i, j)] *= (1 - .75 * q * f[:, None] * f[None])[..., None]
seam = np.exp(-((a + (mid - .5) * .03) / .020) ** 2) + np.exp(-((a - 5.0 + (mid - .5) * .05) / .018) ** 2); col *= (1 - .5 * seam * (.4 + .9 * mid))[..., None]

def cover(name, X, Y, wide, turn): # a lid of iron, a little sunk, tar around it
    global col
    n = int(wide * M); im = scan(name).convert('RGB').resize((n, n), Image.LANCZOS).rotate(turn, Image.BICUBIC); op = scan(name, 'Opacity').convert('L').resize((n, n), Image.LANCZOS).rotate(turn, Image.BICUBIC); c = lin(im); c = c.mean(2, keepdims=True) * .8 + c * .2 * np.array([1.05, .97, .88]); k = np.asarray(op).astype(np.float32)[..., None] / 255; c = c / max(c[k[..., 0] > .5].mean(), 1e-3) * .105; m = int(.09 * M); K = np.pad(k, ((m, m), (m, m), (0, 0))); around = np.clip(blur(K, 7) * 2.6, 0, 1); i = (np.arange(n + 2 * m) + int(Y * M)) % H; j = (np.arange(n + 2 * m) + int((X + 8) * M)) % W; p = col[np.ix_(i, j)] * (1 - .55 * around); col[np.ix_(i, j)] = p * (1 - K) + np.pad(c, ((m, m), (m, m), (0, 0))) * K
cover('ManholeCover005', -3.0, 9.2, .72, 20); cover('ManholeCover009', 2.6, 26.4, .74, 75); cover('ManholeCover011', 5.6, 13.5, .62, 0); cover('ManholeCover008', -2.1, 21.8, .68, 130); cover('ManholeCover011', -6.6, 28.6, .50, 0)

pave = piece('brushed_concrete_03', metres=2); pave = np.tile(pave / pave.mean((0, 1)), (H // (2 * M), W // (2 * M), 1)); g = ((a > 7.06) & (a < 7.6)).astype(np.float32)[..., None]; joint = 1 - .6 * np.exp(-((np.mod(y, 3.2) - 1.6) / .014) ** 2)[:, None, None]; mud = np.clip(np.exp(-((a - 7.42) / .11) ** 2) * (.25 + 1.3 * mid) + (fine - .55) * .7, 0, 1)[..., None]; col = col * (1 - g) + g * np.array([.27, .255, .23]) * (.45 + .55 * pave) * joint * (.78 + .36 * mid[..., None]) * (1 - .6 * mud); col *= (1 - .55 * np.exp(-((a - 7.05) / .035) ** 2))[..., None] # the gutter, its dirt, the joint before it
def grate(q, o): # where the rain goes
    for s, Y in ((-1, 6.0), (1, 22.0)): X = (8 + s * 7.33) * M; Y = o + Y * M; q.rectangle((X - 28, Y - 52, X + 28, Y + 52), fill=110); [q.rectangle((X - 22, Y - 46 + k * 11, X + 22, Y - 41 + k * 11), fill=255) for k in range(9)]
k = drawn(grate, .8)[..., None]; col = np.where(k > .02, col * (1 - np.minimum(k * 2.4, 1)) + np.array([.085, .075, .065]) * (.6 + .8 * tiny[..., None]) * np.minimum(k * 2.4, 1) * (1 - np.clip(k * 2 - 1, 0, 1) * .93), col)
def bays(q, o): # white corners between the places at the kerb
    for s in (-1, 1):
        for k in range(5): Y = o + (k * 6.4 + 1.6) * M; X0, X1 = sorted(((8 + s * 5.2) * M, (8 + s * 5.95) * M)); q.rectangle((X0, Y - 6, X1, Y + 6), fill=255); X = (8 + s * 5.2) * M; q.rectangle((X - 6, Y - 52, X + 6, Y + 52), fill=255)
w = drawn(bays, 1.); stones = np.clip(grain.mean(2) * 1.15 - .2, 0, 1.2); w = np.clip(w * np.clip(stones * (.45 + .9 * fine) * 1.5 - .12, 0, .92), 0, 1)[..., None]; col = col * (1 - w) + np.array([.47, .46, .43]) * (.85 + .3 * tiny[..., None]) * w
dark = np.clip(1 - c.mean(2) * .9, 0, 1); water = 100 + 72 * (1 - big) * (.5 + mid) + 34 * (bell(1.62, .4) + bell(3.38, .4)) + 95 * np.exp(-((a - 6.95) / .33) ** 2) * (.5 + .8 * mid) + (fine - .5) * 22; water = np.where(dark > .35, water - 14, water).clip(0, 255)
root = np.sqrt((col / .35).clip(0, 1)); al = (96 + water * 159 / 255) / 255; im = Image.fromarray((np.dstack([root, al]) * 255 + .5).astype(np.uint8), 'RGBA'); f = OUT / 'street.webp'; im.save(f, quality=82, alpha_quality=60, method=6, exact=True); print(f, f.stat().st_size // 1024, 'kB', 'mean light', col.mean((0, 1)).round(3))
if len(sys.argv) > 3: Image.fromarray(((col * 2.6).clip(0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).resize((1024, 2048), Image.LANCZOS).save(sys.argv[3], quality=90)
