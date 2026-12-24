# All pictures of plants on two sheets: colour + coverage; and light from above, light of lamps, what is leaf.   python3 flora.py <quality>
import sys; sys.path.insert(0, '.'); from shoot import *; import film, math
PX, SIZE = 200, 2048; IMP = D['impostors']; cells = []  # name, view, array (h, w, 7)
def E(n): h = np.clip(n * .5 + .5, 0, 1); return .059 + .941 * h * np.sqrt(h)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
B, N, A = (np.fromfile(f'raw/{n}.rgba', np.uint8).reshape(6144, 2048, 4).astype(np.float32) / 255 for n in ('imp_base', 'imp_nrm', 'imp_ao')); meta = {}
def tree(name, k=1.0, views=(0, 2, 4, 6), cut=1.0):
    q = IMP[T[name]['impostor']]; w, h = q['w'] // 4, q['h'] // 2; v = T[name]['vary']; tint = np.array([(a + b) / 2 for a, b in zip(v['tint0'], v['tint1'])])
    for i, u in enumerate(views):
        x, y = q['x'] + u % 4 * w, q['page'] * 2048 + q['y'] + u // 4 * h; b, n, a = (z[y:y + h, x:x + w] for z in (B, N, A)); c = lin(b[..., :3]) * tint; nx, ny, nz = (n[..., j] * 2 - 1 for j in range(3)); vis, tr = a[..., 0], a[..., 1]
        U = ((1 - tr) * E(ny) + tr * 1.25 * E(-ny)) * vis; Fr = ((1 - tr) * (.12 + .88 * np.abs(nz)) + tr * .38) * (.35 + .65 * vis); o = np.concatenate([c, U[..., None], Fr[..., None], np.clip(tr * 3.2, 0, 1)[..., None], b[..., 3:]], -1); o[..., :6] *= o[..., 6:]
        if k != 1: W, H = round(w * k), round(h * k); o = np.stack([np.asarray(Image.fromarray(o[..., j]).resize((W, H), Image.BOX if k < .6 else Image.LANCZOS)) for j in range(7)], -1).clip(0)
        cells.append((name, i, o))
    meta[name] = dict(wide=q['size'][0], high=q['size'][2], low=q['lo'][2], tree=1, leaf='needle' if 'spruce' in name or 'pine' in name else 'leaf')
def bare(name, src, seed, wide, high, k=30):
    r = Rnd(seed); J = [dict(w=int(wide * k), h=int(high * k), wide=wide, high=high, low=-.05, elev=0, vis=0, ss=6, ones=[one(src, 0, 0, 0, math.pi / 2 * i + .3, 1, lambda *a: .5, 0, 'bare')]) for i in range(3)]
    for i, a in enumerate(run(J, 'bare')): cells.append((name, i, a))
    meta[name] = dict(wide=wide, high=high, low=-.05, tree=1, leaf='none')
def patch(name, seeds, wide, high, deep, mixt, elev=8, shade=.55, px=PX, leaf='leaf', edge=.72, low=-.03):
    J = []
    for seed in seeds:
        r = Rnd(seed); ones = []
        for n_, per, s0, s1 in mixt:
            n = per * wide * deep; n = int(n) + (r() < n % 1)
            for _ in range(n): half = max(.02, wide / 2 - T[n_]['radius'] * s1 * edge); ones.append(one(n_, r(-half, half), r(0, deep), -.02, r(0, 6.283), r(s0, s1), r))
        J.append(dict(w=int(wide * px), h=int(high * px), wide=wide, high=high, low=low, elev=math.radians(elev), shade=shade, ones=ones))
    for i, a in enumerate(run(J, 'patch')): cells.append((name, i, a))
    meta[name] = dict(wide=wide, high=high, low=low, tree=0, leaf=leaf)
