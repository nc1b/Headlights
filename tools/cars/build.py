"""From a car's numbers (cars.py) to triangles: parts are cut out of one solid body, thinned out, shaded and packed.   <blender python> tools/cars/build.py [names] [--look folder]   -> assets/cars.bin"""
import sys, pathlib, json, gzip, struct, time
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from solid import *

MATS = ['paint', 'trim', 'glass', 'black', 'chrome', 'head', 'tail', 'turn', 'white', 'inside', 'seat', 'grille', 'under', 'lamp', 'plate', 'sign', 'wood', 'cloth']; M = {n: i for i, n in enumerate(MATS)}
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def loft(shape):
    """A body from three outlines: side view, how wide it is along its length, and its cross section (x measured from the widest place). crown bends the top, bow the nose and the tail."""
    S, w, C = poly(shape['side']), curve(shape['width']), poly([(p[0] or -1., *p[1:]) for p in shape['sect']]); # it goes on beyond the middle: an edge there would be a groove along the whole car
    W = max(p[0] for p in shape['sect']); k, crown, bf, br, mid = shape.get('round', .05), shape.get('crown', .05), shape.get('bow', .06), shape.get('tail', .04), shape.get('mid', 0)
    def f(x, y, z):
        q = x * x; yy = y + q * (bf * st(mid, mid + 1, y) - br * st(mid, mid - 1, y)); a = S(yy, z + crown * q); b = C(np.abs(x) + W - w(y), z); return smax(a, b, k)
    return f


def evenly(reg, solid, e=.012):
    """How far it is to the edge of a region, measured along the skin and not across it: a windscreen is drawn from the front, and where it bends round to the side a finger's width of rubber would become a hand's."""
    def f(x, y, z):
        x, y, z = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32), np.asarray(z, np.float32)); d = np.broadcast_to(reg(x, y, z), x.shape); out = np.array(d, np.float32); near = np.abs(d) < .06
        if not near.any(): return out
        p = [a[near] for a in (x, y, z)]; look = lambda g, k: g(*[a + (e if i == k else 0) for i, a in enumerate(p)]); a = d[near]; s = solid(*p); g = [look(reg, k) - a for k in range(3)]; n = [look(solid, k) - s for k in range(3)]; c = sum(u * v for u, v in zip(g, n)) / (np.sqrt(sum(u * u for u in g)) * np.sqrt(sum(u * u for u in n)) + 1e-12); out[near] = a / np.maximum(np.sqrt(np.maximum(1 - c * c, 0)), .14); return out
    return f


class Part:
    def __init__(self, mat, f, lo, hi, tris, step=.012, mirror=True, keep=None, rules=(), by=None, edges=()): self.__dict__.update(locals()) # edges: pairs of surfaces that meet in a sharp line; by: the surface that it follows, where its own edges would only spoil how it shines


