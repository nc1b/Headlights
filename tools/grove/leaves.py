"""Twigs for the trees of the newer lands -> <out>/{sakura,maple,petals}.png, as tools/coast/leaves.py makes them, with its tools: each picture holds four twigs that grow up from the middle of their lower edge. Every petal is a shape of its own; nothing here is taken from a scan but the young leaves.      <python with bpy> tools/grove/leaves.py <folder with scans> <out> [only=sakura]"""
import math, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'coast'))
import numpy as np
from leaves import Sheet, pieces, four, save, tone, N, ONLY

class Twig(Sheet):
    def face(self, p, tint): n = len(self.v); self.v += [tuple(map(float, q)) for q in p]; self.f.append(tuple(range(n, n + 4))); self.uv += [(0, 0)] * 4; self.mat.append(None); self.tint.append(tint)
    def flower(self, r, at, size, look, col, z):
        """Five petals with a notch in each, stamens with yellow heads. look: which way it faces, (0, 0, 1) = straight at us; col: tips and base of a petal."""
        c, base = np.array(col[0]) * r.uniform(.90, 1.08), np.array(col[1]); n = np.array(look, float); n /= np.linalg.norm(n); u = np.cross(n, (r.uniform(-1, 1), r.uniform(-1, 1), .2)); u /= np.linalg.norm(u); w = np.cross(n, u); o = np.array([*at, z]); P = lambda a, b, h: o + (u * a + w * b + n * h) * size; turn = r.random() * math.tau; ROW = ((.06, .05), (.25, .20), (.48, .345), (.70, .375), (.86, .31), (.99, .15))
        for k in range(5):
            a = turn + k * math.tau / 5 + r.uniform(-.07, .07); ca, sa = math.cos(a), math.sin(a); cup = r.uniform(.10, .30); light = r.uniform(.93, 1.05); q = lambda t, s: P((ca * t - sa * s) * .5, (sa * t + ca * s) * .5, cup * t * t * .5 + .06 * abs(s))
            for (t0, w0), (t1, w1) in zip(ROW, ROW[1:]):
                m = min(1, ((t0 + t1) / 2 / .55) ** 1.1); tint = tuple((base * (1 - m) + c * m) * light); m0, m1 = min(t0, .88), min(t1, .88); self.face((q(m0, 0), q(t0, w0), q(t1, w1), q(m1, 0)), tint); self.face((q(t0, -w0), q(m0, 0), q(m1, 0), q(t1, -w1)), tuple(x * .965 for x in tint))
        for k in range(9): a = turn + k * .7 + r.uniform(-.2, .2); l = r.uniform(.14, .25); d = np.array([math.cos(a), math.sin(a)]); s = np.array([-d[1], d[0]]) * .008; e = d * l; self.face((P(-s[0], -s[1], .03), P(s[0], s[1], .03), P(e[0] + s[0], e[1] + s[1], .16), P(e[0] - s[0], e[1] - s[1], .16)), (.80, .46, .50)); h = .018; self.face((P(e[0] - h, e[1] - h, .17), P(e[0] + h, e[1] - h, .17), P(e[0] + h, e[1] + h, .17), P(e[0] - h, e[1] + h, .17)), (.78, .48, .07))
        h = .045; self.face((P(-h, -h, .035), P(h, -h, .035), P(h, h, .035), P(-h, h, .035)), (.42, .10, .12))
    def bud(self, r, at, d, size, z): d = np.array(d) / np.linalg.norm(d); s = np.array([-d[1], d[0]]); p = np.array(at, float); f = lambda t, w: (*(p + d * t * size + s * w * size), z); c = np.array([.72, .20, .34]) * r.uniform(.85, 1.1); self.face((f(0, -.10), f(0, .10), f(.5, .24), f(.5, -.24)), tuple(c * .75)); self.face((f(.5, -.24), f(.5, .24), f(1, .06), f(1, -.06)), tuple(c))
def line(r, p, a, long, bend, n=9): # a twig: a few steps, each turned a little
    out = [np.array(p, float)]
    for i in range(n): a += bend / n + r.uniform(-.10, .10); out.append(out[-1] + np.array([math.cos(a), math.sin(a)]) * long / n)
    return out
