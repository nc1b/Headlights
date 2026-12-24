"""Monsters, as formulas with bones; two of them were people once (flesh.py).
   <blender python> tools/monsters/make.py <makehuman>/makehuman/data <unpacked pack> assets [--look folder]      where to get MakeHuman: tools/people/make.py"""
import pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).parent; sys.path[:0] = [str(HERE.parent / 'cars'), str(HERE.parent / 'people'), str(HERE)]
from build import thin, hpk
from solid import *
from human import unit, nearest
from flesh import Body, paint, rot, FACE
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
MH, PACK, OUT = map(pathlib.Path, sys.argv[1:4])
ZONE = {'hide': 0, 'bone': 1, 'dark': 2, 'eye': 3, 'horn': 4, 'raw': 5, 'hair': 7}
STRANDS = [(.016, .10, .51, .96), (.11, .187, .565, .955), (.45, .527, .505, .94), (.805, .84, .55, .95), (.863, .918, .53, .935), (.922, .992, .525, .955)] # locks in the picture of the hair, on the sheet of ponytail01: from, to across; root, tip


def chain(pts, radii): # limbs: from joint to joint, thinner towards the end
    return [pipe(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)]
def rough(f, a, k, s=0.): # skin that is not smooth
    return lambda x, y, z: f(x, y, z) + a * (np.sin(x * k + s) * np.sin(y * k * .83 + 1.7 + s) * np.sin(z * k * 1.17 + .6) + .5 * np.sin(x * k * 2.3) * np.sin(y * k * 2.1 + s) * np.sin(z * k * 2.6 + 2.))
mirror = lambda p: [-p[0], p[1], p[2]]


class Creature:
    def __init__(self): self.bones, self.joint, self.parent, self.flesh, self.extra, self.ready, self.later = [], [], [], [], [], [], None
    def bone(self, name, at, parent=None): self.bones.append(name); self.joint.append(list(map(float, at))); self.parent.append(-1 if parent is None else self.bones.index(parent)); return name
    def put(self, bone, *f): self.flesh += [(self.bones.index(bone), g) for g in f]
    def add(self, bone, zone, f, tris, step=.012): self.extra.append((self.bones.index(bone), zone, f, tris, step))
    def hair(self, P, N, W, long, wide, rnd, fall=.45, stiff=0., parts=3, kinds=range(6)): # locks: roots, the skin's direction there, bones; fall: how soon they hang down
        A, B, C, D, U, k = [], [], [], [], [], 0
        for p, n, w in zip(P, N, W):
            l, b = long * (.65 + .7 * rnd.random()), wide * (.7 + .6 * rnd.random()); u0, u1, v0, v1 = STRANDS[rnd.choice(list(kinds))]; d = unit(n + rnd.normal(0, .25, 3) + np.array([0, -stiff, 0])); q = p - n * .012; s = unit(np.cross(d, unit(n * .3 + rnd.normal(0, 1, 3)))); u0, u1 = (u1, u0) if rnd.random() < .5 else (u0, u1)
            for i in range(parts + 1):
                t = i / parts; e = b * (.75 + .5 * t - .75 * t * t); A += [q - s * e / 2, q + s * e / 2]; m = unit(n * .8 + np.array([0, 0, .35])); B += [m, m]; D += [w, w]; U += [[u0, v0 + (v1 - v0) * t], [u1, v0 + (v1 - v0) * t]]; d = unit(d * (1 - fall) + np.array([0, 0, -1.]) * fall * (1 if stiff == 0 else .25) + rnd.normal(0, .07, 3)); q = q + d * l / parts; s = unit(s - d * (s @ d))
                if i: C += [[k - 2, k - 1, k + 1], [k - 2, k + 1, k]]
                k += 2
        if len(A): self.ready.append((np.array(A), np.array(C), np.array(B), ZONE['hair'], np.array(D), np.array(U)))


def at(f, o, pitch, k=1.): # a part that was made at the origin, looking ahead: put there, tilted (radians), as large as it should be
    c, s = np.cos(pitch), np.sin(pitch); return lambda x, y, z: k * f((x - o[0]) / k, ((y - o[1]) * c + (z - o[2]) * s) / k, (-(y - o[1]) * s + (z - o[2]) * c) / k)
def oval(p, q, r, r2, wide): f = pipe([0, *p[1:]], [0, *q[1:]], r, r2); return lambda x, y, z: f(x / wide, y, z) * min(wide, 1)
def bone_names(front, hind): # which bone of MakeHuman belongs to which of ours
    import re
    rule = [(r'^(root|pelvis.*|spine05)$', 'pelvis'), (r'^spine0[34]$', 'spine'), (r'^(spine0[12]|breast.*|clavicle.*|shoulder01.*)$', 'chest'), (r'^neck', 'neck'), (r'^(jaw|special04|tongue.*|oris05|oris0[67].*)$', 'jaw'), (r'^upperarm', front[0]), (r'^lowerarm', front[1]), (r'^finger[2-5]', front[3]), (r'^(wrist|metacarpal|finger1)', front[2]), (r'^upperleg', hind[0]), (r'^lowerleg', hind[1]), (r'^(foot|toe)', hind[2])]
    def f(n):
        for r, b in rule:
            if re.match(r, n): return b if b in ('pelvis', 'spine', 'chest', 'neck', 'jaw') else b + n[-1]
        return 'head'
    return f
