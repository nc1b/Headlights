"""The walls of the coast city -> assets/facades-flat.webp: 16 pictures of 512 x 512, four in a row, and beside them their masks.      <python with bpy> tools/facades/make.py <folder with surfaces from polyhaven.com> assets [only=deco,brick] [again] [--look folder]
Each is a piece of a front that can be repeated, built from boxes and rendered from straight ahead under a soft white sky, so that every ledge and balcony has its shade. Colour: root of the light that comes back. Mask: 0 = glass, about 150 = has its own colour, 255 = wall that takes the colour of the house. The last picture holds 16 rooms that can be seen behind the windows. again: do not render what has been rendered before (_*.exr).
Surfaces: polyhaven.com (CC0). Sizes and number of windows of each piece stand in src/world/facades.js as well."""
import math, pathlib, random, sys, time
import bpy
import numpy as np
from PIL import Image
SURF, OUT = map(pathlib.Path, sys.argv[1:3]); ONLY = next((a[5:].split(',') for a in sys.argv if a.startswith('only=')), None); LOOK = pathlib.Path(sys.argv[sys.argv.index('--look') + 1]) if '--look' in sys.argv else None; N = 512; TMP = str(OUT / '_')
S = bpy.context.scene

def begin(w, h, samples=96):
    global S, MATS, W, H
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; MATS = {}; W, H = w, h; S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.max_bounces = 4; S.render.resolution_x = S.render.resolution_y = N; S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'; S.render.pixel_aspect_x = 1; S.render.film_transparent = False; S.render.threads_mode = 'FIXED'; S.render.threads = int(next((a[8:] for a in sys.argv if a.startswith('threads=')), 4))
    wd = bpy.data.worlds.new('sky'); S.world = wd; wd.use_nodes = True; t = wd.node_tree; bg = t.nodes['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1); g = t.nodes.new('ShaderNodeNewGeometry'); x = t.nodes.new('ShaderNodeSeparateXYZ'); m = t.nodes.new('ShaderNodeMapRange'); m.inputs['From Min'].default_value = -.5; m.inputs['From Max'].default_value = .9; m.inputs['To Min'].default_value = .42; m.inputs['To Max'].default_value = 1.55; t.links.new(g.outputs['Incoming'], x.inputs[0]); inv = t.nodes.new('ShaderNodeMath'); inv.operation = 'MULTIPLY'; inv.inputs[1].default_value = -1; t.links.new(x.outputs['Z'], inv.inputs[0]); t.links.new(inv.outputs[0], m.inputs['Value']); t.links.new(m.outputs[0], bg.inputs['Strength'])
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = max(w, h); o = bpy.data.objects.new('c', c); o.location = (w / 2, -30, h / 2); o.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(o); S.camera = o; S.render.pixel_aspect_x, S.render.pixel_aspect_y = (w / h, 1) if w > h else (1, h / w)
    if w / h > 1: S.render.pixel_aspect_x = 1; S.render.pixel_aspect_y = 1; S.render.resolution_x = N * 3 // 2; S.render.resolution_y = max(16, round(N * 1.5 * h / w))
    else: S.render.resolution_y = N * 3 // 2; S.render.resolution_x = max(16, round(N * 1.5 * w / h))

def mat(name, col=(.8, .8, .8), tex=None, size=2., mask=.6, rough=.8, much=1., glow=0., metal=0.):
    """A surface: colour, or a photograph that covers so many metres; mask: see above."""
    if name in MATS: return name
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Base Color'].default_value = (*col, 1)
    if tex:
        co = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(SURF / f'{tex}_diff.jpg')); im.projection = 'BOX'; im.projection_blend = .1; nx = max(1, round(W / size)); nz = max(1, round(H / size)); mp.inputs['Scale'].default_value = (nx / W, 1 / size, nz / H); t.links.new(co.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], im.inputs[0]); mx = t.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (*col, 1); gm = t.nodes.new('ShaderNodeMixRGB'); gm.inputs[0].default_value = much; gm.inputs[1].default_value = (.55, .55, .55, 1); t.links.new(im.outputs[0], gm.inputs[2]); t.links.new(gm.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], b.inputs['Base Color'])
        try: dp = t.nodes.new('ShaderNodeTexImage'); dp.image = bpy.data.images.load(str(SURF / f'{tex}_disp.png')); dp.image.colorspace_settings.name = 'Non-Color'; dp.projection = 'BOX'; dp.projection_blend = .1; bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5; bu.inputs['Distance'].default_value = .02; t.links.new(mp.outputs[0], dp.inputs[0]); t.links.new(dp.outputs[0], bu.inputs['Height']); t.links.new(bu.outputs[0], b.inputs['Normal'])
        except RuntimeError: pass
    if glow: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = glow
    MATS[name] = (m, mask); return name