PINK = ((.90, .64, .72), (.72, .26, .40)); PALE = ((.93, .76, .80), (.80, .38, .48)); DEEP = ((.84, .46, .58), (.60, .14, .28)); WOOD = (.105, .070, .058)
def bough(r, col, size, clusters, twigs, leaves=0., hang=False):
    """A bough from the lower edge up; clusters: flowers in one bunch, from .. to."""
    S = Twig(); main = line(r, (0, -.5), math.pi / 2 + r.uniform(-.1, .1), .84, r.uniform(-.25, .25), 12); T = [(main, .30)]; young = pieces('LeafSet024', 6000) if leaves else None
    for k in range(twigs): t = .16 + .74 * (k + r.uniform(.1, .9)) / twigs; i = int(t * 12); s = 1 if k % 2 else -1; T.append((line(r, main[i], math.pi / 2 - s * r.uniform(.55, 1.05), (.52 - .30 * abs(t - .35)) * r.uniform(.8, 1.05), s * r.uniform(.1, .5)), .12))
    if hang: T = [(line(r, (x, -.5), math.pi / 2 + r.uniform(-.06, .06), r.uniform(.78, .97), r.uniform(-.08, .08), 14), .03) for x in np.linspace(-.40, .40, twigs) + np.array([r.uniform(-.04, .04) for _ in range(twigs)])]
    for j, (p, first) in enumerate(T):
        m = len(p) - 1; [S.bar(p[i], p[i + 1], (.0095 if j == 0 and not hang else .0052) * (1 - .75 * i / m), (.0095 if j == 0 and not hang else .0052) * (1 - .75 * (i + 1) / m), .0, tuple(x * r.uniform(.8, 1.2) for x in WOOD)) for i in range(m)]; long = sum(np.linalg.norm(b - a) for a, b in zip(p, p[1:])); n = max(2, round(long / (size * (.62 if hang else .72))))
        for k in range(n):
            t = first + (1 - first) * (k + r.uniform(.2, .8)) / n; i = min(int(t * m), m - 1); q = p[i] + (p[i + 1] - p[i]) * (t * m - i); a0 = r.random() * math.tau; many = r.randint(*clusters); z0 = .02 + r.uniform(0, .10)
            for c in range(many):
                a = a0 + c / many * math.tau + r.uniform(-.5, .5); l = size * r.uniform(.25, .95) * (.75 if hang else 1); e = q + np.array([math.cos(a), math.sin(a)]) * l
                if not (-.485 < e[0] < .485 and -.47 < e[1] < .485): continue
                S.bar(q, e, .0011, .0011, z0, (.22, .20, .09)); tilt = r.uniform(.15, 1.15); f = size * r.uniform(.82, 1.12)
                if r.random() < .07: S.bud(r, e, e - q, f * .5, z0 + .02)
                else: S.flower(r, e, f, (math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)), col if r.random() < .8 else PALE, z0 + r.uniform(.01, .05))
            if young and r.random() < leaves: a = r.random() * math.tau; g = tone(r); S.leaf('LeafSet024', young[r.randrange(len(young))], q, (math.cos(a), math.sin(a)), size * r.uniform(1.0, 1.6), size * .75, r.uniform(-.4, .4), z0 + .03, tuple(x * y for x, y in zip(g, (1.7, .62, .42))), .02)
    return S.shoot(-.5, .5, -.5, .5, N // 2, N // 2)

def star(S, r, at, a, size, col, z): # a leaf of the Japanese maple: seven fingers
    c = np.array(col) * r.uniform(.72, 1.22); o = np.array(at, float); LONG = (.44, .72, .94, 1.0, .94, .72, .44)
    for k, l in enumerate(LONG):
        b = a + (k - 3) * .62; d = np.array([math.cos(b), math.sin(b)]); s = np.array([-d[1], d[0]]); w = .125 * l ** .5; f = lambda t, x: (*(o + (d * t * l + s * x) * size), z + .05 * size * t); t = tuple(c * (1 - .10 * (k % 2)))
        S.face((f(0, -.03), f(0, .03), f(.38, w), f(.38, -w)), tuple(x * .86 for x in t)); S.face((f(.38, -w), f(.38, w), f(.72, w * .62), f(.72, -w * .62)), t); S.face((f(.72, -w * .62), f(.72, w * .62), f(1, .004), f(1, -.004)), t)
    S.bar(o, o - np.array([math.cos(a), math.sin(a)]) * size * .8, .003, .002, z, (.30, .06, .04))
def maple(r, cols):
    S = Twig(); main = line(r, (0, -.5), math.pi / 2, .80, r.uniform(-.3, .3), 12); T = [main] + [line(r, main[int((.14 + .8 * k / 7) * 12)], math.pi / 2 - (1 if k % 2 else -1) * r.uniform(.7, 1.15), r.uniform(.30, .50), 0) for k in range(7)]
    for j, p in enumerate(T): m = len(p) - 1; [S.bar(p[i], p[i + 1], (.008 if not j else .004) * (1 - .7 * i / m), (.008 if not j else .004) * (1 - .7 * (i + 1) / m), 0, WOOD) for i in range(m)]
    for k in range(235): p = T[r.randrange(len(T))]; i = r.randrange(1, len(p)); q = p[i] + np.array([r.uniform(-.13, .13), r.uniform(-.10, .10)]); r.random() < .9 and abs(q[0]) < .43 and -.42 < q[1] < .42 and star(S, r, q, -math.pi / 2 + r.uniform(-1.0, 1.0), r.uniform(.060, .092), cols[r.randrange(len(cols))], .02 + .0008 * k)
    return S.shoot(-.5, .5, -.5, .5, N // 2, N // 2)
def bamboo(r, n): # narrow leaves that hang in fans from thin twigs
    S = Twig(); B = pieces('Foliage001')[:8]
    for k in range(n):
        x, y = r.uniform(-.38, .38), r.uniform(-.28, .42); y = min(y, .44 - abs(x) * .5); S.bar((x * .3, y - .30), (x, y), .003, .002, .008, (.24, .30, .10)); a0 = -math.pi / 2 + r.uniform(-.9, .9)
        for c in range(r.randint(3, 6)): a = a0 + (c - 2) * r.uniform(.28, .45); l = r.uniform(.085, .145); g = tone(r); S.leaf('Foliage001', B[r.randrange(len(B))], (x, y), (math.cos(a), math.sin(a)), l, r.uniform(.013, .019), r.uniform(-.3, .3), .01 + .0005 * k + .0001 * c, tuple(u * v for u, v in zip(g, (1.02, 1.05, .60))), r.uniform(-.02, .02))
    return S.shoot(-.5, .5, -.5, .5, N // 2, N // 2)
def petal(S, r, x, y, size, z): # one that has fallen, flat on the ground or on its edge
    a = r.random() * math.tau; ca, sa = math.cos(a), math.sin(a); flat = r.uniform(.45, 1); c = np.array(PINK[0]) * r.uniform(.72, 1.05) if r.random() < .8 else np.array(DEEP[0]) * r.uniform(.8, 1.1); f = lambda t, s: (x + (ca * (t - .5) - sa * s * flat) * size, y + (sa * (t - .5) + ca * s * flat) * size, z + abs(s) * size * .35)
    for (t0, w0), (t1, w1), k in (((0, .07), (.35, .29), .82), ((.35, .29), (.72, .38), .96), ((.72, .38), (1, .20), 1.)): S.face((f(t0, -w0), f(t0, w0), f(t1, w1), f(t1, -w1)), tuple(c * k))
def patch(r, n): # a drift on the road: thick in the middle
    S = Twig(); B = [(r.uniform(-.22, .22), r.uniform(-.22, .22), r.uniform(.06, .20)) for _ in range(7)]
    for k in range(n):
        x, y, q = B[r.randrange(7)]; x += r.gauss(0, q); y += r.gauss(0, q)
        if abs(x) < .47 and abs(y) < .47: petal(S, r, x, y, r.uniform(.020, .030), .001 + .00002 * k)
    return S.shoot(-.5, .5, -.5, .5, N // 2, N // 2)
def carpet(r, n): # the same as a square that goes on at its sides
    S = Twig(); g = [[r.random() for _ in range(5)] for _ in range(5)]
    def thick(x, y): i, j = int(x * 5), int(y * 5); u, v = x * 5 - i, y * 5 - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); q = lambda a, b: g[(i + a) % 5][(j + b) % 5]; return (q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v
    for k in range(n):
        x, y = r.random(), r.random()
        if r.random() > .25 + 1.1 * thick(x, y): continue
        size, st = r.uniform(.0095, .0135), r.getstate(); m = .02
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if -m < x + dx < 1 + m and -m < y + dy < 1 + m: r.setstate(st); petal(S, r, x + dx, y + dy, size, .001 + .00001 * k)
    return S.shoot(0, 1, 0, 1, N, N)
RED = [(.50, .030, .020), (.62, .060, .020), (.42, .018, .022), (.70, .13, .025)]
MAKE = {'sakura': lambda r: four(bough(r, PINK, .078, (4, 6), 8), bough(r, PINK, .074, (4, 7), 9), bough(r, DEEP, .076, (3, 6), 7, .35), bough(r, PINK, .066, (3, 5), 7, 0, True)), 'maple': lambda r: four(maple(r, RED), patch(r, 1500), bamboo(r, 190), bamboo(r, 140)), 'petals': lambda r: carpet(r, 15000)}
if __name__ == '__main__':
    for name, make in MAKE.items():
        if not ONLY or name in ONLY: save(name, make(random.Random(name)))
