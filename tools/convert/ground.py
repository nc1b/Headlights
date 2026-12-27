"""All kinds of ground -> assets/ground.bin (an album as tools/facades/pack.py writes it): one WebP of 2048 x 1024 for each, on the left its colours, on the right how high each point lies.      python3 -I tools/convert/ground.py <rallybench/public/assets> <folder with scans: ph/, acg/> <folder with older downloads> <folder of tools/coast/leaves.py and tools/grove/leaves.py> assets [only=sakura,maple]
rb: from RallyBench (CC BY 4.0); ph: scans of polyhaven.com (CC0); made: put together here from such scans. The game takes only those that a land needs (src/world/lands.js)."""
import io, json, pathlib, struct, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFilter
RB, LIB, OLD, LEAF, OUT = map(pathlib.Path, sys.argv[1:6]); N = 1024
LAYERS = [('litter', 'rb:0'), ('moss', 'rb:1'), ('turf', 'rb:2'), ('mud', 'rb:3'), ('gravel', 'rb:4'), ('needles', 'rb:5'), ('tarmac', 'agg'), ('snow', 'ph:snow_02'), ('sand', 'ph:red_sand'), ('cracked', 'ph:cracked_red_ground'), ('burnt', 'ph:burned_ground_01'), ('rock', 'ph:rock_face_03'), ('paving', 'ph:concrete_pavement_02'), ('soil', 'ph:farm_soil'), ('drygrass', 'ph:withered_grass'), ('barkSpruce', 'bark:0'), ('barkBirch', 'bark:1'), ('barkRock', 'bark:5'), ('barkWood', 'bark:7'), ('stones', 'ph:red_laterite_soil_stones'), ('beach', 'made:beach'), ('slabs', 'made:slabs'), *((n, 'leaf:' + n) for n in ('palmbark', 'palmring', 'fronds', 'fans', 'twigs', 'blooms', 'crag', 'stumps', 'granite', 'quiver', 'sakura', 'maple')), ('petals', 'made:petals')] # the last four: tools/coast/scans.py
def scan(name):
    d = LIB / 'ph' / name
    if d.exists(): c, h = d / 'diff.jpg', next(iter([*d.glob('disp.*')]), None)
    else: c, h = next(p for p in (OLD / f'{name}_c.jpg', OLD / 'ground' / f'{name}_c.jpg') if p.exists()), None; h = next(iter(c.parent.glob(f'{name}_h.*')), None)
    im = Image.open(c).convert('RGB').resize((N, N), Image.LANCZOS); q = Image.open(h) if h else im.convert('L'); q = np.asarray(q.resize((N, N), Image.LANCZOS)).astype(np.float32); return np.asarray(im).astype(np.float32), q if q.ndim == 2 else q[:, :, 0]
def norm(h): lo, hi = np.percentile(h, 1), np.percentile(h, 99); return np.clip((h - lo) / (hi - lo + 1e-6), 0, 1) * 255
def soft(a, r): # around the edges
    for ax in (0, 1):
        for _ in range(3): c = np.cumsum(np.concatenate([np.take(a, range(-r, 0), ax), a, np.take(a, range(0, r + 1), ax)], ax), ax, dtype=np.float64); a = ((np.take(c, range(2 * r, 2 * r + N), ax) - np.take(c, range(0, N), ax)) / (2 * r)).astype(np.float32)
    return a
def waves(n, seed, k=4): # smooth noise that fits at the ends, 0 .. 1
    r = np.random.default_rng(seed); out = np.zeros((N, N), np.float32); amp = 1.
    for i in range(k): m = n << i; g = r.random((m, m)); y = np.arange(N) * m / N; p = y.astype(int); u = y - p; u = u * u * (3 - 2 * u); f = lambda j, l: g[(p + j) % m][:, (p + l) % m]; out += amp * ((f(0, 0) * (1 - u) + f(0, 1) * u) * (1 - u[:, None]) + (f(1, 0) * (1 - u) + f(1, 1) * u) * u[:, None]); amp *= .55
    return (out - out.min()) / (out.max() - out.min())