FACE = [(0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (4, 5, 7, 6), (2, 3, 1, 0)]
class Made:
    def __init__(self): self.by = {}
    def box(self, x0, x1, y0, y1, z0, z1, m): v, f = self.by.setdefault(m, ([], [])); n = len(v); v += [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; f += [tuple(n + i for i in q) for q in FACE]; return self
    def quad(self, a, b, c, d, m): v, f = self.by.setdefault(m, ([], [])); n = len(v); v += [a, b, c, d]; f.append((n, n + 1, n + 2, n + 3)); return self
    def drum(self, x, y, z0, z1, r, m, n=16): v, f = self.by.setdefault(m, ([], [])); k = len(v); v += [(x + math.cos(i / n * math.tau) * r, y + math.sin(i / n * math.tau) * r, z) for z in (z0, z1) for i in range(n)]; f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(k + n + i for i in range(n))]; return self
    def rod(self, a, b, r, m, n=6): # a bar between two places
        d = np.subtract(b, a); l = np.linalg.norm(d); d = d / l; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); v, f = self.by.setdefault(m, ([], [])); k = len(v); v += [tuple(np.add(p, u * math.cos(i / n * math.tau) * r + w * math.sin(i / n * math.tau) * r)) for p in (a, b) for i in range(n)]; f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)]; return self
    def put(self, across=(-1, 0, 1), up=(-1, 0, 1)):
        for m, (v, f) in self.by.items():
            me = bpy.data.meshes.new(m); me.from_pydata(v, [], f); me.update(); me.materials.append(MATS[m][0])
            for i in across:
                for k in up: o = bpy.data.objects.new(m, me); o.location = (i * W, 0, k * H); S.collection.objects.link(o)

def shot(f):
    S.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3].copy()
def scaled(a): return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((N, N), Image.LANCZOS)).clip(0, 1)
GAIN = {'grid': 1.5, 'arcade': 1.55, 'service': 1.5, 'office': 1.2} # these walls take the colour of the house, too: so they have to be as light as the others
def finished(name, a, k): # colours and mask are made smaller apart from each other: glass has no colour that could be lost
    a = a * (1 + (GAIN.get(name, 1) - 1) * (k > .9))[..., None]
    return np.dstack([scaled(np.sqrt(np.clip(a[..., c] * .92, 0, 1))) for c in range(3)] + [scaled(np.clip(k, 0, 1))])
def picture(name):
    """Light first, then once more with every surface shining as bright as its mask."""
    t0 = time.time(); a = shot(TMP + name); S.cycles.samples = 24; S.cycles.use_denoising = False; S.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    for l in list(S.world.node_tree.links):
        if l.to_socket.name == 'Strength': S.world.node_tree.links.remove(l)
    for m, k in MATS.values(): t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (k, k, k, 1); t.links.new(e.outputs[0], t.nodes['Material Output'].inputs['Surface'])
    k = shot(TMP + name + '_m')[..., 0]; print(f'{name}: {time.time() - t0:.0f} s', flush=True); return finished(name, a, k)
def kept(f): im = bpy.data.images.load(f); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3].copy()

R = random.Random(4)
def base():
    mat('wall', (.86, .86, .86), 'white_stucco', 2, mask=1, much=.55); mat('smooth', (.88, .88, .88), 'painted_plaster_wall', 3, mask=1, much=.4); mat('white', (.84, .83, .80)); mat('glass', (.022, .030, .034), mask=0, rough=.1); mat('steel', (.32, .33, .34), rough=.4); mat('dark', (.045, .045, .05)); mat('black', (.012, .012, .014)); mat('teal', (.06, .30, .29)); mat('pink', (.72, .26, .30)); mat('wood', (.30, .16, .08)); mat('green', (.05, .13, .05)); mat('terra', (.45, .17, .09)); mat('cream', (.78, .70, .54)); mat('red', (.42, .05, .04)); mat('blue', (.05, .14, .30)); mat('leaf', (.07, .16, .04)); mat('concrete', (.80, .79, .76), 'concrete_wall_006', 3, mask=1, much=.75)
