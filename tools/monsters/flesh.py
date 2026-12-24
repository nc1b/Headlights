"""The two that once were people: the Hollow Man and the Stag. A starved old body (MakeHuman, CC0), its bones stretched and its pose changed for good, its skin painted here. make.py adds skull, teeth, antlers and hair."""
import json, re
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from build import thin
from human import *

SHAPE = {'macrodetails/caucasian-male-old': 1, 'macrodetails/universal-male-old-minmuscle-minweight': 1.12, 'stomach/stomach-pregnant-decr': .6, 'torso/torso-scale-depth-decr': .35, 'head/head-fat-decr': 1, 'head/head-age-incr': .8, 'cheek/l-cheek-volume-decr': 1, 'cheek/r-cheek-volume-decr': 1, 'cheek/l-cheek-inner-decr': 1, 'cheek/r-cheek-inner-decr': 1, 'cheek/l-cheek-bones-incr': 1, 'cheek/r-cheek-bones-incr': 1, 'neck/neck-scale-horiz-decr': .8, 'nose/nose-volume-decr': 1, 'nose/nose-scale-depth-decr': .8, 'nose/nose-width2-decr': 1}
FACE = {**{f'eyes/{s}-eye-{k}': w for s in 'lr' for k, w in (('scale-incr', 1.3), ('height1-incr', 1), ('height2-incr', 1.2), ('height3-incr', 1), ('push1-in', 1), ('push2-in', 1), ('bag-incr', .8))}, 'mouth/mouth-scale-horiz-incr': 1.2, 'mouth/mouth-upperlip-volume-decr': 1, 'mouth/mouth-lowerlip-volume-decr': 1, 'expression/units/caucasian/mouth-upward-retraction': .6, 'chin/chin-height-incr': 1, 'ears/l-ear-scale-decr': .8, 'ears/r-ear-scale-decr': .8}


def rot(x=0, y=0, z=0): # degrees about the axes to the right, ahead, up
    x, y, z = np.radians([x, y, z]); c, s = np.cos, np.sin; return np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]]) @ np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]) @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])
def arc(a, b): # the shortest turn from one direction to another
    a, b = unit(np.array(a, float)), unit(np.array(b, float)); v = np.cross(a, b); c = a @ b
    if c < -.9999: return rot(180)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + k + k @ k / (1 + c)
def about(a, deg): t = np.radians(deg); a = unit(np.array(a, float)); k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k


class Body:
    def __init__(self, MH, more):
        self.obj = read_obj(MH / '3dobjs/base.obj'); V = self.obj[0].copy()
        for n, w in {**SHAPE, **more}.items():
            try: i, d = target(MH, n)
            except FileNotFoundError: print('  no such shape:', n); continue
            V[i] += w * d
        K = json.load(open(MH / 'rigs/default.mhskel')); self.rig = K['bones']; self.G = game(V); at = lambda j: self.G[K['joints'][j]].mean(0); self.head = {b: at(q['head']) for b, q in self.rig.items()}; self.tail = {b: at(q['tail']) for b, q in self.rig.items()}
        order, left = [], list(self.rig)
        while left: go = [b for b in left if self.rig[b]['parent'] in (None, '', *order)]; order += go; left = [b for b in left if b not in go]
        self.order = order; self.W = {n: (np.array([i for i, _ in l]), np.array([w for _, w in l])) for n, l in json.load(open(MH / 'rigs/default_weights.mhw'))['weights'].items() if l}; self.faces = [q for q, g in zip(self.obj[2], self.obj[3]) if g == 'body']
        g = {}; [g.setdefault(k, set()).update(a for a, _ in q) for q, k in zip(self.obj[2], self.obj[3])]; self.group = {k: np.array(sorted(v)) for k, v in g.items()}

    def bend(self, rule): # rule(bone) -> { len, thick, turn, aim, roll, same }
        self.M = M = {}; self.R = R = {}; self.S = S = {}; self.at = {}
        for b in self.order:
            p = self.rig[b]['parent'] or None; r = rule(b); a = unit(self.tail[b] - self.head[b]); Q = R[p] if p else np.eye(3); h = self.head[b] if p is None else M[p][0] @ self.head[b] + M[p][1]
            if 'turn' in r: Q = Q @ rot(*r['turn'])
            if 'aim' in r: Q = arc(Q @ a, r['aim']) @ Q
            if 'roll' in r: Q = about(Q @ a, r['roll']) @ Q
            s = S[p] if r.get('same') else r.get('thick', 1) * (np.eye(3) - np.outer(a, a)) + r.get('len', 1) * np.outer(a, a)
            if 'more' in r: s = np.diag(r['more']) @ s
            A = Q @ s; M[b] = (A, h - A @ self.head[b]); R[b] = Q; S[b] = s; self.at[b] = h
        P = np.zeros_like(self.G); w = np.zeros(len(P))
        for b, (i, k) in self.W.items(): A, c = M[b]; P[i] += (self.G[i] @ A.T + c) * k[:, None]; w[i] += k
        self.P = np.where(w[:, None] > 0, P / np.maximum(w, 1e-9)[:, None], self.G); return self

    def settle(self, tall=None, k=None): # feet on the ground, as tall as it should be
        q = self.P[self.group['body']]; low = q[:, 2].min(); k = k or tall / (q[:, 2].max() - low); mid = self.at['root'][:1] * 0; f = lambda x: (x - [0, 0, low]) * k; self.P = f(self.P); self.at = {b: f(x) for b, x in self.at.items()}; self.k = k; return self
    def weights(self, bones, bone_of): # of the few bones that the game knows
        w = np.zeros((len(self.P), len(bones)))
        for n, (i, k) in self.W.items(): w[i, bones.index(bone_of(n))] += k
        return w / (w.sum(1, keepdims=True) + 1e-9)
    def skin(self, want, W, keep=None): # thinned, with its place in the picture
        T, U = tri(self.faces)
        if keep is not None: k = keep[T].all(1); T, U = T[k], U[k]
        Q, R = thin(self.P, T, want); vert, ix, uv = lay(self.P, T, U, self.obj[1], Q, R); n = normals(Q, R)[vert]; return Q[vert], ix, n, nearest(Q, self.P[:13380], W[:13380])[vert], uv