def body(c):
    """All parts of a car."""
    low = loft(c['low']); solid = low; parts = []; add = lambda *a, **k: parts.append(Part(*a, **k)); L0, L1, W, H = c['box']; big = ([0, L0, .05], [W + .12, L1, H + .1])
    if 'cab' in c: solid = either(low, loft(c['cab']), k=c.get('blend', .03))
    for w in c['wheels']: # lips over the wheels
        y, z, r, x = w['y'], w['r'], w['r'], w['x']; lip = c.get('lip')
        if lip: solid = either(solid, both(rod('x', y, z + lip.get('up', 0), 0, x + w['w'] / 2 + lip['out'], r + lip['big'], .03), above(lip.get('low', z - .06)), k=.02), k=lip.get('soft', .06))
    for f in c.get('add', []): solid = either(solid, f, k=.02)
    for f in c.get('cut', []): solid = less(solid, f, k=.01)
    solid = memo(solid); shell = solid; sides = twin(solid) # the formulas know the right half only; whoever asks about the whole car asks this one
    edges = []; y0, y1, z0 = c['cabin']; hollow = both(grow(solid, -.045), ahead(y0), behind(y1), above(z0))
    for w in c['wheels']: hollow = less(hollow, rod('x', w['y'], w['r'] + .01, w['x'] - w['w'] / 2 - .145, 3, w['r'] + c.get('gap', .045) + .045)) # a wall between the arch and the driver's legs
    shell = less(shell, hollow)
    for w in c['wheels']: arch = rod('x', w['y'], w['r'] + .01, w['x'] - w['w'] / 2 - .10, 3, w['r'] + c.get('gap', .045)); shell = less(shell, arch); edges.append((solid, arch))
    skin = lambda d, reg: both(grow(solid, d), reg) # what the body looks like d further out, inside a region
    trim = lambda d, reg: less(skin(d, reg), grow(solid, -.030)) # what stands on the body ends inside its wall, or whoever sits in the car looks at the back of it
    on = lambda d: (lambda P: np.abs(solid(*P.T) - d) < .004) # only the outer face of such a skin
    for reg in c.get('windows', []): # pane, and the hole for it
        hole = both(reg, less(grow(solid, .02), grow(solid, -.10))); shell = less(shell, hole); add('glass', skin(-.012, grow(reg, .012)), *big, 300, step=.014, keep=on(-.012), by=solid, edges=[(grow(solid, -.012), grow(reg, .012))]) # a pane is as smooth as the body around it, up to its rim
        if c.get('frames'): even = evenly(reg, solid); add(c['frames'], trim(.004, less(grow(even, .019), grow(even, -.001))), *big, 300, step=.0075, edges=[(grow(solid, .004), grow(even, .019)), (grow(solid, .004), grow(even, -.001))])
    for mat, reg, deep, n in c.get('set', []): # lamps, grilles: sunk (deep < 0) or standing out
        if -.015 < deep < 0: deep = .005 # a recess as shallow as this would be lost when the paint is thinned out, and the paint would close over the lamp: so it lies on top, like glass that ends flush
        if deep < 0: # no recess goes as far as a wheel arch, or one looks through the lamp
            hole = both(reg, less(grow(solid, .03), grow(solid, deep)))
            for w in c['wheels']: hole = less(hole, rod('x', w['y'], w['r'] + .01, w['x'] - w['w'] / 2 - .12, 3, w['r'] + c.get('gap', .045) + .012))
            shell = less(shell, hole); edges.append((solid, reg))
        add(mat, trim(deep, reg) if deep > 0 else skin(deep + .001, grow(reg, .003)), *big, n, step=.006 if n <= 200 else .009, keep=on(deep + .001) if deep < 0 else None, edges=[(grow(solid, deep), reg) if deep > 0 else (grow(solid, deep + .001), grow(reg, .003))])
    def outer(P, N): # what one sees of the body from outside; it is painted, also right above a wheel
        g = gradient(sides, P, 4e-3); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; return (sides(*P.T) > -.03) & ((g * N).sum(1) > .7) # on a coarse model a flat triangle lies some centimetres below the round skin
    def within_(P, N): # everything below the skin; the cut edges of the windows belong to it too, or paint and lining meet in a saw's teeth
        d = sides(*P.T); g = gradient(sides, P, 4e-3); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; a = (g * N).sum(1); return (d < -.06) | ((d < -.02) & (a < .7)) | ((d < -.0025) & (a < .5))
    side_ = lambda P, N: N[:, 0] * np.sign(P[:, 0]) > -.3 # the wall between arch and cabin has two faces, only one of them is the arch's
    rules = [((lambda w: lambda P, N: (np.hypot(P[:, 1] - w['y'], P[:, 2] - w['r'] - .01) < w['r'] + c.get('gap', .045) + .004) & (np.abs(P[:, 0]) < w['x'] + w['w'] / 2 + .2) & (np.abs(N[:, 0]) < .8) & ~outer(P, N) | ((np.hypot(P[:, 1] - w['y'], P[:, 2] - w['r']) < w['r']) & (np.abs(P[:, 0]) < w['x']) & side_(P, N) & ~outer(P, N)))(w), 'under') for w in c['wheels']] + [(within_, 'inside')] + [(lambda P, N: (N[:, 2] < -.75) & (P[:, 2] < c.get('floor', .3)), 'under')] + c.get('rules', [])
    parts.insert(0, Part('paint', shell, *big, max(c.get('tris', 0), 7600), step=c.get('step', .0125) * .94, rules=rules, edges=edges))
    for p in c.get('parts', []): add(p[0], p[1], *(p[2] if p[2] else big), p[3], **(p[4] if len(p) > 4 else {}))
    return parts, solid


