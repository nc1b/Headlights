"""People: two bodies, five sets of clothes, shoes, ten ways to wear one's hair, with bones. From MakeHuman's free models (CC0).
   git clone https://github.com/makehumancommunity/makehuman ;  unpack https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
   <blender python> tools/people/make.py <makehuman>/makehuman/data <unpacked pack> assets"""
import json, pathlib, re, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'cars'))
import bpy
from build import thin, hpk
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
MH, PACK, OUT = map(pathlib.Path, sys.argv[1:4])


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
def target(name):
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


BASE = read_obj(MH / '3dobjs/base.obj'); BODY = [q for q, g in zip(BASE[2], BASE[3]) if g == 'body']
BONES = ['pelvis', 'spine', 'chest', 'neck', 'head', 'clavL', 'armL', 'foreL', 'handL', 'clavR', 'armR', 'foreR', 'handR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']; BI = {b: i for i, b in enumerate(BONES)}
PARENT = [-1, 0, 1, 2, 3, 2, 5, 6, 7, 2, 9, 10, 11, 0, 13, 14, 0, 16, 17]
RULE = [(r'^(root|pelvis.*|spine05)$', 'pelvis'), (r'^spine0[34]$', 'spine'), (r'^(spine0[12]|breast.*)$', 'chest'), (r'^neck', 'neck'), (r'^(clavicle|shoulder01)', 'clav'), (r'^upperarm', 'arm'), (r'^lowerarm', 'fore'), (r'^(wrist|metacarpal|finger)', 'hand'), (r'^upperleg', 'thigh'), (r'^lowerleg', 'shin'), (r'^(foot|toe)', 'foot'), (r'.', 'head')]
def bone_of(n):
    for r, b in RULE:
        if re.match(r, n): return b if b in BI else b + n[-1]
SKEL = json.load(open(MH / 'rigs/default.mhskel')); WEI = json.load(open(MH / 'rigs/default_weights.mhw'))['weights']; W = np.zeros((len(BASE[0]), len(BONES)))
for n, l in WEI.items():
    for i, w in l: W[i, BI[bone_of(n)]] += w
W /= W.sum(1, keepdims=True) + 1e-9
JOINT = {'pelvis': 'root', 'spine': 'spine04', 'chest': 'spine02', 'neck': 'neck01', 'head': 'head'}; [JOINT.update({f'clav{s}': f'clavicle.{s}', f'arm{s}': f'upperarm01.{s}', f'fore{s}': f'lowerarm01.{s}', f'hand{s}': f'wrist.{s}', f'thigh{s}': f'upperleg01.{s}', f'shin{s}': f'lowerleg01.{s}', f'foot{s}': f'foot.{s}'}) for s in 'LR']
game = lambda P: np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1) * .1 # X right, Y ahead, Z up, metres


def body(sex):
    V = BASE[0].copy(); mix = {f'macrodetails/caucasian-{sex}-young': .5, f'macrodetails/african-{sex}-young': .25, f'macrodetails/asian-{sex}-young': .25, f'macrodetails/universal-{sex}-young-averagemuscle-averageweight': 1}
    for n, w in mix.items():
        i, d = target(n); V[i] += w * d
    return V


def tri(faces): return np.array([[q[a][0] for a in t] for q in faces for t in ([0, 1, 2], [0, 2, 3])[:len(q) - 2]]), np.array([[q[a][1] for a in t] for q in faces for t in ([0, 1, 2], [0, 2, 3])[:len(q) - 2]])
def islands(n, T): # which corners hang together
    r = np.arange(n)
    def f(a):
        while r[a] != a: r[a] = r[r[a]]; a = r[a]
        return a
    for a, b, c in T: x = f(a); r[f(b)] = x; r[f(c)] = x
    return np.array([f(i) for i in range(n)])
CELL = {'race': (0, 0, .5, 1), 'sweater': (.5, 0, .25, .5), 'jacket': (.75, 0, .25, .5), 'shirt': (.5, .5, .25, .5), 'overalls': (.75, .5, .25, .5)} # where each pattern lies in clothes.webp (tools/people/cloth.py): from the left, from above, wide, high
HAND = 14
ZONE = {'skin': 0, 'top': 1, 'legs': 2, 'shoes': 3, 'sole': 4, 'shirt': 5, 'tie': 6, 'hair': 7, 'eye': 8, 'socks': 9}
parts, meta = [], {'bones': BONES, 'parent': PARENT, 'zones': ZONE, 'people': {}, 'hair': {}}