def of_human(body, front, hind): # our few bones, from the joints of the bent body
    c = Creature(); J = body.at; c.bone('pelvis', J['root']); c.bone('spine', J['spine04'], 'pelvis'); c.bone('chest', J['spine02'], 'spine'); c.bone('neck', J['neck01'], 'chest'); c.bone('head', J['head'], 'neck'); c.bone('jaw', J['jaw'], 'head')
    for s in 'LR':
        for n, b, p in zip(front, ('upperarm01', 'lowerarm01', 'wrist'), ('chest', front[0] + s, front[1] + s)): c.bone(n + s, J[f'{b}.{s}'], p)
        c.bone(front[3] + s, np.mean([J[f'finger{k}-1.{s}'] for k in (2, 3, 4, 5)], 0), front[2] + s)
        for n, b, p in zip(hind, ('upperleg01', 'lowerleg01', 'foot'), ('pelvis', hind[0] + s, hind[1] + s)): c.bone(n + s, J[f'{b}.{s}'], p)
    return c, body.weights(c.bones, bone_names(front, hind))
def under(body, b): # everything that hangs on a bone
    out = {b}
    for n in body.order:
        if body.rig[n]['parent'] in out: out.add(n)
    return out
def sow(P, T, N, W, ok, n, rnd): # places on the skin, spread evenly
    a = P[T]; area = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) * ok(a.mean(1), N[T].mean(1)); i = rnd.choice(len(T), n, p=area / area.sum()); u, v = rnd.random((2, n)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; w = np.stack([1 - u - v, u, v], 1); return (a[i] * w[:, :, None]).sum(1), unit((N[T[i]] * w[:, :, None]).sum(1)), (W[T[i]] * w[:, :, None]).sum(1)


def stag():
    """Down on its fingers and toes, the hands and feet stretched to legs of an animal. It can still get up."""
    body = Body(MH, {}); heads = under(body, 'head')
    def rule(b):
        g = -1 if b.endswith('L') else 1; n = b.split('.')[0]; k = int(n[6]) if n.startswith('finger') else int(n[10]) if n.startswith('metacarpal') else int(n[3]) if n.startswith('toe') else 0; e = int(n[-1]) if n[-1].isdigit() else 0
        if b in heads: return dict(same=True)
        if b == 'root': return dict(turn=(-76, 0, 0), len=1.06, thick=.92)
        if n.startswith('spine'): return dict(aim=(0, *{5: (.93, .30), 4: (.96, .28), 3: (.98, .20), 2: (1, .10), 1: (1, .06)}[e]), len=1.10, thick=.94)
        if n.startswith('neck'): return dict(aim=(0, *{1: (.86, .50), 2: (.72, .69), 3: (.78, .62)}[e]), len=2.15, thick=1.22)
        if n == 'clavicle': return dict(len=.92, thick=1)
        if n.startswith('upperarm'): return dict(aim=(g * .13, -.26, -1), len=1.38, thick=.88)
        if n.startswith('lowerarm'): return dict(aim=(g * .02, .20, -1), len=1.52, thick=.84)
        if n == 'wrist': return dict(aim=(0, .16, -1), len=1.25, thick=.95)
        if n.startswith('metacarpal'): return dict(aim=(g * (k - 2.5) * .10, .30, -1), len=1.5, thick=.9)
        if n.startswith('finger'): return dict(aim=(g * ((k - 3.5) * .20 if k > 1 else -.55), .92 if k > 1 else .45, (-.42, -.42, -.10, -.55)[e]), len=(1, 1.7, 1.6, 2.4)[e], thick=(1, .82, .76, .52)[e])
        if n.startswith('upperleg'): return dict(aim=(g * .13, .52, -.86), len=1.12, thick=.92)
        if n.startswith('lowerleg'): return dict(aim=(g * .02, -.60, -.80), len=1.16, thick=.88)
        if n == 'foot': return dict(aim=(0, .20, -1), len=1.55, thick=.90)
        if n.startswith('toe'): return dict(aim=(g * (k - 3) * .10, .92, -.38), len=2.2, thick=.8)
        return {}
    body.bend(rule); body.settle(k=1.62); FR, HI = ('fup', 'flo', 'fft', 'toe'), ('hup', 'hlo', 'hft'); c, W = of_human(body, FR, HI); own = W[:, c.bones.index('head')] + W[:, c.bones.index('jaw')]; P, T, N, w, uv = body.skin(4300, W, own < .5); uv[:, 0] = .5 + uv[:, 0] * .5; c.ready.append((P, T, N, ZONE['hide'], w, uv)); neck = body.at['head']; rnd = np.random.default_rng(5)
    o, tilt, K = neck + np.array([0, -.02, .0]), -.34, 1.36; put = lambda f: at(f, o, tilt, K); c.joint[c.bones.index('head')] = (neck + np.array([0, .01, .0])).tolist(); c.joint[c.bones.index('jaw')] = (np.array(o) + K * rot(np.degrees(tilt)) @ [0, .085, -.018]).tolist()
    a, b = np.array(c.joint[c.bones.index('neck')]), neck; v = unit(b - a); nk = np.cross(v, [1, 0, 0]); nk *= np.sign(nk[2]); lump = [ball(*(a + (b - a) * t + nk * (.105 - .035 * t)), .030, .034, .050) for t in np.linspace(.0, .95, 7)]; c.add('neck', 'hide', either(pipe(a - v * .10 - nk * .02, a + (b - a) * .55, .135, .098), pipe(a + (b - a) * .5, b + v * .05, .098, .080), *lump, k=.04), 620, .017); c.add('neck', 'raw', twin(either(*[pipe(a + (b - a) * -.05 + np.array([.105, 0, 0]) - nk * h, b + np.array([.062, 0, 0]) - nk * h * .4, .021, .013) for h in (-.02, .045)], pipe(a - nk * .115, b - nk * .070, .034, .026), k=.01)), 260, .012)
    # the skull: brain case, broad forehead, rims around the eyes, long nose with its open end
    case = either(ball(0, .070, .046, .060, .088, .054), ball(0, .150, .058, .076, .074, .032), oval((0, .16, .030), (0, .43, -.020), .054, .021, .72), pipe((0, .16, .074), (0, .385, .028), .017, .011), k=.030); rim = twin(lambda x, y, z: ring('x', .172, .040, .074, .034, .0105)(x + (y - .172) * .35, y, z)); cheek = twin(either(pipe((.080, .185, .010), (.076, .110, -.002), .0115, .0085), pipe((.076, .110, -.002), (.060, .040, .010), .0085, .010), pipe((.070, .20, .012), (.040, .33, -.014), .013, .012), k=.012)); jaws = twin(pipe((.017, .37, -.012), (.007, .515, -.036), .0115, .0062)); crest = twin(pipe((.050, .115, .088), (.056, .100, .118), .021, .019))
    skull = either(case, rim, cheek, jaws, crest, k=.016); holes = either(twin(ball(.084, .172, .040, .034, .030, .029)), ball(0, .418, .014, .0135, .062, .024), twin(ball(.055, .245, .028, .011, .036, .013)), twin(ball(.034, -.012, .060, .012, .020, .010)), k=.004); skull = less(skull, holes, k=.007); crack = lambda x, y, z: skull(x, y, z) + .0016 * np.maximum(0, 1 - np.abs(np.sin(x * 61 + 9 * np.sin(y * 23)) + .3 * np.sin(z * 90)) * 5)
    c.add('head', 'bone', put(crack), 1700, .0072); c.add('head', 'dark', put(either(twin(ball(.056, .166, .040, .030, .028, .027)), ball(0, .40, .006, .011, .055, .014))), 150, .010); c.add('head', 'eye', put(twin(ball(.0815, .1815, .0425, .0085))), 60, .0045)
    fang = lambda x, y, z0, l, r, lean=0.: pipe((x, y, z0), (x * .92, y + lean, z0 - l), r, r * .10); up = [fang(.0405 - .0030 * i, .222 + .0245 * i, -.026 - .0022 * i, .026 + .012 * (i % 2), .0068) for i in range(6)] + [fang(.0140, .395, -.030, .070, .0092, .012), fang(.0110, .432, -.034, .036, .0062, .006), fang(.0085, .462, -.036, .044, .0062, .008), fang(.0070, .490, -.038, .026, .0050, .006)]
    c.add('head', 'bone', put(twin(either(*up))), 460, .0046); m = [(.058, .078, -.004), (.054, .094, -.088), (.034, .24, -.094), (.014, .43, -.082), (.009, .500, -.066)]; low = [fang(.0400 - .0034 * i, .205 + .0255 * i, -.075, -.024 - .010 * (i % 2), .0062) for i in range(7)] + [fang(.0125, .420, -.074, -.058, .0085, -.004), fang(.0100, .455, -.070, -.030, .0056), fang(.0070, .486, -.064, -.036, .0056, .004)]
    c.add('jaw', 'bone', put(either(twin(either(*[pipe(m[i], m[i + 1], a, b) for i, (a, b) in enumerate(((.0125, .0145), (.0150, .0125), (.0125, .0095), (.0095, .0070)))], k=.014)), pipe((-.010, .47, -.074), (.010, .47, -.074), .0085), k=.008)), 420, .0068); c.add('jaw', 'bone', put(twin(either(*low))), 380, .0046); c.add('jaw', 'raw', put(either(oval((0, .10, -.074), (0, .39, -.070), .024, .010, 1.35), ball(0, .115, -.050, .034, .05, .034), k=.02)), 200, .010)
    c.add('head', 'raw', put(twin(either(pipe((.066, .095, -.006), (.055, .115, -.080), .0095, .0075), pipe((.060, .125, -.004), (.050, .165, -.084), .0062, .0040), pipe((.068, .075, .0), (.058, .080, -.070), .0070, .0055)))), 200, .008)
    # antlers: heavy, crooked, a tine broken off on the left
    beam = [(.054, .098, .112), (.135, .035, .235), (.300, -.070, .335), (.430, -.060, .520), (.420, .060, .700), (.330, .150, .800)]; tines = [((.085, .075, .160), (.105, .260, .245)), ((.105, .260, .245), (.090, .330, .330)), ((.220, -.018, .290), (.250, .175, .400)), ((.365, -.070, .425), (.600, -.040, .505)), ((.600, -.040, .505), (.655, .010, .610)), ((.430, -.050, .540), (.585, -.090, .720)), ((.425, .020, .640), (.285, -.090, .785)), ((.390, .100, .745), (.460, .190, .880))]
    A = either(*[pipe(beam[i], beam[i + 1], a, b) for i, (a, b) in enumerate(((.0270, .0245), (.0245, .0215), (.0215, .0185), (.0185, .0130), (.0130, .0040)))], *[pipe(a, b, .0135 if i not in (1, 4) else .0095, .0095 if i in (0, 3) else .0025) for i, (a, b) in enumerate(tines)], k=.020); gone = ball(-.585, -.090, .720, .115); groove = lambda x, y, z: A(np.abs(x), y, z) + .0022 * np.sin(np.arctan2(y, x) * 9 + z * 40) * np.sin(z * 55 + y * 38)
    c.add('head', 'horn', put(less(groove, gone)), 1300, .0092)
    # a mane, matted: neck, shoulders, back; rags of skin on the antlers
    J = {b: np.array(j) for b, j in zip(c.bones, c.joint)}; hip = J['pelvis'][1]; c.hair(*sow(P, T, N, w, lambda q, n: (q[:, 1] > J['neck'][1] - .22) * (q[:, 2] > J['chest'][2] - .42) * (np.abs(q[:, 0]) < .30) * (1.4 + n[:, 2] - .5 * n[:, 1]).clip(.25), 190, rnd), .50, .062, rnd, .62); c.hair(*sow(P, T, N, w, lambda q, n: (q[:, 1] <= J['neck'][1] - .15) * (q[:, 1] > hip - .30) * (np.abs(q[:, 0]) < .22) * (q[:, 2] > J['pelvis'][2] - .25) * (n[:, 2] > -.35), 90, rnd), .26, .055, rnd, .5, parts=2); c.hair(*sow(P, T, N, w, lambda q, n: (q[:, 1] < hip + .25) * (q[:, 2] < J['pelvis'][2]) * (q[:, 2] > J['pelvis'][2] - .55), 40, rnd), .24, .05, rnd, .6, parts=2)
    g = np.zeros(len(c.bones)); g[c.bones.index('neck')] = 1; n = 84; t, ang = rnd.random(n), rnd.random(n) * 2 * np.pi; out = np.array([1., 0, 0])[None] * np.cos(ang)[:, None] + nk[None] * np.sin(ang)[:, None]; c.hair(a + (b - a) * t[:, None] + out * (.12 - .035 * t)[:, None], out, [g] * n, .46, .058, rnd, .62); top = lambda p: np.array(o) + K * rot(np.degrees(tilt)) @ np.array(p); H = np.zeros(len(c.bones)); H[c.bones.index('head')] = 1; Q = [top(p) for p in ((.30, -.07, .32), (-.30, -.07, .32), (.42, -.05, .52), (-.40, .06, .68), (.40, .08, .71), (-.24, -.02, .29), (.55, -.05, .48), (-.13, .03, .22), (.24, .15, .39))]; c.hair(Q, [np.array([0, 0, -1.])] * len(Q), [H] * len(Q), .26, .05, rnd, .6, kinds=(3, 4, 5))
    e = top((.0815, .1815, .0425)); c.info = dict(gait='four', scale=1.0, eye=[round(float(v), 4) for v in e], reach=2.1, top=round(float(top((0, 0, .8))[2]), 3)); return c


def face(c, body, P, T, N, w, rnd, head, jaw, locks, long, put=lambda q: q): # holes for eyes with an ember in each, too many teeth, wet hair
    G, k = body.group, body.k; body = type('', (), dict(P=put(body.P))); eye = (body.P[G['helper-l-eye']].mean(0) + body.P[G['helper-r-eye']].mean(0)) / 2; mine = (np.linalg.norm(P - eye, axis=1) < .19 * k) & (w[:, c.bones.index(head)] > .5); mid = P[mine].mean(0)
    for s in ('l', 'r'): q = body.P[G[f'helper-{s}-eye']]; m = q.mean(0); r = float(np.linalg.norm(q - m, axis=1).max()); d = unit(np.cross(body.P[G['helper-r-eye']].mean(0) - body.P[G['helper-l-eye']].mean(0), eye - body.P[G['helper-upper-teeth']].mean(0))); d *= np.sign(d @ (body.P[G['helper-upper-teeth']].mean(0) - mid)); c.add(head, 'dark', ball(*(m - d * r * .16), r * 1.02), 110, r / 3.2); c.add(head, 'eye', ball(*(m + d * r * .80), r * .17), 40, r * .08)
    up = unit(body.P[G['helper-l-eye']].mean(0) * [0, 1, 1] - body.P[G['helper-upper-teeth']].mean(0) * [0, 1, 1])
    for b, g, s in ((head, 'helper-upper-teeth', -1), (jaw, 'helper-lower-teeth', 1)):
        q = body.P[G[g]]; m = q.mean(0) * [0, 1, 1]; x = q[:, 0]; half = np.abs(x).max() * .80; f = unit(np.cross([1, 0, 0], unit(q[np.abs(x) < half * .5].mean(0) * [0, 1, 1] - q[np.abs(x) > half].mean(0) * [0, 1, 1]))); f *= np.sign(f @ up); ah = unit(np.cross(f, [1, 0, 0])); ah *= np.sign(ah @ (q[np.abs(x) < half * .5].mean(0) - q[np.abs(x) > half].mean(0))); y = (q - m) @ ah; y1 = y.max(); y0 = y[np.abs(x) > half].mean(); t = []
        for i in np.linspace(-1, 1, 15): a = m + [half * np.sin(i * 1.35) / np.sin(1.35), 0, 0] + ah * (y1 - (y1 - y0) * (1 - np.cos(i * 1.35)) / (1 - np.cos(1.35)) - .004); l = k * (.0125 + .0085 * rnd.random() + .006 * (abs(abs(i) - .45) < .08)); r = k * .0036; t.append(pipe(a - f * s * .004, a * [.97, 1, 1] + f * s * l + ah * .004 * s, r, r * .22))
        c.add(b, 'bone', either(*t), 420, .0034)
    back = unit(np.cross([1, 0, 0], up)); back *= np.sign(back @ (mid - eye)); u = lambda q: (q - eye) @ up; v = lambda q: (q - eye) @ back
    if locks: c.hair(*sow(P, T, N, w, lambda q, n: (u(q) > .042 * k) * (v(q) > k * (.046 + .038 * (np.abs(q[:, 0]) < .04 * k))) * mine[T].all(1), locks, rnd), long, .038 * k, rnd, .62, parts=4, kinds=(0, 1, 3, 4, 5))
    return P[:, 2].max(), body.P[G['helper-l-eye']].mean(0)


def crawler():
    """One of the Pack: on hands and feet, belly low, elbows and knees out to the sides."""
    body = Body(MH, FACE); heads = under(body, 'head')
    def rule(b):
        g = -1 if b.endswith('L') else 1; n = b.split('.')[0]; k = int(n[6]) if n.startswith('finger') else int(n[10]) if n.startswith('metacarpal') else int(n[3]) if n.startswith('toe') else 0; e = int(n[-1]) if n[-1].isdigit() else 0
        if b == 'jaw': return dict(turn=(-30, 0, 0), same=True, more=(.92, 1.0, 1.25))
        if b == 'head': return dict(aim=(0, -.42, .91), len=1.12, thick=1.06)
        if b in heads: return dict(same=True)
        if b == 'root': return dict(turn=(-84, 0, 0), len=1.0, thick=.95)
        if n.startswith('spine'): return dict(aim=(0, *{5: (.95, .30), 4: (.98, .16), 3: (1, .02), 2: (1, -.10), 1: (1, -.06)}[e]), len=1.05, thick=.95)
        if n.startswith('neck'): return dict(aim=(0, *{1: (.95, .30), 2: (.85, .52), 3: (.72, .69)}[e]), len=1.35, thick=.85)
        if n.startswith('upperarm'): return dict(aim=(g * .62, -.22, -.75), len=1.18, thick=.86)
        if n.startswith('lowerarm'): return dict(aim=(-g * .10, .26, -1), len=1.28, thick=.84)
        if n == 'wrist': return dict(aim=(g * .10, .45, -.85), len=1.05)
        if n.startswith('metacarpal'): return dict(aim=(g * (k - 2.5) * .14, .92, -.36), len=1.3, thick=.9)
        if n.startswith('finger'): return dict(aim=(g * ((k - 3.5) * .24 if k > 1 else -.75), 1 if k > 1 else .6, (-.1, .12, -.22, -.30)[e]), len=(1, 1.45, 1.4, 2.0)[e], thick=(1, .80, .72, .52)[e])
        if n.startswith('upperleg'): return dict(aim=(g * .62, .66, -.42), len=1.05, thick=.90)
        if n.startswith('lowerleg'): return dict(aim=(-g * .16, -.50, -.82), len=1.10, thick=.88)
        if n == 'foot': return dict(aim=(g * .08, .62, -.78), len=1.15)
        if n.startswith('toe'): return dict(aim=(g * (k - 3) * .10, 1, -.10), len=1.5, thick=.9)
        return {}
    body.bend(rule); body.settle(k=1.18); FR, HI = ('fup', 'flo', 'fft', 'toe'), ('hup', 'hlo', 'hft'); c, W = of_human(body, FR, HI); P, T, N, w, uv = body.skin(5000, W); uv[:, 0] *= .5; c.ready.append((P, T, N, ZONE['hide'], w, uv)); rnd = np.random.default_rng(4); crown, eye = face(c, body, P, T, N, w, rnd, 'head', 'jaw', 26, .24)
    c.info = dict(gait='four', scale=1.0, eye=[round(float(abs(v)) if i == 0 else float(v), 4) for i, v in enumerate(eye)], reach=1.3, top=round(float(crown), 3)); return c


def man():
    """The Hollow Man: too tall, arms down to its knees, fingers like twigs, holes for eyes, and a jaw that has come loose."""
    body = Body(MH, FACE); heads, jaws = under(body, 'head'), under(body, 'jaw')
    def rule(b):
        n = b.split('.')[0]; e = int(n[-1]) if n[-1].isdigit() else 0
        if b == 'jaw': return dict(turn=(-33, 0, 0), same=True, more=(.92, 1.0, 1.30))
        if b == 'head': return dict(turn=(15, 0, 0), len=1.10, thick=1.02)
        if b in heads: return dict(same=True)
        if n.startswith('neck'): return dict(turn=(-7, 0, 0), len=1.5, thick=.80)
        if n.startswith('spine'): return dict(turn=(-3 if e < 3 else 1, 0, 0), len=1.10, thick=.94)
        if n == 'clavicle': return dict(len=1.04)
        if n.startswith('upperarm'): return dict(len=1.36, thick=.82)
        if n.startswith('lowerarm'): return dict(len=1.58, thick=.80)
        if n == 'wrist': return dict(len=1.2, thick=.92)
        if n.startswith('metacarpal'): return dict(len=1.42, thick=.86)
        if n.startswith('finger'): return dict(len=(1, 1.75, 1.8, 2.5)[e], thick=(1, .74, .68, .46)[e])
        if n.startswith('upperleg'): return dict(len=1.22, thick=.88)
        if n.startswith('lowerleg'): return dict(len=1.34, thick=.86)
        if n == 'foot': return dict(len=1.2, thick=.95)
        if n.startswith('toe'): return dict(len=1.5, thick=.9)
        return {}
    body.bend(rule); body.settle(tall=2.72); FR, HI = ('arm', 'fore', 'hand', 'claw'), ('thigh', 'shin', 'foot'); c, W = of_human(body, FR, HI); P, T, N, w, uv = body.skin(5800, W); uv[:, 0] *= .5; c.ready.append((P, T, N, ZONE['hide'], w, uv)); rnd = np.random.default_rng(9); crown, eye = face(c, body, P, T, N, w, rnd, 'head', 'jaw', 44, .46); hip = body.at['upperleg01.L'][2]; knee = body.at['lowerleg01.L'][2]; leg = w[:, [c.bones.index(b + s) for b in ('pelvis', 'thigh', 'shin') for s in ('L', 'R') if b + s in c.bones]].sum(1) + w[:, 0]; c.hair(*sow(P, T, N, w, lambda q, n: (leg[T].mean(1) > .9) * (np.abs(q[:, 2] - (knee - .20)) < .07), 22, rnd), .20, .07, rnd, .8, parts=2, kinds=(0, 1, 2)); c.hair(*sow(P, T, N, w, lambda q, n: (leg[T].mean(1) > .9) * (np.abs(q[:, 2] - (hip + .02)) < .10), 16, rnd), .26, .08, rnd, .8, parts=2, kinds=(0, 1, 2))
    c.info = dict(gait='two', scale=1.0, eye=[round(float(abs(v)) if i == 0 else float(v), 4) for i, v in enumerate(eye)], reach=1.9, top=round(float(crown), 3)); return c


def rider(c): # what grows out of its front: once a person, down to the waist
    body = Body(MH, FACE); heads = under(body, 'head')
    def rule(b):
        g = -1 if b.endswith('L') else 1; n = b.split('.')[0]; k = int(n[6]) if n.startswith('finger') else int(n[10]) if n.startswith('metacarpal') else 0; e = int(n[-1]) if n[-1].isdigit() else 0
        if b == 'jaw': return dict(turn=(-40, 0, 0), same=True, more=(.92, 1.0, 1.32))
        if b == 'head': return dict(aim=(.10, -.05, 1), len=1.10, thick=1.04)
        if b in heads: return dict(same=True)
        if b == 'root': return dict(turn=(-38, 0, 0))
        if n.startswith('spine'): return dict(aim=(0, *{5: (.80, .60), 4: (.72, .70), 3: (.55, .83), 2: (.42, .91), 1: (.40, .92)}[e]), len=1.12, thick=.92)
        if n.startswith('neck'): return dict(aim=(0, *{1: (.62, .78), 2: (.70, .71), 3: (.55, .83)}[e]), len=1.5, thick=.80)
        if n.startswith('upperarm'): return dict(aim=(g * .52, .62, -.58), len=1.30, thick=.82)
        if n.startswith('lowerarm'): return dict(aim=(-g * .06, .92, .12 * g), len=1.48, thick=.80)
        if n == 'wrist': return dict(aim=(0, .95, -.30))
        if n.startswith('metacarpal'): return dict(aim=(g * (k - 2.5) * .16, .9, -.42), len=1.35, thick=.86)
        if n.startswith('finger'): return dict(aim=(g * ((k - 3.5) * .26 if k > 1 else -.7), .85, (-.5, -.10, -.75, -1.3)[e]), len=(1, 1.7, 1.7, 2.3)[e], thick=(1, .74, .68, .46)[e])
        return {}
    waist = (body.G[:, 2] > body.head['spine04'][2] - .010) | (np.abs(body.G[:, 0]) > .27); body.bend(rule); body.settle(k=1.30); H = c.bones.index('head'); d = np.array([0, .47, 1.93]) - body.at['spine04']; put = lambda q: q + d; W = np.zeros((len(body.P), len(c.bones))); W[:, H] = 1; P, T, N, w, uv = body.skin(4200, W, waist); P = put(P); uv[:, 0] *= .5; c.ready.append((P, T, N, ZONE['hide'], w, uv)); return face(c, body, P, T, N, w, np.random.default_rng(6), 'head', 'head', 34, .44, put)


def legs():
    c = Creature(); c.bone('body', (0, -.2, 1.9)); c.bone('back', (0, -.45, 1.95), 'body'); c.bone('head', (0, .42, 1.86), 'body'); c.put('body', ball(0, .05, 1.88, .30, .46, .22)); c.put('back', ball(0, -.98, 2.12, .46, .66, .44), pipe((0, -.4, 1.94), (0, -.7, 2.0), .13, .2)); c.put('head', ball(0, .46, 1.90, .215, .25, .19)); c.add('back', 'bone', twin(either(ball(.16, -1.05, 2.50, .09, .16, .035), ball(.10, -.75, 2.46, .05, .10, .03), ball(.13, -1.38, 2.36, .06, .09, .03))), 200, .012)
    for i, (a, spread, r0) in enumerate(((.62, 2.05, .36), (.98, 2.25, .10), (1.72, 2.30, -.12), (2.35, 2.10, -.30))):
        for s, sg in (('L', -1), ('R', 1)): d = np.array([np.sin(a) * sg, np.cos(a), 0]); p0 = np.array([.22 * sg, r0 * .8, 1.84]); p1 = p0 + d * .75 + [0, 0, 1.25]; p2 = p0 + d * 1.75 + [0, 0, .30]; p3 = p0 * [1, 1, 0] + d * spread * 1.12; c.bone(f'a{i}{s}', p0, 'body'); c.bone(f'b{i}{s}', p1, f'a{i}{s}'); c.bone(f'c{i}{s}', p2, f'b{i}{s}'); c.put(f'a{i}{s}', pipe(p0, p1, .085, .055)); c.put(f'b{i}{s}', ball(*p1, .068), pipe(p1, p2, .055, .036)); c.put(f'c{i}{s}', ball(*p2, .042), pipe(p2, p3, .036, .006)); c.info_feet = getattr(c, 'info_feet', []) + [p3.round(3).tolist()]
    crown, eye = rider(c); c.info = dict(tris=5200, step=.020, melt=.05, rough=(.010, 38.), gait='eight', scale=1.15, eye=[round(float(abs(v)) if i == 0 else float(v), 4) for i, v in enumerate(eye)], reach=2.8, feet=c.info_feet, top=round(float(crown), 3))
    def later(P, T, N, W, rnd): c.hair(*sow(P, T, N, W, lambda q, n: np.hypot(q[:, 0], q[:, 1]) > .6, 230, rnd), .17, .030, rnd, .12, stiff=0, parts=1, kinds=(3, 4, 5)); c.hair(*sow(P, T, N, W, lambda q, n: np.hypot(q[:, 0], q[:, 1] + .3) <= .9, 90, rnd), .20, .035, rnd, .2, stiff=.5, parts=2, kinds=(3, 4, 5))
    c.later = later; return c


def build_one(name, make, look=None):
    import time
    t0 = time.time(); c = make(); I = c.info; fl = c.flesh; out = []
    if fl: f = rough(lambda x, y, z: __import__('functools').reduce(lambda a, b: smin(a, b, I['melt']), [g(x, y, z) for _, g in fl]), *I['rough']); P = np.array(c.joint); far_ = 4.2; P0, T0 = mesh(f, [-far_, -far_, -.1], [far_, far_, 4.4], I['step'], mirror=False); P0, T0 = thin(P0, T0, I['tris']); out = [(P0, T0, f, ZONE['hide'], None)]
    fine = []
    for b, zone, g, n, st in c.extra: q, t = mesh(g, [-2, -2.4, -.1], [2, 2.4, 4.2], st, mirror=False); q, t = thin(q, t, n); out.append((q, t, g, ZONE[zone], b)); fine.append((q, t, g, ZONE[zone], b, st))
    A, B, N, Z, W, UV, base = [], [], [], [], [], [], 0
    for q, t, g, z, b in out:
        if not len(t): print('  nothing left of', z, 'in', name); continue
        a = q[t]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); mid = a.mean(1); flip = (gradient(g, mid) * fn).sum(1) < 0; t[flip] = t[flip][:, ::-1]; n = gradient(g, q, 4e-3); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        if b is None: D = np.full((len(q), len(c.bones)), 9.); [D.__setitem__((slice(None), i), np.minimum(D[:, i], h(*q.T))) for i, h in fl]; w = np.exp(-np.maximum(D - D.min(1, keepdims=True), 0) / .028)
        else: w = np.zeros((len(q), len(c.bones))); w[:, b] = 1
        A.append(q); B.append(t + base); N.append(n); Z.append(np.full(len(q), z)); W.append(w); UV.append(np.zeros((len(q), 2))); base += len(q)
    if c.later: rnd = np.random.default_rng(3); c.later(A[0], B[0], N[0], W[0], rnd)
    for q, t, n, z, w, u in c.ready: A.append(q); B.append(t + base); N.append(n); Z.append(np.full(len(q), z)); W.append(w); UV.append(u); base += len(q)
    A, B, N, Z, W, UV = map(np.concatenate, (A, B, N, Z, W, UV)); tiny = np.concatenate([[False] * len(x[1]) if fl else [] for x in out[:1]] + [[b is not None and z == ZONE['bone'] and st < .006] * len(t) for q, t, g, z, b, st in fine] + [[z == ZONE['hair']] * len(t) for q, t, n, z, w, u in c.ready]).astype(bool); B = np.concatenate([B[~tiny], B[tiny]]); c.far = int((~tiny).sum()); bvh = BVHTree.FromPolygons([tuple(p) for p in A], [tuple(map(int, t)) for t in B[Z[B[:, 0]] != ZONE['hair']]]); k = np.arange(26) + .5; ph = np.arccos(np.sqrt(1 - k / 26)); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); S = np.ones(len(A))
    for i, (p, n) in enumerate(zip(A, N)):
        a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a) + 1e-9; V = D @ np.stack([a, np.cross(n, a), n]); S[i] = np.mean([1. if h[0] is None else min(1, h[3] / .6) * .5 for h in (bvh.ray_cast(Vector(p + n * .012), Vector(v), .6) for v in V)])
    print(f'{name:<8} {len(B)} triangles, {len(A)} corners, {len(c.bones)} bones, {time.time() - t0:.0f} s', flush=True); return c, A, B, N, Z, S, W, UV


