"""Palms, hedges, flowers and the people of the coast city -> assets/coast.bin, coast.webp, coast-light.webp, in the same form as the pictures of the wood (tools/rally/flora/).      <python with bpy> tools/coast/plants.py assets folk=<what people.mjs wrote> [keep=<folder>] [only=palm_tall] [set=grove] [--look folder]
Every plant is built from single leaves and photographed from the side three times: its own colours, how much light from above each point gets, how much of the light of lamps beside the eye it throws back.
People (people.mjs) are photographed from eight sides, so that they look where they should whoever goes past. keep: pictures that are there already are not taken again."""
import json, math, pathlib, random, sys
import bpy
import numpy as np
from PIL import Image
OUT = pathlib.Path(sys.argv[1]); LOOK = pathlib.Path(sys.argv[sys.argv.index('--look') + 1]) if '--look' in sys.argv else None; ONLY = next((a[5:].split(',') for a in sys.argv if a.startswith('only=')), None); W, H = 2048, 4096
ARG = lambda k: next((a[len(k) + 1:] for a in sys.argv if a.startswith(k + '=')), None); KEEP = pathlib.Path(ARG('keep')) if ARG('keep') else None; FOLK = {q['name']: q for q in json.loads(pathlib.Path(ARG('folk')).read_text())} if ARG('folk') else {}

class Leaves:
    """Thin things as quads, each with its colour."""
    def __init__(self): self.v, self.f, self.c = [], [], []
    def quad(self, a, b, c, d, col): n = len(self.v); self.v += [tuple(a), tuple(b), tuple(c), tuple(d)]; self.f.append((n, n + 1, n + 2, n + 3)); self.c.append(col)
    def blade(self, p, d, side, long, wide, droop, col, steps=3):
        """A narrow leaf from p in direction d: it bends down and runs out to a point."""
        p = np.array(p, float); d = np.array(d, float); s = np.array(side, float); last = (p - s * wide * .35, p + s * wide * .35)
        for i in range(1, steps + 1): t = i / steps; d = d + np.array([0, 0, -droop / steps]); d /= np.linalg.norm(d); p = p + d * long / steps; w = wide * (.5 if i < steps else .04) * (1.1 - .3 * t); now = (p - s * w, p + s * w); self.quad(last[0], last[1], now[1], now[0], col); last = now
    def tube(self, pts, rad, col, n=9):
        rings = []
        for i, p in enumerate(pts): d = np.subtract(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]); d = d / np.linalg.norm(d); u = np.cross(d, (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); r = rad(i / (len(pts) - 1)); rings.append([np.add(p, u * math.cos(a) * r + w * math.sin(a) * r) for a in np.arange(n) / n * math.tau])
        for i in range(len(rings) - 1): c = col(i / (len(rings) - 1)); [self.quad(rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k], c) for k in range(n)]
near = lambda c, r, k=.18: tuple(max(0, x * (1 + r.uniform(-k, k))) for x in c)
def tone(c, r): k = r.uniform(.68, 1.22); q = r.uniform(-.10, .20); return (c[0] * k * (1 + q), c[1] * k, c[2] * k * (1 - q)) # every leaf has its own green

def feather(L, r, at, out, up, long, col, droop=1.1, leaf=.62, pairs=44, wide=.045):
    """A frond like a feather: `out` = compass direction, `up` = how steep it starts."""
    col = tone(col, r); d = np.array([math.cos(out) * math.cos(up), math.sin(out) * math.cos(up), math.sin(up)]); p = np.array(at, float); n = 26; line = [p.copy()]; twist = r.uniform(-.5, .5)
    for i in range(n): d = d + np.array([0, 0, -droop / n * (.4 + 1.5 * i / n)]); d /= np.linalg.norm(d); p = p + d * long / n; line.append(p.copy())
    side0 = np.array([-math.sin(out), math.cos(out), 0]); stem = tuple(min(1, c * 1.7) for c in col)
    for i in range(n): a, b = line[i], line[i + 1]; s = side0 * .022 * (1.15 - i / n); L.quad(a - s, a + s, b + s, b - s, stem)
    for k in range(pairs):
        t = .12 + .87 * k / pairs; i = min(int(t * n), n - 1); f = t * n - i; q = line[i] * (1 - f) + line[i + 1] * f; d = line[i + 1] - line[i]; d = d / np.linalg.norm(d); nrm = np.cross(side0, d); size = leaf * math.sin(math.pi * min(1, .10 + t * .92)) ** .55 * r.uniform(.85, 1.1)
        for s in (-1, 1): e = side0 * s * .86 + d * .62 + nrm * (.26 + twist * s * .3); e /= np.linalg.norm(e); L.blade(q, e, d * .9 + nrm * .3, size, wide, r.uniform(.55, 1.05), near(col, r))
