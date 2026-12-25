"""What stands about in the coast city -> assets/props.bin (shapes in three levels of detail) and <out>/props1.png .. (their pictures: four to a sheet; tools/facades/pack.py adds the sheets to the walls).      <python with bpy> tools/coast/props.py <folder with scans: ph/> <out> assets/props.bin [look=<folder>]
Scans of polyhaven.com (CC0), made lighter; parasols, loungers, lamps, newspaper boxes and parking meters are built here, with worn metal, cloth and planks from there."""
import gzip, json, math, pathlib, struct, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
LIB, OUT, BIN = pathlib.Path(sys.argv[1]) / 'ph', pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]); OUT.mkdir(exist_ok=True); ARG = dict(a.split('=', 1) for a in sys.argv[4:]); N = 512; FONT = next(iter(pathlib.Path(p) for p in (ARG.get('font', ''), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf') if p and pathlib.Path(p).exists()), None)
CELLS = ['hydrant', 'bin', 'chair', 'table', 'mono', 'bench', 'box', 'board', 'steel', 'cloth', 'planks', 'pole'] # 4 x 512 to a sheet
def pic(p, size=N): return Image.open(p).convert('RGB').resize((size, size), Image.LANCZOS)
def chalk(im): # what there is today, written by hand on both sides
    from PIL import ImageDraw, ImageFont, ImageFilter
    a = Image.new('L', im.size, 0); r = np.random.default_rng(3); f = lambda s: ImageFont.truetype(str(FONT), s) if FONT else ImageFont.load_default(s); W = im.size[0]; H = int(W * .75)
    for x0 in (0, W // 2): # on their picture both boards stand on their heads
        b = Image.new('L', (W // 2, H), 0); g = ImageDraw.Draw(b)
        for t, y, s in (('TODAY', .09, 74), ('fish tacos', .27, 52), ('key lime pie', .40, 52), ('iced coffee', .53, 52), ('cold juice', .66, 52), ('OPEN LATE', .81, 58)): w = g.textlength(t, font=f(s)); g.text((W / 4 - w / 2 + r.uniform(-8, 8), y * H), t, fill=235, font=f(s))
        g.line([(W * .10, H * .235), (W * .40, H * .225)], fill=220, width=5); a.paste(b.rotate(180), (x0, 0))
    n = np.asarray(Image.fromarray((r.random((256, 256)) * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR)).astype(np.float32) / 255; m = np.asarray(a.filter(ImageFilter.GaussianBlur(1.1))).astype(np.float32) / 255 * (.45 + .6 * n); return Image.fromarray((np.asarray(im).astype(np.float32) * (1 - m[..., None]) + np.array([238, 236, 226]) * m[..., None]).clip(0, 255).astype(np.uint8))
def old_wood(): # round a pole that has stood in the weather for forty years: grey, brown towards the foot, with long cracks
    a = np.asarray(Image.open(LIB / 'brown_planks_05/diff.jpg').convert('L').resize((2048, 2048), Image.LANCZOS)).astype(np.float32); rows = a.mean(1); seam = [y for y in range(30, 2018) if rows[y] == rows[y - 30:y + 31].min()]; bands = [a[p + 26:q - 22] for p, q in zip(seam, seam[1:]) if q - p > 150][:5]; h = min(len(b) for b in bands); bands = [(b[:h] / b[:h].mean()) for b in bands]; w = 40; out = bands[0]
    for b in bands[1:]: k = np.linspace(0, 1, w)[:, None]; out = np.concatenate([out[:-w], out[-w:] * (1 - k) + b[:w] * k, b[w:]])
    out = out[:, :1024]; g = np.asarray(Image.fromarray(np.clip(out.T * 128, 0, 255).astype(np.uint8)).resize((N, N), Image.LANCZOS)).astype(np.float32) / 128; k = np.linspace(0, 1, 24)[None]; g[:, :24] = g[:, :24] * k + g[:, -24:] * (1 - k); g = 1 + (g - 1) * 1.7; r = np.random.default_rng(8); crack = np.zeros((N, N), np.float32)
    for _ in range(34): # cracks along the grain
        x, y0, long = r.integers(N), r.integers(-80, N), r.integers(60, 330); wide = r.uniform(.8, 2.6); y = np.arange(max(0, y0), min(N, y0 + long)); t = (y - y0) / long; c = x + np.cumsum(r.normal(0, .12, len(y))); [crack.__setitem__((y, (np.round(c).astype(int) + d) % N), np.maximum(crack[y, (np.round(c).astype(int) + d) % N], np.clip(1 - abs(d) / (wide * np.sin(np.pi * t) + .3), 0, 1))) for d in (-2, -1, 0, 1, 2)]
    v = np.linspace(0, 1, N)[:, None]; tone = np.stack([(.47 - .05 * v), (.405 - .055 * v), (.335 - .06 * v)], 2); return Image.fromarray(np.clip((g * (1 - .78 * crack))[..., None] * tone * 255 * (1 + r.normal(0, .035, (N, N, 1))), 0, 255).astype(np.uint8))
def cells():
    d = lambda n, f='diff': next(iter(sorted((LIB / n).rglob(f'*{f}*'))))
    steel = np.asarray(pic(LIB / 'brushed_concrete_03/diff.jpg')).astype(np.float32).mean(2); steel = (steel / steel.mean() - 1) * .30 + 1; rust = np.asarray(pic(LIB / 'corrugated_iron_02/diff.jpg')).astype(np.float32); rust = rust / rust.mean() * 120; r = np.random.default_rng(4); y, x = np.mgrid[0:N, 0:N] / N; blot = sum(np.sin(x * a * 6.283 + p) * np.sin(y * b * 6.283 + q) for a, b, p, q in r.uniform([2, 1, 0, 0], [14, 9, 6, 6], (14, 4))); blot = np.clip((blot - 4.2) / 1.4, 0, 1)[..., None]; steel = np.clip(steel[..., None] * 196 * np.array([1, 1, .985]), 0, 255) * (1 - blot * .8) + rust * np.array([1.15, .82, .62]) * blot * .8
    cloth = np.asarray(pic(LIB / 'rough_linen/diff.jpg')).astype(np.float32).mean(2); cloth = np.clip((cloth / cloth.mean() - 1) * .55 + 1, 0, 1.4)[..., None] * 205 * np.array([1, .985, .95]); board = Image.new('RGB', (N, N)); board.paste(pic(d('standing_chalkboard_01', 'frame_diff')).resize((N, N // 2)), (0, 0)); board.paste(chalk(pic(d('standing_chalkboard_01', 'board_diff'), 1024)).resize((N, N // 2), Image.LANCZOS), (0, N // 2))
    im = {'hydrant': pic(d('fire_hydrant', 'fire_hydrant_diff')), 'bin': pic(d('metal_trash_can', 'can_diff')), 'chair': pic(d('outdoor_table_chair_set_01', 'chair_diff')), 'table': pic(d('outdoor_table_chair_set_01', 'table_diff')), 'mono': pic(d('plastic_monobloc_chair_01')), 'bench': pic(d('painted_wooden_bench')), 'box': pic(d('utility_box_02')), 'board': board, 'steel': Image.fromarray(np.clip(steel, 0, 255).astype(np.uint8)), 'cloth': Image.fromarray(np.clip(cloth, 0, 255).astype(np.uint8)), 'planks': pic(LIB / 'weathered_planks/diff.jpg'), 'pole': old_wood()}
    for s in range(0, len(CELLS), 4): a = Image.new('RGB', (1024, 1024)); [a.paste(im[c], (i % 2 * N, i // 2 * N)) for i, c in enumerate(CELLS[s:s + 4])]; a.save(OUT / f'props{s // 4 + 1}.png')

class Thing:
    """Triangles: corners (place, normal, picture 0 .. 1 in its cell), which cell, the colour laid over it; tint 1 = the colour that this one is painted in, -1 = shines by itself."""
    def __init__(self): self.p, self.n, self.uv, self.cell, self.col, self.tint = [], [], [], [], [], []
    def tri(self, p, n, uv, cell, col=(1, 1, 1), tint=0): self.p.append(p); self.n.append(n); self.uv.append(uv); self.cell.append(cell); self.col.append(col); self.tint.append(tint)
    def quad(self, p, n, uv, cell, col=(1, 1, 1), tint=0): n = [n] * 4 if len(np.shape(n)) == 1 else n; [self.tri([p[i] for i in t], [n[i] for i in t], [uv[i] for i in t], cell, col, tint) for t in ((0, 1, 2), (0, 2, 3))]; return self
    def box(self, x0, x1, y0, y1, z0, z1, cell, col=(1, 1, 1), tint=0, at=(.05, .05), per=.55):
        q = lambda a, b: [(at[0] + a0, at[1] + b0) for a0, b0 in ((0, 0), (min(a * per, .9), 0), (min(a * per, .9), min(b * per, .9)), (0, min(b * per, .9)))]; X, Y, Z = x1 - x0, y1 - y0, z1 - z0
        for P, n, u in (([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), q(X, Z)), ([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], (0, 1, 0), q(X, Z)), ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), q(Y, Z)), ([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], (-1, 0, 0), q(Y, Z)), ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), q(X, Y)), ([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], (0, 0, -1), q(X, Y))): self.quad(P, n, u, cell, col, tint)
        return self
    def tube(self, pts, rad, cell, sides=8, col=(1, 1, 1), tint=0, v=(.02, .98), cap=True):
        pts = [np.asarray(p, float) for p in pts]; rows = []; far = np.cumsum([0] + [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]); ref = np.array([0, 1, .001]) if abs((pts[-1] - pts[0])[1]) < .9 * far[-1] else np.array([1, .001, 0])
        for i, p in enumerate(pts): d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); a = np.cross(d, ref); a /= np.linalg.norm(a); b = np.cross(d, a); r = rad(far[i] / far[-1]) if callable(rad) else rad; rows.append([(p + (a * math.cos(t) + b * math.sin(t)) * r, a * math.cos(t) + b * math.sin(t), (.03 + .94 * k / sides, v[0] + (v[1] - v[0]) * far[i] / far[-1])) for k in range(sides + 1) for t in [k / sides * math.tau]])
        for A, B in zip(rows, rows[1:]):
            for k in range(sides): q = (A[k], A[k + 1], B[k + 1], B[k]); self.quad([x[0] for x in q], [x[1] for x in q], [x[2] for x in q], cell, col, tint)
        if cap:
            for R, s in ((rows[0], -1), (rows[-1], 1)): c = sum(x[0] for x in R[:-1]) / sides; n = (pts[1] - pts[0]) * s if s < 0 else pts[-1] - pts[-2]; n = np.asarray(n, float); n /= np.linalg.norm(n); [self.tri([c, R[k][0], R[k + 1][0]], [n] * 3, [(.5, .5), (.5 + .1 * math.cos(k), .5 + .1 * math.sin(k)), (.5 + .1 * math.cos(k + 1), .5 + .1 * math.sin(k + 1))], cell, col, tint) for k in range(sides)]
        return self

def parasol(l):
    T = Thing(); n = 8; sub, rings = (3, 4, 1)[l] if l < 2 else 1, (4, 2, 1)[l]; T.tube([(0, 0, 0), (0, 0, 2.52)], .024, 'planks', (8, 5, 3)[l], (1.0, .92, .80), v=(.0, .98)); T.tube([(0, 0, 0), (0, 0, .07)], .25, 'steel', (14, 8, 5)[l], (.62, .62, .60)); sub = (3, 2, 1)[l]
    def at(a, t): # a: 0 .. n round it, t: 0 top .. 1 rim
        f = a % 1; sag = 4 * f * (1 - f); r = 1.38 * t * (1 - .075 * sag * t); z = 2.50 - .44 * t ** 1.25 - .05 * sag * t; w = a / n * math.tau; return np.array([math.cos(w) * r, math.sin(w) * r, z])
    for s in range(n):
        for i in range(sub):
            a, b = s + i / sub, s + (i + 1) / sub
            for j in range(rings):
                t0, t1 = j / rings, (j + 1) / rings; P = [at(a, t0), at(a, t1), at(b, t1), at(b, t0)]; c = np.cross(P[2] - P[0], P[1] - (P[3] if j else P[0] + (P[3] - P[0]) + 1e-6)); c = -c if c[2] < 0 else c; c /= np.linalg.norm(c) + 1e-9; uv = [(.06 + .88 * (x - s), .08 + .8 * t) for x, t in ((a, t0), (a, t1), (b, t1), (b, t0))]; T.quad(P, c, uv, 'cloth', (1, 1, 1), s & 1)
            if l < 2: p, q = at(a, 1), at(b, 1); d = np.array([0, 0, -.13]); o = (p + q) / 2 * np.array([1, 1, 0]); o /= np.linalg.norm(o); T.quad([p, p + d + o * .012, q + d + o * .012, q], o, [(.06 + .88 * (a - s), .89), (.06 + .88 * (a - s), .98), (.06 + .88 * (b - s), .98), (.06 + .88 * (b - s), .89)], 'cloth', (.96, .96, .96), s & 1)
    if l == 0:
        for s in range(n): w = s / n * math.tau; T.tube([(math.cos(w) * .02, math.sin(w) * .02, 1.95), (math.cos(w) * .78, math.sin(w) * .78, 2.27)], .008, 'planks', 4, (.9, .8, .7), cap=False)
    return T
def lounger(l):
    T = Thing(); s = (8, 5, 3)[l]; W, frame = .31, (.94, .94, .93); knee, top = (0, -.42, .33), (0, -1.02, .80)
    for x in (-W, W): T.tube([(x, .92, .30), (x, knee[1], .31), (x, top[1], top[2])], .017, 'steel', s, frame); [T.tube([(x, y, 0), (x, y, .30)], .016, 'steel', s, frame) for y in ((.72, -.36) if l < 2 else (.72,))]
    for y, z in ((.92, .30), (top[1], top[2])): T.tube([(-W, y, z), (W, y, z)], .017, 'steel', s, frame)
    n = (5, 2, 1)[l]; line = [(.90 + (knee[1] - .90) * i / n, .30 - .035 * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(knee[1] + (top[1] - knee[1]) * i / 2, knee[2] + (top[2] - knee[2]) * i / 2 - .03 * math.sin(math.pi * i / 2)) for i in (1, 2)]
    for i in range(len(line) - 1): (y0, z0), (y1, z1) = line[i], line[i + 1]; c = np.array([0, z1 - z0, -(y1 - y0)]); c /= np.linalg.norm(c); k = 1 / (len(line) - 1); T.quad([(-W, y0, z0), (W, y0, z0), (W, y1, z1), (-W, y1, z1)], c, [(.05, .05 + .9 * i * k), (.95, .05 + .9 * i * k), (.95, .05 + .9 * (i + 1) * k), (.05, .05 + .9 * (i + 1) * k)], 'cloth', (1, 1, 1), 1)
    if l < 2: T.box(-.24, .24, -1.0, -.80, .70, .80, 'cloth', (.97, .97, .97), 0)
    return T
def lamp(l): # over the road: 7 m high, its arm towards -x
    T = Thing(); s = (12, 7, 4)[l]; C = (.50, .55, .57); T.tube([(0, 0, -.2), (0, 0, .85)], lambda t: .16 - .03 * t, 'steel', s, C, v=(.55, .7)).tube([(0, 0, .80), (0, 0, 3.6), (0, 0, 6.5)], lambda t: .095 - .035 * t, 'steel', s, C); n = (9, 5, 2)[l]; T.tube([(-2.45 * math.sin(t * math.pi / 2) ** 1.0, 0, 6.45 + .62 * (1 - math.cos(t * math.pi / 2)) + .25 * t) for t in np.linspace(0, 1, n)], .042, 'steel', (8, 6, 3)[l], C, cap=False)
    P = [(-2.36, .0), (-2.44, .115), (-2.75, .155), (-3.08, .10), (-3.14, 0)]; z = 7.24
    for i in range(len(P) - 1):
        (x0, y0), (x1, y1) = P[i], P[i + 1]; T.quad([(x0, -y0, z), (x0, y0, z), (x1, y1, z), (x1, -y1, z)], (0, 0, 1), [(.1, .1), (.2, .1), (.2, .2), (.1, .2)], 'steel', C)
        for g in (-1, 1): m = np.array([(y1 - y0) * -1, (x1 - x0) * g * -1, 0]); m = np.array([-(y1 - y0) / 1.0, -g * (x1 - x0), 0]) if False else np.array([(y0 - y1) * -1, g * abs(x1 - x0), 0]); m /= np.linalg.norm(m) + 1e-9; T.quad([(x0, g * y0, z - .09), (x1, g * y1, z - .09), (x1, g * y1, z), (x0, g * y0, z)], m, [(.3, .1), (.4, .1), (.4, .15), (.3, .15)], 'steel', C)
        T.quad([(x0, -y0, z - .09), (x1, -y1, z - .09), (x1, y1, z - .09), (x0, y0, z - .09)], (0, 0, -1), [(.1, .1)] * 4, 'steel', (1, .86, .66) if 0 < i < 3 else C, -1 if 0 < i < 3 else 0)
    return T
def news(l): # a box with today's paper in it
    T = Thing(); T.box(-.20, .20, -.19, .19, .0, .10, 'steel', (.30, .30, .31)).box(-.045, .045, -.045, .045, .10, .52, 'steel', (.45, .45, .46)) if l < 2 else T.box(-.05, .05, -.05, .05, 0, .52, 'steel', (.4, .4, .4)); T.box(-.21, .21, -.19, .19, .50, 1.06, 'steel', (1, 1, 1), 1); T.quad([(-.21, -.19, 1.06), (.21, -.19, 1.06), (.21, .10, 1.20), (-.21, .10, 1.20)], (0, -.43, .9), [(.1, .5), (.4, .5), (.4, .7), (.1, .7)], 'steel', (1, 1, 1), 1)
    if l < 2: T.box(-.21, .21, .10, .19, 1.05, 1.20, 'steel', (1, 1, 1), 1); T.quad([(-.16, -.196, .62), (.16, -.196, .62), (.16, -.196, 1.0), (-.16, -.196, 1.0)], (0, -1, 0), [(.1, .1), (.2, .1), (.2, .2), (.1, .2)], 'steel', (.06, .07, .08)); T.quad([(-.13, -.199, .64), (.13, -.199, .64), (.13, -.199, .90), (-.13, -.199, .90)], (0, -1, 0), [(.3, .3), (.5, .3), (.5, .5), (.3, .5)], 'cloth', (.92, .90, .84)); T.quad([(-.11, -.201, .82), (.11, -.201, .82), (.11, -.201, .87), (-.11, -.201, .87)], (0, -1, 0), [(.3, .3)] * 4, 'steel', (.05, .05, .06)); T.box(-.06, .06, -.215, -.19, 1.015, 1.035, 'steel', (.55, .55, .56))
    return T
def meter(l):
    T = Thing(); s = (9, 6, 3)[l]; C = (.52, .54, .56); T.tube([(0, 0, 0), (0, 0, 1.05)], .030, 'steel', s, C).tube([(0, 0, 1.03), (0, 0, 1.10), (0, 0, 1.30), (0, 0, 1.42), (0, 0, 1.46)], lambda t: .045 + .055 * math.sin(math.pi * min(1, t * 1.02)) ** .6, 'steel', (12, 7, 4)[l], (.40, .42, .45)); T.box(-.05, .05, -.105, -.09, 1.24, 1.34, 'steel', (.07, .09, .10)) if l < 2 else None; return T
def pole(l): # for the wires along a road, with two arms and eight insulators; the wires hang from 6.6 m (src/world/things.js)
    T = Thing(); s = (12, 7, 4)[l]; W = (1, 1, 1); T.tube([(0, 0, -.4), (0, 0, 2.4), (0, 0, 4.9), (0, 0, 7.3)], lambda t: .155 - .05 * t, 'pole', s, W, v=(.985, .015)); I = (.66, .76, .70)
    def arm(z, half, h): # a beam: its grain runs along it
        for n, p in (((0, -1, 0), ((-half, -.055, z), (half, -.055, z), (half, -.055, z + h), (-half, -.055, z + h))), ((0, 1, 0), ((half, .055, z), (-half, .055, z), (-half, .055, z + h), (half, .055, z + h))), ((0, 0, 1), ((-half, -.055, z + h), (half, -.055, z + h), (half, .055, z + h), (-half, .055, z + h))), ((0, 0, -1), ((-half, .055, z), (half, .055, z), (half, -.055, z), (-half, -.055, z)))): u = .1 + .2 * (abs(n[2]) + (n[1] > 0)); T.quad([(x, y - .10, w) for x, y, w in p], n, [(u, .05), (u, .95), (u + .13, .95), (u + .13, .05)], 'pole', (1.06, 1.05, 1.04))
        for x in (-half, half): g = 1 if x > 0 else -1; T.quad([(x, -.155 if g > 0 else -.045, z), (x, -.045 if g > 0 else -.155, z), (x, -.045 if g > 0 else -.155, z + h), (x, -.155 if g > 0 else -.045, z + h)], (g, 0, 0), [(.6, .4), (.7, .4), (.7, .45), (.6, .45)], 'pole', (.8, .78, .75))
    arm(6.35, 1.06, .12); arm(5.75, .76, .11)
    if l < 2:
        for g in (-1, 1): T.tube([(g * .62, -.165, 6.38), (g * .05, -.165, 5.98)], .014, 'steel', 4, (.42, .40, .38), cap=False)
        T.box(-.17, .17, -.17, -.155, 6.36, 6.46, 'steel', (.42, .40, .38)) if l == 0 else None
    for z, xs in ((6.47, (-.95, -.4, .4, .95)), (5.86, (-.62, .62))):
        for x in xs: T.tube([(x, -.10, z - .02), (x, -.10, z + .035), (x, -.10, z + .07), (x, -.10, z + .14)], lambda t: (.016, .046, .038, .020)[min(3, int(t * 3 + .5))], 'steel', (8, 5, 3)[l], I)
    return T
OWN = {'pole': pole, 'parasol': parasol, 'lounger': lounger, 'lamp': lamp, 'news': news, 'meter': meter}
# name: scan, which of its parts, cell, triangles for each level, turned by (degrees), or how its materials are spread over the cell
SCANS = {'hydrant': ('fire_hydrant', lambda o, l: 'aged' not in o and (l == 0 or 'chain' not in o), 'hydrant', (1300, 420, 90), 0), 'bin': ('metal_trash_can', lambda o, l: 'rust' not in o and 'lid' not in o, 'bin', (700, 260, 60), 0), 'chair': ('outdoor_table_chair_set_01', lambda o, l: 'chair_01' in o, 'chair', (1100, 360, 90), 0), 'table': ('outdoor_table_chair_set_01', lambda o, l: 'table' in o.replace('outdoor_table_chair', ''), 'table', (700, 240, 60), 0), 'mono': ('plastic_monobloc_chair_01', lambda o, l: True, 'mono', (1100, 340, 80), 0), 'bench': ('painted_wooden_bench', lambda o, l: True, 'bench', (630, 260, 60), 0), 'box': ('utility_box_02', lambda o, l: True, 'box', (500, 150, 30), 0), 'board': ('standing_chalkboard_01', lambda o, l: True, 'board', (460, 160, 40), 0)}
def scanned(name, l):
    src, mine, cell, many, turn = SCANS[name]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(next((LIB / src).glob('*.gltf')))); parts = [o for o in bpy.context.scene.objects if o.type == 'MESH' and mine(o.name, l)]; [o.select_set(o in parts) for o in bpy.context.scene.objects]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.make_single_user(object=True, obdata=True); [o.select_set(True) for o in parts]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join() if len(parts) > 1 else None
    o = bpy.context.view_layer.objects.active; w = o.modifiers.new('w', 'WELD'); w.merge_threshold = .0006; t = sum(len(p.vertices) - 2 for p in o.data.polygons); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, many[l] / t); d.use_collapse_triangulate = True; me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); uv = me.uv_layers.active.data; nm = me.corner_normals; T = Thing(); mats = [m.name if m else '' for m in o.data.materials]
    P = np.array([v.co[:] for v in me.vertices]); lo, hi = P.min(0), P.max(0); mid = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]); a = math.radians(turn); c, s = math.cos(a), math.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    for t in me.loop_triangles:
        q = [(P[v] - mid) @ R.T for v in t.vertices]; u = [tuple(uv[i].uv) for i in t.loops]; f = np.cross(q[1] - q[0], q[2] - q[0]); L = np.linalg.norm(f)
        if L < 1e-9: continue
        f /= L; n = [np.array(nm[i].vector) @ R.T for i in t.loops]; n = [f if k @ f < .25 else k for k in n]; u = [(x % 1 if not 0 <= x <= 1 else x, y % 1 if not 0 <= y <= 1 else y) for x, y in u]
        if name == 'board': u = [(x, y / 2 + (.5 if 'frame' in mats[t.material_index] else 0)) for x, y in u]
        T.tri(q, n, u, cell)
    return T
def shade(T, rays=48): # how much sky each corner sees
    P = np.array(T.p, float).reshape(-1, 3); V = [tuple(p) for p in P]; F = [(i, i + 1, i + 2) for i in range(0, len(V), 3)]; z = P[:, 2].min() - .002; g = len(V); V += [(-9, -9, z), (9, -9, z), (9, 9, z), (-9, 9, z)]; F += [(g, g + 1, g + 2), (g, g + 2, g + 3)]; tree = BVHTree.FromPolygons(V, F); N_ = np.array(T.n, float).reshape(-1, 3); k = np.arange(rays) + .5; ph = np.arccos(np.sqrt(1 - k / rays)); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); out = np.zeros(len(P)); memo = {}
    C = np.repeat(P.reshape(-1, 3, 3).mean(1), 3, 0); P = P * .82 + C * .18 # a little inside its triangle: the corner itself may sit in the middle of a tube
    for i, (p, n) in enumerate(zip(P, N_)):
        key = (*np.round(p, 3), *np.round(n, 1))
        if key in memo: out[i] = memo[key]; continue
        n = n / (np.linalg.norm(n) + 1e-9); a = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a) + 1e-9; b = np.cross(n, a); o = Vector(p + n * .006); s = 0.
        for v in D @ np.stack([a, b, n]): h = tree.ray_cast(o, Vector(v), 3.); s += 1 if h[0] is None else .45 if h[2] >= len(F) - 2 else min(h[3], 1.) * .35
        out[i] = memo[key] = s / rays
    return np.clip(out * 1.12, 0, 1)
def rows(T): # 12 numbers a corner, as world/things.js keeps them: place, normal, colour, code, picture
    sheet = np.array([CELLS.index(c) for c in T.cell]); P, Q, U = (np.array(x, np.float32).reshape(-1, 3 if x is not T.uv else 2) for x in (T.p, T.n, T.uv)); Q /= np.linalg.norm(Q, axis=1)[:, None] + 1e-9; ao = shade(T); i = np.repeat(sheet, 3); u = np.clip(U[:, 0], .004, .996) * .5 + (i % 2) * .5; v = (1 - np.clip(U[:, 1], .004, .996)) * .5 + (i % 4 // 2) * .5; col, tint = np.repeat(np.array(T.col, np.float32), 3, 0), np.repeat(np.array(T.tint), 3); d = np.column_stack([P, Q, ao, col, tint, i // 4, u, v]).astype(np.float32); key = np.round(d * 2000).astype(np.int64); _, at, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); order = np.argsort(at); back = np.empty_like(order); back[order] = np.arange(len(order)); return d[at[order]], back[inv.ravel()].astype(np.uint16)
if __name__ == '__main__':
    cells(); arrays, meta, blob = [], {}, b''
    for name in [*SCANS, *OWN]:
        L = []
        for l in range(3):
            T = scanned(name, l) if name in SCANS else OWN[name](l); d, ix = rows(T); q = np.zeros((len(d), 22), np.uint8); q[:, 0:6] = np.round(d[:, 0:3] * 3000).astype('<i2').view(np.uint8).reshape(-1, 6); q[:, 6:9] = np.round(d[:, 3:6] * 127).astype(np.int8).view(np.uint8); q[:, 9] = np.round(d[:, 6] * 255); q[:, 10:13] = np.round(np.clip(d[:, 7:10], 0, 1) * 255); q[:, 13] = d[:, 10].astype(np.int8).view(np.uint8); q[:, 14] = d[:, 11]; q[:, 16:20] = np.round(d[:, 12:14] * 65535).astype('<u2').view(np.uint8).reshape(-1, 4); a = q.tobytes(); b = ix.astype('<u2').tobytes(); L.append([len(blob), len(d), len(blob) + len(a), len(ix)]); blob += a + b
        P = np.array(T.p).reshape(-1, 3); meta[name] = {'lods': L, 'r': round(float(np.linalg.norm(P, axis=1).max()), 2)}; print(name, [x[3] // 3 for x in L], flush=True)
    h = json.dumps({'props': meta}, separators=(',', ':')).encode(); BIN.write_bytes(gzip.compress(b'PRP1' + struct.pack('<I', len(h)) + h + blob, 9, mtime=0)); print(BIN, BIN.stat().st_size // 1024, 'kB')
