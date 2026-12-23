"""Monsters, as formulas with bones.    <blender python> tools/monsters/make.py assets [--look folder]"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'cars'))
from build import thin, hpk
import build
from solid import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ZONE = {'hide': 0, 'bone': 1, 'dark': 2, 'eye': 3, 'horn': 4, 'raw': 5}


def chain(pts, radii): # limbs: from joint to joint, thinner towards the end
    return [pipe(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)]
def rough(f, a, k, s=0.): # skin that is not smooth
    return lambda x, y, z: f(x, y, z) + a * (np.sin(x * k + s) * np.sin(y * k * .83 + 1.7 + s) * np.sin(z * k * 1.17 + .6) + .5 * np.sin(x * k * 2.3) * np.sin(y * k * 2.1 + s) * np.sin(z * k * 2.6 + 2.))
mirror = lambda p: [-p[0], p[1], p[2]]


class Creature:
    def __init__(self): self.bones, self.joint, self.parent, self.flesh, self.extra = [], [], [], [], []
    def bone(self, name, at, parent=None): self.bones.append(name); self.joint.append(list(map(float, at))); self.parent.append(-1 if parent is None else self.bones.index(parent)); return name
    def put(self, bone, *f): self.flesh += [(self.bones.index(bone), g) for g in f]
    def add(self, bone, zone, f, tris, step=.012): self.extra.append((self.bones.index(bone), zone, f, tris, step))


def stag():
    c = Creature(); c.bone('pelvis', (0, -.95, 1.75)); c.bone('spine', (0, -.35, 1.86), 'pelvis'); c.bone('chest', (0, .30, 1.84), 'spine'); c.bone('neck', (0, .78, 1.98), 'chest'); c.bone('head', (0, 1.28, 2.52), 'neck'); c.bone('jaw', (0, 1.36, 2.42), 'head')
    ribs = [ring('y', 0, 1.66 - .02 * abs(k), .52 - .16 * k, .235 - .016 * abs(k - 1), .026) for k in range(6)]
    c.put('pelvis', ball(0, -.98, 1.72, .20, .34, .22), pipe((0, -1.2, 1.75), (0, -1.62, 1.45), .05, .012)); c.put('spine', pipe((0, -.95, 1.80), (0, -.2, 1.88), .115, .13), *[ball(0, -.9 + .13 * i, 1.95 + .02 * np.sin(i), .028, .035, .06) for i in range(6)]); c.put('chest', ball(0, .22, 1.70, .235, .52, .31), either(*ribs), *[ball(0, -.12 + .13 * i, 2.02 - .004 * i * i, .026, .034, .075) for i in range(7)]); c.put('neck', pipe((0, .62, 1.86), (0, 1.0, 2.22), .17, .105), pipe((0, 1.0, 2.22), (0, 1.27, 2.48), .105, .085))
    c.put('head', pipe((0, 1.24, 2.52), (0, 1.42, 2.55), .10, .085))
    skull = either(ball(0, 1.40, 2.57, .105, .16, .10), pipe((0, 1.46, 2.56), (0, 1.84, 2.36), .075, .036), k=.05); sock = twin(ball(.078, 1.47, 2.595, .036, .042, .034)); c.add('head', 'bone', less(less(skull, sock, k=.012), twin(ball(.022, 1.86, 2.375, .012, .045, .016)), k=.008), 900, .0085); c.add('head', 'eye', twin(ball(.070, 1.475, 2.595, .017)), 60, .006); c.add('head', 'dark', twin(ball(.062, 1.465, 2.595, .030)), 60, .008); c.add('jaw', 'bone', either(twin(pipe((.055, 1.36, 2.45), (.018, 1.74, 2.30), .017, .010)), pipe((-.018, 1.74, 2.30), (.018, 1.74, 2.30), .010)), 180, .008); c.add('jaw', 'bone', twin(either(*[pipe((.052 - .006 * i, 1.42 + .055 * i, 2.44 - .022 * i), (.052 - .006 * i, 1.425 + .055 * i, 2.475 - .022 * i), .007, .002) for i in range(6)])), 200, .005)
    beam = [(.05, 1.34, 2.66), (.20, 1.20, 2.86), (.46, 1.06, 3.02), (.66, 1.10, 3.30), (.62, 1.26, 3.58)]; tines = [((.13, 1.27, 2.77), (.17, 1.52, 2.92)), ((.32, 1.13, 2.94), (.38, 1.42, 3.12)), ((.55, 1.07, 3.10), (.90, 1.16, 3.22)), ((.66, 1.10, 3.28), (.86, .98, 3.54)), ((.64, 1.18, 3.44), (.48, 1.02, 3.72))]
    c.add('head', 'horn', twin(either(*chain(beam, [.036, .034, .028, .021, .006]), *[pipe(a, b, .019, .004) for a, b in tines], k=.02)), 900, .0095)
    for s, sg in (('L', -1), ('R', 1)):
        m = (lambda p: (sg * p[0], p[1], p[2]))
        f = [m((.17, .42, 1.70)), m((.21, .50, 1.18)), m((.18, .36, .62)), m((.17, .47, .10))]; h = [m((.15, -1.0, 1.66)), m((.20, -.80, 1.12)), m((.18, -1.22, .66)), m((.17, -1.08, .10))]
        for n, q, r in (('f', f, (.115, .072, .046, .036)), ('h', h, (.135, .080, .046, .036))): c.bone(f'{n}up{s}', q[0], 'chest' if n == 'f' else 'pelvis'); c.bone(f'{n}lo{s}', q[1], f'{n}up{s}'); c.bone(f'{n}ft{s}', q[2], f'{n}lo{s}'); g = chain(q, r); c.put(f'{n}up{s}', g[0]); c.put(f'{n}lo{s}', g[1]); c.put(f'{n}ft{s}', g[2]); e = q[3]; c.add(f'{n}ft{s}', 'horn', either(*[pipe((e[0] + d * .03, e[1], .12), (e[0] + d * .06, e[1] + .13 - abs(d) * .02, .015), .030, .008) for d in (-1, 0, 1)], k=.01), 130, .009)
    c.info = dict(tris=4200, step=.017, melt=.07, rough=(.010, 31.), gait='four', scale=1.0, eye=[.07, 1.475, 2.595], reach=2.1); return c


def hound():
    c = Creature(); c.bone('pelvis', (0, -.52, .82)); c.bone('spine', (0, -.18, .86), 'pelvis'); c.bone('chest', (0, .18, .86), 'spine'); c.bone('neck', (0, .46, .92), 'chest'); c.bone('head', (0, .74, 1.02), 'neck'); c.bone('jaw', (0, .80, .98), 'head'); c.put('pelvis', ball(0, -.50, .80, .13, .20, .15), pipe((0, -.66, .84), (0, -1.05, .66), .030, .006)); c.put('spine', pipe((0, -.5, .84), (0, 0, .88), .085, .11)); c.put('chest', ball(0, .16, .80, .165, .32, .22)); c.put('neck', pipe((0, .36, .86), (0, .70, 1.0), .125, .10)); c.put('head', ball(0, .82, 1.03, .10, .14, .095), pipe((0, .88, 1.03), (0, 1.12, .985), .062, .038))
    c.add('spine', 'horn', either(*[pipe((0, -.45 + .09 * i, .93), (0, -.52 + .09 * i, 1.03 + .05 * np.sin(i * .9)), .018, .002) for i in range(5)]), 160, .008); c.add('chest', 'horn', either(*[pipe((0, .0 + .09 * i, .98), (0, -.07 + .09 * i, 1.13 - .012 * i), .020, .002) for i in range(5)]), 160, .008); c.add('jaw', 'raw', both(pipe((0, .84, .955), (0, 1.09, .925), .046, .026), below(.96)), 160, .009); c.add('jaw', 'bone', twin(either(*[pipe((.036 - .003 * i, .92 + .035 * i, .955), (.036 - .003 * i, .925 + .035 * i, .985 + .010 * (i == 4)), .008, .001) for i in range(6)])), 160, .005); c.add('head', 'bone', twin(either(*[pipe((.040 - .003 * i, .93 + .036 * i, .995), (.040 - .003 * i, .935 + .036 * i, .955 - .014 * (i == 4)), .008, .001) for i in range(6)])), 160, .005); c.add('head', 'eye', twin(either(ball(.066, .885, 1.065, .014), ball(.078, .845, 1.075, .010))), 60, .005); c.add('head', 'hide', twin(pipe((.06, .74, 1.10), (.13, .66, 1.24), .034, .004)), 90, .009)
    for s, sg in (('L', -1), ('R', 1)):
        m = (lambda p: (sg * p[0], p[1], p[2])); f = [m((.12, .26, .80)), m((.15, .20, .50)), m((.13, .30, .24)), m((.13, .31, .05))]; h = [m((.10, -.52, .78)), m((.14, -.38, .50)), m((.12, -.66, .28)), m((.12, -.58, .05))]
        for n, q, r in (('f', f, (.080, .050, .032, .030)), ('h', h, (.095, .052, .030, .030))): c.bone(f'{n}up{s}', q[0], 'chest' if n == 'f' else 'pelvis'); c.bone(f'{n}lo{s}', q[1], f'{n}up{s}'); c.bone(f'{n}ft{s}', q[2], f'{n}lo{s}'); g = chain(q, r); c.put(f'{n}up{s}', g[0]); c.put(f'{n}lo{s}', g[1]); c.put(f'{n}ft{s}', g[2], ball(q[3][0], q[3][1] + .04, .045, .045, .075, .035)); c.add(f'{n}ft{s}', 'horn', either(*[pipe((q[3][0] + d * .025, q[3][1] + .09, .045), (q[3][0] + d * .032, q[3][1] + .15, .012), .011, .002) for d in (-1, 0, 1)]), 90, .006)
    c.info = dict(tris=3000, step=.0115, melt=.05, rough=(.006, 52.), gait='four', scale=1.15, eye=[.066, .885, 1.065], reach=1.3); return c


def man():
    c = Creature(); c.bone('pelvis', (0, 0, 1.56)); c.bone('spine', (0, 0, 1.78), 'pelvis'); c.bone('chest', (0, .02, 2.04), 'spine'); c.bone('neck', (0, 0, 2.38), 'chest'); c.bone('head', (0, .02, 2.56), 'neck'); c.bone('jaw', (0, .06, 2.60), 'head'); c.put('pelvis', ball(0, 0, 1.55, .135, .085, .12)); c.put('spine', pipe((0, 0, 1.58), (0, .01, 1.98), .072, .085)); c.put('chest', ball(0, .01, 2.12, .165, .10, .22), either(*[ring('z', 0, .015, 1.94 + .055 * k, .125 + .012 * k - .002 * k * k, .014) for k in range(6)]), twin(pipe((0, 0, 2.31), (.21, -.01, 2.31), .045, .045))); c.put('neck', pipe((0, 0, 2.28), (0, .02, 2.56), .048, .046))
    head = either(ball(0, .03, 2.74, .098, .115, .155), ball(0, .055, 2.62, .068, .08, .09), k=.05); eyes = twin(ball(.040, .135, 2.755, .026, .035, .034)); mouth = ball(0, .135, 2.605, .030, .05, .058); c.add('head', 'bone', less(less(head, eyes, k=.012), mouth, k=.012), 900, .0085); c.add('head', 'dark', either(twin(ball(.040, .105, 2.755, .030, .03, .038)), ball(0, .085, 2.605, .034, .04, .062)), 160, .009); c.add('head', 'eye', twin(ball(.040, .126, 2.752, .0075)), 40, .003)
    for s, sg in (('L', -1), ('R', 1)):
        m = (lambda p: (sg * p[0], p[1], p[2])); a = [m((.215, 0, 2.30)), m((.30, -.04, 1.76)), m((.31, .06, 1.22)), m((.31, .10, 1.08))]; l = [m((.085, 0, 1.52)), m((.105, .04, .82)), m((.10, -.03, .09)), m((.10, .12, .04))]
        c.bone(f'arm{s}', a[0], 'chest'); c.bone(f'fore{s}', a[1], f'arm{s}'); c.bone(f'hand{s}', a[2], f'fore{s}'); g = chain(a[:3], (.050, .034, .024)); c.put(f'arm{s}', g[0], ball(*a[1], .036)); c.put(f'fore{s}', g[1]); c.put(f'hand{s}', ball(*m((.31, .08, 1.15)), .034, .022, .062)); c.add(f'hand{s}', 'hide', either(*[either(pipe(m((.285 + .017 * i, .085, 1.11)), m((.275 + .024 * i, .11 + .01 * (i % 2), .96)), .011, .009), pipe(m((.275 + .024 * i, .11 + .01 * (i % 2), .96)), m((.268 + .028 * i, .10, .80 + .015 * i)), .009, .002)) for i in range(4)], pipe(m((.29, .11, 1.14)), m((.24, .16, 1.02)), .011, .002)), 260, .0062)
        c.bone(f'thigh{s}', l[0], 'pelvis'); c.bone(f'shin{s}', l[1], f'thigh{s}'); c.bone(f'foot{s}', l[2], f'shin{s}'); g = chain(l[:3], (.075, .046, .030)); c.put(f'thigh{s}', g[0], ball(*l[1], .049)); c.put(f'shin{s}', g[1]); c.put(f'foot{s}', pipe(l[2], m((.10, .20, .03)), .034, .020))
    c.info = dict(tris=3600, step=.0125, melt=.04, rough=(.005, 60.), gait='two', scale=1.0, eye=[.04, .13, 2.752], reach=1.7); return c


def legs():
    c = Creature(); c.bone('body', (0, -.2, 1.9)); c.bone('back', (0, -.45, 1.95), 'body'); c.bone('head', (0, .42, 1.86), 'body'); c.put('body', ball(0, .05, 1.88, .30, .46, .22)); c.put('back', ball(0, -.98, 2.12, .46, .66, .44), pipe((0, -.4, 1.94), (0, -.7, 2.0), .13, .2)); c.put('head', ball(0, .58, 1.86, .21, .24, .17)); c.add('head', 'eye', either(twin(ball(.055, .79, 1.93, .030)), twin(ball(.12, .75, 1.955, .022)), twin(ball(.155, .69, 1.985, .017)), twin(ball(.045, .81, 1.87, .018))), 200, .008); c.add('head', 'horn', twin(either(pipe((.09, .74, 1.76), (.10, .90, 1.60), .045, .030), pipe((.10, .90, 1.60), (.035, .93, 1.40), .030, .003), k=.02)), 260, .010); c.add('back', 'bone', twin(either(ball(.16, -1.05, 2.50, .09, .16, .035), ball(.10, -.75, 2.46, .05, .10, .03), ball(.13, -1.38, 2.36, .06, .09, .03))), 200, .012)
    for i, (a, spread, r0) in enumerate(((.62, 2.05, .36), (.98, 2.25, .10), (1.72, 2.30, -.12), (2.35, 2.10, -.30))):
        for s, sg in (('L', -1), ('R', 1)): d = np.array([np.sin(a) * sg, np.cos(a), 0]); p0 = np.array([.22 * sg, r0 * .8, 1.84]); p1 = p0 + d * .75 + [0, 0, 1.25]; p2 = p0 + d * 1.75 + [0, 0, .30]; p3 = p0 * [1, 1, 0] + d * spread * 1.12; c.bone(f'a{i}{s}', p0, 'body'); c.bone(f'b{i}{s}', p1, f'a{i}{s}'); c.bone(f'c{i}{s}', p2, f'b{i}{s}'); c.put(f'a{i}{s}', pipe(p0, p1, .085, .055)); c.put(f'b{i}{s}', ball(*p1, .068), pipe(p1, p2, .055, .036)); c.put(f'c{i}{s}', ball(*p2, .042), pipe(p2, p3, .036, .006)); c.info_feet = getattr(c, 'info_feet', []) + [p3.round(3).tolist()]
    c.info = dict(tris=6200, step=.020, melt=.05, rough=(.010, 38.), gait='eight', scale=1.15, eye=[.055, .80, 1.93], reach=2.6, feet=c.info_feet); return c


def build_one(name, make, look=None):
    import time
    t0 = time.time(); c = make(); I = c.info; fl = c.flesh
    f = rough(lambda x, y, z: __import__('functools').reduce(lambda a, b: smin(a, b, I['melt']), [g(x, y, z) for _, g in fl]), *I['rough']); P = np.array(c.joint); far_ = 4.2; P0, T0 = mesh(f, [-far_, -far_, -.1], [far_, far_, 4.4], I['step'], mirror=False); P0, T0 = thin(P0, T0, I['tris']); out = [(P0, T0, f, ZONE['hide'], None)]
    for b, zone, g, n, st in c.extra: q, t = mesh(g, [-2, -2.4, -.1], [2, 2.4, 4.2], st, mirror=False); q, t = thin(q, t, n); out.append((q, t, g, ZONE[zone], b))
    A, B, N, Z, W, S, base = [], [], [], [], [], [], 0; bp, bt = [], []
    for q, t, g, z, b in out:
        if not len(t): print('  nothing left of', z, 'in', name); continue
        a = q[t]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); mid = a.mean(1); flip = (gradient(g, mid) * fn).sum(1) < 0; t[flip] = t[flip][:, ::-1]; n = gradient(g, q, 4e-3); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        if b is None: D = np.full((len(q), len(c.bones)), 9.); [D.__setitem__((slice(None), i), np.minimum(D[:, i], h(*q.T))) for i, h in fl]; w = np.exp(-np.maximum(D - D.min(1, keepdims=True), 0) / .028)
        else: w = np.zeros((len(q), len(c.bones))); w[:, b] = 1
        A.append(q); B.append(t + base); N.append(n); Z.append(np.full(len(q), z)); W.append(w); base += len(q)
    A, B, N, Z, W = map(np.concatenate, (A, B, N, Z, W)); bvh = BVHTree.FromPolygons([tuple(p) for p in A], [tuple(map(int, t)) for t in B]); k = np.arange(26) + .5; ph = np.arccos(np.sqrt(1 - k / 26)); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); S = np.ones(len(A))
    for i, (p, n) in enumerate(zip(A, N)):
        a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a) + 1e-9; V = D @ np.stack([a, np.cross(n, a), n]); S[i] = np.mean([1. if h[0] is None else min(1, h[3] / .6) * .5 for h in (bvh.ray_cast(Vector(p + n * .012), Vector(v), .6) for v in V)])
    print(f'{name:<8} {len(B)} triangles, {len(A)} corners, {len(c.bones)} bones, {time.time() - t0:.0f} s', flush=True); return c, A, B, N, Z, S, W


def emit(P, T, N, zone, shade, Wt, scale):
    n = len(P); b = np.zeros((n, 24), np.uint8); b[:, 0:6] = np.round(P / scale * 32767).astype('<i2').view(np.uint8).reshape(n, 6); b[:, 6] = zone; b[:, 7] = np.round(np.clip(shade, 0, 1) * 255); b[:, 8:11] = np.round(N * 127).astype(np.int8).view(np.uint8); o = np.argsort(-Wt, 1)[:, :4]; w = np.take_along_axis(Wt, o, 1); w = w / (w.sum(1, keepdims=True) + 1e-9); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); b[:, 12:16] = o; b[:, 16:20] = q; seen, first, ix = {}, [], np.zeros(T.size, int)
    for i, v in enumerate(T.ravel()):
        if v not in seen: seen[v] = len(first); first.append(v)
        ix[i] = seen[v]
    return b[first], ix


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1]); meta, vb, ib, nv, at = {'zones': ZONE, 'monsters': {}}, [], [], 0, 0
    for name, make in (('stag', stag), ('pack', hound), ('man', man), ('legs', legs)):
        c, A, B, N, Z, S, W = build_one(name, make); scale = float(np.abs(A).max()) * 1.001; b, ix = emit(A, B, N, Z, S, W, scale); vb.append(b); ib.append(ix + nv); meta['monsters'][name] = {**c.info, 'size': scale, 'bones': c.bones, 'parent': c.parent, 'joints': [[round(x, 4) for x in j] for j in c.joint], 'part': [at, len(ix)]}; nv += len(b); at += len(ix)
    hpk(out / 'monsters.bin', meta, np.concatenate(vb), np.concatenate(ib)); print('monsters.bin', (out / 'monsters.bin').stat().st_size // 1000, 'kB')
