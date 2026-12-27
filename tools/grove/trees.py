"""Trees of the newer lands: cherries in blossom, maples, bamboo -> assets/grove.bin (near by: two levels of detail) and their pictures for the distance (<hold>/, for tools/coast/plants.py set=grove). Made as tools/coast/green.py makes its palms, with its tools.      <python with bpy> tools/grove/trees.py <folder of leaves.py> assets/grove.bin hold=<folder> [only=cherry_a] [threads=3]"""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'coast'))
import numpy as np
import green as T
from green import Shape, n_, leafy
PLAIN, SPRUCE, BIRCH, ROCK, WOOD, FLOWER, LEAF = 0, 1, 2, 3, 4, 6, 7; T.FILES.clear(); T.FILES.update({PLAIN: 'plain', SPRUCE: 'barkSpruce', BIRCH: 'barkBirch', ROCK: 'barkRock', WOOD: 'barkWood', FLOWER: 'sakura', LEAF: 'maple'}) # the numbers in native/plants.h: barks give only light and dark, the colour is the corner's
V = lambda *a: np.array(a, float)
def way(r, p, d, long, n, up=0., wild=.12): # a bough: it wanders, and bends up or down
    out = [np.array(p, float)]; d = n_(d)
    for i in range(n): d = n_(d + V(r.uniform(-wild, wild), r.uniform(-wild, wild), r.uniform(-wild, wild) + up / n)); out.append(out[-1] + d * long / n)
    return out
def at(p, t): m = len(p) - 1; i = min(int(t * m), m - 1); return p[i] + (p[i + 1] - p[i]) * (t * m - i), n_(p[i + 1] - p[i])
BARK = (.215, .160, .138)
def bark(r, c=BARK, k=.12): return lambda t: tuple(x * (1 - .25 * t) * r.uniform(1 - k, 1 + k) for x in c)
def cherry(S, l, high, wide, fork, limbs, cells, big, hang=0.):
    """A cherry: a short trunk that leans, limbs that leave it one after the other and go out, boughs on them, flowers on everything thin. Its crown is a flat dome, wider than high."""
    r = S.r; trunk = way(r, (0, 0, -.25), V(r.uniform(-.22, .22), r.uniform(-.22, .22), 1), fork + 1.0, (7, 4)[l], .3, .16); R0 = .034 * high; S.tube(trunk, lambda t: R0 * (1.18 - .62 * t + .75 * math.exp(-t * 9) + .05 * math.sin(t * 19)), BIRCH, 1, 1.1, (10, 6)[l], bark(r)); B = []; mid = V(at(trunk, 1)[0][0], at(trunk, 1)[0][1], fork + (high - fork) * .30); dome = lambda q: math.sqrt(max(0, 1 - min(1, math.hypot(q[0], q[1]) / (wide * .54)) ** 2.2)) * (high - fork * .9) + fork * .9
    for i in range(limbs):
        t0 = .62 + .38 * i / (limbs - 1); a = i * 2.399 + r.uniform(-.25, .25); mitte = i >= limbs - 2; u = r.uniform(.18, .52) if not mitte else r.uniform(1.0, 1.35); L = way(r, at(trunk, t0)[0], V(math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u) + .15), wide * .50 * r.uniform(.86, 1.08) if not mitte else (high - fork) * .80, (7, 4)[l], .42 if not mitte else -.1, .20); k = R0 * r.uniform(.42, .55); S.tube(L, lambda t: k * (1 - .82 * t) + .012, BIRCH, 1, 1.3, (6, 4)[l], bark(r)); B.append((L, .34))
        for j in range((8, 6)[l]):
            t = .22 + .74 * (j + r.uniform(.1, .9)) / 8; p, d = at(L, t); s = n_(np.cross(d, V(0, 0, 1))) * (1 if j % 2 else -1); long = wide * r.uniform(.15, .24) * (1.15 - .4 * t); q = way(r, p, d * .45 + s * r.uniform(.5, 1.0) + V(0, 0, r.uniform(-.05, .75)), long, 2, -.25 if not hang else -.4, .18); B.append((q, .10)); l or S.tube(q, lambda t: k * .34 * (1 - .8 * t) + .006, BIRCH, 1, 1.3, 3, bark(r))
    long = lambda p: sum(np.linalg.norm(b - a) for a, b in zip(p, p[1:])); step = (.255, .56)[l]
    for p, t0 in B:
        n = max(2, round(long(p) / step))
        for k in range(n):
            t = t0 + (1 - t0) * (k + r.random()) / n; o, d = at(p, t); o = o + V(r.uniform(-.25, .25), r.uniform(-.25, .25), r.uniform(-.12, .30)); o[2] = min(o[2], dome(o) + .15); out = n_(o - mid + V(0, 0, .5)); e = n_(d * .35 + out * .45 + V(*[r.uniform(-.8, .8) for _ in range(3)])); w = big * r.uniform(.80, 1.18) * (1, 1.45)[l]; f = n_(out + V(*[r.uniform(-.75, .75) for _ in range(3)])); f = f - e * (f @ e); g = .78 + .22 * min(1, max(0, (o[2] - fork) / (high - fork)))
            S.card(o - e * w * .42, e, f if np.linalg.norm(f) > .15 else V(.1, .2, 1), w, w, FLOWER, r.choice(cells), tuple(x * g for x in leafy(r, .06)), r.uniform(-.1, .3), .30, 1)
    if hang: # strings of flowers that reach down
        for _ in range((130, 52)[l]): p, t0 = B[r.randrange(len(B))]; o, d = at(p, r.uniform(.35, 1)); far = min(o[2] - r.uniform(.7, 1.6), hang * r.uniform(.7, 1.1)); a = r.random() * math.tau; out = n_(V(o[0], o[1], .01)); w = big * r.uniform(.7, 1.0) * (1, 1.5)[l]; far > .7 and S.card(o + V(0, 0, .1), V(out[0] * .16 + r.uniform(-.06, .06), out[1] * .16 + r.uniform(-.06, .06), -1), V(math.cos(a), math.sin(a), .1), w, far, FLOWER, 3, leafy(r, .06), r.uniform(-.06, .06), .8, (3, 2)[l])
    return wide * 1.18, high * 1.08
