"""The pistol, and two hands that hold it -> hands.bin, gun.webp.
   <blender python> tools/gun/make.py <makehuman>/makehuman/data <unpacked pack> <service_pistol.gltf> assets [--look file]
The pistol: "Service Pistol" from polyhaven.com (CC0, 1k glTF). The hands: MakeHuman (CC0), see tools/people/make.py. In metres: X right, Y where it shoots, Z up; the place the eye looks along is the top of the slide."""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).parent; sys.path[:0] = [str(HERE.parent / d) for d in ('cars', 'people', 'monsters')]
import bpy
from PIL import Image
from build import thin, hpk
from human import *
from flesh import Body, about
from mathutils import Vector
from mathutils.bvhtree import BVHTree
MH, PACK, GLTF, OUT = map(pathlib.Path, sys.argv[1:5]); BONES = ['all', 'right', 'left', 'slide', 'mag', 'trigger']; PARENT = [-1, 0, 0, 0, 0, 0]; SKIN, CLOTH, METAL = 0, 1, 8
Q, TT, NN, ZZ, WW, UU, base = [], [], [], [], [], [], [0]
def put(P, T, N, zone, bone, uv): w = np.zeros((len(P), len(BONES))); w[:, BONES.index(bone)] = 1; Q.append(P); TT.append(T + base[0]); NN.append(N); ZZ.append(np.full(len(P), zone)); WW.append(w); UU.append(uv); base[0] += len(P)


# ---- the pistol
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(GLTF)); spin = lambda c: np.stack([-c[:, 1], c[:, 0], c[:, 2]], 1); joints = {'all': [0, 0, 0]}; far = []
for name, bone, want in (('pistol_a', 'all', 1700), ('slide_a', 'slide', 800), ('trigger_a', 'trigger', 70), ('hammer_a', 'all', 70), ('magazine_empty', 'mag', 260)):
    o = bpy.data.objects['service_pistol_' + name]; m = o.data; m.calc_loop_triangles(); P = spin(np.array([o.matrix_world @ v.co for v in m.vertices])); L = np.array([t.loops[:] for t in m.loop_triangles]); uvl = np.zeros(len(m.loops) * 2); m.uv_layers[0].data.foreach_get('uv', uvl); uvl = uvl.reshape(-1, 2); li = np.array([l.vertex_index for l in m.loops])
    if name == 'magazine_empty': g = bpy.data.objects['service_pistol_pistol_a']; c = spin(np.array([g.matrix_world @ v.co for v in g.data.vertices])); P = P + [0, .100, -.150]; low = c[c[:, 2] < c[:, 2].min() + .006]; P[:, 1] += low[:, 1].mean() - P[P[:, 2] < P[:, 2].min() + .006][:, 1].mean(); P[:, 2] += low[:, 2].min() - .004 - P[:, 2].min()
    key, inv = np.unique(np.round(P, 5), axis=0, return_inverse=True); T = inv[li[L]]; T, uvt = T.reshape(-1, 3), L; Q0, R0 = thin(key, T, want); vert, ix, uv = lay(key, T, L, uvl, Q0, R0); n = normals(Q0, R0); sharp = np.cross(Q0[R0[:, 1]] - Q0[R0[:, 0]], Q0[R0[:, 2]] - Q0[R0[:, 0]]); sharp /= np.linalg.norm(sharp, axis=1)[:, None] + 1e-12
    # edges of steel stay sharp: a corner takes the mean only of the faces that look about the same way
    pos, idx, nor, uvs, seen = [], np.zeros_like(ix), [], [], {}; faces = [[] for _ in range(len(Q0))]; [faces[v].append(f) for f, t in enumerate(R0) for v in t]
    for f, t in enumerate(ix):
        for k in range(3):
            v = vert[t[k]]; a = np.mean([sharp[g] for g in faces[v] if sharp[g] @ sharp[f] > .72], 0); a /= np.linalg.norm(a) + 1e-9; h = (int(t[k]), *np.round(a * 12).astype(int))
            if h not in seen: seen[h] = len(pos); pos.append(Q0[v]); nor.append(a); uvs.append(uv[t[k]])
            idx[f, k] = seen[h]
    put(np.array(pos), idx, np.array(nor), METAL, bone, np.array(uvs) * [.5, 1]); far.append(len(idx)); print(name, len(idx), 'triangles', P.min(0).round(3), P.max(0).round(3), flush=True)