def window(q, x, z, w, h, frame='white', bars=(1, 1), deep=.20, f=.07, blind=None):
    """An opening with a frame, bars and glass, let into the wall by `deep`. The wall itself is built around it by hole()."""
    y = deep; q.box(x, x + w, y, y + .02, z, z + h, 'glass')
    for a, b, c, d in ((x, x + f, z + f, z + h - f), (x + w - f, x + w, z + f, z + h - f), (x, x + w, z, z + f), (x, x + w, z + h - f, z + h)): q.box(a, b, y - .06, y, c, d, frame)
    for i in range(1, bars[0] + 1): u = x + w * i / (bars[0] + 1); q.box(u - f * .35, u + f * .35, y - .045, y, z + f, z + h - f, frame)
    for i in range(1, bars[1] + 1): u = z + h * i / (bars[1] + 1); q.box(x + f, x + w - f, y - .040, y, u - f * .3, u + f * .3, frame)
def hole(q, wall, holes, thick=.45, x0=0, x1=None, z0=0, z1=None):
    """A wall with rectangular openings: cut into strips."""
    x1 = W if x1 is None else x1; z1 = H if z1 is None else z1; xs = sorted({x0, x1, *[a for h in holes for a in (h[0], h[0] + h[2])]}); zs = sorted({z0, z1, *[a for h in holes for a in (h[1], h[1] + h[3])]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if not any(h[0] <= a + 1e-6 and b <= h[0] + h[2] + 1e-6 and h[1] <= c + 1e-6 and d <= h[1] + h[3] + 1e-6 for h in holes): q.box(a, b, 0, thick, c, d, wall)
def rail(q, x0, x1, y, z, h=1.05, bars='steel', gap=.12, top='steel'):
    q.box(x0, x1, y - .025, y + .025, z + h - .05, z + h, top); q.box(x0, x1, y - .015, y + .015, z + .08, z + .11, bars); n = max(1, round((x1 - x0) / gap))
    for i in range(n): u = x0 + (i + .5) * (x1 - x0) / n; q.box(u - .009, u + .009, y - .009, y + .009, z + .08, z + h, bars)
def plant(q, x, y, z, r=.28, pot='terra'):
    q.drum(x, y, z, z + r * 1.1, r * .62, pot, 12)
    for i in range(26): a = R.random() * math.tau; b = R.uniform(.3, 1.2); l = r * R.uniform(1.1, 2.2); p = np.array([x, y, z + r]); e = p + np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]) * l; s = np.array([-math.sin(a), math.cos(a), 0]) * r * .16; m = (p + e) / 2 + (0, 0, r * .2); q.quad(tuple(p), tuple(m - s), tuple(e), tuple(m + s), 'leaf')

def deco():
    begin(6, 3.3); base(); q = Made(); w = [(.75, .95, 1.7, 1.45), (3.55, .95, 1.7, 1.45)]; hole(q, 'smooth', w); [window(q, *a, bars=(2, 2)) for a in w]
    q.box(.35, 5.65, -.52, 0, 2.55, 2.68, 'smooth'); q.box(.35, 5.65, -.54, -.50, 2.57, 2.66, 'white'); q.box(.75, 5.25, -.10, 0, .86, .93, 'white')
    for z in (.22, .36, .50): q.box(0, 6, -.035, 0, z, z + .06, 'white')
    q.box(2.92, 3.08, -.16, 0, 0, 3.3, 'smooth'); q.put()
def fins():
    begin(6, 3.3); base(); q = Made(); w = [(.45, .75, 1.35, 1.75), (4.2, .75, 1.35, 1.75), (2.36, .3, .32, 2.7), (3.32, .3, .32, 2.7)]; hole(q, 'smooth', w); [window(q, *a, bars=(1, 3)) for a in w[:2]]; [window(q, *a, bars=(0, 8), f=.05) for a in w[2:]]
    for x in (2.1, 2.84, 3.0, 3.16, 3.74): q.box(x, x + .15, -.34, 0, 0, 3.3, 'smooth')
    for x in (.3, 4.05): q.box(x, x + 1.65, -.30, 0, 2.62, 2.72, 'white'); q.box(x + .05, x + 1.6, -.12, 0, .66, .74, 'white')
    q.box(0, 2.1, -.03, 0, .15, .24, 'teal').box(3.89, 6, -.03, 0, .15, .24, 'teal'); q.put()