def beach():
    """Pale sand, 4 m of it: a real beach, bleached, and what feet and the wind have left in it."""
    a = (scan('sand_02')[0] / 255) ** 2.2; b = (scan('coast_sand_02')[0] / 255) ** 2.2; ga, gb = a.mean(2), b.mean(2); ga = ga / soft(ga, 90); gb = np.roll(gb / soft(gb, 60), (311, 97), (0, 1)); k = np.clip(waves(3, 5) * 2.6 - 1.0, 0, 1); g = 1 + (ga * (1 - k) + gb * k - 1) * .9; r = np.random.default_rng(3); y, x = np.mgrid[0:N, 0:N].astype(np.float32); d = np.zeros((N, N), np.float32)
    for _ in range(64): # tracks: a few steps in a row, each a dent with its far edge in the light
        px, py, t = r.random() * N, r.random() * N, r.random() * 6.3
        for s in range(int(r.integers(1, 6))):
            side = (s % 2 - .5) * 34; X, Y = px + np.cos(t) * s * 150 - np.sin(t) * side, py + np.sin(t) * s * 150 + np.cos(t) * side; dx, dy = (x - X + N * 8.5) % N - N / 2, (y - Y + N * 8.5) % N - N / 2; q = t + r.normal(0, .12); u, v = (dx * np.cos(q) + dy * np.sin(q)) / 34, (dy * np.cos(q) - dx * np.sin(q)) / 13; e = np.exp(-(u * u + v * v) ** 2) * r.uniform(.5, 1); d += e * (v * .55 - .55) * .30 + np.exp(-((u * u + v * v) ** .5 - 1.35) ** 2 * 14) * .05
    rip = np.sin((y / N * 26 + (waves(4, 9) - .5) * 5) * 2 * np.pi) * .035 * np.clip(waves(2, 11) * 2 - .8, 0, 1); l = (g * (1 + np.clip(d, -.7, .3) + rip))[..., None] * np.array([.520, .450, .350]) * (.9 + .2 * waves(2, 21))[..., None]; return l.clip(0, 1) ** (1 / 2.2) * 255, norm(ga) * .5 + d * 170 + rip * 900
def slabs():
    """A pavement as in any seaside town, 4.5 x 4.5 m: nine slabs of poured concrete, each from another scan or another corner of one, worn, stained, cracked, with chewing gum on them."""
    r = np.random.default_rng(4); src = [(scan(n)[0] / 255) ** 2.2 for n in ('concrete_wall_009', 'gravel_concrete_03', 'dirty_concrete', 'concrete_wall_008', 'brushed_concrete_03')]; src = [np.clip(s.mean(2) / soft(s.mean(2), 80) ** .8, .3, 1.9) for s in src]; src = [s / s.mean() for s in src]; g = np.ones((N, N), np.float32); tone = np.ones((N, N, 3), np.float32); cut = [0, 341, 683, 1024]; e = np.full((N, N), 99., np.float32); y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    for j in range(3):
        for i in range(3): a, b, c, d = cut[j], cut[j + 1], cut[i], cut[i + 1]; s = src[[0, 2, 1, 3, 0, 4, 2, 0, 3][j * 3 + i]]; s = np.roll(np.rot90(s, int(r.integers(4))), (int(r.integers(N)), int(r.integers(N))), (0, 1)); g[a:b, c:d] = s[a:b, c:d] ** .8; tone[a:b, c:d] = np.array([1, .985, .955]) * r.uniform(.84, 1.10) * np.array([1, 1 + r.uniform(-.012, .012), 1 + r.uniform(-.03, .03)]); e[a:b, c:d] = np.minimum(np.minimum(x[a:b, c:d] - c, d - 1 - x[a:b, c:d]), np.minimum(y[a:b, c:d] - a, b - 1 - y[a:b, c:d]))
    fine, big = waves(24, 7), waves(3, 8); e = e + (fine - .5) * 2.4; joint = 1 - .80 * np.exp(-(e / 2.4) ** 2) - .16 * np.exp(-(e / 22.) ** 2) * (.4 + 1.2 * fine); im = Image.new('L', (N, N), 0); q = ImageDraw.Draw(im)
    for _ in range(70): X, Y, s = r.random() * N, r.random() * N, r.uniform(1.4, 4.6); q.ellipse((X - s, Y - s * r.uniform(.7, 1), X + s, Y + s), fill=int(r.uniform(50, 210)))
    gum = 1 - .50 * np.asarray(im.filter(ImageFilter.GaussianBlur(.8))) / 255.; stain = 1 - .34 * np.clip(waves(5, 12) * 2.4 - 1.35, 0, 1) - .22 * np.clip(big * 2 - 1.1, 0, 1); c = np.asarray(Image.open(LIB / 'ph/asphalt_02/diff.jpg').convert('L').resize((N, N), Image.LANCZOS)).astype(np.float32); c = np.clip((soft(c, 12) - c - 26) / 40, 0, 1); c = np.roll(np.rot90(c), (190, 420), (0, 1)); c[:, :cut[1]] = 0; c[:cut[1]] = 0; crack = 1 - .8 * c
    l = (g * joint * gum * stain * crack)[..., None] * tone * np.array([.335, .315, .285]) * r.normal(1, .02, (N, N, 1)); return l.clip(0, 1) ** (1 / 2.2) * 255, joint * 200 + (g - 1) * 40 - c * 90