def maple(S, l): # low and wide, its leaves lie in tiers
    r = S.r; B = []
    for i in range(6): a = i / 6 * math.tau + r.uniform(-.3, .3); u = r.uniform(.70, 1.35); L = way(r, (math.cos(a) * .06, math.sin(a) * .06, -.2), V(math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u)), r.uniform(3.4, 4.3), (6, 3)[l], -.55, .14); S.tube(L, lambda t: .085 * (1 - .82 * t) + .01, BIRCH, 1, 1.2, (6, 4)[l], bark(r, (.17, .13, .10))); B.append((L, .34)); [B.append((way(r, *(lambda q: (q[0], q[1] * .5 + n_(np.cross(q[1], V(0, 0, 1))) * (1 if j % 2 else -1) + V(0, 0, .12)))(at(L, .35 + .6 * j / 5)), r.uniform(.9, 1.5), 2, -.1, .12), .05)) for j in range(5)]
    for p, t0 in B:
        n = max(2, round(sum(np.linalg.norm(b - a) for a, b in zip(p, p[1:])) / (.19, .44)[l]))
        for k in range(n): t = t0 + (1 - t0) * (k + r.random()) / n; o, d = at(p, t); a = r.random() * math.tau; e = n_(d * .6 + V(math.cos(a), math.sin(a), r.uniform(-.25, .15)) * .8); w = r.uniform(.85, 1.15) * (1, 1.42)[l]; S.card(o - e * w * .35 + V(0, 0, r.uniform(-.05, .12)), e, V(r.uniform(-.55, .55), r.uniform(-.55, .55), 1), w, w, LEAF, 0, leafy(r, .10), r.uniform(.05, .35), .30, 1)
    return 7.9, 4.6
