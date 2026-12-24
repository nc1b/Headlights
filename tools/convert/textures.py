"""Ground pictures -> assets/ground.webp (512 x 512 each, one below the other; alpha = height). The road is made by tools/rally/road/.
From RallyBench (CC BY 4.0, @matthewabides) and Poly Haven (CC0).      python3 tools/convert/textures.py <rallybench>/public/assets <folder for downloads> assets [add]"""
import json, pathlib, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RB, DL, OUT = map(pathlib.Path, sys.argv[1:4]); DL.mkdir(parents=True, exist_ok=True); N = 512
# name: where from, how much of the scan (1 = all of it), brightness, colour. The order is the number of the layer in src/world/lands.js
LAYERS = [('litter', 'rb:0'), ('moss', 'rb:1'), ('turf', 'rb:2'), ('mud', 'rb:3'), ('gravel', 'rb:4'), ('needles', 'rb:5'), ('tarmac', 'agg'), ('snow', 'ph:snow_02'), ('sand', 'ph:red_sand'), ('cracked', 'ph:cracked_red_ground'),
          ('burnt', 'ph:burned_ground_01'), ('rock', 'ph:rock_face_03'), ('paving', 'ph:concrete_pavement_02'), ('soil', 'ph:farm_soil'), ('drygrass', 'ph:withered_grass'), ('barkSpruce', 'bark:0'), ('barkBirch', 'bark:1'), ('barkRock', 'bark:5'), ('barkWood', 'bark:7'), ('stones', 'ph:red_laterite_soil_stones'),
          ('beach', 'made:beach'), ('slabs', 'made:slabs')]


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


def beach():
    """Pale sand: the ripples of the red one, and what feet have left in it."""
    c, h = haven('red_sand'); g = (c / 255) ** 2.2; g = g.mean(2); g = 1 + (g / g.mean() - 1) * .55; r = np.random.default_rng(3); y, x = np.mgrid[0:N, 0:N].astype(np.float32); d = np.zeros((N, N), np.float32)
    for _ in range(46): # a dent, its far edge in the light
        px, py, a, s = r.random() * N, r.random() * N, r.random() * 6.3, r.uniform(9, 15); dx, dy = (x - px + N / 2) % N - N / 2, (y - py + N / 2) % N - N / 2; u, v = (dx * np.cos(a) + dy * np.sin(a)) / s, (dy * np.cos(a) - dx * np.sin(a)) / (s * .45); e = np.exp(-(u * u + v * v) ** 1.5); d += e * (v * .9 - .55) * .24
    l = (g * (1 + d))[..., None] * np.array([.575, .490, .372]); grit = r.normal(1, .045, (N, N, 1)); return (l * grit).clip(0, 1) ** (1 / 2.2) * 255, norm(h.astype(np.float32)) * .7 + d * 160


def slabs():
    """Poured concrete, 3 x 3 m of it in four slabs, each a little different, with chewing gum on it."""
    c, h = haven('concrete_wall_006'); g = ((c / 255) ** 2.2).mean(2); g = (g / g.mean()) ** .8; soft = np.asarray(Image.fromarray((np.tile(g, (3, 3)) * 110).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(22)))[N:2 * N, N:2 * N] / 110.; g = np.maximum(g, soft * .80) / (.45 + .55 * soft); r = np.random.default_rng(4); y, x = np.mgrid[0:N, 0:N]; m = N // 2; t = np.array([[1.0, .90], [.94, 1.06]])[y // m, x // m]; e = np.minimum(np.minimum(x % m, m - 1 - x % m), np.minimum(y % m, m - 1 - y % m)); joint = 1 - .62 * np.exp(-(e / 1.7) ** 2) - .10 * np.exp(-(e / 9.) ** 2); im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im)
    for _ in range(38): px, py, s = r.random() * N, r.random() * N, r.uniform(1.2, 3.2); d.ellipse((px - s, py - s, px + s, py + s), fill=int(r.uniform(60, 200)))
    gum = 1 - .45 * np.asarray(im.filter(ImageFilter.GaussianBlur(.6))) / 255.; l = (g * t * joint * gum)[..., None] * np.array([.400, .372, .334]) * r.normal(1, .03, (N, N, 1)); return l.clip(0, 1) ** (1 / 2.2) * 255, joint * 200 + g * 20


def norm(h):
    lo, hi = np.percentile(h, 1), np.percentile(h, 99); return np.clip((h - lo) / (hi - lo + 1e-6), 0, 1) * 255


def layer(spec):
    kind, _, name = spec.partition(':')
    if kind == 'made':
        c, h = globals()[name]()
    elif kind == 'ph':
        c, h = haven(name)
    elif kind == 'rb':
        im = np.asarray(Image.open(RB / 'stage/tex/tile_c.avif').crop((0, int(name) * 1024, 1024, int(name) * 1024 + 1024)).resize((N, N), Image.LANCZOS)).astype(np.float32); c, h = im[:, :, :3], im[:, :, 3]
    elif kind == 'bark':
        c = np.asarray(Image.open(RB / 'veg/bark_base.avif').crop((0, int(name) * 1024, 1024, int(name) * 1024 + 1024)).convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32); h = c.mean(2)
    else:
        c = np.asarray(Image.open(RB / 'stage/tex/road_agg_c.avif').convert('RGB').resize((N, N), Image.LANCZOS)).astype(np.float32); h = np.asarray(Image.open(RB / 'stage/tex/road_agg_n.avif').resize((N, N), Image.LANCZOS)).astype(np.float32)[:, :, 3]
    return np.dstack([c, 40 + norm(h) * .84]).clip(0, 255).astype(np.uint8)


have = Image.open(OUT / 'ground.webp').convert('RGBA') if 'add' in sys.argv else None  # add: only the layers that are missing at the end; the others stay as they are
old = [np.asarray(have.crop((0, i * N, N, i * N + N))) for i in range(min(have.size[1] // N, 20))] if have else []
with ThreadPoolExecutor(4) as ex:
    done = old + list(ex.map(lambda l: layer(l[1]), LAYERS[len(old):]))
sheet = Image.fromarray(np.concatenate(done), 'RGBA'); sheet.save(OUT / 'ground.webp', quality=82, alpha_quality=76, method=6, exact=True)
means = {n: [round(float(((d[:, :, k] / 255.) ** 2.2).mean()), 4) for k in range(3)] for (n, _), d in zip(LAYERS, done)}; print(json.dumps(means))

print('ground.webp', (OUT / 'ground.webp').stat().st_size // 1000, 'kB')
prev = sheet.convert('RGB').resize((160, 160 * len(LAYERS))); tiles = [prev.crop((0, i * 160, 160, i * 160 + 160)) for i in range(len(LAYERS))]; p = Image.new('RGB', (1600, 480)); [p.paste(t, ((i % 10) * 160, i // 10 * 160)) for i, t in enumerate(tiles)]; p.save(DL / 'preview.png')