def fan(L, r, at, out, up, stalk, size, col, fingers=30, wide=.05):
    """A leaf like a hand, at the end of a stalk."""
    col = tone(col, r); d = np.array([math.cos(out) * math.cos(up), math.sin(out) * math.cos(up), math.sin(up)]); a = np.array(at, float); b = a + d * stalk * .6 + (0, 0, .02); c = b + (d + np.array([0, 0, -.35])) * stalk * .4; side = np.array([-math.sin(out), math.cos(out), 0]); s = side * .018
    L.quad(a - s, a + s, b + s, b - s, near(col, r)); L.quad(b - s, b + s, c + s, c - s, near(col, r)); d = d + np.array([0, 0, -.45]); d /= np.linalg.norm(d); n = np.cross(side, d)
    for k in range(fingers): t = (k / (fingers - 1) - .5) * 4.4; e = d * math.cos(t) + side * math.sin(t) + n * .10; e /= np.linalg.norm(e); L.blade(c, e, np.cross(e, n), size * (.72 + .28 * math.cos(t * .5)) * r.uniform(.9, 1.06), wide, r.uniform(.5, 1.1), near(col, r))
GREEN, DEEP, OLD, DEAD = (.088, .128, .036), (.046, .078, .026), (.170, .140, .046), (.205, .145, .080)
def bark(r, light, dark): # fine rings, one every hand's width
    def col(t): k = (.80 if int(t * 150) % 3 == 0 else 1.) * r.uniform(.94, 1.06); return tuple(x * k for x in (light if t > .05 else dark))
    return col

def tall(r): # the thin high one of every postcard: a skirt of dead leaves under a small round crown
    L = Leaves(); h = 13.6; lean = r.uniform(-.5, .5); pts = [(lean * (z / h) ** 2, 0, z) for z in np.linspace(-.1, h, 150)]; L.tube(pts, lambda t: .20 + .16 * math.exp(-t * 22) + .02 * math.sin(t * 40), bark(r, (.27, .23, .19), (.21, .18, .15))); top = np.array(pts[-1])
    for i in range(46): fan(L, r, top - (0, 0, r.uniform(.2, 1.5)), r.random() * math.tau, r.uniform(-1.35, -.9), r.uniform(.3, .6), r.uniform(.5, .8), near(DEAD, r), 14, .055)
    for i in range(44): u = 1.45 - 2.15 * (i / 44) ** .85; fan(L, r, top + (0, 0, .1), i * 2.399 + r.uniform(-.2, .2), u, r.uniform(.8, 1.15), r.uniform(.8, 1.0), GREEN if u > -.2 else OLD if r.random() < .4 else DEEP, 34, .045)
    return L, 4.6, 15.6
def royal(r): # a smooth grey column, a green neck, long feathers
    L = Leaves(); h = 8.6; pts = [(.05 * math.sin(z * .4), 0, z) for z in np.linspace(-.1, h, 150)]; L.tube(pts, lambda t: .235 + .05 * math.sin(t * 2.6) + .07 * math.exp(-t * 16), bark(r, (.44, .42, .38), (.30, .28, .25))); top = np.array(pts[-1]); L.tube([top + (0, 0, z) for z in np.linspace(-.1, 1.25, 8)], lambda t: .185 - .07 * t, lambda t: near((.10, .20, .05), r, .08)); top = top + (0, 0, 1.2)
    for i in range(21): u = 1.35 - 1.9 * (i / 21) ** .9; feather(L, r, top, i * 2.399 + r.uniform(-.15, .15), u, r.uniform(3.0, 3.6), GREEN if u > -.1 else DEEP, 1.25, .74, 58, .046)
    return L, 7.4, 12.9
