"""The street of the coast city -> assets/street.webp: 16 m wide and 32 m long, 1024 x 2048, goes on without an end.      python3 -I tools/coast/street.py <folder with surfaces from polyhaven.com (CC0)> assets [look.jpg]
Asphalt bleached by the sun, darker where oil drips, polished where wheels run; seams filled with tar, patches, manholes, gutters and bays for parked cars. Colour: root of (light / .35); alpha = 96 + how much water x 159 / 255, as in road.webp (tools/rally/road/)."""
import pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
IN, OUT = map(pathlib.Path, sys.argv[1:3]); W, H, M = 1024, 2048, 64; rnd = np.random.default_rng(11)
lin = lambda im: (np.asarray(im.convert('RGB')).astype(np.float32) / 255) ** 2.2
def surface(name, metres): # laid over the whole street, whole numbers of it
    n = int(round(metres * M)); a = lin(Image.open(IN / f'{name}_diff.jpg').resize((n, n), Image.LANCZOS)); return np.tile(a, (H // n + 1, W // n + 1, 1))[:H, :W]
def waves(cx, cy, k=4): # smooth noise that fits at the ends, about 0 .. 1
    out = np.zeros((H, W), np.float32); amp = 1.
    for i in range(k): g = rnd.random((cy << i, cx << i)).astype(np.float32); g = np.pad(g, 1, 'wrap'); im = Image.fromarray(g, 'F').resize((W * ((cx << i) + 2) // (cx << i), H * ((cy << i) + 2) // (cy << i)), Image.BICUBIC); a = np.asarray(im); y, x = (a.shape[0] - H) // 2, (a.shape[1] - W) // 2; out += amp * a[y:y + H, x:x + W]; amp *= .55
    return (out - out.min()) / (out.max() - out.min())
def drawn(f, blur=0): # something drawn by hand, three times one above the other so that it goes on
    im = Image.new('L', (W, H * 3), 0); g = ImageDraw.Draw(im)
    for k in range(3): f(g, k * H)
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im)[H:2 * H].astype(np.float32) / 255
x = (np.arange(W) + .5) / M - 8; a = np.abs(x)[None, :]; y = (np.arange(H) + .5) / M
c = surface('clean_asphalt', 4); c = c / c.mean((0, 1)); stone = c.mean(2, keepdims=True); c = (.35 + .65 * c) * stone ** .5; big, mid, fine = waves(2, 4), waves(6, 12), waves(24, 48)
col = np.array([.150, .146, .140]) * c * (.84 + .34 * big + .14 * (mid - .5))[..., None]
bell = lambda m, w: np.exp(-((a - m) / w) ** 2); col *= (1 - .26 * bell(2.5, .42) * (.5 + .8 * mid) + .10 * (bell(1.62, .34) + bell(3.38, .34)))[..., None]; col *= (1 - .16 * (1 / (1 + np.exp(-(a - 5.05) * 9))) * (.6 + .6 * big))[..., None] # oil, wheels, where cars stand
drops = drawn(lambda g, o: [g.ellipse((px - r, o + py - r * 1.2, px + r, o + py + r * 1.2), fill=int(v)) for px, py, r, v in zip((8 + rnd.choice([-6.2, 6.2, -2.5, 2.5], 150) + rnd.normal(0, .35, 150)) * M, rnd.random(150) * H, rnd.gamma(2., 4., 150), rnd.uniform(40, 210, 150))], 5); rnd = np.random.default_rng(12); col *= (1 - .55 * drops)[..., None]
def patches(g, o):
    for px, py, w, h, v in ((-3.9, 3.1, 1.5, 3.4, 255), (1.1, 12.2, 2.3, 1.6, 200), (-6.9, 18.5, 1.6, 5.2, 235), (3.1, 24.0, 1.2, 6.0, 255), (5.4, 7.5, 1.5, 2.2, 215)): g.rectangle(((px + 8) * M, o + py * M, (px + 8 + w) * M, o + (py + h) * M), fill=v)
p = drawn(patches, 1.2)[..., None]; col = col * (1 - p) + np.array([.088, .088, .090]) * (.4 + .6 * c) * (.9 + .25 * mid[..., None]) * p
def lines(seed, n, step, side, wide): # tar in the cracks
    def f(g, o):
        r = np.random.default_rng(seed)
        for _ in range(n):
            px, py = r.random() * W, r.random() * H; along = r.random() < .72; way = r.choice([-1, 1]); pts = [(px, py)]
            for _ in range(int(r.integers(8, 40))): px += (r.normal(0, side) if along else step * way); py += (step if along else r.normal(0, side)); pts.append((px, py))
            g.line([(q[0], q[1] + o) for q in pts], fill=255, width=int(r.integers(*wide)), joint='curve')
    return f
tar = drawn(lines(5, 9, 22, 9, (3, 7)), .8); cracks = drawn(lines(6, 34, 9, 7, (1, 2)), .5); col *= (1 - .58 * tar * (.7 + .4 * fine))[..., None]; col *= (1 - .55 * cracks)[..., None]
seam = np.exp(-((a - .0) / .02) ** 2) + np.exp(-((a - 5.0) / .018) ** 2); col *= (1 - .42 * seam * (.4 + .9 * mid))[..., None]
def holes(g, o):
    for px, py in ((-2.6, 9.4), (3.0, 27.2)): X, Y, r = (px + 8) * M, o + py * M, .36 * M; g.ellipse((X - r - 5, Y - r - 5, X + r + 5, Y + r + 5), fill=90); g.ellipse((X - r, Y - r, X + r, Y + r), fill=255); [g.line((X + dx, Y - r * .7, X + dx, Y + r * .7), fill=120, width=2) for dx in range(-18, 19, 6)]; [g.line((X - r * .7, Y + dy, X + r * .7, Y + dy), fill=120, width=2) for dy in range(-18, 19, 6)]
h = drawn(holes, .7)[..., None]; col = np.where(h > .02, col * (1 - h) + h * np.array([.10, .092, .084]) * (.5 + .9 * h), col)
pave = surface('square_concrete_pavers', 4); pave = pave / pave.mean((0, 1)); g = ((a > 7.06) & (a < 7.6)).astype(np.float32)[..., None]; joint = 1 - .5 * np.exp(-((np.mod(y, 3.2) - 1.6) / .02) ** 2)[:, None, None]; col = col * (1 - g) + g * np.array([.30, .285, .26]) * (.55 + .45 * pave) * joint * (.8 + .3 * mid[..., None]); col *= (1 - .45 * np.exp(-((a - 7.05) / .06) ** 2))[..., None] # the gutter
def bays(g, o): # white corners between the places at the kerb
    for s in (-1, 1):
        for k in range(5): Y = o + (k * 6.4 + 1.6) * M; X0, X1 = sorted(((8 + s * 5.2) * M, (8 + s * 5.95) * M)); g.rectangle((X0, Y - 3, X1, Y + 3), fill=255); X = (8 + s * 5.2) * M; g.rectangle((X - 3, Y - 26, X + 3, Y + 26), fill=255)
w = (drawn(bays, .7) * np.clip(fine * 1.8 + .1, 0, .92))[..., None]; col = col * (1 - w) + np.array([.52, .51, .48]) * w
water = 104 + 70 * (1 - big) * (.5 + mid) + 34 * (bell(1.62, .4) + bell(3.38, .4)) + 95 * np.exp(-((a - 6.95) / .33) ** 2) * (.5 + .8 * mid); water = np.where(p[..., 0] > .5, water - 26, water).clip(0, 255)
root = np.sqrt((col / .35).clip(0, 1)); al = (96 + water * 159 / 255) / 255; im = Image.fromarray((np.dstack([root, al]) * 255 + .5).astype(np.uint8), 'RGBA'); f = OUT / 'street.webp'; im.save(f, quality=80, alpha_quality=72, method=6, exact=True); print(f, f.stat().st_size // 1024, 'kB', 'mean light', col.mean((0, 1)).round(3))
if len(sys.argv) > 3: Image.fromarray(((col * 2.6).clip(0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(sys.argv[3], quality=90)
