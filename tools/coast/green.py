"""Everything that grows in the coast city, as real shapes with the leaves of leaves.py on them: palms, hedges, bushes, flower beds, agaves -> assets/green.bin (what stands near the road: two levels of detail, as tools/convert/hpk.mjs writes plants.bin) and pictures of the same shapes for the distance (<hold>/<name>-<view>-<size>.npz, for plants.py).
<python with bpy> tools/coast/green.py <folder of leaves.py> assets/green.bin hold=<folder> [only=palm_tall] [look=<folder>] [threads=3]"""
import gzip, json, math, pathlib, random, struct, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
LEAF, OUT = map(pathlib.Path, sys.argv[1:3]); ARG = dict(a.split('=', 1) for a in sys.argv[3:]); HOLD = pathlib.Path(ARG['hold']); HOLD.mkdir(exist_ok=True); ONLY = ARG['only'].split(',') if 'only' in ARG else None
BARK, RING, FROND, FAN, TWIG, BLOOM = 1, 2, 6, 7, 8, 9; FILES = {BARK: 'palmbark', RING: 'palmring', FROND: 'fronds', FAN: 'fans', TWIG: 'twigs', BLOOM: 'blooms'} # the numbers in native/plants.h and src/gl/plantfield.js
n_ = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)

class Shape:
    """Corners with place, normal, picture, colour; how much each gives way to the wind (0 .. 1), whether light shines through."""
    def __init__(self, seed): self.r = random.Random(seed); self.p, self.n, self.uv, self.c, self.lay, self.flex, self.thin, self.f = [], [], [], [], [], [], [], []
    def dot(self, p, n, uv, c, lay, flex=0., thin=1.): self.p.append(tuple(p)); self.n.append(tuple(n)); self.uv.append(tuple(uv)); self.c.append(c); self.lay.append(lay); self.flex.append(flex); self.thin.append(thin); return len(self.p) - 1
    def tube(self, pts, rad, lay, around, up, sides, tint, flex=lambda t: 0):
        """A trunk. around: how often its picture goes round it, up: metres of one picture."""
        pts = [np.asarray(p, float) for p in pts]; rows = []; s = 0
        for i, p in enumerate(pts):
            d = n_(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); u = n_(np.cross(d, (0, 1, .01))); w = np.cross(d, u); t = i / (len(pts) - 1); s += np.linalg.norm(p - pts[i - 1]) if i else 0; q = rad(t); rows.append([self.dot(p + (u * math.cos(a) + w * math.sin(a)) * q, u * math.cos(a) + w * math.sin(a), (k / sides * around, s / up), tint(t), lay, flex(t), 0) for k in range(sides + 1) for a in [k / sides * math.tau]])
        for a, b in zip(rows, rows[1:]): self.f += [t for k in range(sides) for t in ((a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k]))]
    def frond(self, at, out, up, long, wide, droop, sag, steps, dry, tint, flex=.8):
        """A feather that bends down; both halves hang a little. dry: the lower picture of the sheet."""
        r = self.r; d = np.array([math.cos(out) * math.cos(up), math.sin(out) * math.cos(up), math.sin(up)]); p = np.asarray(at, float); side0 = np.array([-math.sin(out), math.cos(out), 0]); roll = r.uniform(-.45, .45); v0, v1 = (.5, 0) if dry else (1, .5); rows = []
        for i in range(steps + 1):
            t = i / steps; n = n_(np.cross(d, side0)) * (1 if np.cross(d, side0)[2] >= 0 or d[2] > .9 else -1); s = side0 * math.cos(roll * t) + n * math.sin(roll * t); row = []
            for e in (-1, 0, 1): h = -sag * abs(e) * (.35 + .65 * t); row.append(self.dot(p + s * e * wide * .5 + n * h * wide, n_(n + s * e * .45 * (1 if sag > 0 else -1)), (t, v0 + (v1 - v0) * (e + 1) / 2), tint, FROND, flex * t ** 1.3, 1))
            rows.append(row); k = droop / steps * (.35 + 1.5 * t); d = n_(d + np.array([0, 0, -k])); p = p + d * long / steps
        for a, b in zip(rows, rows[1:]): self.f += [t for k in (0, 1) for t in ((a[k], b[k], b[k + 1]), (a[k], b[k + 1], a[k + 1]))]
    def card(self, at, d, n, wide, long, lay, cell, tint, bend=0., flex=.3, steps=2, thin=1.):
        """A flat picture (one of the four of its sheet) that grows from `at` along d and bends back a little."""
        d, n = n_(d), n_(n); s = n_(np.cross(d, n)); n = np.cross(s, d); u0, v0 = (cell & 1) * .5, (0 if cell & 2 else .5); p = np.asarray(at, float); rows = []; e = .004
        for i in range(steps + 1):
            t = i / steps; rows.append([self.dot(p + s * k * wide * .5, n_(n + d * .15 + s * k * .25), (u0 + .25 + k * (.25 - e), v0 + e + t * (.5 - 2 * e)), tint, lay, flex * t, thin) for k in (-1, 1)]); d = n_(d - n * bend / steps * 1.4); n = np.cross(s, d); p = p + d * long / steps
        for a, b in zip(rows, rows[1:]): self.f += [(a[0], a[1], b[1]), (a[0], b[1], b[0])]
    def blade(self, at, d, wide, long, which, tint, bend, steps): # an agave's: folded along its middle
        d = n_(d); s = n_(np.cross(d, (0, 0, 1))); n = np.cross(s, d); p = np.asarray(at, float); u0 = .5 + which * .125; rows = []
        for i in range(steps + 1): t = i / steps; rows.append([self.dot(p + s * k * wide * .5 + n * abs(k) * wide * .16, n_(n - s * k * .35), (u0 + .0625 + k * .0605, .002 + t * .496), tint, BLOOM, .1 * t, .5) for k in (-1, 0, 1)]); d = n_(d - n * bend / steps); n = np.cross(s, d); p = p + d * long / steps
        for a, b in zip(rows, rows[1:]): self.f += [t for k in (0, 1) for t in ((a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k]))]