def petals():
    """Moss under a cherry, 2.4 m of it, with what the wind has shaken down (tools/grove/leaves.py)."""
    im = Image.open(RB / 'stage/tex/tile_c.avif').crop((0, 1024, 1024, 2048)); a = np.asarray(im).astype(np.float32); c, h = (a[:, :, :3] / 255) ** 2.2 * np.array([.62, .92, .55]), a[:, :, 3]; p = np.asarray(Image.open(LEAF / 'petals.png')).astype(np.float32) / 255; k = p[..., 3:]; sh = np.roll(k, (2, 2), (0, 1)); c = c * (1 - .45 * sh * (1 - k)) * (1 - k) + p[..., :3] ** 2.2 * .52 * k; return c.clip(0, 1) ** (1 / 2.2) * 255, norm(h) * .8 + k[..., 0] * 60
def layer(spec):
    kind, _, name = spec.partition(':')
    if kind == 'leaf': im = np.asarray(Image.open(LEAF / f'{name}.png')); return np.concatenate([im[:, :, :3], np.repeat(im[:, :, 3:] if name[:4] != 'palm' else (40 + norm(im[:, :, 3].astype(np.float32)) * .84)[..., None].astype(np.uint8), 3, 2)], 1) # clear where there is no leaf
    if kind == 'made': c, h = globals()[name]()
    elif kind == 'ph': c, h = scan(name)
    elif kind == 'rb': im = np.asarray(Image.open(RB / 'stage/tex/tile_c.avif').crop((0, int(name) * 1024, 1024, int(name) * 1024 + 1024))).astype(np.float32); c, h = im[:, :, :3], im[:, :, 3]
    elif kind == 'bark': c = np.asarray(Image.open(RB / 'veg/bark_base.avif').crop((0, int(name) * 1024, 1024, int(name) * 1024 + 1024)).convert('RGB')).astype(np.float32); h = c.mean(2)
    else: c = np.asarray(Image.open(RB / 'stage/tex/road_agg_c.avif').convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32); h = np.asarray(Image.open(RB / 'stage/tex/road_agg_n.avif').resize((N, N), Image.LANCZOS)).astype(np.float32)[:, :, 3]
    return np.concatenate([c, np.repeat((40 + norm(h) * .84)[..., None], 3, 2)], 1).clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    NEW = next((a[5:].split(',') for a in sys.argv if a.startswith('only=')), None); old = {}
    if NEW: d = (OUT / 'ground.bin').read_bytes(); n = struct.unpack('<I', d[4:8])[0]; H = json.loads(d[8:8 + n]); old = {f: (d[8 + n + at:8 + n + at + size], H['meta']['means'][f]) for f, at, size in H['files'] if f not in NEW} # the others stay as they are
    def one(l):
        if l[0] in old: return l[0], None, old[l[0]][0]
        a = layer(l[1]); f = io.BytesIO(); Image.fromarray(a).save(f, 'WEBP', quality=84, method=6); return l[0], a, f.getvalue()
    with ThreadPoolExecutor(3) as ex: done = list(ex.map(one, LAYERS))
    at, files = 0, []
    for n, _, b in done: files.append([n, at, len(b)]); at += len(b)
    means = {n: old[n][1] if a is None else [round(float(((a[:, :N, k] / 255.) ** 2.2).mean()), 4) for k in range(3)] for n, a, _ in done}; head = json.dumps(dict(meta=dict(means=means), files=files), separators=(',', ':')).encode(); (OUT / 'ground.bin').write_bytes(b'HPP1' + struct.pack('<I', len(head)) + head + b''.join(b for _, _, b in done)); print('ground.bin', (OUT / 'ground.bin').stat().st_size // 1024, 'kB;', ', '.join(f'{n} {len(b) // 1024}' for n, _, b in done))
    if len(sys.argv) > 6 and not NEW: s = Image.new('RGB', (1792, 1024)); [s.paste(Image.fromarray(a[:, :N]).resize((256, 256), Image.LANCZOS), (i % 7 * 256, i // 7 * 256)) for i, (_, a, _) in enumerate(done)]; s.save(sys.argv[6], quality=88)
