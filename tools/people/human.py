"""MakeHuman's free models (CC0): how to read them, dress a body, thin it and find one's way on its pattern. Used by make.py and cloth.py here and by the monsters that once were people."""
import numpy as np
F = np.float32

unit = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9); step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def read_obj(path):
    v, vt, f, g, grp = [], [], [], [], ''
    for line in open(path, encoding='utf-8', errors='ignore'):
        p = line.split()
        if not p: continue
        if p[0] == 'v': v.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
        elif p[0] == 'g': grp = p[1] if len(p) > 1 else ''
        elif p[0] == 'f': f.append([tuple(int(x) - 1 if x else 0 for x in (c.split('/') + ['1'])[:2]) for c in p[1:]]); g.append(grp)
    return np.array(v), np.array(vt), f, g
def target(MH, name):
    i, d = [], []
    for line in open(MH / 'targets' / (name + '.target'), encoding='utf-8', errors='ignore'):
        p = line.split()
        if len(p) == 4 and p[0].isdigit(): i.append(int(p[0])); d.append([float(x) for x in p[1:]])
    return np.array(i, int), np.array(d, float).reshape(-1, 3)
def clo(path): # how a piece of clothing hangs on the body: three corners of the body for each of its own
    s, rows, on, hide = {}, [], False, set()
    for line in open(path, encoding='utf-8', errors='ignore'):
        p = line.split()
        if not p or p[0].startswith('#'): continue
        if p[0] in ('x_scale', 'y_scale', 'z_scale'): s[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == 'verts': on = True
        elif p[0] == 'delete_verts': on = 'del'
        elif on == 'del':
            t = line.replace('-', ' - ').split(); k = 0
            while k < len(t):
                if not t[k].isdigit(): k += 1; continue
                if k + 2 < len(t) and t[k + 1] == '-': hide.update(range(int(t[k]), int(t[k + 2]) + 1)); k += 3
                else: hide.add(int(t[k])); k += 1
        elif on:
            if len(p) == 1 and p[0].isdigit(): rows.append(([int(p[0])] * 3, [1, 0, 0], [0, 0, 0]))
            elif len(p) >= 9 and p[0].isdigit(): rows.append(([int(x) for x in p[:3]], [float(x) for x in p[3:6]], [float(x) for x in p[6:9]]))
            elif p[0] not in ('material', 'vertexboneweights_file'): on = False
    return s, np.array([r[0] for r in rows]), np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), hide
def fit(c, V): s, i, w, o = c[:4]; k = np.array([abs(V[s[a][0]][n] - V[s[a][1]][n]) / s[a][2] if a in s else 1 for n, a in enumerate('xyz')]); return (V[i] * w[:, :, None]).sum(1) + o * k
game = lambda P: np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1) * .1 # X right, Y ahead, Z up, metres


def tri(faces): return np.array([[q[a][0] for a in t] for q in faces for t in ([0, 1, 2], [0, 2, 3])[:len(q) - 2]]), np.array([[q[a][1] for a in t] for q in faces for t in ([0, 1, 2], [0, 2, 3])[:len(q) - 2]])
def islands(n, T): # which corners hang together
    r = np.arange(n)
    def f(a):
        while r[a] != a: r[a] = r[r[a]]; a = r[a]
        return a
    for a, b, c in T: x = f(a); r[f(b)] = x; r[f(c)] = x
    return np.array([f(i) for i in range(n)])
def normals(P, T): n = np.zeros_like(P); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)


def nearest(Q, P, values): from scipy.spatial import cKDTree; d, i = cKDTree(P).query(Q, k=3); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True); return (values[i] * w[:, :, None]).sum(1)
def split(T, UV, n_uv): # corners with their own place in the picture
    key, inv = np.unique(T.ravel() * n_uv + UV.ravel(), return_inverse=True); return key // n_uv, key % n_uv, inv.reshape(-1, 3)


def lay(P, T, U, vt, Q, R): # places in the pattern for the thinned triangles: each one stays within one piece of it. Corners between two pieces come twice
    from mathutils import Vector; from mathutils.bvhtree import BVHTree; ch = islands(len(vt), U)[U[:, 0]]; pts = [tuple(p) for p in P]; whole = BVHTree.FromPolygons(pts, [tuple(map(int, t)) for t in T]); own = {c: (k := np.flatnonzero(ch == c), BVHTree.FromPolygons(pts, [tuple(map(int, T[i])) for i in k])) for c in np.unique(ch)}; key, vert, uv, ix = {}, [], [], np.zeros_like(R)
    for r, t in enumerate(R):
        c = ch[whole.find_nearest(Vector(Q[t].mean(0)))[2]]; k, tree = own[c]
        for a in range(3):
            if (t[a], c) not in key: q, _, i, _ = tree.find_nearest(Vector(Q[t[a]])); f = k[i]; A, B, C = P[T[f]]; e, g, h = B - A, C - A, np.array(q) - A; d = np.array([[e @ e, e @ g], [e @ g, g @ g]]); w = np.linalg.solve(d + np.eye(2) * 1e-14, [e @ h, g @ h]); w = np.clip(np.array([1 - w.sum(), *w]), 0, 1); w /= w.sum(); key[t[a], c] = len(vert); vert.append(t[a]); uv.append(w @ vt[U[f]])
            ix[r, a] = key[t[a], c]
    uv = np.array(uv) % 1.0000001; return np.array(vert), ix, np.stack([uv[:, 0], 1 - uv[:, 1]], 1)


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
def noise(x, y, seed): # smooth, about -1 .. 1, one bump per unit
    r = np.random.default_rng(seed).random((64, 64)).astype(F) * 2 - 1; i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); g = lambda a, b: r[(j + b) % 64, (i + a) % 64]; return (g(0, 0) * (1 - u) + g(1, 0) * u) * (1 - v) + (g(0, 1) * (1 - u) + g(1, 1) * u) * v