def thin(P, T, want):
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])] # Blender never comes back from corners that fall together, or from the same triangle twice
    if len(T): T = T[np.unique(np.sort(T, 1), axis=0, return_index=True)[1]]
    if len(T) <= want or not len(T): return P, T
    u, inv = np.unique(T, return_inverse=True); P, T = P[u], inv.reshape(-1, 3); m = bpy.data.meshes.new('m'); m.from_pydata(P.tolist(), [], T.tolist()); m.validate(); o = bpy.data.objects.new('o', m); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = want / len(T); d.use_collapse_triangulate = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = e.to_mesh(); q.calc_loop_triangles()
    co = np.zeros(len(q.vertices) * 3, np.float32); q.vertices.foreach_get('co', co); t = np.zeros(len(q.loop_triangles) * 3, np.int32); q.loop_triangles.foreach_get('vertices', t); e.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(m); return co.reshape(-1, 3).astype(float), t.reshape(-1, 3)


def slim(P, T, want, off):
    """thin(), but nothing may stretch across an opening: a frame is a ring, and when too few triangles are left for it, one of them ends up right across the window. Every new one is compared with the surface it came from; then it takes more of them, and what is still wrong goes."""
    if len(T) <= want or not len(T): return thin(P, T, want)
    tree = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(map(int, t)) for t in T])
    for go in range(6):
        Q, R = thin(P, T, want)
        if not len(R): return Q, R
        a, b, c = (Q[R[:, k]] for k in range(3)); wrong = np.zeros(len(R), bool)
        for m in ((a + b + c) / 3, (a + b) / 2, (b + c) / 2, (c + a) / 2): wrong |= np.array([(tree.find_nearest(Vector(p))[3] or 0) > off for p in m])
        if not wrong.any(): return Q, R
        want = int(want * 1.5) + 8
        if want >= len(T): return P, T
    return Q, R[~wrong]


def corners(P, T, f, mats): # normals from the formula, taken a little inside each triangle, so that edges stay sharp; corners that agree become one
    if not len(T): return [np.zeros((0, 3))] * 2 + [np.zeros(0, int), np.zeros((0, 3), int)]
    a, b, c = (P[T[:, k]] for k in range(3)); fn = np.cross(b - a, c - a); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12; mid = (a + b + c) / 3; key, out_p, out_n, out_m = {}, [], [], []; ix = np.zeros((len(T), 3), int)
    N = np.zeros((len(T), 3, 3))
    for k in range(3): q = P[T[:, k]] * .8 + mid * .2; g = gradient(f, q, 2e-3); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-12; bad = (g * fn).sum(1) < .55; g[bad] = fn[bad]; mid0 = (np.abs(P[T[:, k], 0]) < 2e-3) & (np.abs(g[:, 0]) < .35); g[mid0, 0] = 0; g /= np.linalg.norm(g, axis=1)[:, None] + 1e-12; N[:, k] = g
    for i in range(len(T)):
        for k in range(3):
            v, n, m = T[i, k], N[i, k], mats[i]; l = key.setdefault((v, m), []); hit = next((j for j in l if out_n[j] @ n / (np.linalg.norm(out_n[j]) + 1e-12) > .88), None)
            if hit is None: hit = len(out_p); out_p.append(P[v]); out_n.append(n.copy()); out_m.append(m); l.append(hit)
            else: out_n[hit] = out_n[hit] + n
            ix[i, k] = hit
    Nn = np.array(out_n); return np.array(out_p), Nn / (np.linalg.norm(Nn, axis=1)[:, None] + 1e-12), np.array(out_m), ix


def shade(P, N, bvh, rays=40, far=1.4): # how much sky a corner sees past the rest of the car and the road
    k = np.arange(rays) + .5; ph = np.arccos(np.sqrt(1 - k / rays)); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); out = np.ones(len(P))
    for i, (p, n) in enumerate(zip(P, N)):
        a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a) + 1e-9; b = np.cross(n, a); V = D @ np.stack([a, b, n]); o = p + n * .012; s = 0.
        for v in V:
            h = bvh.ray_cast(Vector(o), Vector(v), far); d = h[3] if h[0] is not None else 9; g = -o[2] / v[2] if v[2] < -1e-3 else 9; s += 1 if d > far and g > far else (min(d, far) / far) ** 1.3 * .5 if d < g else .35 * min(1, g / .9)
        out[i] = s / rays
    return out