def leafy(r, k=.10): a = r.uniform(1 - k * 1.6, 1 + k); q = r.uniform(-.05, .09); return (a * (1 + q), a, a * (1 - q))
def tall(S, l): # the thin high one of every postcard: a skirt of dead leaves under a small round crown
    r = S.r; h = 13.4; lean = r.uniform(-.5, .5); n = (15, 7)[l]; pts = [(lean * (z / h) ** 2, .12 * math.sin(z * .5), z) for z in np.linspace(-.15, h, n)]; S.tube(pts, lambda t: .185 + .16 * math.exp(-t * 24) + .015 * math.sin(t * 40), BARK, 1, 1.1, (10, 6)[l], lambda t: (1. - .08 * t, .985 - .08 * t, .955 - .08 * t)); top = np.array(pts[-1])
    for i in range((54, 26)[l]): a = r.random() * math.tau; u = r.uniform(-1.45, -1.0); S.card(top + np.array([math.cos(a) * .14, math.sin(a) * .14, r.uniform(-1.75, -.05)]), (math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u)), (math.cos(a), math.sin(a), .25), r.uniform(.8, 1.1) * (1, 1.4)[l], r.uniform(.9, 1.25), FAN, 2 + (r.random() < .5), leafy(r), -.25, .10, (2, 1)[l])
    for i in range((46, 26)[l]): t = i / (46, 26)[l]; u = 1.40 - 2.0 * t ** .85; a = i * 2.399 + r.uniform(-.2, .2); d = np.array([math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u)]); q = np.array([-math.cos(a) * math.sin(u), -math.sin(a) * math.sin(u), math.cos(u)]); S.card(top + (0, 0, .05) + d * .05, d, q, r.uniform(1.25, 1.5) * (1, 1.25)[l], r.uniform(1.65, 1.95), FAN, 1 if t > .72 else 0, leafy(r), .55 + .5 * t, .35, (3, 2)[l])
    return 4.6, 15.6
def feathers(S, l, top, n, long, wide, droop, lo, dead):
    r = S.r; n = (n, int(n * .75))[l]
    for i in range(n): t = i / n; u = 1.38 - (1.38 - lo) * t ** .85; S.frond(top, i * 2.399 + r.uniform(-.16, .16), u, r.uniform(.9, 1.06) * long * (.82 + .18 * min(1, t * 3)), wide * r.uniform(.92, 1.06) * (1, 1.12)[l], droop * r.uniform(.85, 1.15), r.uniform(.10, .26), (7, 4)[l], t > 1 - dead, leafy(r))