def casa():
    begin(5, 3.4); base(); mat('rough', (.88, .87, .84), 'white_stucco', 1.7, mask=1, much=.95); q = Made(); x, w, z, h = 1.85, 1.3, .12, 1.9; r = w / 2; hole(q, 'rough', [(x, z, w, h + r)]); n = 14 # an arch: what is left of the opening is filled beside the half circle
    for i in range(n): a, b = math.pi * i / n, math.pi * (i + 1) / n; xa, za, xb, zb = x + r - math.cos(a) * r, z + h + math.sin(a) * r, x + r - math.cos(b) * r, z + h + math.sin(b) * r; t = z + h + r; q.quad((xa, 0, za), (xb, 0, zb), (xb, 0, t), (xa, 0, t), 'rough'); q.quad((xa, 0, za), (xa, .3, za), (xb, .3, zb), (xb, 0, zb), 'rough'); k = 1.12; xc, zc, xd, zd = x + r - math.cos(a) * r * k, z + h + math.sin(a) * r * k, x + r - math.cos(b) * r * k, z + h + math.sin(b) * r * k; q.quad((xa, -.04, za), (xb, -.04, zb), (xd, -.04, zd), (xc, -.04, zc), 'cream'); q.quad((xa, -.04, za), (xa, 0, za), (xb, 0, zb), (xb, -.04, zb), 'cream')
    window(q, x, z, w, h + r, 'wood', (1, 3), .28, .09)
    for s in (x - .62, x + w + .02): q.box(s, s + .6, -.07, 0, z, z + h, 'teal'); [q.box(s + .06, s + .54, -.085, -.07, z + .1 + i * .13, z + .17 + i * .13, 'teal') for i in range(14)]
    q.box(1.1, 3.9, -.95, 0, -.02, .12, 'cream'); [q.box(u, u + .14, -.7, 0, -.3, -.02, 'cream') for u in (1.3, 3.55)]; rail(q, 1.12, 3.88, -.92, .12, .95, 'black', .13, 'black'); [q.box(u - .01, u + .01, -.92, 0, 1.03, 1.07, 'black') for u in (1.13, 3.87)]; plant(q, 1.4, -.6, .12, .24); plant(q, 3.6, -.62, .12, .20); q.box(.4, .62, -.18, 0, 1.6, 1.95, 'black'); q.put()
def condo():
    begin(6, 3.1); base(); q = Made(); q.box(0, 6, -1.6, .3, 0, .22, 'smooth').box(0, 6, -1.63, -1.6, 0, .22, 'white').box(-.1, .1, -1.6, 0, .22, 3.1, 'smooth'); w = [(.5, .24, 2.35, 2.45), (3.1, .24, 2.35, 2.45)]; hole(q, 'smooth', w, z0=.22); [window(q, *a, bars=(1, 0), deep=.12) for a in w]; mat('pane', (.42, .54, .55), mask=.45, rough=.1)
    for i in range(4): x = .12 + i * 1.47; q.box(x + .03, x + 1.44, -1.56, -1.54, .30, 1.18, 'pane'); q.box(x - .015, x + .015, -1.58, -1.52, .22, 1.22, 'steel')
    q.box(.1, 6, -1.6, -1.5, 1.2, 1.25, 'steel'); plant(q, .55, -1.1, .22, .34, 'white'); plant(q, 5.55, -1.2, .22, .28); q.box(2.2, 2.8, -1.15, -.55, .55, .60, 'white').box(2.2, 2.8, -.58, -.53, .60, 1.05, 'white').box(3.25, 3.85, -1.2, -.7, .62, .66, 'wood'); [q.box(u, u + .04, -1.1, -1.06, .22, .55, 'white') for u in (2.24, 2.72)]; q.put()
def curtain():
    begin(6, 3.7); base(); mat('pan', (.10, .17, .20), mask=.22, rough=.2); q = Made(); q.box(0, 6, 0, .02, .95, 3.7, 'glass').box(0, 6, 0, .02, 0, .95, 'pan')
    for i in range(4): x = i * 1.5; q.box(x - .035, x + .035, -.16, 0, 0, 3.7, 'steel')
    for z in (0, .95, 2.95): q.box(0, 6, -.06, 0, z - .03, z + .03, 'steel')
    q.put()
def grid():
    begin(6, 3.4); base(); q = Made(); w = [(i * 2 + .28, .55, 1.44, 2.3) for i in range(3)]; hole(q, 'concrete', w, .7); [window(q, *a, 'dark', (1, 1), .55, .06) for a in w]; [q.box(i * 2 - .16, i * 2 + .16, -.24, 0, 0, 3.4, 'concrete') for i in range(4)]; q.box(0, 6, -.12, 0, 3.05, 3.4, 'concrete').box(4.35, 5.05, .2, .5, .55, .95, 'steel'); q.put()