def paint(body, kind, PACK, K=768):
    """The skin of one of them, square, as wide as the pattern of MakeHuman. Places are those of the body before it was bent."""
    T, U = tri(body.faces); m = spread(dict(P=body.G, T=T, U=U, vt=body.obj[1]), K); X, Y, Z = np.moveaxis(m['pos'], 2, 0); N = m['nor']; H = body.head; on = m['on']; rnd = lambda f, s: .5 + .5 * noise(X * f + Y * f * .63 + 31, Z * f - Y * f * .47 + 17, s)
    fine = lambda f, s: (rnd(f, s) + .5 * rnd(f * 2.1, s + 1) + .25 * rnd(f * 4.3, s + 2)) / 1.75; col = lambda *c: np.array(c, F); C = np.zeros((K, K, 3), F); mix = lambda c, w: C.__iadd__((np.asarray(c, F) - C) * np.clip(w, 0, 1)[..., None])
    im = np.asarray(Image.open(next((PACK / 'skins/old_caucasian_male').glob('*diffuse.png'))).convert('RGB').resize((K, K), Image.LANCZOS)).astype(F) / 255; L = (im ** 2.2) @ np.array([.3, .6, .1], F); near = nd.gaussian_filter(L, K / 30); pores = np.clip(L / (near + .01), .55, 1.5) ** 1.5
    eyes = [body.G[body.group[f'helper-{s}-eye']].mean(0) for s in 'lr']; lip = (body.G[body.group['helper-upper-teeth']].mean(0) + body.G[body.group['helper-lower-teeth']].mean(0)) / 2 + [0, .02, 0]; far = lambda p, s=(1, 1, 1): np.sqrt(sum(((q - a) * k) ** 2 for q, a, k in zip((X, Y, Z), p, s))); eye = np.minimum(far(eyes[0]), far(eyes[1])); mouth = far(lip); wr = H['wrist.L'][2]; arm = np.abs(X) > np.abs(H['upperarm01.L'][0]) + .02
    z0, z1 = H['spine04'][2], H['clavicle.L'][2]; trunk = step(z0 - .02, z0 + .05, Z) * (1 - step(z1 - .02, z1 + .03, Z)) * ~arm; a = Z + np.abs(X) * .55 * np.where(N[..., 1] > 0, 1, -.6) + .010 * noise(X * 9, Z * 9, 5); rib = .5 + .5 * np.cos(a / .0285 * 2 * np.pi); cage = step(.030, .070, np.abs(X)) * step(z1 - .02, z1 - .10, Z) * step(.175, .125, np.abs(X)) * step(.32, .55, fine(5, 81)); rib = rib ** 1.6 * trunk * cage * np.where(N[..., 1] > .2, step(-.02, .10, Z - z0 + (.16 - np.abs(X)) * .5), 1) # the ribs run down towards the front
    spine = np.exp(-(X / .016) ** 2) * (N[..., 1] < 0) * step(H['pelvis.L'][2] - .05, H['pelvis.L'][2] + .03, Z) * (1 - step(H['head'][2], H['head'][2] + .04, Z)); knob = spine * (.5 + .5 * np.cos(Z / .031 * 2 * np.pi)); fore = lambda b0, b1: np.linalg.norm(m['pos'] - H[b0], axis=2) / np.linalg.norm(H[b1] - H[b0]); hands = np.maximum(step(.75, 1.25, fore('lowerarm01.L', 'wrist.L')) * arm * (X < 0), step(.75, 1.25, fore('lowerarm01.R', 'wrist.R')) * arm * (X > 0)); feet = 1 - step(.03, .20, Z); vein = np.clip(1 - np.abs(noise(X * 21 + 3 * noise(X * 9, Z * 9, 2), Z * 13 + Y * 17, 8)) * 11, 0, 1) * (.4 + .6 * rnd(5, 3))
    if kind == 'man':
        C[:] = col(.315, .285, .235); mix(col(.115, .115, .108), .85 * step(.40, .78, fine(7, 11))); mix(col(.36, .27, .23), .5 * step(.5, .85, fine(13, 21))); mix(col(.12, .115, .15), vein * .5 * (Z < eyes[0][2] + .03)); mix(col(.48, .44, .36), rib * .26 + knob * .5); mix(col(.085, .075, .070), (1 - rib) * trunk * cage * .42); scalp = step(.030, .075, Z - eyes[0][2] - .4 * (Y - eyes[0][1]) - .045) * (Z > H['head'][2]); mix(col(.20, .19, .18), scalp * .9); C *= (np.where(scalp > .3, pores ** .5, pores ** 1.3))[..., None]; C *= (.62 + .38 * step(-.6, .9, N[..., 2]))[..., None]
        mix(col(.030, .024, .022), hands * .96 * (.55 + .45 * fine(30, 5))); mix(col(.035, .028, .024), feet * .92 * (.5 + .5 * fine(24, 6))); mix(col(.20, .085, .075), .55 * step(.060, .034, eye)); mix(col(.045, .035, .045), vein * 1.3 * step(.13, .04, np.minimum(eye, mouth)) * (1 - scalp)); mix(col(.006, .005, .006), step(.046, .021, eye) * .98); run = np.exp(-np.maximum(lip[2] - Z, 0) / .16) * (Z < lip[2] + .02) * (N[..., 1] > -.1) * step(.60, .80, .45 + .5 * noise(X * 70, Z * 5, 31) + .42 * np.exp(-(X / .026) ** 2)); mix(col(.040, .006, .005), np.maximum(run, step(.050, .028, mouth)) * .93); tears = np.exp(-np.maximum(eyes[0][2] - Z, 0) / .05) * (Z < eyes[0][2]) * (N[..., 1] > 0) * step(.016, .006, np.minimum(np.abs(X - eyes[0][0]), np.abs(X - eyes[1][0])) + .004 * noise(X * 60, Z * 30, 4)); mix(col(.02, .012, .012), tears * .85)
        waist = H['upperleg01.L'][2] + .115; hem = H['lowerleg01.L'][2] - .17 + .07 * noise(X * 26, Y * 26, 3); rags = step(hem, hem + .012, Z) * (1 - step(waist - .012, waist, Z + .012 * noise(X * 30, Y * 30, 9))) * ~arm * (1 - step(.86, .88, fine(16, 40))); f = .55 + .9 * fine(28, 50) * (.6 + .4 * np.sin(Z * 95 + 6 * noise(X * 12, Z * 9, 6))); mix(col(.036, .034, .040) * f[..., None], rags * .99); belt = np.exp(-((Z - waist + .012) / .009) ** 4) * ~arm; mix(col(.020, .013, .009), belt * .9)
    else:
        hair = np.clip(.5 + .5 * noise(X * 85 + Y * 60, Z * 11, 12) + .35 * noise(X * 190, Z * 24, 13), .1, 1.4); C[:] = col(.050, .036, .028); C *= (.45 + 1.15 * hair)[..., None]; mix(col(.145, .118, .096), .55 * step(.55, .9, fine(6, 61))); raw = step(.60, .67, fine(6.5, 71) + .13 * trunk - .1 * hands); fibre = .5 + .5 * noise(X * 120 + Z * 30, Z * 14, 14); mix(col(.115, .021, .015) * (.45 + 1.1 * fibre)[..., None], raw * .97); mix(col(.42, .36, .26) * (.6 + .5 * fibre)[..., None], raw * trunk * step(.45, .8, rib)); mix(col(.05, .006, .005), raw * trunk * step(.45, .15, rib) * .8); edge = np.clip(1 - np.abs(fine(6.5, 71) + .13 * trunk - .1 * hands - .60) * 34, 0, 1); mix(col(.015, .008, .007), edge * .8); mix(col(.42, .36, .27), knob * .55); C *= (pores ** .7 * (.6 + .4 * step(-.6, .9, N[..., 2])))[..., None]; mix(col(.014, .011, .010), np.maximum(hands, feet) * .93); up = step(H['neck02'][2] - .02, H['neck03'][2], Z); mix(col(.075, .010, .008) * (.4 + 1.2 * fibre)[..., None], up)
    red = (im[..., 0] - im[..., 1] > .38) & on; C[red] = C[red] * .15 + col(.030, .004, .004) * .85; i = nd.distance_transform_edt(~on, return_distances=False, return_indices=True); C = C[i[0], i[1]]; return np.sqrt(np.clip(C, 0, 1)) # the inside of the mouth is red in the picture of the skin
