"""Ground pictures -> assets/ground.webp (512 x 512 each, one below the other; alpha = height) and assets/road.webp (cracks, seams, wear, puddles of 5.6 x 22.4 m of tarmac).
From RallyBench (CC BY 4.0, @matthewabides) and Poly Haven (CC0).      python3 tools/convert/textures.py <rallybench>/public/assets <folder for downloads> assets"""
import json, pathlib, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

RB, DL, OUT = map(pathlib.Path, sys.argv[1:4]); DL.mkdir(parents=True, exist_ok=True); N = 512
# name: where from, how much of the scan (1 = all of it), brightness, colour. The order is the number of the layer in src/world/lands.js
LAYERS = [('litter', 'rb:0'), ('moss', 'rb:1'), ('turf', 'rb:2'), ('mud', 'rb:3'), ('gravel', 'rb:4'), ('needles', 'rb:5'), ('tarmac', 'agg'), ('snow', 'ph:snow_02'), ('sand', 'ph:red_sand'), ('cracked', 'ph:cracked_red_ground'),
          ('burnt', 'ph:burned_ground_01'), ('rock', 'ph:rock_face_03'), ('paving', 'ph:concrete_pavement_02'), ('soil', 'ph:farm_soil'), ('drygrass', 'ph:withered_grass'), ('barkSpruce', 'bark:0'), ('barkBirch', 'bark:1'), ('barkRock', 'bark:5'), ('barkWood', 'bark:7'), ('stones', 'ph:red_laterite_soil_stones')]


def get(url, path):
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=60).read())
    return path


def haven(name):
    info = json.loads(get(f'https://api.polyhaven.com/files/{name}', DL / f'{name}.json').read_text())
    a = get(info['Diffuse']['1k']['jpg']['url'], DL / f'{name}_c.jpg'); h = info.get('Displacement', {}).get('1k', {}).get('jpg') or info.get('Displacement', {}).get('1k', {}).get('png')
    b = get(h['url'], DL / f"{name}_h{pathlib.Path(h['url']).suffix}")
    im = Image.open(b); h = np.asarray(im.resize((N, N), Image.LANCZOS)).astype(np.float32); h = h if h.ndim == 2 else h[:, :, 0]
    return np.asarray(Image.open(a).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32), h


def norm(h):
    lo, hi = np.percentile(h, 1), np.percentile(h, 99); return np.clip((h - lo) / (hi - lo + 1e-6), 0, 1) * 255


def layer(spec):
    kind, _, name = spec.partition(':')
    if kind == 'ph':
        c, h = haven(name)
    elif kind == 'rb':
        im = np.asarray(Image.open(RB / 'stage/tex/tile_c.avif').crop((0, int(name) * 1024, 1024, int(name) * 1024 + 1024)).resize((N, N), Image.LANCZOS)).astype(np.float32); c, h = im[:, :, :3], im[:, :, 3]
    elif kind == 'bark':
        c = np.asarray(Image.open(RB / 'veg/bark_base.avif').crop((0, int(name) * 1024, 1024, int(name) * 1024 + 1024)).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32); h = c.mean(2)
    else:
        c = np.asarray(Image.open(RB / 'stage/tex/road_agg_c.avif').convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32); h = np.asarray(Image.open(RB / 'stage/tex/road_agg_n.avif').resize((N, N), Image.LANCZOS)).astype(np.float32)[:, :, 3]
    return np.dstack([c, 40 + norm(h) * .84]).clip(0, 255).astype(np.uint8)


with ThreadPoolExecutor(4) as ex:
    done = list(ex.map(lambda l: layer(l[1]), LAYERS))
sheet = Image.fromarray(np.concatenate(done), 'RGBA'); sheet.save(OUT / 'ground.webp', quality=78, alpha_quality=70, method=6, exact=True)
means = {n: [round(float(((d[:, :, k] / 255.) ** 2.2).mean()), 4) for k in range(3)] for (n, _), d in zip(LAYERS, done)}; print(json.dumps(means))

# ---- the tarmac's own map: R = no crack 1 .. crack 0, G = bitumen seam, B = tint per block and old patches, A = height for puddles
crack = Image.open(RB / 'stage/tex/road_crack.avif'); W, H = 512, 2048; a = np.asarray(crack.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255
dist, half, rnd, seam = a[:, :, 0] * 80, a[:, :, 1] * 14, a[:, :, 2], (a[:, :, 3] - .5) * 120  # millimetres
line = np.clip((dist - half) / 9 + .5, 0, 1); band = np.clip(.5 - seam / 14, 0, 1)
rng = np.random.default_rng(5)


def cloud(cells_x, cells_y, octaves=4):  # tiles both ways
    s, amp = np.zeros((H, W)), 1.
    for o in range(octaves):
        cx, cy = cells_x * 2 ** o, cells_y * 2 ** o; g = rng.random((cy, cx)); x = np.arange(W) * cx / W; y = np.arange(H) * cy / H; i, j = x.astype(int), y.astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), (v * v * (3 - 2 * v))[:, None]
        q = lambda a, b: g[np.ix_((j + b) % cy, (i + a) % cx)]; s += amp * ((q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v); amp *= .5
    return (s - s.min()) / (s.max() - s.min())


road = np.dstack([line, band, np.clip(rnd * .35 + cloud(3, 12) * .65, 0, 1), cloud(2, 7, 5)]); Image.fromarray((road * 255).astype(np.uint8), 'RGBA').save(OUT / 'road.webp', quality=80, alpha_quality=80, method=6, exact=True)
for f in ('ground.webp', 'road.webp'): print(f, (OUT / f).stat().st_size // 1000, 'kB')
prev = sheet.convert('RGB').resize((160, 160 * len(LAYERS))); tiles = [prev.crop((0, i * 160, 160, i * 160 + 160)) for i in range(len(LAYERS))]; p = Image.new('RGB', (1600, 320)); [p.paste(t, ((i % 10) * 160, i // 10 * 160)) for i, t in enumerate(tiles)]; p.save(DL / 'preview.png')