def royal(S, l): # a smooth grey column, a green neck, long feathers
    h = 8.6; pts = [(.05 * math.sin(z * .4), 0, z) for z in np.linspace(-.15, h, (13, 6)[l])]; S.tube(pts, lambda t: .225 + .05 * math.sin(t * 2.6) + .08 * math.exp(-t * 18), RING, 1, 1.45, (12, 6)[l], lambda t: (.72, .73, .74)); top = np.array(pts[-1]); S.tube([top + (0, 0, z) for z in np.linspace(-.06, 1.35, (5, 3)[l])], lambda t: .175 - .075 * t ** 1.5, RING, 1, 4, (10, 6)[l], lambda t: (.22, .40, .13)); top = top + (0, 0, 1.25); feathers(S, l, top, 22, 3.55, 1.65, 1.35, -.45, .12); return 7.4, 13.0
def coco(S, l): # leans over the beach, nuts under the crown
    r = S.r; h = 7.4; k = r.choice((-1, 1)) * r.uniform(1.2, 1.8); pts = [(k * max(0, z / h) ** 1.7, .10 * math.sin(z * .7), z) for z in np.linspace(-.15, h, (14, 7)[l])]; S.tube(pts, lambda t: .135 + .14 * math.exp(-t * 15) + .008 * math.sin(t * 60), RING, 1, 1.1, (10, 6)[l], lambda t: (.66, .60, .53)); top = np.array(pts[-1]) + (0, 0, .05)
    if not l:
        for i in range(8): a = r.random() * math.tau; p = top + (math.cos(a) * .20, math.sin(a) * .20, -.24 + r.uniform(-.1, .08)); S.tube([p + (0, 0, z) for z in (-.14, -.08, .02, .10, .14)], lambda t: .115 * math.sin(math.pi * min(.97, max(.07, t))), RING, .3, 3, 7, lambda t: (.42, .46, .16))
    feathers(S, l, top, 26, 3.45, 1.70, 1.75, -.72, .26); return 8.6, 10.4
def low(S, l): # a small fan palm, as high as a person
    r = S.r; n = (34, 20)[l]
    for i in range(n): u = 1.42 - 1.30 * (i / n) ** .9; a = i * 2.399 + r.uniform(-.2, .2); d = np.array([math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u)]); q = np.array([-math.cos(a) * math.sin(u), -math.sin(a) * math.sin(u), math.cos(u)]); S.card((d[0] * .06, d[1] * .06, .02), d, q, r.uniform(.95, 1.2) * (1, 1.2)[l], r.uniform(1.25, 1.6), FAN, 1 if i > n * .8 else 0, leafy(r), .8, .3, (3, 2)[l])
    return 3.2, 2.2
def core(S, f, tint, rows=5, sides=10): # what is dark inside a bush
    R = [[S.dot(np.array(f(a, b)) * (1, 1, 1), n_(np.array(f(a, b)) + (0, 0, .2)), (.12 + .25 * (b / sides), .60 + .2 * (a / rows)), tint, TWIG, 0, .6) for b in range(sides + 1)] for a in range(rows + 1)]
    for a, b in zip(R, R[1:]): S.f += [t for k in range(sides) for t in ((a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k]))]
def bush(S, l, lay, cells, wide=.95, deep=.62, high=1.05, n=150):
    r = S.r
    for i in range((n, int(n * .45))[l]): a = r.random() * math.tau; z = r.random() ** .8; e = math.sqrt(max(0, 1 - z * z)) * .92 + .08; k = r.uniform(.70, .95) * (1 + .12 * math.sin(a * 3 + z * 5)); o = np.array([math.cos(a) * e * wide, math.sin(a) * e * deep, z * high]); d = n_(np.array([math.cos(a) * e, math.sin(a) * e, .35 + z]) + [r.uniform(-.45, .45) for _ in range(3)]); w = r.uniform(.38, .55) * (1, 1.45)[l]; q = n_(np.array([math.cos(a) * e, math.sin(a) * e, z + .2]) + [r.uniform(-.8, .8) for _ in range(3)]); q = q - d * (q @ d); g = .55 + .45 * z; t = leafy(r, .14); S.card(o * k - d * w * .55, d, q if np.linalg.norm(q) > .1 else (0, 0, 1), w, w, lay if r.random() < .72 or lay == TWIG else TWIG, r.choice(cells) if lay == TWIG or True else 0, tuple(x * g for x in t), .3, .22, 1)
    return 2.2, 1.4