def coco(r): # leans over the beach, nuts under the crown
    L = Leaves(); h = 7.4; k = r.choice((-1, 1)) * r.uniform(1.2, 1.8); pts = [(k * max(0, z / h) ** 1.7, 0, z) for z in np.linspace(-.1, h, 150)]; L.tube(pts, lambda t: .145 + .13 * math.exp(-t * 15) + .012 * math.sin(t * 60), bark(r, (.33, .28, .22), (.22, .18, .14))); top = np.array(pts[-1])
    for i in range(9): a = r.random() * math.tau; p = top + (math.cos(a) * .22, math.sin(a) * .22, -.22 + r.uniform(-.1, .1)); L.tube([p + (0, 0, z) for z in (-.13, -.08, 0, .08, .13)], lambda t: .12 * math.sin(math.pi * min(.97, max(.08, t))), lambda t: near((.17, .16, .045), r), 8)
    for i in range(24): u = 1.25 - 2.0 * (i / 24) ** .9; feather(L, r, top, i * 2.399 + r.uniform(-.2, .2), u, r.uniform(2.9, 3.6), GREEN if u > -.15 else OLD if r.random() < .5 else DEEP, 1.55, .78, 54, .052)
    return L, 8.6, 10.3
def low(r): # a small fan palm, as high as a person
    L = Leaves()
    for i in range(30): u = 1.4 - 1.35 * (i / 30); fan(L, r, (0, 0, .25), i * 2.399 + r.uniform(-.2, .2), u, r.uniform(.6, 1.0), r.uniform(.55, .75), GREEN if u > .4 else DEEP, 26, .045)
    return L, 3.2, 2.2
CORE = (.018, .034, .012)
def bush(r, flower=None): # a round shrub with broad leaves, maybe in flower
    L = Leaves()
    for i in range(8): # dark inside
        for j in range(14): P = lambda a, b: (math.cos(b / 14 * math.tau) * math.cos(a / 8 * 1.57) * .72, math.sin(b / 14 * math.tau) * math.cos(a / 8 * 1.57) * .40, math.sin(a / 8 * 1.57) * .92); L.quad(P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), CORE)
    for i in range(1500): a = r.random() * math.tau; z = r.random(); e = (1 - z * z) ** .5; k = r.uniform(.78, 1.0) * (1 + .12 * math.sin(a * 3 + z * 5)); p = np.array([math.cos(a) * e * .86, math.sin(a) * e * .5, z * 1.08 + .05]) * k; d = np.array([math.cos(a) * e, math.sin(a) * e, .5 + z]); d = d / np.linalg.norm(d) + np.array([r.uniform(-.6, .6) for _ in range(3)]); d /= np.linalg.norm(d); s = np.cross(d, (r.uniform(-1, 1), r.uniform(-1, 1), .5)); s /= np.linalg.norm(s); col = near(flower, r, .15) if flower and r.random() < .30 and z > .12 else near(GREEN if r.random() < .5 else DEEP, r); L.blade(p, d, s, r.uniform(.11, .18), .085, .5, col, 2)
    return L, 2.2, 1.4
def hedge(r):
    L = Leaves(); L.quad((-1, -.27, 0), (1, -.27, 0), (1, -.27, .86), (-1, -.27, .86), CORE); L.quad((-1, -.27, .83), (1, -.27, .83), (1, .3, .83), (-1, .3, .83), CORE)
    for i in range(4600): x = r.uniform(-1.0, 1.0); p, d = ((x, -.32 + r.uniform(-.03, .03), r.uniform(0, .82)), (0, -1, .3)) if r.random() < .6 else ((x, r.uniform(-.32, .32), .84 + r.uniform(-.03, .03)), (0, 0, 1)); d = np.array(d) + [r.uniform(-.7, .7) for _ in range(3)]; d /= np.linalg.norm(d); s = np.cross(d, (r.uniform(-1, 1), .3, r.uniform(-1, 1))); s /= np.linalg.norm(s); L.blade(p, d, s, r.uniform(.05, .09), .05, .3, near(GREEN if r.random() < .45 else DEEP, r), 1)
    return L, 2.1, .95
def spikes(r): # an agave, for the strip between the road and the sand
    L = Leaves()
    for i in range(34): u = 1.45 - 1.25 * i / 34; a = i * 2.399; d = np.array([math.cos(a) * math.cos(u), math.sin(a) * math.cos(u), math.sin(u)]); L.blade((0, 0, .05), d, (-math.sin(a), math.cos(a), 0), r.uniform(.75, 1.0), .17, .12, near((.15, .22, .14), r, .12), 4)
    return L, 2.1, 1.15