def brick():
    begin(5, 3.3); base(); mat('brick', (1.05, 1.0, .98), 'brick_wall_04', 1.7, mask=1); mat('stone', (.62, .58, .50)); q = Made(); w = [(.75, .85, 1.05, 1.8), (3.2, .85, 1.05, 1.8)]; hole(q, 'brick', w); [window(q, *a, 'white', (1, 1), .22) for a in w]
    for a in w: q.box(a[0] - .15, a[0] + a[2] + .15, -.14, 0, .72, .85, 'stone').box(a[0] - .12, a[0] + a[2] + .12, -.05, 0, 2.65, 2.9, 'stone')
    q.box(3.3, 4.15, -.38, .2, .9, 1.36, 'steel').box(3.36, 4.09, -.39, -.37, .97, 1.29, 'dark').box(0, 5, -.05, 0, .05, .17, 'stone').box(2.42, 2.5, -.1, 0, 0, 3.3, 'dark'); q.put()
def motel():
    begin(4.5, 2.95); base(); q = Made(); q.box(0, 4.5, -1.45, .2, 0, .16, 'smooth').box(0, 4.5, -1.48, -1.45, .02, .14, 'pink'); w = [(.5, .16, .95, 2.1), (1.95, .85, 1.95, 1.35)]; hole(q, 'smooth', w, z0=.16); q.box(.5, 1.45, .1, .14, .16, 2.26, 'teal').box(1.3, 1.36, .02, .1, 1.1, 1.2, 'steel'); window(q, *w[1], bars=(1, 0), deep=.12); mat('drape', (.62, .52, .36), mask=.5); q.box(2.0, 2.45, .13, .14, .9, 2.15, 'drape'); rail(q, 0, 4.5, -1.4, .16, 1.0, 'white', .14, 'white'); q.box(-.06, .06, -1.45, -1.33, 0, 2.95, 'white').box(1.62, 1.76, -.12, 0, 1.75, 2.0, 'cream').box(2.0, 3.9, -.5, -.05, .35, .42, 'white'); q.put()

def ground(): begin(12, 4.2); base(); mat('tile', (.62, .62, .60), 'square_concrete_pavers', 1.2, much=.7); q = Made(); q.box(0, 12, -6, 0, -.05, 0, 'tile'); return q
def shops():
    q = ground(); w = [(.55, .5, 3.4, 2.45), (4.1, .05, 1.15, 2.9), (6.75, .05, 1.15, 2.9), (8.05, .5, 3.4, 2.45)]; hole(q, 'wall', w); window(q, *w[0], 'dark', (1, 0), .1); window(q, *w[3], 'dark', (1, 0), .1); window(q, *w[1], 'wood', (0, 1), .6, .11); window(q, *w[2], 'dark', (0, 1), .6, .1)
    for x in (0, 5.85): q.box(x - .15, x + .35, -.10, 0, 0, 4.2, 'wall')
    for x, m in ((.45, 'teal'), (6.6, 'red')): q.box(x, x + 5, -.16, 0, 3.12, 3.85, m); q.box(x - .06, x + 5.06, -.24, 0, 3.85, 3.95, 'white')
    q.box(.55, 3.95, -.06, 0, .05, .48, 'teal').box(8.05, 11.45, -.06, 0, .05, .48, 'red').box(0, 12, -.2, 0, 4.05, 4.2, 'wall'); plant(q, 5.55, -.4, 0, .3, 'dark'); [q.box(u, u + .16, -.42, -.24, 3.98, 4.04, 'black') for u in (1.4, 3, 7.6, 9.3)]; q.put((-1, 0, 1), (0,))
def cafe():
    q = ground(); w = [(.4, .05, 5.0, 2.85), (6.6, .05, 5.0, 2.85)]; hole(q, 'wall', w)
    for a in w: window(q, *a, 'black', (5, 1), .14, .06)
    q.box(.2, 11.8, -.14, 0, 3.1, 3.75, 'cream').box(.1, 11.9, -.22, 0, 3.75, 3.86, 'white').box(5.5, 6.5, -.08, 0, 0, 3.1, 'smooth')
    for x in (1.3, 3.7, 7.6, 10): q.drum(x, -1.2, .70, .74, .36, 'white', 18); q.drum(x, -1.2, 0, .7, .035, 'steel', 8); [q.box(x + s * .62 - .2, x + s * .62 + .2, -1.4, -1.0, .43, .47, 'teal').box(x + s * .8 - .02, x + s * .8 + .02, -1.4, -1.0, .47, .88, 'teal') for s in (-1, 1)]
    q.box(5.75, 6.25, -.5, -.44, .1, 1.05, 'black'); [plant(q, x, -.35, 0, .32, 'white') for x in (.25, 5.35, 6.7, 11.75)]; q.put((-1, 0, 1), (0,))