def bed(S, l, cells): # low flowers, as on the strip between road and beach
    r = S.r
    for i in range((86, 40)[l]): x, y = r.uniform(-.92, .92), r.uniform(-.42, .42); a = r.random() * math.tau; w = r.uniform(.34, .5) * (1, 1.4)[l]; S.card((x, y, -.03), (math.cos(a) * .35, math.sin(a) * .35, 1), (math.cos(a), math.sin(a), .6), w, w * r.uniform(.8, 1.1), BLOOM, r.choice(cells), leafy(r, .12), .25, .25, 1)
    return 2.2, .8
def hedge(S, l): # cut straight, but it is leaves all the same
    r = S.r; W, D, H = 1.02, .33, .84; q = [((-W, W), 'y', -D, (0, -1, 0)), ((-W, W), 'y', D, (0, 1, 0)), ((-D, D), 'x', -W, (-1, 0, 0)), ((-D, D), 'x', W, (1, 0, 0))]
    def face(a, b, c, d, n): S.f += [(k, k + 1, k + 2) for k in ()]; o = [S.dot(p, n, uv, (.30, .32, .28), TWIG, 0, .5) for p, uv in zip((a, b, c, d), ((.13, .62), (.37, .62), (.37, .80), (.13, .80)))]; S.f += [(o[0], o[1], o[2]), (o[0], o[2], o[3])]
    x, y, z = W * .86, D * .72, H * .92; face((-x, -y, 0), (x, -y, 0), (x, -y, z), (-x, -y, z), (0, -1, 0)); face((x, y, 0), (-x, y, 0), (-x, y, z), (x, y, z), (0, 1, 0)); face((x, -y, 0), (x, y, 0), (x, y, z), (x, -y, z), (1, 0, 0)); face((-x, y, 0), (-x, -y, 0), (-x, -y, z), (-x, y, z), (-1, 0, 0)); face((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z), (0, 0, 1))
    for i in range((250, 90)[l]):
        s = r.random(); w = r.uniform(.24, .34) * (1, 1.5)[l]
        if s < .34: o, n = (r.uniform(-W, W) * .94, r.uniform(-D, D) * .9, H), (0, 0, 1)
        elif s < .86: b = r.choice((-1, 1)); o, n = (r.uniform(-W, W) * .94, D * b, r.uniform(.05, H * .97)), (0, b, 0)
        else: b = r.choice((-1, 1)); o, n = (W * b, r.uniform(-D, D) * .9, r.uniform(.05, H * .97)), (b, 0, 0)
        d = n_(np.array(n) * .55 + np.array([0, 0, .62]) + [r.uniform(-.55, .55) for _ in range(3)]); q_ = n_(np.array(n) + [r.uniform(-.5, .5) for _ in range(3)]); g = .62 + .38 * (o[2] / H); S.card(np.array(o) - d * w * .62, d, q_ - d * (q_ @ d), w, w, TWIG, r.choice((0, 0, 1)), tuple(x_ * g for x_ in leafy(r, .12)), .2, .10, 1)
    return 2.2, 1.0
def agave(S, l):
    r = S.r; n = (34, 22)[l]
    for i in range(n): u = 1.45 - 1.20 * i / n; a = i * 2.399; S.blade((math.cos(a) * .05, math.sin(a) * .05, .02), (math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u)), r.uniform(.15, .18), r.uniform(.75, 1.0) * (.75 + .25 * min(1, i / n * 2)), r.randrange(4), leafy(r, .08), r.uniform(-.25, .15), (4, 2)[l])
    return 2.1, 1.15
MAKE = {'palm_tall': (tall, 4, 240, 800, 1, 'trunk'), 'palm_royal': (royal, 4, 420, 736, 1, 'trunk'), 'palm_coco': (coco, 4, 500, 600, 1, 'trunk'), 'palm_low': (low, 2, 256, 176, 0, ''), 'bush_a': (lambda S, l: bush(S, l, TWIG, (2, 3)), 2, 220, 140, 0, ''), 'bush_b': (lambda S, l: bush(S, l, BLOOM, (0, 0, 0)), 2, 220, 140, 0, ''), 'bush_c': (lambda S, l: bush(S, l, BLOOM, (1, 1, 1)), 2, 220, 140, 0, ''), 'hedge': (hedge, 2, 256, 116, 0, ''), 'agave': (agave, 2, 176, 96, 0, ''), 'bed_a': (lambda S, l: bed(S, l, (0, 2)), 2, 220, 80, 0, ''), 'bed_b': (lambda S, l: bed(S, l, (1, 2)), 2, 220, 80, 0, '')}

