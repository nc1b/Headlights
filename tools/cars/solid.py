"""Solid shapes as formulas: every shape is a function f(x, y, z) that is negative inside, and tells roughly how far the surface is. X right, Y forward, Z up, metres.
Works on whole grids (three open arrays) and on single points alike, so the same formula gives the mesh and afterwards the exact normals."""
import numpy as np


def poly(points, steps=4):
    """Closed polygon with rounded corners, points = (u, v[, radius]) -> f(u, v), the exact signed distance."""
    P = [tuple(p) + (0,) * (3 - len(p)) for p in points]; out = []; n = len(P)
    for i, (x, y, r) in enumerate(P):
        a, b = np.array(P[i - 1][:2], float), np.array(P[(i + 1) % n][:2], float); c = np.array([x, y], float); u, v = a - c, b - c; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        if r <= 0 or lu < 1e-9 or lv < 1e-9: out.append(c); continue
        u, v = u / lu, v / lv; ang = np.arccos(np.clip(u @ v, -1, 1))
        if ang > np.pi - .02: out.append(c); continue
        t = min(r / np.tan(ang / 2), lu * .49, lv * .49); r2 = t * np.tan(ang / 2); p, q = c + u * t, c + v * t; m = u + v; m = m / np.linalg.norm(m); o = c + m * (r2 / np.sin(ang / 2)); a0, a1 = np.arctan2(*(p - o)[::-1]), np.arctan2(*(q - o)[::-1]); d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
        out += [o + r2 * np.array([np.cos(a0 + d * k / steps), np.sin(a0 + d * k / steps)]) for k in range(steps + 1)]
    Q = np.array(out); look = []

    def f(u, v, table=True):
        if table and np.broadcast(u, v).size > 20000: # many places: from a table
            if not look:
                a, b = Q.min(0) - .5, Q.max(0) + .5; h = .005; n = np.ceil((b - a) / h).astype(int) + 2; look.extend([a, h, n, f(a[0] + np.arange(n[0])[:, None] * h, a[1] + np.arange(n[1])[None] * h, False).astype(np.float32)])
            a, h, n, T = look; p, q = np.broadcast_arrays(np.clip((np.asarray(u, np.float32) - a[0]) / h, 0, n[0] - 1.001), np.clip((np.asarray(v, np.float32) - a[1]) / h, 0, n[1] - 1.001)); i, j = p.astype(np.int32), q.astype(np.int32); s, t = p - i, q - j; return (T[i, j] * (1 - s) + T[i + 1, j] * s) * (1 - t) + (T[i, j + 1] * (1 - s) + T[i + 1, j + 1] * s) * t
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); best = np.full(u.shape, 1e18); inside = np.zeros(u.shape, bool)
        for (ax, ay), (bx, by) in zip(Q, np.roll(Q, -1, 0)):
            ex, ey = bx - ax, by - ay; wx, wy = u - ax, v - ay; t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-18), 0, 1); dx, dy = wx - ex * t, wy - ey * t; best = np.minimum(best, dx * dx + dy * dy)
            if ay != by: hit = ((ay > v) != (by > v)) & (u < ex * (v - ay) / (by - ay) + ax); inside ^= hit
        return np.where(inside, -1, 1) * np.sqrt(best)
    f.points = Q
    return f


def curve(points):
    """Smooth curve through (u, value) points (monotone cubic): no overshoot."""
    P = np.array(sorted(points), float); X, Y = P[:, 0], P[:, 1]; h = np.diff(X); d = np.diff(Y) / h; m = np.zeros(len(X)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(X) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])

    def f(u):
        u = np.asarray(u, float); i = np.clip(np.searchsorted(X, u) - 1, 0, len(h) - 1); t = np.clip((u - X[i]) / h[i], 0, 1); a, b, c, e = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2; return a * Y[i] + b * h[i] * m[i] + c * Y[i + 1] + e * h[i] * m[i + 1]
    return f


def memo(f): # many parts ask the same body about the same places: worked out once
    last = [None]
    def g(x, y, z):
        q = last[0]
        if q is None or q[0] is not x or q[1] is not y or q[2] is not z: q = last[0] = (x, y, z, f(x, y, z))
        return q[3]
    return g


def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25


def smax(a, b, k=0): return -smin(-a, -b, k)
def both(*f, k=0):
    def g(x, y, z):
        r = f[0](x, y, z)
        for q in f[1:]: r = smax(r, q(x, y, z), k)
        return r
    return g
def either(*f, k=0):
    def g(x, y, z):
        r = f[0](x, y, z)
        for q in f[1:]: r = smin(r, q(x, y, z), k)
        return r
    return g