def normals(P, T): n = np.zeros_like(P); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)


def emit(P, T, N, zone, shade, Wt, uv=None): # rows of 24 bytes: place, zone, shade, normal, 4 bones, 4 weights, place in a picture
    n = len(P); b = np.zeros((n, 24), np.uint8); b[:, 0:6] = np.round(P / 2.2 * 32767).astype('<i2').view(np.uint8).reshape(n, 6); b[:, 6] = zone; b[:, 7] = np.round(np.clip(shade, 0, 1) * 255); b[:, 8:11] = np.round(N * 127).astype(np.int8).view(np.uint8); o = np.argsort(-Wt, 1)[:, :4]; w = np.take_along_axis(Wt, o, 1); w = w / (w.sum(1, keepdims=True) + 1e-9); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); b[:, 12:16] = o; b[:, 16:20] = q
    if uv is not None: b[:, 20:24] = np.round(np.clip(uv, 0, 1) * 65535).astype('<u2').view(np.uint8).reshape(n, 4)
    seen, first, ix = {}, [], np.zeros(T.size, int)
    for i, v in enumerate(T.ravel()):
        if v not in seen: seen[v] = len(first); first.append(v)
        ix[i] = seen[v]
    parts.append((b[first], ix)); return len(parts) - 1


def nearest(Q, P, values): from scipy.spatial import cKDTree; d, i = cKDTree(P).query(Q, k=3); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True); return (values[i] * w[:, :, None]).sum(1)
def split(T, UV, n_uv): # corners with their own place in the picture
    key, inv = np.unique(T.ravel() * n_uv + UV.ravel(), return_inverse=True); return key // n_uv, key % n_uv, inv.reshape(-1, 3)


def lay(P, T, U, vt, Q, R): # places in the pattern for the thinned triangles: each one stays within one piece of it. Corners between two pieces come twice
    ch = islands(len(vt), U)[U[:, 0]]; pts = [tuple(p) for p in P]; whole = BVHTree.FromPolygons(pts, [tuple(map(int, t)) for t in T]); own = {c: (k := np.flatnonzero(ch == c), BVHTree.FromPolygons(pts, [tuple(map(int, T[i])) for i in k])) for c in np.unique(ch)}; key, vert, uv, ix = {}, [], [], np.zeros_like(R)
    for r, t in enumerate(R):
        c = ch[whole.find_nearest(Vector(Q[t].mean(0)))[2]]; k, tree = own[c]
        for a in range(3):
            if (t[a], c) not in key: q, _, i, _ = tree.find_nearest(Vector(Q[t[a]])); f = k[i]; A, B, C = P[T[f]]; e, g, h = B - A, C - A, np.array(q) - A; d = np.array([[e @ e, e @ g], [e @ g, g @ g]]); w = np.linalg.solve(d + np.eye(2) * 1e-14, [e @ h, g @ h]); w = np.clip(np.array([1 - w.sum(), *w]), 0, 1); w /= w.sum(); key[t[a], c] = len(vert); vert.append(t[a]); uv.append(w @ vt[U[f]])
            ix[r, a] = key[t[a], c]
    uv = np.array(uv) % 1.0000001; return np.array(vert), ix, np.stack([uv[:, 0], 1 - uv[:, 1]], 1)