grip = np.array([0, -.012, -.008]); joints.update(slide=[0, 0, .06], trigger=[0, .052, .035], mag=[0, -.02, -.02])


# ---- the hands: the forearm points at the target, the palm at the grip, fingers around it
def hand(side, curls, thumb, spread, place, tilt, roll, yaw=0.):
    s = side; g = -1 if s == 'L' else 1; b = Body(MH, {'armslegs/%s-hand-fingers-diameter-incr' % s.lower(): .25}); H, E = b.head, b.tail; w = H[f'wrist.{s}']; n = unit(np.cross(H[f'finger2-1.{s}'] - w, H[f'finger5-1.{s}'] - w)) * g; ahead = unit(H[f'finger3-1.{s}'] - w); n = unit(n - ahead * (n @ ahead)) # n: out of the palm
    if (E[f'finger3-3.{s}'] - H[f'finger3-1.{s}']) @ n < 0: n = -n # relaxed fingers are bent towards the palm already
    up = unit(np.cross(n, ahead)); up *= np.sign(up @ (H[f'finger2-1.{s}'] - H[f'finger5-1.{s}']))
    F = np.stack([n * (-1 if s == 'R' else 1), ahead, up]) # rows: our X, Y, Z in the body's directions; the right palm looks to the left
    if np.linalg.det(F) < 0: F[0] = -F[0]
    A = about([0, 0, 1], yaw) @ about([1, 0, 0], tilt) @ about([0, 1, 0], roll) @ F
    def rule(q):
        q0 = q.split('.')[0]
        if not q.endswith('.' + s) or not q0.startswith('finger'): return {}
        k, e = int(q0[6]), int(q0[-1]); d = unit(E[q] - H[q]); ax = unit(np.cross(d, n)); r = {}
        if k == 1: ax = unit(np.cross(d, unit(n * thumb[3] - up * (1 - thumb[3])))); return dict(axis=(ax, thumb[e - 1]))
        return dict(axis=(ax, curls[k - 2][e - 1]), side=(n, (spread[k - 2] if e == 1 else 0)))
    M, R, P = {}, {}, np.zeros_like(b.G); tot = np.zeros(len(P))
    for q in b.order:
        p = b.rig[q]['parent'] or None; r = rule(q); Qr = R[p] if p else np.eye(3); h = b.head[q] if p is None else M[p][0] @ b.head[q] + M[p][1]
        if 'axis' in r: Qr = Qr @ about(*r['axis'])
        if 'side' in r and r['side'][1]: Qr = Qr @ about(*r['side'])
        M[q] = (Qr, h - Qr @ b.head[q]); R[q] = Qr
    for q, (i, k) in b.W.items(): a, c = M[q]; P[i] += (b.G[i] @ a.T + c) * k[:, None]; tot[i] += k
    P = np.where(tot[:, None] > 0, P / np.maximum(tot, 1e-9)[:, None], b.G); P = (P - H[f'finger2-1.{s}']) @ A.T + place; own = np.zeros(len(P))
    for q, (i, k) in b.W.items():
        if q.endswith('.' + s) and re.match(r'(wrist|metacarpal|finger|lowerarm02)', q): own[i] += k
    b.P = P; keep = own > .5; T, U = tri(b.faces); k = keep[T].all(1); T, U = T[k], U[k]; Q0, R0 = thin(P, T, 1500); vert, ix, uv = lay(P, T, U, b.obj[1], Q0, R0); u0, u1, v0, v1 = .355, .775, .855, 1.; uv = (uv - [u0, v0]) / [u1 - u0, v1 - v0]; uv[((uv < 0) | (uv > 1)).any(1)] = [.40, .42] if s == 'R' else [.60, .42]; put(Q0[vert], ix, normals(Q0, R0)[vert], SKIN, {'R': 'right', 'L': 'left'}[s], uv * [.5, .5] + [.5, 0])
    # the sleeve: the forearm once more, wider, with folds, and longer than it was, so that its end stays out of the picture
    fore = np.zeros(len(P)); [fore.__setitem__(i, fore[i] + k) for q, (i, k) in b.W.items() if q.endswith('.' + s) and re.match(r'lowerarm', q)]; wrist, elbow = ((H[f'{q}.{s}'] - H[f'finger2-1.{s}']) @ A.T + place for q in ('wrist', 'lowerarm01')); ax = unit(elbow - wrist); T, U = tri(b.faces); al = (P - wrist) @ ax; k = ((fore > .35) & (al > -.012) & (al < .30) & (np.linalg.norm(P - wrist - al[:, None] * ax, axis=1) < .085))[T].all(1); T = T[k]; isl = islands(len(P), T); T = T[isl[T[:, 0]] == np.bincount(isl[T[:, 0]]).argmax()]; C = P + normals(P, T) * (.0070 + .0042 * np.abs(np.sin(al * 62 + 5 * np.sin(P[:, 0] * 41 + P[:, 2] * 33))) + .0020 * np.sin(al * 170 + P[:, 2] * 90))[:, None] + ax * (np.maximum(0, al - .10) * 2.4)[:, None]; Q1, R1 = thin(C, T, 1000); put(Q1, R1, normals(Q1, R1), CLOTH, {'R': 'right', 'L': 'left'}[s], np.zeros((len(Q1), 2))); joints[{'R': 'right', 'L': 'left'}[s]] = wrist.round(4).tolist(); print(s, 'hand', len(ix), 'sleeve', len(R1), 'wrist', wrist.round(3), flush=True)