def make(c, look=None):
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); parts, solid = body(c); raw = []
    for p in parts:
        t1 = time.time(); P, T = mesh(p.f, p.lo, p.hi, p.step, p.mirror, p.keep, p.edges); f = twin(p.f) if p.mirror else p.f; by = f if p.by is None else twin(p.by) if p.mirror else p.by; lines = [(twin(a), twin(b)) for a, b in p.edges]; print(f'   {p.mat:<8} {len(T):>7} {time.time() - t1:.1f} s', flush=True) if time.time() - t1 > 1.5 else None
        if not len(T): print('   nothing left of a', p.mat); continue
        big_ = len(P) >= 60000; P, T = thin(P, T, max(p.tris, 60)) if p.mat == 'paint' else slim(P, T, max(p.tris, 60), .010)
        if big_: mid = np.abs(P[:, 0]) < 1e-6; P = snap(f, P, p.step); P[mid & p.mirror, 0] = 0
        if lines: P = crease(P, lines, p.step * .5)
        a, b, d = (P[T[:, k]] for k in range(3)); fn = np.cross(b - a, d - a); ar = np.linalg.norm(fn, axis=1); T, fn, ar = T[ar > 1e-9], fn[ar > 1e-9], ar[ar > 1e-9]; fn = fn / ar[:, None]; mid = P[T].mean(1); g = gradient(f, mid); flip = (g * fn).sum(1) < -.2; T[flip] = T[flip][:, ::-1]; fn[flip] *= -1
        m = np.full(len(T), M[p.mat]); done = np.zeros(len(T), bool)
        for cond, name in p.rules: hit = cond(mid, fn) & ~done; m[hit] = M[name]; done |= hit
        raw.append(corners(P, T, by, m))
    P = np.concatenate([r[0] for r in raw]); N = np.concatenate([r[1] for r in raw]); m = np.concatenate([r[2] for r in raw]); off = np.cumsum([0] + [len(r[0]) for r in raw]); T = np.concatenate([r[3] + o for r, o in zip(raw, off)])
    opaque = T[m[T[:, 0]] != M['glass']]; bp, bt = [tuple(p) for p in P], [tuple(map(int, t)) for t in opaque]
    for w in c['wheels']: # wheels keep the light out of their arches
        n0 = len(bp); s = 14
        for x in (w['x'] - w['w'] / 2, w['x'] + w['w'] / 2):
            for sg in (-1, 1): bp += [(sg * x, w['y'] + np.cos(k / s * 2 * np.pi) * w['r'], w['r'] + np.sin(k / s * 2 * np.pi) * w['r']) for k in range(s)]
        for q in range(4): bt += [(n0 + q * s, n0 + q * s + k, n0 + q * s + k + 1) for k in range(1, s - 1)]
    A = shade(P, N, BVHTree.FromPolygons(bp, bt)); A[m == M['glass']] = 1; o = {'P': P, 'N': N, 'm': m, 'A': A, 'T': T}; print(f"{c['name']:<14} {len(T)} triangles, {len(P)} corners, {time.time() - t0:.0f} s"); return o


FAR = {'Route 13': .30, 'Granite': .26, 'Scorpion': .33} # share of the triangles that the coarsest model keeps, where the usual one is not enough