ALPHA = {}
def clear(lay, uv): # is there a leaf in the picture?
    if lay not in ALPHA: a = np.asarray(Image.open(LEAF / f'{FILES[lay]}.png'))[..., 3]; ALPHA[lay] = a > 110 if 5 < lay < 10 else np.ones_like(a, bool)
    a = ALPHA[lay]; h, w = a.shape; return not a[min(h - 1, int((1 - uv[1] % 1) * h)), min(w - 1, int((uv[0] % 1) * w))]
def shade(S, rays=36): # how much sky every corner sees through the leaves of its own plant
    P = np.array(S.p); N = np.array(S.n); tree = BVHTree.FromPolygons([tuple(p) for p in S.p], S.f); k = np.arange(rays) + .5; ph = np.arccos(1 - .98 * k / rays); th = math.pi * (1 + 5 ** .5) * k; D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); out = np.zeros(len(P)); T = np.array(S.f)
    for i, p in enumerate(P):
        s = 0.
        for v in D:
            o = p + N[i] * (.03 if N[i] @ v > 0 else -.03) + v * .04; left = 1.
            for _ in range(5):
                h, _n, q, dist = tree.ray_cast(Vector(o), Vector(v), 12)
                if h is None: break
                a, b, c = (P[j] for j in T[q]); e0, e1, e2 = b - a, c - a, np.array(h) - a; d00, d01, d11, d20, d21 = e0 @ e0, e0 @ e1, e1 @ e1, e2 @ e0, e2 @ e1; g = d00 * d11 - d01 * d01 + 1e-15; m = (d11 * d20 - d01 * d21) / g; n = (d00 * d21 - d01 * d20) / g; uv = np.array(S.uv[T[q][0]]) * (1 - m - n) + np.array(S.uv[T[q][1]]) * m + np.array(S.uv[T[q][2]]) * n
                if not clear(S.lay[T[q][0]], uv): left *= .0 if S.thin[T[q][0]] < .3 else .28
                if left < .05: break
                o = np.array(h) + v * .02
            s += left * (.35 + .65 * v[2])
        out[i] = s / (.35 * rays + .65 * D[:, 2].sum())
    return out