import re
hand('R', [(4, 40, 30), (68, 78, 44), (72, 80, 46), (74, 78, 48)], (6, 18, 22, .35), (3, 0, -2, -4), np.array([.0170, .021, .031]), -7, -6, 2)
hand('L', [(58, 66, 40), (62, 72, 44), (64, 74, 46), (66, 72, 48)], (2, 10, 14, .3), (2, 0, -1, -3), np.array([-.030, .036, .010]), -10, 24, -24)
A, B, N, Z, W, UV = map(np.concatenate, (Q, TT, NN, ZZ, WW, UU)); bvh = BVHTree.FromPolygons([tuple(p) for p in A], [tuple(map(int, t)) for t in B]); k = np.arange(26) + .5; ph = np.arccos(np.sqrt(1 - k / 26)); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); S = np.ones(len(A))
for i, (p, n) in enumerate(zip(A, N)):
    a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a) + 1e-9; V = D @ np.stack([a, np.cross(n, a), n]); S[i] = np.mean([1. if h[0] is None else min(1, h[3] / .08) * .5 for h in (bvh.ray_cast(Vector(p + n * .0015), Vector(v), .08) for v in V)])
tex = GLTF.parent / 'textures'; dif = Image.open(tex / 'service_pistol_diff_1k.jpg').convert('RGB').resize((512, 512), Image.LANCZOS); arm = np.asarray(Image.open(tex / 'service_pistol_arm_1k.jpg').convert('RGB').resize((512, 512), Image.LANCZOS)).astype(float) / 255; g = (np.asarray(dif).astype(float) / 255) ** 2.2 * (.35 + .65 * arm[..., :1]); im = Image.open(PACK / 'skins/young_caucasian_male/young_lightskinned_male_diffuse.png').convert('RGB'); w, h = im.size; skin = np.asarray(im.crop((round(.355 * w), round(.855 * h), round(.775 * w), h)).resize((512, 256), Image.LANCZOS)).astype(float) / 255; sk = skin ** 2.2; sk = sk / np.median(sk.reshape(-1, 3), 0) * .5
pic = np.zeros((512, 1024, 3)); pic[:, :512] = np.sqrt(np.clip(g, 0, 1)); pic[:256, 512:] = np.sqrt(np.clip(sk, 0, 1)); pic[256:, 512:] = pic[255:256, 512:]; Image.fromarray((pic * 255 + .5).astype(np.uint8)).save(OUT / 'gun.webp', quality=86, method=6)
scale = float(np.abs(A).max()) * 1.001; n = len(A); b = np.zeros((n, 24), np.uint8); b[:, 0:6] = np.round(A / scale * 32767).astype('<i2').view(np.uint8).reshape(n, 6); b[:, 6] = Z; b[:, 7] = np.round(np.clip(S, 0, 1) * 255); b[:, 8:11] = np.round(N * 127).astype(np.int8).view(np.uint8); b[:, 12] = W.argmax(1); b[:, 16] = 255; b[:, 20:24] = np.round(np.clip(UV, 0, 1) * 65535).astype('<u2').view(np.uint8).reshape(n, 4); seen, first, ix = {}, [], np.zeros(B.size, int)
for i, v in enumerate(B.ravel()):
    if v not in seen: seen[v] = len(first); first.append(v)
    ix[i] = seen[v]