PIC = {k: np.asarray(Image.open(OUT / f'{k}.webp').convert('RGBA')).astype(np.float32) / 255 for k in ('clothes', 'faces')} if FOLK else {}
def seen(im, u, v): h, w = im.shape[:2]; return im[np.clip((v * h).astype(int), 0, h - 1), np.clip((u * w).astype(int), 0, w - 1)]
def person(name, k, n):
    """One of people.mjs, seen from side k of n: colours as in src/gl/bodies.js, worked out at every corner."""
    q = FOLK[name]; v = np.array(q['v'], np.float32); f = np.array(q['f']); p, z, sh, uv, up = v[:, :3], v[:, 3].astype(int), v[:, 4], v[:, 5:7], v[:, 7]; c = np.array([q['col'].get(str(i), [.5] * 3) for i in range(16)], np.float32)[z]; on = uv.sum(1) > 0; m = np.isin(z, (1, 2, 3, 4, 5, 6, 9, 10)) & on; t = seen(PIC['clothes'], uv[:, 0], uv[:, 1])[:, :3] ** 2 * 1.6; two = np.where((z == 10)[:, None], q['col']['11'], q['col']['5']); c = np.where(m[:, None], c * t[:, :1] + two * t[:, 1:2] + np.array([.72, .71, .67]) * t[:, 2:3], c); c = np.where(((z < 10) & ~m & (z != 0) & (z != 7))[:, None], c * (.25 + 1.5 * sh[:, None]), c)
    face = q['girl'] * 2 + q['dark']; M = np.array([[.799, .455, .293], [.106, .045, .021], [.779, .521, .374], [.166, .055, .027]][face]); l = seen(PIC['faces'], (face + np.clip(uv[:, 0], .002, .998)) / 4, np.clip(uv[:, 1], .002, .998))[:, :3] ** 2; g = np.clip((l.mean(1) / M.mean())[:, None] * .45 + l / M * .55, .12, 1.7); c = np.where(((z == 0) & on)[:, None], c * g * (.4 + .6 * g), c)
    if q['shorts']: c = np.where(((z == 2) & (up < q['shorts']))[:, None], np.array(q['bare']) * (.8 + .3 * sh[:, None]), c)
    if q['pose'] == 'lie': p = np.stack([p[:, 0], .74 - p[:, 2], p[:, 1] + .09], 1)
    a = math.pi - k / n * math.tau; p = np.stack([p[:, 0] * math.cos(a) + p[:, 1] * math.sin(a), -p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a), p[:, 2]], 1); L = Leaves(); L.v = p.tolist(); L.f = f.tolist(); L.corner = c[f].reshape(-1, 3); L.uv = np.stack([uv[:, 0], 1 - (q['cut'] + np.clip(uv[:, 1], .004, .996)) / 10], 1)[f].reshape(-1, 2); L.hair = (z[f] == 7).all(1); return L
SIZE = {'folk': (8, 100, 208, .95, 1.95), 'walk': (8, 112, 208, 1.10, 1.95), 'sit': (6, 136, 140, 1.36, 1.40), 'lie': (4, 208, 84, 2.08, .84)} # sides, size of the picture, metres
GREEN = [('palm_tall', 4, 240, 800, 1), ('palm_royal', 4, 420, 736, 1), ('palm_coco', 4, 500, 600, 1), ('palm_low', 2, 256, 176, 0), ('bush_a', 2, 220, 140, 0), ('bush_b', 2, 220, 140, 0), ('bush_c', 2, 220, 140, 0), ('hedge', 2, 256, 116, 0), ('agave', 2, 176, 96, 0), ('bed_a', 2, 220, 80, 0), ('bed_b', 2, 220, 80, 0)] # name, pictures, size of each; 1 = a tree, 2 = somebody. green.py has made the shapes and taken the pictures: they lie in keep=
SET = ARG('set') or 'coast' # grove: what tools/grove/trees.py has made, listed in <keep>/list.json
PLANTS = [(n, None, *q) for n, *q in (GREEN if SET == 'coast' else json.loads((KEEP / 'list.json').read_text()))]
PLANTS += [(k, None, *SIZE[k.split('_')[0]][:3], 2) for k in sorted(FOLK, key=lambda k: (-SIZE[k.split('_')[0]][2], k))]