SUITS = [('race', 'male_casualsuit02', 3400), ('sweater', 'male_casualsuit02', 3400), ('jacket', 'male_casualsuit05', 3800), ('shirt', 'male_casualsuit04', 3000), ('suit', 'male_elegantsuit01', 4200), ('overalls', 'male_worksuit01', 3600)]
for sex in ('male', 'female'):
    V = body(sex); G = game(V); low = G[[a for q in BODY for a, _ in q], 2].min(); G[:, 2] -= low; J = {}
    for b, n in JOINT.items(): J[b] = G[SKEL['joints'][SKEL['bones'][n]['head']]].mean(0)
    joints = [J[b].round(4).tolist() for b in BONES]; eyes = [G[SKEL['joints'][k]].mean(0) for k in SKEL['joints'] if re.match(r'eye\.[LR]_+head|eye\.[LR]____head', k)]; person = {'joints': joints, 'suits': {}, 'tall': float(G[[a for q in BODY for a, _ in q], 2].max())}
    hid = lambda name: clo(PACK / 'clothes' / name / f'{name}.mhclo')
    def cloth(name, zone_of, want, tuck=False):
        c = hid(name); v, vt, f, _ = read_obj(next((PACK / 'clothes' / name).glob('*.obj'))); P0 = fit(c, V); P = game(P0); P[:, 2] -= low; T, U = tri(f); Wc = (W[c[1]] * np.abs(c[2])[:, :, None]).sum(1); Wc /= Wc.sum(1, keepdims=True) + 1e-9; im = np.asarray(Image.open(next((PACK / 'clothes' / name).glob('*diffuse.png'))).convert('RGB').resize((1024, 1024), Image.LANCZOS)).astype(float) / 255; col = np.zeros((len(P), 3)); cnt = np.zeros(len(P)); px = np.clip((vt[U.ravel()] * [1, -1] + [0, 1]) % 1 * 1023, 0, 1023).astype(int); np.add.at(col, T.ravel(), im[px[:, 1], px[:, 0]]); np.add.at(cnt, T.ravel(), 1); col /= np.maximum(cnt, 1)[:, None]; isl = islands(len(P), T); Z = np.zeros(len(P), int); S = np.zeros(len(P)); lum = col @ [.3, .6, .1]
        for k in np.unique(isl): m = isl == k; z = zone_of(P[m], col[m]); Z[m] = ZONE[z] if isinstance(z, str) else z; S[m] = .5 * lum[m] / (np.median(lum[m]) + .02)
        if name == 'male_elegantsuit01': up = P[:, 2] > J['pelvis'][2]; Z[up & (lum > .42)] = ZONE['shirt']; Z[up & (lum <= .42) & (np.abs(P[:, 0]) < .045) & (P[:, 2] > J['spine'][2]) & (col[:, 2] > col[:, 0] * 1.25)] = ZONE['tie']; S[Z == ZONE['shirt']] = .5
        if tuck: # one piece: what hangs over the trousers goes into them, below the belt
            low_ = Z == ZONE['legs']; rim = np.percentile(P[low_, 2], 99.7) - .035; mid = P[low_ & (P[:, 2] > rim - .05)].mean(0); k = np.clip((rim + .03 - P[:, 2]) / .05, 0, 1) * ~low_ * (np.abs(P[:, 0]) < .26); r = P[:, :2] - mid[:2]; P[:, :2] -= r / (np.linalg.norm(r, axis=1)[:, None] + 1e-9) * (k * .055)[:, None]
        Q, R = thin(P, T, want); from scipy.spatial import cKDTree; near = cKDTree(P).query(Q)[1]; return Q, R, Z[near], np.clip(S[near], .12, 1), nearest(Q, P, Wc), c[4], (P, T, U, vt)
    legs_top = J['pelvis'][2] + .06
    def zones(name):
        def f(p, c):
            z, x = p[:, 2], np.abs(p[:, 0]); m = z.mean()
            if name == 'suit':
                if m < J['pelvis'][2] - .02: return 'legs'
                if (p[:, 0].max() - p[:, 0].min()) < .16 and m > J['chest'][2] - .25: return 'tie'
                return 'shirt' if c.mean() > .5 else 'top'
            if name == 'overalls': return 'top' if c.mean() > .72 else 'legs'
            if name == 'jacket' and m > legs_top and c[:, 0].mean() > c[:, 1].mean() * 1.15: return 'shirt'
            return 'legs' if m < legs_top else 'top'
        return f
    shoe = cloth('shoes05', lambda p, c: 'shoes', 1100); sz = shoe[0][:, 2]; shoe = (*shoe[:2], np.where(sz > .105, ZONE['socks'], np.where(sz < .022, ZONE['sole'], ZONE['shoes'])), *shoe[3:])
    for name, src, want in SUITS:
        Q, R, Z, S, Wq, hide, raw = cloth(src, zones(name), want, name == 'race'); T, U = tri(BODY); gone = np.zeros(len(G), bool); gone[list((hide | shoe[5]) & set(range(len(G))))] = True; T = T[~gone[T].all(1)]; head = G[:, 2] > J['neck'][2] + .015; body_T = T[~head[T].any(1)]; P2, T2 = thin(G, body_T, 1900)
        allP = np.concatenate([Q, shoe[0], P2]); allT = np.concatenate([R, shoe[1] + len(Q), T2 + len(Q) + len(shoe[0])]); hand = np.abs(P2[:, 0]) > .30; # arms and hands, not the neck
        allZ = np.concatenate([Z, shoe[2], np.where(hand, HAND, 0)]); allS = np.concatenate([S, shoe[3], np.where(hand, 1, .5)]); allW = np.concatenate([Wq, shoe[4], nearest(P2, G[:13380], W[:13380])]); allN = normals(allP, allT); uv = np.zeros((len(allP), 2))
        if name in CELL: # with a pattern of its own the light on the cloth comes from there
            x, y, w, h = CELL[name]; vert, ix, q = lay(*raw, Q, R); more = np.arange(len(Q), len(allP)); pick = np.concatenate([vert, more]); allT = np.concatenate([ix, allT[len(R):] - len(Q) + len(vert)]); uv = np.concatenate([q * [w, h] + [x, y], np.zeros((len(more), 2))]); allS[:len(Q)] = .5; allP, allN, allZ, allS, allW = (k[pick] for k in (allP, allN, allZ, allS, allW))
            if sex == 'male' and len(sys.argv) > 4: np.savez(pathlib.Path(sys.argv[4]) / f'{name}.npz', P=raw[0], T=raw[1], U=raw[2], vt=raw[3], bones=BONES, joints=np.array(joints), src=src)
        person['suits'][name] = emit(allP, allT, allN, allZ, allS, allW, uv)
        print(sex, name, len(allT), 'triangles', np.bincount(allZ, minlength=10).tolist(), flush=True)
    # the head, with its place in the picture of the skin
    T, U = tri(BODY); keep = (G[T][:, :, 2] > J['neck'][2] - .012).all(1); T, U = T[keep], U[keep]; isl = islands(len(G), T); big = np.bincount(isl[T[:, 0]]).argmax(); k = isl[T[:, 0]] == big; T, U = T[k], U[k]; Q, R = thin(G, T, 2300); src = np.unique(T); from scipy.spatial import cKDTree
    tuv = {}; [tuv.setdefault(a, b) for a, b in zip(T.ravel(), U.ravel())]; uv = np.array([BASE[1][tuv[a]] for a in src]); i = cKDTree(G[src]).query(Q)[1]; quv = uv[i]; n = normals(Q, R); bvh = BVHTree.FromPolygons([tuple(p) for p in Q], [tuple(map(int, t)) for t in R]); ao = []
    for p, m in zip(Q, n): ao.append(np.mean([1 if bvh.ray_cast(Vector(p + m * .003), Vector((m + d).tolist()), .08)[0] is None else .35 for d in np.eye(3).repeat(2, 0) * np.tile([.8, -.8], 3)[:, None]]))
    u0, u1, v0, v1 = .615, 1.0, .165, .857; crop = np.stack([(quv[:, 0] - u0) / (u1 - u0), ((1 - quv[:, 1]) - v0) / (v1 - v0)], 1); person['head'] = emit(Q, R, n, np.zeros(len(Q), int), np.array(ao) * .5, nearest(Q, G[:13380], W[:13380]), crop); print(sex, 'head', len(R), 'uv', crop.min(0).round(2), crop.max(0).round(2))
    # eyes: two balls
    ec = clo(PACK / 'eyes/low-poly/low-poly.mhclo'); E = game(fit(ec, V)); E[:, 2] -= low; ep, et, en, ez = [], [], [], []
    for sg in (-1, 1): m = E[E[:, 0] * sg > 0]; c0 = (m.min(0) + m.max(0)) / 2; r0 = (m[:, 0].max() - m[:, 0].min()) / 2; b0 = len(ep); ring, seg = 5, 10; ep.append(c0 + [0, r0, 0]); en.append([0, 1, 0]); ez.append(.0); [(ep.append(c0 + np.array([np.sin(a) * np.cos(t), np.cos(a), np.sin(a) * np.sin(t)]) * r0), en.append([np.sin(a) * np.cos(t), np.cos(a), np.sin(a) * np.sin(t)]), ez.append(i / ring)) for i in range(1, ring + 1) for a in [i / ring * 1.25] for t in [j / seg * 2 * np.pi for j in range(seg)]]; et += [[b0, b0 + 1 + (j + 1) % seg, b0 + 1 + j] for j in range(seg)] + [q for i in range(ring - 1) for j in range(seg) for a, b in [(b0 + 1 + i * seg + j, b0 + 1 + i * seg + (j + 1) % seg)] for q in ([a, b, b + seg], [a, b + seg, a + seg])]
    hw = np.zeros((len(ep), len(BONES))); hw[:, BI['head']] = 1; person['eyes'] = emit(np.array(ep), np.array(et), np.array(en), np.full(len(ep), ZONE['eye']), np.array(ez), hw); person['eye'] = [float(np.abs(E[:, 0]).mean()), float(E[:, 1].mean()), float(E[:, 2].mean())]; meta['people'][sex] = person
    if sex == 'male': HV, HG, HLOW = V, G, low
    else: FV, FLOW = V, low