def less(a, b, k=0): return lambda x, y, z: smax(a(x, y, z), -b(x, y, z), k)
def grow(f, d): return lambda x, y, z: f(x, y, z) - d
def move(f, dx=0, dy=0, dz=0): return lambda x, y, z: f(x - dx, y - dy, z - dz)
def twin(f): return lambda x, y, z: f(np.abs(x), y, z)
def turn_x(f, a, y0=0, z0=0): # about an axis across the car
    c, s = np.cos(a), np.sin(a); return lambda x, y, z: f(x, y0 + (y - y0) * c + (z - z0) * s, z0 - (y - y0) * s + (z - z0) * c)
def turn_z(f, a, x0=0, y0=0):
    c, s = np.cos(a), np.sin(a); return lambda x, y, z: f(x0 + (x - x0) * c + (y - y0) * s, y0 - (x - x0) * s + (y - y0) * c, z)
def box(cx, cy, cz, sx, sy, sz, r=.0): # centre, full sizes, rounding
    def f(x, y, z):
        a, b, c = np.abs(x - cx) - sx / 2 + r, np.abs(y - cy) - sy / 2 + r, np.abs(z - cz) - sz / 2 + r; return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2 + np.maximum(c, 0) ** 2) + np.minimum(np.maximum(a, np.maximum(b, c)), 0) - r
    return f
def ball(cx, cy, cz, rx, ry=None, rz=None):
    ry, rz = ry or rx, rz or rx
    def f(x, y, z): a = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2); return (a - 1) * min(rx, ry, rz)
    return f
def rod(axis, a, b, c0, c1, r, edge=0): # cylinder along an axis: middle in the other two, from c0 to c1
    def f(x, y, z):
        u, v, w = {'x': (y, z, x), 'y': (x, z, y), 'z': (x, y, z)}[axis]; d = np.sqrt((u - a) ** 2 + (v - b) ** 2) - r; e = np.abs(w - (c0 + c1) / 2) - (c1 - c0) / 2; return smax(d, e, edge)
    return f
def ring(axis, a, b, c, R, r):
    def f(x, y, z): u, v, w = {'x': (y, z, x), 'y': (x, z, y), 'z': (x, y, z)}[axis]; return np.sqrt((np.sqrt((u - a) ** 2 + (v - b) ** 2) - R) ** 2 + (w - c) ** 2) - r
    return f
def pipe(p, q, r, r2=None): # from place to place, may get thinner
    p, q = np.array(p, float), np.array(q, float); e = q - p; l = e @ e; r2 = r if r2 is None else r2
    def f(x, y, z): t = np.clip(((x - p[0]) * e[0] + (y - p[1]) * e[1] + (z - p[2]) * e[2]) / l, 0, 1); return np.sqrt((x - p[0] - e[0] * t) ** 2 + (y - p[1] - e[1] * t) ** 2 + (z - p[2] - e[2] * t) ** 2) - (r + (r2 - r) * t)
    return f
def side(pts): f = poly(pts); return lambda x, y, z: f(y, z)
def front(pts): f = poly(pts); return lambda x, y, z: f(x, z)
def top(pts): f = poly(pts); return lambda x, y, z: f(x, y)
def above(h): return lambda x, y, z: h - z
def below(h): return lambda x, y, z: z - h
def ahead(h): return lambda x, y, z: h - y
def behind(h): return lambda x, y, z: y - h
def outside(h): return lambda x, y, z: h - np.abs(x)
def within(h): return lambda x, y, z: np.abs(x) - h


TETRA = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float)
def gradient(f, P, e=1e-3): # four looks are enough
    x, y, z = P.T; g = np.zeros((len(P), 3))
    for t in TETRA: g += t * f(x + t[0] * e, y + t[1] * e, z + t[2] * e)[:, None]
    return g / (4 * e)


def snap(f, P, step): # on to the exact surface
    for _ in range(2): g = gradient(f, P); l = (g * g).sum(1) + 1e-9; d = -(f(*P.T) / l)[:, None] * g; m = np.linalg.norm(d, axis=1)[:, None]; P = P + d * np.minimum(1, step * .6 / (m + 1e-12))
    return P


def onto(fs, q, go=5): # on to all of these surfaces at once
    for _ in range(go):
        for f in fs: g = gradient(f, q); q = q - (f(*q.T) / ((g * g).sum(1) + 1e-6))[:, None] * g
    return q


def crease(P, edges, reach): # where two surfaces meet at an angle, the corners near by go right on to the line
    for a, b in edges:
        near = np.nonzero((np.abs(a(*P.T)) < reach) & (np.abs(b(*P.T)) < reach))[0]
        if not len(near): continue
        q = onto((a, b), P[near]); good = (np.linalg.norm(q - P[near], axis=1) < reach * 1.6) & (np.abs(a(*q.T)) < 1e-3) & (np.abs(b(*q.T)) < 1e-3); P[near[good]] = q[good]
    return P