def shoot(L, wide, high, w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 48; S.cycles.use_denoising = False; S.cycles.max_bounces = 3; S.render.resolution_x, S.render.resolution_y = w, h; S.render.film_transparent = True; S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_mode = 'RGBA'; S.render.threads_mode = 'FIXED'; S.render.threads = int(next((a[8:] for a in sys.argv if a.startswith('threads=')), 4))
    me = bpy.data.meshes.new('p'); me.from_pydata(L.v, [], L.f); at = me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); cc = getattr(L, 'corner', None); cc = np.repeat(np.array(L.c), 4, 0) if cc is None else cc; at.data.foreach_set('color', np.c_[cc, np.ones(len(cc))].astype(np.float32).ravel()); hair = getattr(L, 'hair', None)
    if hair is not None: me.uv_layers.new(name='u').data.foreach_set('uv', L.uv.astype(np.float32).ravel()); me.shade_smooth()
    me.update(); o = bpy.data.objects.new('p', me); S.collection.objects.link(o); m = bpy.data.materials.new('m'); m.use_nodes = True; me.materials.append(m); t = m.node_tree; end = t.nodes['Material Output'].inputs['Surface']; ends = [(t, end, None)]
    if hair is not None: # strands are pictures on small surfaces: where there is no hair one looks through
        m2 = bpy.data.materials.new('h'); m2.use_nodes = True; me.materials.append(m2); me.polygons.foreach_set('material_index', hair.astype(np.int32)); t2 = m2.node_tree; im = t2.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(OUT / 'hair.webp')); im.image.colorspace_settings.name = 'Non-Color'; cut = t2.nodes.new('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = .34; t2.links.new(im.outputs['Alpha'], cut.inputs[0]); gap = t2.nodes.new('ShaderNodeBsdfTransparent'); pick = t2.nodes.new('ShaderNodeMixShader'); t2.links.new(cut.outputs[0], pick.inputs[0]); t2.links.new(gap.outputs[0], pick.inputs[1]); t2.links.new(pick.outputs[0], t2.nodes['Material Output'].inputs['Surface']); ends.append((t2, pick.inputs[2], im))
    me.update()
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; q = bpy.data.objects.new('c', c); q.location = (0, -40, high / 2); q.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(q); S.camera = q; k = (wide / w) / (high / h); S.render.pixel_aspect_x, S.render.pixel_aspect_y = (k, 1) if k > 1 else (1, 1 / k); c.ortho_scale = max(wide, high)
    wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; f = str(OUT / '_plant')
    def shot(): S.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1].copy()
    for t, end, im in ends:
        va = t.nodes.new('ShaderNodeVertexColor'); va.layer_name = 'c'; em = t.nodes.new('ShaderNodeEmission'); t.links.new(em.outputs[0], end)
        if im: sp = t.nodes.new('ShaderNodeSeparateColor'); gr = t.nodes.new('ShaderNodeMath'); gr.operation = 'MULTIPLY_ADD'; gr.inputs[1].default_value = 1.5; gr.inputs[2].default_value = .35; sc = t.nodes.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; t.links.new(im.outputs['Color'], sp.inputs[0]); t.links.new(sp.outputs[1], gr.inputs[0]); t.links.new(va.outputs[0], sc.inputs[0]); t.links.new(gr.outputs[0], sc.inputs['Scale']); t.links.new(sc.outputs[0], em.inputs[0])
        else: t.links.new(va.outputs[0], em.inputs[0])
    bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 0; own = shot()
    for t, end, im in ends: di = t.nodes.new('ShaderNodeBsdfDiffuse'); di.inputs[0].default_value = (.8, .8, .8, 1); tr = t.nodes.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (.8, .8, .8, 1); mx = t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .3 if hair is None else .3 if im else 0; t.links.new(di.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], end)
    n = wd.node_tree; g = n.nodes.new('ShaderNodeNewGeometry'); x = n.nodes.new('ShaderNodeSeparateXYZ'); r = n.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .1; r.inputs['From Max'].default_value = -.1; r.inputs['To Min'].default_value = .12; r.inputs['To Max'].default_value = 1.; n.links.new(g.outputs['Incoming'], x.inputs[0]); n.links.new(x.outputs['Z'], r.inputs['Value']); n.links.new(r.outputs[0], bg.inputs['Strength']); above = shot()[..., :3].mean(2) / .8
    [n.links.remove(l) for l in list(n.links) if l.to_socket.name == 'Strength']; bg.inputs['Strength'].default_value = .12; s = bpy.data.lights.new('s', 'SUN'); s.energy = 3.0; s.angle = .2; so = bpy.data.objects.new('s', s); so.rotation_euler = (math.pi / 2 - .12, 0, .1); S.collection.objects.link(so); front = shot()[..., :3].mean(2) / .8
    return own, above, front