for name in ('short01', 'short02', 'short03', 'short04', 'afro01', 'bob01', 'bob02', 'long01', 'ponytail01', 'braid01'):
    d = PACK / 'hair' / name; v, vt, f, _ = read_obj(d / f'{name}.obj'); c = clo(d / f'{name}.mhclo'); ids = []
    for V, low in ((HV, HLOW), (FV, FLOW)):
        P = game(fit(c, V)); P[:, 2] -= low; T, U = tri(f); a, b, R = split(T, U, len(vt)); Q0, uv0 = P[a], vt[b]; Q, R2 = thin(Q0, R, 1700); from scipy.spatial import cKDTree; i = cKDTree(Q0).query(Q)[1]; w = np.zeros((len(Q), len(BONES))); w[:, BI['head']] = 1; ids.append(emit(Q, R2, normals(Q, R2), np.full(len(Q), ZONE['hair']), np.full(len(Q), .5), w, np.stack([uv0[i][:, 0], 1 - uv0[i][:, 1]], 1)))
    meta['hair'][name] = ids; pic = next(d.glob('*diffuse.png')); im = Image.open(pic).convert('RGBA').resize((256, 256), Image.LANCZOS); a = np.asarray(im).astype(float); g = a[:, :, :3].mean(2); g = np.clip(g / (np.average(g, weights=a[:, :, 3] + 1) + 1) * 110, 0, 255); meta.setdefault('hairPics', []).append(name); H = globals().setdefault('HP', []); H.append(np.dstack([g, g, g, a[:, :, 3]]).astype(np.uint8)); print('hair', name, len(R2))