hpk(OUT / 'hands.bin', {'size': scale, 'bones': BONES, 'parent': PARENT, 'joints': [[round(float(x), 4) for x in joints[q]] for q in BONES], 'gun': sum(far) * 3, 'all': len(ix), 'muzzle': [0, .176, .062], 'sight': [0, 0, .083]}, b[first], ix); print('hands.bin', (OUT / 'hands.bin').stat().st_size // 1000, 'kB, gun.webp', (OUT / 'gun.webp').stat().st_size // 1000, 'kB,', len(B), 'triangles')
if '--look' in sys.argv: # through the sights, from the right, from the left, from above
    ims = []
    for eye, at in (((.0, -.34, .125), (0, .2, .06)), ((.42, .02, .10), (0, .02, .0)), ((-.42, .06, .10), (0, .02, .0)), ((.02, -.10, .46), (0, .02, 0))):
        K = 620; f = unit(np.array(at, float) - np.array(eye)); r = unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f); P = A - np.array(eye); d = P @ f; x, y = (P @ r / d * 1.25 + .5) * K, (.5 - P @ u / d * 1.25) * K; buf = np.full((K, K), 1e9); o = np.full((K, K, 3), .25)
        for t in B:
            X, Y = x[t], y[t]
            if d[t].min() < .03: continue
            D = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
            if D > -1e-9 or X.max() < 0 or Y.max() < 0 or X.min() >= K or Y.min() >= K: continue
            x0, x1, y0, y1 = max(int(X.min()), 0), min(int(X.max()) + 1, K - 1), max(int(Y.min()), 0), min(int(Y.max()) + 1, K - 1); a, c = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); w1 = ((a - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (c - Y[0])) / D; w2 = ((X[1] - X[0]) * (c - Y[0]) - (a - X[0]) * (Y[1] - Y[0])) / D; w0 = 1 - w1 - w2; q = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not q.any(): continue
            w = np.stack([w0[q], w1[q], w2[q]], 1); dd = w @ d[t]; yy, xx = np.nonzero(q); yy += y0; xx += x0; m = dd < buf[yy, xx]
            if not m.any(): continue
            buf[yy[m], xx[m]] = dd[m]; nn = unit(w @ N[t]); l = np.clip(-(nn @ f), 0, 1) * .9 + np.clip(nn[:, 2], 0, 1) * .5 + .15; uv = w @ UV[t]; z = Z[t[0]]; col = pic[(uv[:, 1] * 511).astype(int), (uv[:, 0] * 1023).astype(int)] ** 2 if z != CLOTH else np.full((len(w), 3), .08); o[yy[m], xx[m]] = (col * (l * (.25 + .75 * (w @ S[t])))[:, None])[m]
        ims.append(np.clip(o, 0, 1) ** (1 / 2.2))
    Image.fromarray((np.concatenate(ims, 1) * 255).astype(np.uint8)).save(sys.argv[sys.argv.index('--look') + 1], quality=88)