def sharp(P, T, edges, step):
    """Marching cubes know no edges: a triangle there lies half on one surface and half on the other, and the edge looks like a saw. Such triangles are cut where the two surfaces meet."""
    for a, b in edges:
        near = np.nonzero((np.abs(a(*P.T)) < step * 3) & (np.abs(b(*P.T)) < step * 3))[0]
        if not len(near): continue
        for f, g in ((a, b), (b, a)): mine = near[np.abs(f(*P[near].T)) <= np.abs(g(*P[near].T))]; q = onto((f,), P[mine], 2); ok = np.linalg.norm(q - P[mine], axis=1) < step; P[mine[ok]] = q[ok]
        P = crease(P, ((a, b),), step * .3); tol = step * .1; kind = np.zeros(len(P), int); va, vb = np.abs(a(*P[near].T)) < tol, np.abs(b(*P[near].T)) < tol; kind[near] = va * 1 + vb * 2
        t = np.nonzero(((kind[T] == 1).any(1)) & ((kind[T] == 2).any(1)))[0]
        if not len(t): continue
        E = np.sort(np.concatenate([T[t][:, [0, 1]], T[t][:, [1, 2]], T[t][:, [2, 0]]]), 1); E = np.unique(E[kind[E[:, 0]] + kind[E[:, 1]] == 3], axis=0); E = E[(kind[E] > 0).all(1) & (kind[E] < 3).all(1)]; mid = (P[E[:, 0]] + P[E[:, 1]]) / 2; q = onto((a, b), mid, 8); far_ = np.linalg.norm(q - mid, axis=1) > step * 2; q[far_] = mid[far_]; new = {tuple(e): len(P) + i for i, e in enumerate(E.tolist())}; P = np.concatenate([P, q]); add = []; cut = lambda i, j: new.get((min(i, j), max(i, j)))
        for i, j, k in T[t].tolist():
            for x, y, z in ((i, j, k), (j, k, i), (k, i, j)): # turned until x is the one that stands alone, or x-y is the only edge that is cut
                p, r, w = cut(x, y), cut(x, z), cut(y, z)
                if p is not None and r is not None: add += [(x, p, r), (p, y, z), (p, z, r)]; break
                if p is not None and w is None: add += [(x, p, z), (p, y, z)]; break
            else: add.append((i, j, k))
        T = np.concatenate([np.delete(T, t, 0), np.array(add, int)])
    return P, T


def mesh(f, lo, hi, step, mirror=True, keep=None, edges=()):
    """Triangles of the surface of f inside a box, corners pushed on to the exact surface. mirror: only the right half is computed (box from x = 0), then doubled. keep(points) says which triangles stay."""
    from skimage.measure import marching_cubes
    lo, hi = np.array(lo, float), np.array(hi, float)
    if mirror: lo[0] = 0
    # a coarse look first: where is anything at all?
    q = min(.05, float((hi - lo).min()) / 4); n = np.maximum(np.ceil((hi - lo) / q).astype(int) + 1, 3); a = [(lo[k] + np.arange(n[k]) * q).astype(np.float32) for k in range(3)]; v = np.broadcast_to(f(a[0][:, None, None], a[1][None, :, None], a[2][None, None, :]), tuple(n)) < q * 1.8
    if not v.any(): return np.zeros((0, 3)), np.zeros((0, 3), int)
    for k in range(3): on = np.nonzero(v.any(tuple(j for j in range(3) if j != k)))[0]; l, h = lo[k] + (on[0] - 1.5) * q, lo[k] + (on[-1] + 1.5) * q; lo[k], hi[k] = max(lo[k], l), min(hi[k], h)
    if mirror and lo[0] < q * 2: lo[0] = 0
    if mirror and lo[0] > 0: lo[0] = max(lo[0], step)
    n = np.maximum(np.ceil((hi - lo) / step).astype(int) + 1, 3); ax = [(lo[k] + np.arange(n[k]) * step).astype(np.float32) for k in range(3)]; v = np.broadcast_to(f(ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :]), tuple(n)).astype(np.float32)
    if v.min() > 0 or v.max() < 0: return np.zeros((0, 3)), np.zeros((0, 3), int)
    P, T, _, _ = marching_cubes(v, 0.); P = lo + P * step; T = T[:, ::-1]
    mid = mirror & (P[:, 0] < step * .02)
    P = snap(f, P, step) if len(P) < 60000 else P
    if len(edges): P, T = sharp(P, T, edges, step); mid = np.concatenate([mid, np.zeros(len(P) - len(mid), bool)])
    if mirror: P[mid, 0] = 0
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); T = T[ar > 1e-10]
    mc = P[T].mean(1); some = np.linspace(0, len(T) - 1, min(len(T), 200)).astype(int); q = T[some]
    if ((gradient(f, mc[some]) * np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]])).sum(1)).mean() < 0: T = T[:, ::-1]
    if keep is not None: T = T[keep(mc)]
    if mirror:
        k = len(P); Q = P * [-1, 1, 1]; same = np.where(P[:, 0] == 0, np.arange(k), np.arange(k) + k); P = np.concatenate([P, Q]); T = np.concatenate([T, same[T][:, ::-1]])
    u, inv = np.unique(T, return_inverse=True); return P[u], inv.reshape(-1, 3)