Image.fromarray(np.concatenate(HP), 'RGBA').save(OUT / 'hair.webp', quality=72, alpha_quality=80, method=6, exact=True)
F = [('male', 'young_caucasian_male/young_lightskinned_male_diffuse.png'), ('male', 'young_african_male/young_darkskinned_male_diffuse.png'), ('female', 'young_caucasian_female/young_lightskinned_female_diffuse.png'), ('female', 'young_african_female/young_darkskinned_female_diffuse.png')]; faces = []
for _, s in F: im = Image.open(PACK / 'skins' / s).convert('RGB'); w, h = im.size; faces.append(np.asarray(im.crop((round(.615 * w), round(.165 * h), w, round(.857 * h))).resize((320, 512), Image.LANCZOS)))
Image.fromarray(np.concatenate(faces, 1)).save(OUT / 'faces.webp', quality=82, method=6); meta['faceMean'] = [[round(float(((f[150:330, 90:230, k] / 255.) ** 2.2).mean()), 4) for k in range(3)] for f in faces]
vb, ib, at, nv = [], [], [], 0
for b, ix in parts: at.append([sum(len(i) for i in ib), len(ix)]); vb.append(b); ib.append(ix + nv); nv += len(b)
meta['parts'] = at; hpk(OUT / 'people.bin', meta, np.concatenate(vb), np.concatenate(ib)); print('people.bin', (OUT / 'people.bin').stat().st_size // 1000, 'kB; hair.webp', (OUT / 'hair.webp').stat().st_size // 1000, 'kB; faces.webp', (OUT / 'faces.webp').stat().st_size // 1000, 'kB;', nv, 'corners')