def bamboo(S, l): # a clump: canes as high as a house, bent by their own leaves
    r = S.r
    for i in range((15, 9)[l]):
        a = i * 2.399; q = .10 + .20 * i ** .5; h = r.uniform(8.0, 11.0); c = way(r, (math.cos(a) * q, math.sin(a) * q, -.2), V(math.cos(a) * .10 + r.uniform(-.05, .05), math.sin(a) * .10 + r.uniform(-.05, .05), 1), h, (6, 4)[l], -.80, .04); g = r.uniform(.8, 1.2); col = (.150 * g, .215 * g, .058 * g) if r.random() < .8 else (.26 * g, .24 * g, .085 * g); S.tube(c, lambda t: .050 * (1 - .75 * t) + .004, PLAIN, 1, 1, (5, 3)[l], lambda t: tuple(x * (1.1 - .25 * (int(t * 6) % 2)) for x in col), lambda t: .5 * t ** 2)
        for k in range((22, 8)[l]): t = .28 + .70 * ((k + r.random()) / (22, 8)[l]) ** .85; o, d = at(c, t); b = r.random() * math.tau; e = n_(V(math.cos(b) * .75, math.sin(b) * .75, r.uniform(.15, 1.0))); w = r.uniform(.95, 1.35) * (1, 1.6)[l] * (1.12 - .35 * t); q = V(r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.2, .8)); q = q - e * (q @ e); S.card(o - e * w * .16, e, q, w, w, LEAF, 2 + r.randrange(2), leafy(r, .12), .5, .5 + .4 * t, (2, 1)[l])
        o, d = at(c, .93); S.card(o - d * .3, d, V(r.uniform(-1, 1), r.uniform(-1, 1), .1), 1.1, 1.3, LEAF, 3, leafy(r, .1), .5, .9, (2, 1)[l])
    return 7.6, 11.5
def drift(S, l): # petals on the road
    S.card((0, -.8, .02), V(0, 1, 0), V(0, 0, 1), 1.6, 1.6, LEAF, 1, (1, 1, 1), 0, 0, 1); return 1.7, .1
# name: shape, pictures, points of each, 1 = a tree, how thick its trunk is for whoever runs into it
MAKE = {'cherry_a': (lambda S, l: cherry(S, l, 7.6, 9.4, 1.9, 7, (0, 1, 0, 1), 1.18), 4, 480, 384, 1, .24), 'cherry_b': (lambda S, l: cherry(S, l, 5.8, 6.6, 1.6, 6, (0, 1, 2), 1.0), 4, 400, 336, 1, .17), 'cherry_c': (lambda S, l: cherry(S, l, 7.0, 7.6, 2.6, 7, (0, 1), .95, 2.9), 4, 440, 384, 1, .22), 'cherry_d': (lambda S, l: cherry(S, l, 6.6, 7.4, 1.7, 6, (2,), 1.06), 4, 440, 368, 1, .20), 'maple_a': (maple, 4, 448, 272, 1, .12), 'bamboo_a': (bamboo, 4, 328, 480, 1, .5), 'drift': (drift, 0, 8, 8, 0, 0)}
SEED = {'cherry_d': '7'}
if __name__ == '__main__':
    import json
    shapes = T.HOLD / 'shapes'; shapes.mkdir(exist_ok=True)
    for name, (make, views, w, h, tree, _) in MAKE.items():
        f = shapes / f'{name}.npz'
        if not ((T.ONLY and name in T.ONLY) or not f.exists() and not T.ONLY): continue
        d = {}
        for l in (0, 1): S = Shape(name + SEED.get(name, '0')); wide, high = make(S, l); d.update({f'p{l}': S.p, f'n{l}': S.n, f'uv{l}': S.uv, f'c{l}': S.c, f'lay{l}': S.lay, f'flex{l}': S.flex, f'thin{l}': S.thin, f'f{l}': S.f, f'ao{l}': T.shade(S, 28)}); d[f'ao{l}'] = np.where(np.array(S.lay) == FLOWER, .42 + .58 * np.array(d[f'ao{l}']), d[f'ao{l}']); S0 = S if l == 0 else S0 # light goes through petals and from one to the next
        np.savez_compressed(f, wide=wide, high=high, **{k: np.array(v) for k, v in d.items()}); S0.c = [tuple(x * 1.8 for x in c) if q < 5 else c for c, q in zip(S0.c, S0.lay)] # the pictures of barks are that much darker
        for i in range(int(T.ARG.get('views', views))): own, above, front = T.pictures(T.turned(S0, i / views * math.tau), wide, high, w, h, name); np.savez_compressed(T.HOLD / f'{name}-{i}-{w}x{h}.npz', own=own, above=above, front=front, wide=wide, high=high)
        print(name, len(d['f0']), len(d['f1']), 'triangles, ao', round(float(np.mean(d['ao0'])), 2), flush=True)
    if not T.ONLY: T.write({n: {'trunk': 1} if m[4] else {} for n, m in MAKE.items()}, lambda lay: lay); (T.HOLD / 'list.json').write_text(json.dumps([[n, m[1], m[2], m[3], m[4]] for n, m in MAKE.items() if m[1]]))