def lobby():
    q = ground(); w = [(.8, .7, 2.6, 2.2), (8.6, .7, 2.6, 2.2), (4.7, .22, 2.6, 2.75)]; hole(q, 'smooth', w); [window(q, *a, 'white', (2, 2), .18) for a in w[:2]]; window(q, *w[2], 'steel', (1, 0), .5, .1)
    for i, m in enumerate(('white', 'white')): q.box(3.7 - i * .3, 8.3 + i * .3, -1.0 - i * .35, 0, 0, .22 - i * .11, m)
    q.box(3.4, 8.6, -1.9, 0, 3.25, 3.52, 'smooth').box(3.38, 8.62, -1.94, -1.9, 3.30, 3.47, 'pink').box(3.35, 8.65, -1.92, 0, 3.52, 3.58, 'white'); [q.drum(x, -1.6, .11, 3.25, .13, 'white') for x in (3.8, 8.2)]
    for z in (.18, .34, .50): q.box(0, 3.7, -.05, 0, z, z + .07, 'teal').box(8.3, 12, -.05, 0, z, z + .07, 'teal')
    q.box(0, 12, -.42, 0, 3.72, 3.84, 'smooth').box(0, 12, -.45, -.42, 3.74, 3.82, 'white'); [plant(q, x, -.6, 0, .42, 'white') for x in (3.3, 8.7)]; plant(q, .4, -.35, 0, .3); plant(q, 11.6, -.35, 0, .3); q.put((-1, 0, 1), (0,))
def arcade():
    q = ground(); r, xs = 1.45, (.55, 4.55, 8.55); top = 3.75; hole(q, 'concrete', [(x, 0, 2.9, top) for x in xs], .5); n = 16
    for x in xs:
        for i in range(n): a, b = math.pi * i / n, math.pi * (i + 1) / n; xa, za, xb, zb = x + r - math.cos(a) * r, 2.25 + math.sin(a) * r, x + r - math.cos(b) * r, 2.25 + math.sin(b) * r; q.quad((xa, 0, za), (xb, 0, zb), (xb, 0, top), (xa, 0, top), 'concrete'); q.quad((xa, 0, za), (xa, .5, za), (xb, .5, zb), (xb, 0, zb), 'concrete')
        q.box(x + .3, x + 2.6, 2.4, 2.42, .5, 2.7, 'glass').box(x + .2, x + 2.7, 2.36, 2.4, 2.7, 2.85, 'wood').box(x + 1.4, x + 1.5, 2.36, 2.4, .5, 2.7, 'wood').box(x + 1.35, x + 1.55, .9, 1.1, 2.9, 3.2, 'cream')
    q.box(0, 12, 2.42, 2.6, 0, 4.2, 'smooth').box(0, 12, .5, 2.42, 3.8, 4.2, 'smooth').box(0, 12, .3, 2.42, -.05, 0, 'tile').box(0, 12, -.14, 0, 3.92, 4.2, 'concrete'); [q.box(x + 2.9 + .3, x + 2.9 + .8, -.10, 0, 2.15, 2.32, 'concrete') for x in xs]; q.put((-1, 0, 1), (0,))