def far(o, share, near=None): # farther away: fewer triangles, small things go. Every piece that hangs together is thinned out by itself: a lamp may lose corners, but it never spreads over the paint next to it
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    near = share > .2 if near is None else near; gone = ['seat', 'cloth', 'plate'] + ([] if near else ['turn', 'white', 'sign']); hidden = ['inside', 'under'] # hardly seen from outside; but paint, lining and arches are one closed shell: thinned out each by itself they would part, and one could see through the car
    tm = o['m'][o['T'][:, 0]]; OP, ON, OM, OA, OT = [], [], [], [], []; at = 0
    for name, mt in M.items():
        shell = name == 'paint'; T = o['T'][np.isin(tm, [mt] + [M[h] for h in hidden]) if shell else tm == mt]
        if name in gone + hidden or not len(T): continue
        key = np.round(o['P'] * 2000).astype(int); own = np.unique(T); u, inv = np.unique(key[own], axis=0, return_inverse=True); inv = inv.ravel(); full = np.zeros(len(o['P']), int); full[own] = inv; P = np.zeros((len(u), 3)); P[inv] = o['P'][own]; W = full[T]
        lab = connected_components(coo_matrix((np.ones(len(W) * 2), (np.concatenate([W[:, 0], W[:, 1]]), np.concatenate([W[:, 1], W[:, 2]]))), shape=(len(P),) * 2), directed=False)[1][W[:, 0]]; tree = cKDTree(np.concatenate([o['P'][own], o['N'][own] * .3], 1)); seen = {}; bvh = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(map(int, w)) for w in W]) if shell else None; wm = o['m'][T[:, 0]]
        for piece in np.unique(lab):
            w = W[lab == piece]; q = P[np.unique(w)]; size = np.sort(np.ptp(q, 0)); lamp = name in ('tail', 'head', 'lamp'); want = int((np.where(np.isin(wm[lab == piece], [M[h] for h in hidden]), 1 if near else .5, 1) * share).sum()); floor = (90 if lamp or name == 'glass' else 40) if near else 30 if lamp else 16
            if want < floor:
                if not near and not lamp and size[1] < .16: continue # a bar or a strip: better nothing than a blade
                want = min(len(w), floor)
            Q, R = thin(P, w, want) if shell else slim(P, w, want, .018 if near else .040); out = (.006 if near else .016) if lamp or name in ('turn', 'white', 'sign') else 0 # the paint around it is coarser now: a lamp must not drown in it
            if not len(R): continue
            a, b, c = (Q[R[:, k]] for k in range(3)); fn = np.cross(b - a, c - a); l = np.linalg.norm(fn, axis=1); R, fn = R[l > 1e-9], (fn / (l[:, None] + 1e-12))[l > 1e-9]
            if not len(R): continue
            J = own[tree.query(np.concatenate([Q[R].reshape(-1, 3), np.repeat(fn, 3, 0) * .3], 1))[1]].reshape(-1, 3); ix = np.zeros_like(R)
            kinds = [wm[bvh.find_nearest(Vector(p))[2]] for p in Q[R].mean(1)] if shell else [mt] * len(R)
            for i in range(len(R)):
                for k in range(3):
                    v, j = R[i, k], J[i, k]; n = o['N'][j]; n = fn[i] if n @ fn[i] < .3 else n; q = (piece, v, kinds[i], tuple(np.round(n * 3).astype(int)))
                    if q not in seen: seen[q] = at; at += 1; OP.append(Q[v] + n * out); ON.append(n); OM.append(kinds[i]); OA.append(o['A'][j])
                    ix[i, k] = seen[q]
            OT.append(ix)
    return {'P': np.array(OP), 'N': np.array(ON), 'm': np.array(OM), 'A': np.array(OA), 'T': np.concatenate(OT)}


def rows(o, scale): # 12 bytes: place, material, shade, normal
    n = len(o['P']); b = np.zeros((n, 12), np.uint8); b[:, 0:6] = np.round(o['P'] / scale * 32767).astype('<i2').view(np.uint8).reshape(n, 6); b[:, 6] = o['m']; b[:, 7] = np.round(np.clip(o['A'], 0, 1) * 255); b[:, 8:11] = np.round(o['N'] * 127).astype(np.int8).view(np.uint8); return b


def order(o): # by material (glass last), corners in order of first use
    t = o['m'][o['T'][:, 0]]; r = np.argsort(np.where(t == M['glass'], 99, t), kind='stable'); T = o['T'][r]; seen, first = {}, []
    for v in T.ravel():
        if v not in seen: seen[v] = len(first); first.append(v)
    f = np.array(first); return {k: o[k][f] for k in 'PNmA'} | {'T': np.vectorize(seen.get)(T)}, int((t != M['glass']).sum())


def hpk(path, meta, vb, ib): # same file format as tools/convert/hpk.mjs
    n = len(vb); d = np.diff(vb.astype(np.int16), axis=0, prepend=np.zeros((1, vb.shape[1]), np.int16)).astype(np.uint8).T.tobytes(); top, out = 0, np.zeros(len(ib), np.uint32)
    for i, v in enumerate(ib): out[i] = top - v; top += v == top
    e = out.astype('<u4').view(np.uint8).reshape(-1, 4).T.tobytes(); h = json.dumps({'meta': meta, 'arrays': {'vb': {'type': 'u8', 'at': 0, 'bytes': len(d), 'stride': vb.shape[1]}, 'ib': {'type': 'u32', 'at': len(d), 'bytes': len(e), 'index': 1}}}, separators=(',', ':')).encode(); path.write_bytes(gzip.compress(b'HPK1' + struct.pack('<I', len(h)) + h + d + e, 9, mtime=0))