a = np.zeros((H, W, 4), np.float32); light = np.zeros((H // 2, W // 2 * 3), np.float32); kinds = {}; x = y = row = 0
for name, make, views, w, h, tree in PLANTS:
    if ONLY and name not in ONLY: continue
    k = kinds[name] = {'wide': 0, 'high': 0, 'low': 0, 'tree': tree, 'leaf': 'none', 'at': []}
    for i in range(views):
        hold = KEEP / f'{name}-{i}-{w}x{h}.npz' if KEEP else None
        if hold and hold.exists(): q = np.load(hold); own, above, front, wide, high = q['own'], q['above'], q['front'], float(q['wide']), float(q['high'])
        else:
            if make: L, wide, high = make(random.Random(f'{name}{i}'))
            else: L = person(name, i, views); wide, high = SIZE[name.split('_')[0]][3:]
            own, above, front = shoot(L, wide, high, w, h)
            if hold: np.savez_compressed(hold, own=own, above=above, front=front, wide=wide, high=high)
        if x + w > W: x, y, row = 0, y + row, 0
        al = own[..., 3]; assert y + h <= H, 'the sheet is full'; rgb = own[..., :3] / np.maximum(al, 1e-4)[..., None]; a[y:y + h, x:x + w, :3] = np.clip(rgb / .7, 0, 1) ** (1 / 2.2); a[y:y + h, x:x + w, 3] = al
        for c, v in enumerate((above, front, np.zeros_like(above))): v = np.sqrt(np.clip(v / np.maximum(al, 1e-4), 0, 1)) * (al > .03); light[y // 2:(y + h) // 2, x // 2 + c * W // 2:(x + w) // 2 + c * W // 2] = v.reshape(h // 2, 2, w // 2, 2).max((1, 3))
        k['at'].append([0, x, y, w, h]); k['wide'], k['high'] = wide, high; x += w; row = max(row, h)
    print(name, 'done', flush=True)
H2 = -(-(y + row) // 64) * 64; im = (a[:H2] * 255 + .5).clip(0, 255).astype(np.uint8)
for _ in range(6): # colour runs on into what is clear, so that no dark rim comes from between
    empty = (im[..., 3] < 8) & (im[..., :3].sum(2) == 0); s = np.zeros((*im.shape[:2], 3), np.float32); n = np.zeros(im.shape[:2], np.float32)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): m = np.roll(im, (dy, dx), (0, 1)); ok = (m[..., :3].sum(2) > 0) & empty; s += m[..., :3] * ok[..., None]; n += ok
    got = empty & (n > 0); im[got, :3] = (s[got] / n[got][:, None]).astype(np.uint8)
Image.fromarray(im, 'RGBA').save(OUT / f'{SET}.webp', quality=88, method=6, exact=True, alpha_quality=90); Image.fromarray((light[:H2 // 2] * 255).clip(0, 255).astype(np.uint8)).convert('RGB').save(OUT / f'{SET}-light.webp', quality=80, method=6); (OUT / f'{SET}.bin').write_text(json.dumps({'size': [W, H2], 'kinds': kinds}, separators=(',', ':'))); (OUT / '_plant.exr').unlink(missing_ok=True); print([(f, (OUT / f).stat().st_size // 1024) for f in (f'{SET}.webp', f'{SET}-light.webp', f'{SET}.bin')], H2)
if LOOK: big = lambda v: np.kron(v, np.ones((2, 2)))[..., None] ** 2; c = (im[..., :3] / 255.) ** 2.2 * .7; o = c * (big(light[:H2 // 2, :W // 2]) * .9 + big(light[:H2 // 2, W // 2:W]) * .5) * 2.2; q = im[..., 3:] / 255.; Image.fromarray(((o * q + np.array([.32, .45, .62]) * (1 - q)).clip(0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(LOOK / f'{SET}.jpg', quality=90)