for n in ('spruce_edge_a', 'spruce_edge_b', 'spruce_edge_c', 'spruce_deep_a', 'spruce_deep_b', 'spruce_deep_c', 'pine_a', 'pine_b', 'birch_a', 'birch_b', 'birch_c', 'birch_d'): tree(n, .84)
for n in ('rowan_a', 'young_spruce_c', 'small_birch_a', 'shrub_a', 'shrub_b', 'shrub_c', 'young_spruce_b', 'sapling_b'): tree(n)
bare('bare_spruce', 'spruce_edge_a', 1, 5.4, 15.9, 28); bare('bare_pine', 'pine_a', 2, 6.4, 19.0, 24); bare('bare_birch', 'birch_c', 3, 5.0, 11.0, 36); bare('bare_young', 'birch_d', 4, 3.6, 6.7, 44)
# shares as counted in the scene of RallyBench, plants per m2: short grass 4, tall grass 1.2, blueberry 1.05, fern .4, bracken .2, heather .45, lingonberry .2, moss 1.2; each kind of clump has more of one thing
low = [('moss_a', .6, 1, 1.6), ('moss_b', .6, 1, 1.6)]
def many(what, per, s0, s1): return [(n, per / len(what), s0, s1) for n in what]
SHORT, TALL, BLUE, LINGON, FERN, BRACKEN, HEATH = ['grass_short_a', 'grass_short_b', 'grass_short_c', 'grass_short_d'], ['grass_tall_a', 'grass_tall_b', 'grass_tall_c', 'grass_tall_d'], ['blueberry_a', 'blueberry_b', 'blueberry_c'], ['lingonberry_a', 'lingonberry_c'], ['fern_a', 'fern_b', 'fern_c', 'fern_d'], ['bracken_a', 'bracken_c'], ['heather_a', 'heather_b', 'heather_c']
patch('berries', (1, 5, 11, 12, 13), 2.4, 1.0, 1.4, many(SHORT, 2.6, .8, 1.25) + many(TALL, .5, .6, .95) + many(BLUE, 2.6, .8, 1.25) + many(LINGON, .9, .9, 1.4) + many(FERN, .5, .8, 1.1) + many(HEATH, .3, .8, 1.2) + [('stick_a', .4, .8, 1.2)] + low)
patch('ferns', (2, 21, 22, 23), 2.4, 1.15, 1.4, many(FERN, 2.0, .85, 1.25) + many(BRACKEN, .7, .7, 1.0) + many(SHORT, 2.2, .8, 1.25) + many(BLUE, 1.0, .8, 1.2) + many(TALL, .3, .6, .9) + low)
patch('grass', (4, 6, 31, 32), 2.2, 1.1, 1.2, many(SHORT, 8, .85, 1.35) + many(TALL, 1.6, .7, 1.05) + many(BLUE, 1.2, .8, 1.2) + many(LINGON, .3, .9, 1.3) + many(FERN, .4, .8, 1.0) + low)
patch('verge', (3, 41, 42, 43), 1.3, .55, .9, many(SHORT, 24, .8, 1.25) + many(TALL, .5, .5, .75) + [('leaves_a', 1, .8, 1.2)])
patch('heather', (51, 52, 53), 2.2, .75, 1.4, many(HEATH, 5.2, .8, 1.3) + many(SHORT, 2.4, .8, 1.2) + many(LINGON, .7, .9, 1.3) + many(BLUE, .5, .8, 1.1) + many(TALL, .3, .5, .7) + low)
patch('reeds', (61, 62), 1.8, 1.6, 1.0, [('grass_tall_b', 5, 1.15, 1.75), ('grass_tall_d', 4, 1.0, 1.45), ('grass_tall_a', 3, 1.0, 1.5)], elev=5)
patch('corn', (71, 72, 73), 2.4, 2.75, 1.1, [('corn_a', 2.6, .85, 1.12), ('corn_b', 2.6, .85, 1.12), ('grass_short_a', 3, .8, 1.2)], elev=3, shade=.8, px=112)
patch('mushrooms', (81, 82), 1.1, .5, .6, [('mushroom_a', 5, .7, 1.3), ('mushroom_b', 3, .7, 1.1), ('moss_a', 3, 1, 1.4)], leaf='leaf')
print(len(cells), 'pictures', sum(c[2].shape[0] * c[2].shape[1] for c in cells) / 1e6, 'million points')
# ---- on to sheets, tallest first
order = sorted(range(len(cells)), key=lambda i: (-cells[i][2].shape[0], cells[i][0], cells[i][1])); sheets = [np.zeros((SIZE, SIZE, 7), np.float32)]; x = y = row = 0; G = 4; spot = {}
for i in order:
    n, v, a = cells[i]; h, w = a.shape[:2]
    if x + w + G > SIZE: x = 0; y += row; row = 0
    if y + h + G > SIZE: sheets.append(np.zeros((SIZE, SIZE, 7), np.float32)); x = y = row = 0
    sheets[-1][y + 2:y + 2 + h, x + 2:x + 2 + w] = a; spot[(n, v)] = [len(sheets) - 1, x + 2, y + 2, w, h]; x += w + G; row = max(row, h + G)
print(len(sheets), 'sheets, the last one filled to', y + row)
for n, m in meta.items(): m['at'] = [spot[(n, v)] for v in range(sum(1 for c in cells if c[0] == n))]; m['wide'], m['high'], m['low'] = (round(float(m[k]), 3) for k in ('wide', 'high', 'low'))
S = np.concatenate(sheets, 0)[:(len(sheets) - 1) * SIZE + (y + row + 15) // 16 * 16]; json.dump(dict(kinds=meta, size=[S.shape[1], S.shape[0]], white=.7), open('raw/flora.json', 'w')); np.save('raw/flora.npy', S.astype(np.float16)); print(S.shape, {n: len(m['at']) for n, m in meta.items()})
# ---- a look at everything
C = S[..., 6:]; col = S[..., :3] / np.maximum(C, 1e-3); lit = col * (S[..., 3:4] / np.maximum(C, 1e-3)) * .29 * C + (1 - C) * .012; print('99.5 % of the colours below', np.percentile(col[C[..., 0] > .5], 99.5).round(3), 'light', np.percentile((S[..., 3:4] / np.maximum(C, 1e-3))[C > .5], [5, 50, 95, 99.5]).round(3), 'lamps', np.percentile((S[..., 4:5] / np.maximum(C, 1e-3))[C > .5], [5, 50, 95, 99.5]).round(3))
im = film.film(lit.astype(np.float32), film.OUTSIDE, 1.6, False); Image.fromarray((im * 255 + .5).astype(np.uint8)).resize((1024, S.shape[0] // 2), Image.LANCZOS).save(OUT + 'fl2.jpg', quality=90)