COLOUR = {'paint': (.32, .02, .02), 'trim': (.7, .7, .7), 'glass': (.02, .03, .035), 'black': (.018, .018, .02), 'chrome': (.75, .75, .77), 'head': (.8, .8, .75), 'tail': (.35, .01, .01), 'turn': (.6, .2, .01), 'white': (.7, .7, .7), 'inside': (.03, .03, .032), 'seat': (.05, .045, .04), 'grille': (.012, .012, .013), 'under': (.012, .012, .012), 'lamp': (.8, .75, .55), 'plate': (.6, .6, .55), 'sign': (.7, .5, .05), 'wood': (.16, .07, .025), 'cloth': (.25, .22, .16)}


def picture(o, c, path, views=((38, 14), (218, 18)), size=(720, 400)):
    """A quick look, with Cycles."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = size; sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .62, .72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75; sc.world = w; sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 3; sun.data.angle = .1; sun.rotation_euler = (.7, .2, .9); sc.collection.objects.link(sun); mats = []
    for n in MATS:
        m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; col = c.get('look', COLOUR['paint']) if n == 'paint' else COLOUR[n]; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = {'paint': .3, 'glass': .03, 'chrome': .12, 'head': .1, 'tail': .15}.get(n, .55); b.inputs['Metallic'].default_value = 1 if n == 'chrome' else 0; b.inputs['Coat Weight'].default_value = 1 if n == 'paint' else 0
        if n == 'glass': b.inputs['Alpha'].default_value = .55
        mats.append(m)
    def put(P, T, N, mi):
        me = bpy.data.meshes.new('c'); me.from_pydata(P.tolist(), [], T.tolist()); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.polygons.foreach_set('use_smooth', [True] * len(T)); me.normals_split_custom_set(N[T].reshape(-1, 3).tolist()); ob = bpy.data.objects.new('c', me); sc.collection.objects.link(ob)
    put(o['P'], o['T'], o['N'], o['m'][o['T'][:, 0]])
    for wh in c['wheels']:
        for sg in (-1, 1): bpy.ops.mesh.primitive_cylinder_add(radius=wh['r'], depth=wh['w'], location=(sg * wh['x'], wh['y'], wh['r']), rotation=(0, np.pi / 2, 0), vertices=48); bpy.context.object.data.materials.append(mats[M['black']]); bpy.ops.mesh.primitive_cylinder_add(radius=wh['r'] * .66, depth=wh['w'] + .01, location=(sg * wh['x'], wh['y'], wh['r']), rotation=(0, np.pi / 2, 0), vertices=32); bpy.context.object.data.materials.append(mats[M['chrome']])
    bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.data.materials.new('g'); g.use_nodes = True; g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.13, .13, .13, 1); bpy.context.object.data.materials.append(g); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.lens = 50; sc.collection.objects.link(cam); sc.camera = cam; long = c['box'][1] - c['box'][0]
    for i, (az, el) in enumerate(views): a, e = np.radians(az), np.radians(el); d = (long * 1.72 + .4) * max(1, c['box'][3] / long * 2.1); m = Vector((0, 0, (.32 if c['box'][3] < long * .45 else .46) * c['box'][3])); cam.location = m + Vector((np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e))) * d; cam.rotation_euler = (m - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{path}_{i}.png'; bpy.ops.render.render(write_still=True)


def rim(name, f, look=None):
    """One rim, two parts: painted face with its bed, and the bright middle."""
    from wheels import barrel
    face, mid = f(); bed = barrel(); out = []
    for g, mat, n, step in ((bed, 'trim', 700, .024), (face, 'trim', 1500 if name in ('Wire', 'Mesh', 'Turbine') else 900, .0165 if name in ('Wire', 'Mesh') else .02), (mid, 'chrome', 420, .012)):
        P, T = mesh(g, [-.4, -1.05, -1.05], [.7, 1.05, 1.05], step, mirror=False); P, T = thin(P, T, n); a, b, d = (P[T[:, k]] for k in range(3)); fn = np.cross(b - a, d - a); ar = np.linalg.norm(fn, axis=1); T, fn = T[ar > 1e-9], fn[ar > 1e-9]; g0 = gradient(g, P[T].mean(1)); flip = (g0 * fn).sum(1) < 0; T[flip] = T[flip][:, ::-1]; out.append(corners(P, T, g, np.full(len(T), M[mat])))
    P = np.concatenate([r[0] for r in out]); N = np.concatenate([r[1] for r in out]); m = np.concatenate([r[2] for r in out]); off = np.cumsum([0] + [len(r[0]) for r in out]); T = np.concatenate([r[3] + o for r, o in zip(out, off)]); bvh = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(map(int, t)) for t in T]); A = np.ones(len(P)); k = np.arange(40) + .5; ph = np.arccos(np.sqrt(1 - k / 40)); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
    for i, (p, n) in enumerate(zip(P, N)):
        a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a) + 1e-9; V = D @ np.stack([a, np.cross(n, a), n]); s = 0.
        for v in V: h = bvh.ray_cast(Vector(p + n * .01), Vector(v), 1.5); s += 1 if h[0] is None else min(1, h[3]) * .4
        A[i] = s / 40
    print(f'rim {name:<10} {len(T)} triangles', flush=True); return {'P': P, 'N': N, 'm': m, 'A': A, 'T': T}


def write(folder, out):
    """Everything that is there in `folder` -> one file."""
    from cars import CARS
    from wheels import RIMS
    vb, ib, meta, nv = [], [], {'mats': MATS, 'cars': {}, 'rims': {}}, 0; at = lambda: sum(len(i) for i in ib)
    def put(o, scale):
        nonlocal nv
        q, solid_ = order(o); a = at(); vb.append(rows(q, scale)); ib.append((q['T'] + nv).ravel()); nv += len(q['P']); return [a, solid_ * 3, (len(q['T']) - solid_) * 3]
    for c in CARS:
        f = pathlib.Path(folder) / f"{c['name']}.npz"
        if not f.exists(): continue
        z = np.load(f); L = [{k: z[f'{k}{i}'] for k in 'PNmAT'} for i in range(3)]; scale = float(np.abs(L[0]['P']).max()) * 1.001; meta['cars'][c['name']] = {'scale': scale, 'box': c['box'], 'wheels': c['wheels'], 'at': c['at'], 'lods': [put(o, scale) for o in L], 'marks': c.get('marks', {}), 'spots': c.get('spots', {})}
    for name, _ in RIMS:
        f = pathlib.Path(folder) / f'rim_{name}.npz'
        if f.exists(): z = np.load(f); L = [{k: z[f'{k}{i}'] for k in 'PNmAT'} for i in range(2)]; scale = float(np.abs(L[0]['P']).max()) * 1.001; meta['rims'][name] = {'scale': scale, 'lods': [put(o, scale) for o in L]}
    hpk(pathlib.Path(out), meta, np.concatenate(vb), np.concatenate(ib)); print(out, round(pathlib.Path(out).stat().st_size / 1e6, 2), 'MB', list(meta['cars']), list(meta['rims']))


if __name__ == '__main__': # build.py --to folder [names] | --far folder [names] | --rims folder [names] | --pack folder file
    from cars import CARS
    from wheels import RIMS
    mode, folder, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    if mode == '--pack': write(folder, names[0])
    elif mode == '--far': # only the thinner models again
        for c in CARS:
            f = pathlib.Path(folder) / f"{c['name']}.npz"
            if f.exists() and (not names or c['name'] in names): z = np.load(f); o = {k: z[f'{k}0'] for k in 'PNmAT'}; L = [o, far(o, .30), far(o, FAR.get(c['name'], .15), False)]; np.savez_compressed(f, **{f'{k}{i}': v for i, l in enumerate(L) for k, v in l.items()}); print(c['name'], [len(l['T']) for l in L], flush=True)
    elif mode == '--rims': [np.savez_compressed(f'{folder}/rim_{n}.npz', **{f'{k}{i}': v for i, l in enumerate((lambda o: [o, far(o, .22)])(rim(n, f))) for k, v in l.items()}) for n, f in RIMS if not names or n in names]
    else:
        for c in CARS:
            if names and c['name'] not in names: continue
            o = make(c); L = [o, far(o, .30), far(o, FAR.get(c['name'], .15), False)]; np.savez_compressed(f"{folder}/{c['name']}.npz", **{f'{k}{i}': v for i, l in enumerate(L) for k, v in l.items()})
            if mode == '--look': picture(o, c, f"{folder}/{c['name']}")