def service():
    q = ground(); w = [(.6, 0, 3.9, 3.1), (5.4, 0, 1.0, 2.15), (7.6, 1.5, 3.4, 1.2)]; hole(q, 'concrete', w); [q.box(.6, 4.5, .14, .18, .03 + i * .11, .12 + i * .11, 'steel') for i in range(28)]; q.box(5.4, 6.4, .1, .14, 0, 2.15, 'blue').box(6.22, 6.28, .03, .1, 1.0, 1.12, 'steel'); window(q, *w[2], 'steel', (5, 1), .15, .05); q.box(.4, 4.7, -.12, 0, 3.1, 3.3, 'dark').box(6.75, 6.87, -.14, -.02, 0, 4.2, 'steel').box(11.3, 11.75, -.3, 0, 1.0, 1.9, 'steel').box(0, 12, -.06, 0, 0, .35, 'dark'); [q.box(9.0 + i * .75, 9.65 + i * .75, -.012, 0, .45, 1.3, m) for i, m in enumerate(('cream', 'pink', 'blue'))]
    for i in range(16): x = R.uniform(7.2, 8.8); z = R.uniform(.5, 1.3); q.quad((x, -.008, z), (x + R.uniform(.1, .5), -.008, z + R.uniform(-.2, .3)), (x + R.uniform(.1, .5), -.008, z + R.uniform(.1, .5)), (x - .05, -.008, z + R.uniform(.05, .3)), R.choice(('teal', 'pink', 'black', 'cream', 'blue')))
    q.put((-1, 0, 1), (0,))
def office():
    q = ground(); mat('slab', (.52, .47, .40), 'patio_tiles', 2, mask=1, much=.55); w = [(.5, .1, 5.0, 3.6), (6.5, .1, 5.0, 3.6)]; hole(q, 'slab', w)
    for a in w: window(q, *a, 'steel', (3, 1), .3, .07)
    q.box(8.3, 9.7, -1.4, 0, 2.5, 2.62, 'steel').box(0, 12, -.1, 0, 3.95, 4.2, 'slab'); [q.box(x - .35, x + .35, -.7, -.15, 0, .5, 'dark') for x in (.3, 6, 11.7)]; [plant(q, x, -.42, .3, .34, 'dark') for x in (.3, 6, 11.7)]; q.put((-1, 0, 1), (0,))
def plain(): begin(6, 6); base(); q = Made(); hole(q, 'smooth', []); q.put() # nothing but plaster: gables, towers, parapets
PIECES = [('deco', deco), ('fins', fins), ('casa', casa), ('condo', condo), ('curtain', curtain), ('grid', grid), ('brick', brick), ('motel', motel), ('shops', shops), ('cafe', cafe), ('lobby', lobby), ('arcade', arcade), ('service', service), ('office', office), ('plain', plain)]