def pictures(S, wide, high, w, h, name):
    """The shape seen from the side three times: its own colours, light from above, light of lamps beside the eye. As shoot() in plants.py."""
    bpy.ops.wm.read_factory_settings(use_empty=True); Q = bpy.context.scene; Q.render.engine = 'CYCLES'; Q.cycles.samples = int(ARG.get('samples', 40)); Q.cycles.use_denoising = False; Q.cycles.max_bounces = 4; Q.cycles.transparent_max_bounces = int(ARG.get('deep', 48)); Q.render.resolution_x, Q.render.resolution_y = w, h; Q.render.film_transparent = True; Q.view_settings.view_transform = 'Raw'; Q.render.image_settings.file_format = 'OPEN_EXR'; Q.render.image_settings.color_mode = 'RGBA'; Q.render.threads_mode = 'FIXED'; Q.render.threads = int(ARG.get('threads', 4))
    me = bpy.data.meshes.new('p'); me.from_pydata(S.p, [], S.f); ix = np.array(S.f).ravel(); me.uv_layers.new(name='u').data.foreach_set('uv', np.array(S.uv, np.float32)[ix].ravel()); c = me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', np.c_[np.array(S.c, np.float32)[ix], np.ones(len(ix), np.float32)].ravel()); used = sorted(set(S.lay)); lay = np.array(S.lay); ends = []
    for q in used:
        m = bpy.data.materials.new(FILES[q]); m.use_nodes = True; t = m.node_tree; L, A = t.links.new, t.nodes.new; im = A('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(LEAF / f'{FILES[q]}.png')); im.image.alpha_mode = 'CHANNEL_PACKED'; tint = A('ShaderNodeVertexColor'); tint.layer_name = 'c'; mx = A('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L(im.outputs[0], mx.inputs[6]); L(tint.outputs[0], mx.inputs[7]); end = t.nodes['Material Output'].inputs['Surface']
        if 5 < q < 10: cut = A('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = .43; L(im.outputs[1], cut.inputs[0]); tr = A('ShaderNodeBsdfTransparent'); pick = A('ShaderNodeMixShader'); L(cut.outputs[0], pick.inputs[0]); L(tr.outputs[0], pick.inputs[1]); L(pick.outputs[0], end); end = pick.inputs[2]
        me.materials.append(m); ends.append((t, end, mx, 5 < q < 10))
    me.polygons.foreach_set('material_index', np.array([used.index(lay[f[0]]) for f in S.f], np.int32)); me.normals_split_custom_set_from_vertices(np.array(S.n, np.float32)); me.update(); Q.collection.objects.link(bpy.data.objects.new('p', me)); k = bpy.data.cameras.new('c'); k.type = 'ORTHO'; o = bpy.data.objects.new('c', k); o.location = (0, -40, high / 2); o.rotation_euler = (math.pi / 2, 0, 0); Q.collection.objects.link(o); Q.camera = o; a = (wide / w) / (high / h); Q.render.pixel_aspect_x, Q.render.pixel_aspect_y = (a, 1) if a > 1 else (1, 1 / a); k.ortho_scale = max(wide, high)
    wd = bpy.data.worlds.new('w'); Q.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1); f = str(HOLD / f'_{name}')
    def shot(): Q.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); pathlib.Path(f + '.exr').unlink(); return a.reshape(h, w, 4)[::-1].copy()
    for t, end, mx, _ in ends: em = t.nodes.new('ShaderNodeEmission'); t.links.new(mx.outputs[2], em.inputs[0]); t.links.new(em.outputs[0], end)
    bg.inputs['Strength'].default_value = 0; many = Q.cycles.samples; Q.cycles.samples = max(4, many // 3); own = shot(); Q.cycles.samples = many
    for t, end, _, leaf in ends: di = t.nodes.new('ShaderNodeBsdfDiffuse'); di.inputs[0].default_value = (.8, .8, .8, 1); tr = t.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.8, .8, .8, 1); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .35 if leaf else 0; t.links.new(di.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], end)
    n = wd.node_tree; g = n.nodes.new('ShaderNodeNewGeometry'); x = n.nodes.new('ShaderNodeSeparateXYZ'); r = n.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .1; r.inputs['From Max'].default_value = -.1; r.inputs['To Min'].default_value = .12; r.inputs['To Max'].default_value = 1.; n.links.new(g.outputs['Incoming'], x.inputs[0]); n.links.new(x.outputs['Z'], r.inputs['Value']); n.links.new(r.outputs[0], bg.inputs['Strength']); above = shot()[..., :3].mean(2) / .8
    [n.links.remove(l) for l in list(n.links) if l.to_socket.name == 'Strength']; bg.inputs['Strength'].default_value = .12; s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.0; s.angle = .2; so = bpy.data.objects.new('s', s); so.rotation_euler = (math.pi / 2 - .12, 0, .1); Q.collection.objects.link(so); Q.cycles.samples = max(4, many // 2); front = shot()[..., :3].mean(2) / .8; return own, above, front
def turned(S, a): c, s = math.cos(a), math.sin(a); q = Shape(0); q.__dict__.update(S.__dict__); q.p = [(x * c - y * s, x * s + y * c, z) for x, y, z in S.p]; q.n = [(x * c - y * s, x * s + y * c, z) for x, y, z in S.n]; return q
def octa(n): n = n / (np.abs(n).sum(1)[:, None] + 1e-9); x, y = n[:, 0].copy(), n[:, 1].copy(); m = n[:, 2] < 0; x[m], y[m] = ((1 - np.abs(n[m, 1])) * np.where(n[m, 0] >= 0, 1, -1), (1 - np.abs(n[m, 0])) * np.where(n[m, 1] >= 0, 1, -1)); return np.stack([x, y], 1)
def write(kinds, number):
    """All shapes that lie in hold/shapes as one file. number: from the numbers of this tool to those of the game."""
    vb, ib, plants, nv, ni = [], [], {}, 0, 0
    for name, more in kinds.items():
        z = np.load(HOLD / 'shapes' / f'{name}.npz'); lo = np.minimum(z['p0'].min(0), z['p1'].min(0)); size = np.maximum(z['p0'].max(0), z['p1'].max(0)) - lo + 1e-6; lods = []
        for l in (0, 1):
            p, n, uv, c, lay, F = (z[f'{k}{l}'] for k in ('p', 'n', 'uv', 'c', 'lay', 'f')); m = len(p); b = np.zeros((m, 20), np.uint8); b[:, 0:6] = np.round((p - lo) / size * 65535).astype('<u2').view(np.uint8).reshape(m, 6); b[:, 6:8] = np.round(np.clip(z[f'flex{l}'], 0, 1) * 65535).astype('<u2').view(np.uint8).reshape(m, 2); b[:, 8:10] = np.round(octa(n) * 127).astype(np.int8).view(np.uint8); b[:, 10] = np.round(np.clip(z[f'ao{l}'], 0, 1) * 255); b[:, 11] = np.round(z[f'thin{l}'] * 255); b[:, 12:15] = np.round(np.clip(c * .5, 0, 1) ** (1 / 2.2) * 255); b[:, 15] = number(lay)
            b[:, 16:20] = uv.astype('<f2').view(np.uint8).reshape(m, 4); lods.append([ni, len(F) * 3]); vb.append(b); ib.append((F + nv).ravel()); nv += m; ni += len(F) * 3
        plants[name] = {'lods': lods, 'lo': [round(float(x), 5) for x in lo], 'size': [round(float(x), 5) for x in size], 'height': round(float(z['high']), 3), 'whole': 1, **more}
    V, I = np.concatenate(vb), np.concatenate(ib).astype(np.uint32); top = 0; code = np.zeros(len(I), np.uint32); order = np.full(len(V), -1, np.int64); used = 0 # corners in the order in which they are first used
    for k, i in enumerate(I):
        if order[i] < 0: order[i] = used; used += 1
    back = np.zeros(used, np.int64); on = order >= 0; back[order[on]] = np.flatnonzero(on); V = V[back]; I = order[I]
    for k, i in enumerate(I): code[k] = top - i; top += i == top
    d = np.diff(V.astype(np.int16), axis=0, prepend=np.zeros((1, 20), np.int16)).astype(np.uint8).T.tobytes(); e = code.astype('<u4').view(np.uint8).reshape(-1, 4).T.tobytes(); h = json.dumps({'meta': {'plants': plants}, 'arrays': {'vb': {'type': 'u8', 'at': 0, 'bytes': len(d), 'stride': 20}, 'ib': {'type': 'u32', 'at': len(d), 'bytes': len(e), 'index': 1}}}, separators=(',', ':')).encode(); OUT.write_bytes(gzip.compress(b'HPK1' + struct.pack('<I', len(h)) + h + d + e, 9, mtime=0)); print(OUT, OUT.stat().st_size // 1024, 'kB,', len(V), 'corners', len(I) // 3, 'triangles')
if __name__ == '__main__':
    shapes = HOLD / 'shapes'; shapes.mkdir(exist_ok=True)
    for name, (make, views, w, h, tree, trunk) in MAKE.items():
        f = shapes / f'{name}.npz'
        if (ONLY and name in ONLY) or not f.exists():
            d = {}
            for l in (0, 1): S = Shape(f'{name}0'); wide, high = make(S, l); d.update({f'p{l}': S.p, f'n{l}': S.n, f'uv{l}': S.uv, f'c{l}': S.c, f'lay{l}': S.lay, f'flex{l}': S.flex, f'thin{l}': S.thin, f'f{l}': S.f, f'ao{l}': shade(S)}); S0 = S if l == 0 else S0
            np.savez_compressed(f, wide=wide, high=high, **{k: np.array(v) for k, v in d.items()})
            for i in range(views): own, above, front = pictures(turned(S0, i / views * math.tau if tree else i * math.pi), wide, high, w, h, name); np.savez_compressed(HOLD / f'{name}-{i}-{w}x{h}.npz', own=own, above=above, front=front, wide=wide, high=high)
            print(name, len(d['f0']), len(d['f1']), 'triangles, ao', round(float(np.mean(d['ao0'])), 2), flush=True)
    write({n: {'trunk': 1} if m[5] else {} for n, m in MAKE.items()}, lambda lay: np.where(lay < 3, lay + 9, lay)) # trunks in the colours of their picture: 10, 11