def emit(P, T, N, zone, shade, Wt, uv, scale):
    n = len(P); b = np.zeros((n, 24), np.uint8); b[:, 0:6] = np.round(P / scale * 32767).astype('<i2').view(np.uint8).reshape(n, 6); b[:, 6] = zone; b[:, 7] = np.round(np.clip(shade, 0, 1) * 255); b[:, 8:11] = np.round(N * 127).astype(np.int8).view(np.uint8); o = np.argsort(-Wt, 1)[:, :4]; w = np.take_along_axis(Wt, o, 1); w = w / (w.sum(1, keepdims=True) + 1e-9); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1); b[:, 12:16] = o; b[:, 16:20] = q; b[:, 20:24] = np.round(np.clip(uv, 0, 1) * 65535).astype('<u2').view(np.uint8).reshape(n, 4); seen, first, ix = {}, [], np.zeros(T.size, int)
    for i, v in enumerate(T.ravel()):
        if v not in seen: seen[v] = len(first); first.append(v)
        ix[i] = seen[v]
    return b[first], ix


def look(name, c, A, B, N, Z, S, UV, folder, pic): # a quick look, without a renderer: light from the front, a little from above
    from scipy import ndimage as nd
    base = {0: (.10, .10, .10), 1: (.45, .40, .30), 2: (.004, .004, .004), 3: (1, .5, .1), 4: (.17, .13, .09), 5: (.20, .03, .02), 7: (.03, .025, .02)}; ims = []; hair = np.asarray(Image.open(OUT / 'hair.webp').convert('RGBA')).astype(np.float32) / 255
    lo, hi = A.min(0), A.max(0); mid = (lo + hi) / 2; size = (hi - lo).max() * 1.04; head = np.array(c.joint[c.bones.index('head')]) + [0, .15, 0]
    for yaw, m, wide in ((25, mid, size), (90, mid, size), (12, head, .95), (55, head, .95)):
        K = 620; R = rot(0, 0, yaw); P = (A - m) @ R.T; n = N @ R.T; buf = np.full((K, K), 1e9, np.float32); im = np.full((K, K, 3), .22, np.float32); u, v = (-P[:, 0] / wide + .5) * K, (.5 - P[:, 2] / wide) * K; d = -P[:, 1]
        for t in B:
            x, y = u[t], v[t]; D = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            if abs(D) < 1e-7 or x.max() < 0 or y.max() < 0 or x.min() >= K or y.min() >= K: continue
            z = Z[t[0]]
            if D > 0 and z != 7: continue
            x0, x1, y0, y1 = max(int(x.min()), 0), min(int(x.max()) + 1, K - 1), max(int(y.min()), 0), min(int(y.max()) + 1, K - 1); X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); w1 = ((X - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (Y - y[0])) / D; w2 = ((x[1] - x[0]) * (Y - y[0]) - (X - x[0]) * (y[1] - y[0])) / D; w0 = 1 - w1 - w2; q = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not q.any(): continue
            w = np.stack([w0[q], w1[q], w2[q]], 1); dd = w @ d[t]; yy, xx = np.nonzero(q); yy += y0; xx += x0; o = dd < buf[yy, xx]
            if z == 7: a = w @ UV[t]; h = hair[(((8 + a[:, 1]) / 10) * hair.shape[0]).astype(int), (a[:, 0] * 255).astype(int)]; o &= h[:, 3] > .34
            if not o.any(): continue
            buf[yy[o], xx[o]] = dd[o]; nn = unit(w @ n[t]); s = (w @ S[t]); l = np.clip(np.abs(nn[:, 1]) if z == 7 else nn[:, 1], 0, 1) * 1.5 + np.clip(nn[:, 2], 0, 1) * .5 + .10; col = np.array(base[z])[None] * np.ones((len(w), 1))
            if z == 7: col = col * (.35 + 1.5 * h[:, 1:2])
            if z == 0 and UV[t].sum() > 0: a = w @ UV[t]; col = pic[(a[:, 1] * (pic.shape[0] - 1)).astype(int), (a[:, 0] * (pic.shape[1] - 1)).astype(int)] ** 2
            im[yy[o], xx[o]] = (col * (l * (.2 + .8 * s))[:, None])[o] if z != 3 else np.array(base[3])
        ims.append(np.clip(im, 0, 1) ** (1 / 2.2))
    Image.fromarray((np.concatenate(ims, 1) * 255).astype(np.uint8)).save(pathlib.Path(folder) / f'{name}.jpg', quality=88)


if __name__ == '__main__':
    args = sys.argv[4:]; only = [a[5:].split(',') for a in args if a.startswith('only=')]; meta, vb, ib, nv, at_ = {'zones': ZONE, 'monsters': {}}, [], [], 0, 0; skins = np.concatenate([paint(Body(MH, m), k, PACK) for k, m in (('man', FACE), ('stag', {}))], 1); im = Image.fromarray((skins * 255 + .5).astype(np.uint8)); im.save(OUT / 'beast.webp', quality=84, method=6); print('beast.webp', (OUT / 'beast.webp').stat().st_size // 1000, 'kB', flush=True)
    for name, make in (('stag', stag), ('pack', crawler), ('man', man), ('legs', legs)):
        if only and name not in only[0]: continue
        c, A, B, N, Z, S, W, UV = build_one(name, make); scale = float(np.abs(A).max()) * 1.001; b, ix = emit(A, B, N, Z, S, W, UV, scale); vb.append(b); ib.append(ix + nv); meta['monsters'][name] = {**c.info, 'size': scale, 'bones': c.bones, 'parent': c.parent, 'joints': [[round(float(x), 4) for x in j] for j in c.joint], 'part': [at_, len(ix)], 'far': c.far * 3}; nv += len(b); at_ += len(ix)
        if '--look' in args: look(name, c, A, B, N, Z, S, UV, args[args.index('--look') + 1], skins)
    if not only: hpk(OUT / 'monsters.bin', meta, np.concatenate(vb), np.concatenate(ib)); print('monsters.bin', (OUT / 'monsters.bin').stat().st_size // 1000, 'kB')