def rooms():
    """Sixteen views into lit rooms: eight homes, four offices, four shops."""
    sheet = np.zeros((N, N, 3), np.float32); n = N // 4
    for k in range(16):
        r = random.Random(100 + k); begin(4, 2.8, 48); S.render.resolution_x = S.render.resolution_y = n; S.render.pixel_aspect_x = S.render.pixel_aspect_y = 1; S.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.
        for l in list(S.world.node_tree.links):
            if l.to_socket.name == 'Strength': S.world.node_tree.links.remove(l)
        S.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .05; c = S.camera; c.data.type = 'PERSP'; c.data.sensor_width = 36; c.data.lens = 36; c.location = (2, -3.9, 1.45); pick = lambda *a: r.choice(a); wall = pick((.62, .50, .36), (.40, .52, .52), (.66, .60, .52), (.58, .36, .30), (.45, .48, .60), (.68, .66, .60)); mat('w', wall); mat('f', pick((.30, .17, .09), (.45, .36, .26), (.20, .20, .22))); mat('c', (.75, .74, .70)); mat('a', pick((.10, .22, .30), (.45, .12, .10), (.16, .28, .16), (.50, .40, .20))); mat('b', pick((.50, .42, .30), (.16, .14, .13), (.60, .56, .50))); mat('drape', pick((.70, .62, .50), (.55, .20, .16), (.24, .38, .42), (.75, .72, .68))); mat('dark', (.03, .03, .035)); lamp = (1., .74, .46) if k < 8 else (.95, .97, 1.) if k < 12 else (1., .88, .72); mat('lamp', lamp, glow=16 if k < 8 else 11)
        q = Made(); q.box(0, 4, 4, 4.1, 0, 2.8, 'w').box(-.1, 0, 0, 4, 0, 2.8, 'w').box(4, 4.1, 0, 4, 0, 2.8, 'w').box(0, 4, 0, 4, -.1, 0, 'f').box(0, 4, 0, 4, 2.8, 2.9, 'c')
        if k < 8:
            q.box(.6, 2.9, 2.6, 3.5, .1, .5, 'a').box(.6, 2.9, 3.4, 3.65, .5, 1.0, 'a'); q.box(r.uniform(.6, 1.2), r.uniform(1.8, 2.6), 3.96, 3.99, 1.4, 2.1, pick('b', 'dark', 'a')); x = pick(.35, 3.5); q.drum(x, 3.3, 0, 1.45, .03, 'dark', 8); q.drum(x, 3.3, 1.45, 1.8, .2, 'lamp'); q.box(3.1, 3.9, 3.55, 3.95, 0, r.uniform(1.2, 2.2), 'b'); q.drum(2, 2, 2.35, 2.5, .28, 'lamp')
            w = r.uniform(.25, .9); [q.box(a, b, .06 + .05 * i % .1, .12, .0, 2.75, 'drape') for i, (a, b) in enumerate([(j * .09, j * .09 + .07) for j in range(int(w / .09))] + [(4 - j * .09 - .07, 4 - j * .09) for j in range(int(w / .09))])]
            if k in (2, 5): [q.box(0, 4, .05, .07, 2.75 - i * .07 - .045, 2.75 - i * .07, 'c') for i in range(r.randint(14, 30))]
            if k in (1, 6): x = r.uniform(1.2, 2.8); q.drum(x, 1.6, .75, 1.45, .2, 'dark'); q.drum(x, 1.6, 0, .75, .15, 'b'); q.drum(x, 1.6, 1.5, 1.74, .10, 'f')
        elif k < 12: [q.box(x, x + 1.3, 1.6 + j * 1.3, 2.2 + j * 1.3, .7, .74, 'c').box(x + .4, x + .9, 1.9 + j * 1.3, 1.94 + j * 1.3, .8, 1.15, 'dark').box(x + .4, x + .85, 1.2 + j * 1.3, 1.5 + j * 1.3, .45, 1.0, 'a') for j in range(2) for x in (.3, 2.3)]; [q.box(.7 + i * 1.6, 1.7 + i * 1.6, 1 + j * 1.4, 1.25 + j * 1.4, 2.76, 2.79, 'lamp') for i in range(2) for j in range(2)]
        else:
            for z in (.35, .9, 1.45, 2.0): q.box(.1, 3.9, 3.5, 3.9, z, z + .04, 'c'); [q.box(x, x + r.uniform(.12, .3), 3.55, 3.8, z + .04, z + r.uniform(.16, .45), pick('a', 'b', 'drape', 'dark', 'w')) for x in np.arange(.15, 3.6, .33)]
            for x in (.8, 2, 3.2): q.box(x - .3, x + .3, .9, 1.4, 0, .5, 'c'); (q.drum(x, 1.15, .5, 1.25, .17, 'a'), q.drum(x, 1.15, 1.3, 1.55, .09, 'c')) if r.random() < .6 else q.box(x - .2, x + .2, 1, 1.3, .5, r.uniform(.7, 1.1), 'b')
            [q.box(.4 + i * 1.2, 1.2 + i * 1.2, 1.2, 1.4, 2.76, 2.79, 'lamp') for i in range(3)]
        q.put((0,), (0,)); a = shot(TMP + 'room'); a = a / (a + .55) * 1.35; sheet[k // 4 * n:k // 4 * n + n, k % 4 * n:k % 4 * n + n] = a[:n, :n]
    print('rooms', flush=True); return np.dstack([np.sqrt(np.clip(sheet, 0, 1)), np.full((N, N), .6)])

F = OUT / 'facades-flat.webp'; sheet = np.zeros((N * 4, N * 4, 4), np.float32) + .5
if ONLY and F.exists(): a = np.asarray(Image.open(F)).astype(np.float32) / 255; sheet[..., :3] = a[:, :N * 4]; sheet[..., 3] = a[:, N * 4:, 0]
for i, (name, f) in enumerate([*PIECES, ('rooms', rooms)]):
    if ONLY and name not in ONLY: continue
    if f is rooms: a = rooms()
    elif 'again' in sys.argv and pathlib.Path(TMP + name + '_m.exr').exists(): a = finished(name, kept(TMP + name + '.exr'), kept(TMP + name + '_m.exr')[..., 0])
    else: f(); a = picture(name)
    sheet[i // 4 * N:i // 4 * N + N, i % 4 * N:i % 4 * N + N] = a
q = (sheet.clip(0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(np.concatenate([q[..., :3], np.repeat(q[..., 3:], 3, 2)], 1)).save(F, quality=86, method=6); print(F, F.stat().st_size // 1024, 'kB')
if LOOK: Image.fromarray(np.where(q[..., 3:] > 215, q[..., :3] * np.array([1., .93, .88]), q[..., :3]).clip(0, 255).astype(np.uint8)).save(LOOK / 'facades.jpg', quality=90)
