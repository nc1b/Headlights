"""The walls of the coast city -> <out>/<name>.color.png, .mask.png, .relief.png, 1024 x 1024 each; tools/facades/pack.py makes assets/walls.bin of them.      <python with bpy> tools/facades/make.py <folder with scans> <out> [only=deco,brick] [threads=3] [samples=96]
Each picture is a piece of a front that can be repeated: built from shapes, covered with scanned surfaces, furnished with scanned things, and rendered from straight ahead under a soft white sky, so that every ledge has its shade and every corner its dirt. Sunlight is left out: the game puts it in, with the help of the relief.
Colour: root of the light that comes back. Mask: 0 = glass, about 85 = curtain (a lit room shines through it), about 150 = has its own colour, 255 = wall that takes the colour of the house. Relief: how far it stands out of the wall, (metres + 1) / 3.
Scans: polyhaven.com and ambientcg.com (CC0), as CREDITS.md lists them. Sizes of the pieces stand in src/world/coast.js as well."""
import math, os, pathlib, random, sys, time
import bpy
import numpy as np
from PIL import Image
from mathutils import Matrix, Vector
LIB, OUT = map(pathlib.Path, sys.argv[1:3]); ARG = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a); ONLY = ARG.get('only', '').split(',') if ARG.get('only') else None; N = 1024; SPP = int(ARG.get('samples', 96)); S = None; R = random.Random(4)

def begin(w, h, seed=1, sky=1.0):
    global S, MATS, W, H, MODELS, R
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; MATS = {}; MODELS = {}; W, H = w, h; R = random.Random(seed); S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = SPP; S.cycles.use_adaptive_sampling = True; S.cycles.adaptive_threshold = .02; S.cycles.use_denoising = True; S.cycles.max_bounces = 5; S.cycles.transparent_max_bounces = 16; S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'; S.render.threads_mode = 'FIXED'; S.render.threads = int(ARG.get('threads', 4))
    wd = bpy.data.worlds.new('sky'); S.world = wd; wd.use_nodes = True; t = wd.node_tree; bg = t.nodes['Background']; bg.inputs['Color'].default_value = (.93, .97, 1.05, 1); g = t.nodes.new('ShaderNodeNewGeometry'); x = t.nodes.new('ShaderNodeSeparateXYZ'); m = t.nodes.new('ShaderNodeMapRange'); inv = t.nodes.new('ShaderNodeMath'); inv.operation = 'MULTIPLY'; inv.inputs[1].default_value = -1
    for k, v in (('From Min', -.4), ('From Max', .9), ('To Min', .30 * sky), ('To Max', 1.62 * sky)): m.inputs[k].default_value = v
    t.links.new(g.outputs['Incoming'], x.inputs[0]); t.links.new(x.outputs['Z'], inv.inputs[0]); t.links.new(inv.outputs[0], m.inputs['Value']); t.links.new(m.outputs[0], bg.inputs['Strength'])
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; o = bpy.data.objects.new('c', c); o.location = (w / 2, -30, h / 2); o.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(o); S.camera = o; c.ortho_scale = max(w, h); px = 1280; S.render.resolution_x = px if w >= h else round(px * w / h / 2) * 2; S.render.resolution_y = px if h > w else round(px * h / w / 2) * 2

# ---- surfaces
def picture(path, plain=False): im = bpy.data.images.load(str(path), check_existing=True); im.colorspace_settings.name = 'Non-Color' if plain else 'sRGB'; return im
def files(tex):
    d = LIB / 'ph' / tex
    if d.exists(): f = lambda n: next((d / f'{n}.{x}' for x in ('jpg', 'png') if (d / f'{n}.{x}').exists()), None); return f('diff'), f('disp'), f('rough')
    d = LIB / 'acg' / tex; f = lambda n: next(iter(sorted(d.glob(f'*_{n}.jpg'))), None); return f('Color'), f('Displacement'), f('Roughness')
MEAN = {}
def mean(path):
    if path not in MEAN: MEAN[path] = (np.asarray(Image.open(path).convert('RGB').resize((64, 64), Image.BOX)).astype(np.float32) / 255) ** 2.2; MEAN[path] = MEAN[path].reshape(-1, 3).mean(0)
    return MEAN[path]
def mat(name, col=(.8, .8, .8), tex=None, size=2., mask=.6, rough=.75, much=1., bump=.5, dirt=.6, glow=0., metal=0., grey=False, sat=1., turn=False):
    """A surface. tex: a scan that covers so many metres, brought to the mean colour `col`; much: how much of its contrast is kept, sat: how much of its own colour; dirt: how much gathers in corners; mask: see above."""
    if name in MATS: return name
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; new, link = t.nodes.new, t.links.new; co = new('ShaderNodeTexCoord'); c = None
    def val(op, a, b_, clamp=False): n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp; [link(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v) for i, v in enumerate((a, b_))]; return n.outputs[0]
    def mix(kind, f, a, b_): n = new('ShaderNodeMixRGB'); n.blend_type = kind; [link(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v if i == 0 else (*v, 1)) for i, v in enumerate((f, a, b_))]; return n.outputs[0]
    normal = None
    if tex:
        diff, disp, _ = files(tex); mp = new('ShaderNodeMapping'); nx = max(1, round(W / size)); nz = max(1, round(H / size)); mp.inputs['Scale'].default_value = (nx / W, 1 / size, nz / H); mp.inputs['Rotation'].default_value = (0, math.pi / 2 if turn else 0, 0); mp.inputs['Location'].default_value = (R.random(), R.random(), R.random()); link(co.outputs['Object'], mp.inputs[0]); im = new('ShaderNodeTexImage'); im.image = picture(diff); im.projection = 'BOX'; im.projection_blend = .15; link(mp.outputs[0], im.inputs[0]); q = mean(diff); hs = new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0 if grey else sat; link(im.outputs[0], hs.inputs['Color']); g = q.mean(); base = [g] * 3 if grey else [g + (v - g) * sat for v in q]; c = mix('MIX', much, base, hs.outputs[0]); c = mix('MULTIPLY', 1, c, [k / max(v, .004) for k, v in zip(col, base)])
        if disp and bump: dp = new('ShaderNodeTexImage'); dp.image = picture(disp, True); dp.projection = 'BOX'; dp.projection_blend = .15; link(mp.outputs[0], dp.inputs[0]); bu = new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .02 * size; link(dp.outputs[0], bu.inputs['Height']); normal = bu.outputs[0]
    if c: link(c, b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*col, 1)
    if normal: link(normal, b.inputs['Normal'])
    if glow: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = glow
    MATS[name] = (m, mask); m['dirt'] = dirt; return name
def decal(x, z, w, h, tex, strength=.8, col=(.10, .085, .07), y=-.004, mask=None, own=False):
    """A stain or a painting in front of the wall. Stains leave the mask as it is."""
    n = f'{tex}{x:.2f}{z:.2f}'; m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; new, link = t.nodes.new, t.links.new; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .9; d = LIB / 'acg' / tex; op = new('ShaderNodeTexImage'); op.image = picture(next(iter(d.glob('*_Opacity.jpg'))), True); k = new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = strength; link(op.outputs[0], k.inputs[0]); link(k.outputs[0], b.inputs['Alpha'])
    if own: im = new('ShaderNodeTexImage'); im.image = picture(next(iter(d.glob('*_Color.jpg')))); link(im.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*col, 1)
    me = bpy.data.meshes.new(n); u0, v0, u1, v1 = own if isinstance(own, tuple) else (0, 0, 1, 1); me.from_pydata([(x, y, z), (x + w, y, z), (x + w, y, z + h), (x, y, z + h)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))]; me.materials.append(m); MATS[n] = (m, mask); o = []
    for i in (-1, 0, 1): q = bpy.data.objects.new(n, me); q.location = (i * W, 0, 0); S.collection.objects.link(q); q['stain'] = mask is None; o.append(q)
def scan(name, x, y, z, turn=0., size=1., parts=None, mask=.6, zero=True, dull=1.):
    """A scanned thing. turn: in degrees, seen from above; parts: only pieces whose name has one of these in it."""
    key = (name, parts)
    if name not in MODELS:
        had = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(LIB / 'ph' / name / f'{name}.gltf')); new = [o for o in bpy.data.objects if o not in had]; bpy.context.view_layer.update(); MODELS[name] = [(o.name, o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH']
        for _, d, _ in MODELS[name]:
            for m in d.materials: MATS.setdefault(m.name, (m, mask))
        for o in new: [c.objects.unlink(o) for c in list(o.users_collection)]
    if key not in MODELS:
        at = [(d, M) for n, d, M in MODELS[name] if not parts or any(p(n) if callable(p) else n == p for p in (parts if isinstance(parts, tuple) else (parts,)))]; b = [M @ Vector(c) for d, M in at for c in _box(d)]; MODELS[key] = (at, Vector([min(c[k] for c in b) for k in range(3)]), Vector([max(c[k] for c in b) for k in range(3)]))
    at, lo, hi = MODELS[key]; mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)) if zero else Vector((0, 0, 0)); T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Scale(size, 4) @ Matrix.Translation(-mid)
    for i in (-1, 0, 1):
        for d, M in at: o = bpy.data.objects.new(name, d); o.matrix_world = Matrix.Translation((i * W, 0, 0)) @ T @ M; S.collection.objects.link(o)
def _box(d): v = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get('co', v); v = v.reshape(-1, 3); a, b = v.min(0), v.max(0); return [(x, y, z) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]

# ---- shapes
FACE = [(0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (4, 5, 7, 6), (2, 3, 1, 0)]
class Made:
    def __init__(self): self.by = {}
    def box(self, x0, x1, y0, y1, z0, z1, m): v, f = self.by.setdefault(m, ([], [])); n = len(v); v += [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; f += [tuple(n + i for i in q) for q in FACE]; return self
    def quad(self, a, b, c, d, m): v, f = self.by.setdefault(m, ([], [])); n = len(v); v += [a, b, c, d]; f.append((n, n + 1, n + 2, n + 3)); return self
    def drum(self, x, y, z0, z1, r, m, n=20, r1=None): v, f = self.by.setdefault(m, ([], [])); k = len(v); v += [(x + math.cos(i / n * math.tau) * q, y + math.sin(i / n * math.tau) * q, z) for z, q in ((z0, r), (z1, r if r1 is None else r1)) for i in range(n)]; f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)] + [tuple(k + n + i for i in range(n))]; return self
    def rod(self, a, b, r, m, n=8): # a bar between two places
        d = np.subtract(b, a); l = np.linalg.norm(d); d = d / l; u = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); v, f = self.by.setdefault(m, ([], [])); k = len(v); v += [tuple(np.add(p, u * math.cos(i / n * math.tau) * r + w * math.sin(i / n * math.tau) * r)) for p in (a, b) for i in range(n)]; f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)]; return self
    def line(self, ps, r, m, n=6): [self.rod(a, b, r, m, n) for a, b in zip(ps, ps[1:])]; return self
    def put(self, across=(-1, 0, 1), up=(0,)):
        for m, (v, f) in self.by.items():
            me = bpy.data.meshes.new(m); me.from_pydata(v, [], f); me.update(); me.materials.append(MATS[m][0])
            for i in across:
                for k in up: o = bpy.data.objects.new(m, me); o.location = (i * W, 0, k * H); S.collection.objects.link(o)
def shot(f): S.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(f + '.exr'); return a.reshape(h, w, 4)[::-1, :, :3].copy()
def scaled(a, n=N): return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize((n, n), Image.LANCZOS))
def clouds(h, w, cy, cx, seed, octaves=4): # smooth noise that repeats, 0 .. 1
    g = np.random.default_rng(seed); out = np.zeros((h, w)); amp = 1
    for o in range(octaves): a = g.random((cy << o, cx << o)); y = np.arange(h) * (cy << o) / h; x = np.arange(w) * (cx << o) / w; i, j = y.astype(int), x.astype(int); u, v = y - i, x - j; u = (u * u * (3 - 2 * u))[:, None]; v = (v * v * (3 - 2 * v))[None]; f = lambda p, q: a[(i + p) % (cy << o)][:, (j + q) % (cx << o)]; out += amp * ((f(0, 0) * (1 - v) + f(0, 1) * v) * (1 - u) + (f(1, 0) * (1 - v) + f(1, 1) * v) * u); amp *= .55
    return (out - out.min()) / (out.max() - out.min())
def blurred(a, r): # sideways and upwards, around the edges
    for ax in (0, 1):
        for _ in range(2): c = np.cumsum(np.concatenate([np.take(a, range(-r, 0), ax), a, np.take(a, range(0, r + 1), ax)], ax), ax); n = a.shape[ax]; a = (np.take(c, range(2 * r, 2 * r + n), ax) - np.take(c, range(0, n), ax)) / (2 * r)
    return a
def weathered(a, h, w, seed, floor, much=1.): # what years do to a wall. a: light; h: how far it stands out, m; w: how much dirt clings to it; floor: it stands on the ground
    H_, W_ = h.shape; p = W_ / W; g = np.random.default_rng(seed); s3 = max(2, round(.022 * p)); out = np.clip((h - np.roll(h, -s3, 0)) / .05, 0, 1); out[-s3:] = 0 if floor else out[-s3:] # lower edges, from which water drips
    col = np.interp(np.arange(W_), np.arange(0, W_ + 2, 2), g.random(W_ // 2 + 1)); wide = clouds(1, W_, 1, max(4, round(W * 1.5)), seed + 1, 3)[0]; run = col ** 2.2 * np.clip(wide * 1.7 - .35, 0, 1); far = np.exp(-1 / ((.16 + 1.5 * g.random(W_)) * p)); d = np.zeros(W_); streak = np.zeros_like(h)
    for go in range(1 if floor else 2):
        for y in range(H_): d = np.maximum(d * far, out[y] * run); streak[y] = d
    streak = (streak + np.roll(streak, 1, 1) + np.roll(streak, -1, 1)) / 3; n = clouds(H_, W_, max(2, round(H * 1.2)), max(2, round(W * 1.2)), seed + 2, 6); big = clouds(H_, W_, 1, 2, seed + 3, 3); cav = np.clip((blurred(h, round(.10 * p)) - h) / .10, 0, 1) * (.35 + .9 * n); f = streak * 1.05 + cav * .55 + np.clip(n * big * 1.5 - .42, 0, 1) * .55
    if floor: z = (H_ - np.arange(H_))[:, None] / p; f += np.exp(-z / .22) * (.25 + .9 * n) * .8
    f = np.clip(f * w * much, 0, .82)[..., None]; tint = np.array([.40, .345, .28]) * (1 - big[..., None] * .5) + np.array([.30, .32, .26]) * big[..., None] * .5; return a * (1 - f + f * tint) * (1 + (big[..., None] - .5) * .14 * np.minimum(w, 1)[..., None])
def finish(name, floor=False, much=1., gain=1.):
    """Light first, then once more with every surface shining as bright as its mask and as far as it stands out."""
    t0 = time.time(); tmp = str(OUT / f'_{name}'); a = shot(tmp) * gain; S.cycles.samples = 16; S.cycles.use_denoising = False; S.cycles.use_adaptive_sampling = False; S.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    for l in list(S.world.node_tree.links):
        if l.to_socket.name == 'Strength': S.world.node_tree.links.remove(l)
    for o in S.collection.objects:
        if o.get('stain'): o.hide_render = True
    for m, k in MATS.values():
        if k is None or not m.use_nodes: continue
        t = m.node_tree; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); e = t.nodes.new('ShaderNodeEmission'); g = t.nodes.new('ShaderNodeNewGeometry'); s = t.nodes.new('ShaderNodeSeparateXYZ'); q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = -1 / 3; q.inputs[2].default_value = 1 / 3; c = t.nodes.new('ShaderNodeCombineColor'); c.inputs[0].default_value = k; c.inputs[2].default_value = m.get('dirt', .35); t.links.new(g.outputs['Position'], s.inputs[0]); t.links.new(s.outputs['Y'], q.inputs[0]); t.links.new(q.outputs[0], c.inputs[1]); t.links.new(c.outputs[0], e.inputs[0]); p = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None); al = p.inputs['Alpha'].links[0].from_socket if p and p.inputs['Alpha'].links else None
        if al: mx = t.nodes.new('ShaderNodeMixShader'); tr = t.nodes.new('ShaderNodeBsdfTransparent'); t.links.new(al, mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs['Surface'])
        else: t.links.new(e.outputs[0], out.inputs['Surface'])
    k = shot(tmp); a = weathered(a, k[..., 1] * 3 - 1, k[..., 2], sum(map(ord, name)), floor, much); save = lambda q, f: Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / f'{name}.{f}.png'); save(np.dstack([np.sqrt(np.clip(scaled(a[..., c] * .92), 0, 1)) for c in range(3)]), 'color'); save(scaled(k[..., 0]), 'mask'); save(scaled(k[..., 1]), 'relief'); print(f'{name}: {time.time() - t0:.0f} s, wall {np.median(a[k[..., 0] > .9]) if (k[..., 0] > .9).any() else 0:.2f}', flush=True)

# ---- what fronts are made of
def base(wall='red_plaster_weathered', size=2.6, much=.75, trim='PaintedPlaster017'):
    mat('wall', (.60, .60, .60), wall, size, mask=1, much=much, grey=True, bump=.35); mat('clean', (.62, .62, .62), 'PaintedPlaster017', 2.4, mask=1, grey=True, bump=.3); mat('rough', (.58, .58, .58), 'white_stucco_02', 1.6, mask=1, much=1., grey=True, bump=.8); mat('white', (.66, .65, .61), trim, 2.2, much=.9, bump=.2, dirt=.8); mat('cream', (.60, .52, .38), trim, 2.2, dirt=.7); mat('stone', (.46, .43, .37), 'concrete_wall_009', 2.4, dirt=.7); mat('concrete', (.40, .39, .36), 'dirty_concrete', 3, dirt=.6)
    mat('glass', (.020, .026, .030), mask=0, rough=.1, dirt=0); mat('alu', (.42, .43, .44), rough=.35, dirt=.5); mat('steel', (.28, .29, .30), 'corrugated_iron_02', 9, much=.2, bump=0, dirt=.6); mat('dark', (.030, .030, .033), dirt=.2); mat('bronze', (.075, .055, .04), rough=.4, dirt=.3); mat('black', (.012, .012, .014), dirt=.1); mat('rubber', (.02, .02, .02), dirt=0)
    mat('teal', (.055, .23, .22), dirt=.7); mat('pink', (.58, .20, .23), dirt=.7); mat('red', (.34, .04, .035), dirt=.7); mat('blue', (.04, .11, .25), dirt=.7); mat('green', (.045, .12, .05), dirt=.7); mat('yellow', (.55, .36, .05), dirt=.7); mat('wood', (.22, .115, .055), 'weathered_planks', 1.6, sat=1.2, dirt=.5); mat('terra', (.40, .16, .085), dirt=.7)
    mat('sheer', (.62, .60, .55), mask=.33, dirt=.25); mat('drape', (.36, .25, .16), mask=.36, dirt=.3); mat('drape2', (.13, .24, .27), mask=.36, dirt=.3); mat('slat', (.60, .58, .52), mask=.46, dirt=.35); mat('paper', (.62, .60, .55), mask=.6, dirt=.2)
DRESS = ['none'] * 4 + ['sheer', 'sheer', 'pair', 'pair', 'left', 'right', 'blind', 'blind', 'blind', 'shade', 'paper']
def folds(q, x0, x1, y, z0, z1, m, step=.09, deep=.035): # cloth that hangs
    n = max(2, round((x1 - x0) / step * 3)); p = [(x0 + (x1 - x0) * i / n, y - deep * (.5 + .5 * math.sin(i * 2.1 + x0 * 9 + .6 * math.sin(i * .7)))) for i in range(n + 1)]
    for (a, b), (c, d) in zip(p, p[1:]): q.quad((a, b, z0), (c, d, z0), (c, d - .004, z1), (a, b - .004, z1), m)
def window(q, x, z, w, h, frame='white', bars=(1, 1), deep=.20, f=.06, dress=None, sill='white', open_=False, lintel=None, reveal=None):
    """An opening with a frame, bars and glass, let into the wall by `deep`, and what its people have hung behind it. The wall around it is built by hole()."""
    y = deep; q.box(x, x + w, y, y + .02, z, z + h, 'glass'); d = R.choice(DRESS) if dress is None else dress; b = y - .012; k = R.uniform(.22, .42) * w
    if d in ('pair', 'left'): folds(q, x + f, x + f + k, b, z + f, z + h - f, R.choice(('sheer', 'drape', 'drape2')))
    if d in ('pair', 'right'): folds(q, x + w - f - k, x + w - f, b, z + f, z + h - f, R.choice(('sheer', 'drape', 'drape2')))
    if d == 'sheer': folds(q, x + f, x + w - f, b, z + f, z + h - f, 'sheer', .13)
    if d == 'blind': n = int(h * R.uniform(.35, .95) / .05); [q.quad((x + f, b - .012, z + h - f - i * .05 - .042), (x + w - f, b - .012 + R.uniform(-.002, .002), z + h - f - i * .05 - .042), (x + w - f, b, z + h - f - i * .05), (x + f, b, z + h - f - i * .05), 'slat') for i in range(n)]
    if d in ('shade', 'paper'): q.box(x + f, x + w - f, b - .004, b, z + h * (R.uniform(.35, .7) if d == 'shade' else 0) + f, z + h - f, 'slat' if d == 'shade' else 'paper')
    for a, c, e, g in ((x, x + f, z + f, z + h - f), (x + w - f, x + w, z + f, z + h - f), (x, x + w, z, z + f), (x, x + w, z + h - f, z + h)): q.box(a, c, y - .055, y, e, g, frame)
    for i in range(1, bars[0] + 1): u = x + w * i / (bars[0] + 1); q.box(u - f * .4, u + f * .4, y - .045, y, z + f, z + h - f, frame)
    for i in range(1, bars[1] + 1): u = z + h * i / (bars[1] + 1); q.box(x + f, x + w - f, y - .040, y, u - f * .32, u + f * .32, frame)
    if sill: q.box(x - .07, x + w + .07, -.075, y - .05, z - .07, z, sill)
def hole(q, wall, holes, thick=.45, x0=0, x1=None, z0=0, z1=None):
    """A wall with rectangular openings: cut into strips."""
    x1 = W if x1 is None else x1; z1 = H if z1 is None else z1; xs = sorted({x0, x1, *[a for h in holes for a in (h[0], h[0] + h[2])]}); zs = sorted({z0, z1, *[a for h in holes for a in (h[1], h[1] + h[3])]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            if not any(h[0] <= a + 1e-6 and b <= h[0] + h[2] + 1e-6 and h[1] <= c + 1e-6 and d <= h[1] + h[3] + 1e-6 for h in holes): q.quad((a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d), wall)
    for h in holes: x, z, w, k = h[:4]; q.quad((x, 0, z), (x, thick, z), (x, thick, z + k), (x, 0, z + k), wall).quad((x + w, thick, z), (x + w, 0, z), (x + w, 0, z + k), (x + w, thick, z + k), wall).quad((x, 0, z), (x + w, 0, z), (x + w, thick, z), (x, thick, z), wall).quad((x, thick, z + k), (x + w, thick, z + k), (x + w, 0, z + k), (x, 0, z + k), wall)
def rail(q, x0, x1, y, z, h=1.05, bars='steel', gap=.12, top='steel'):
    q.box(x0, x1, y - .025, y + .025, z + h - .05, z + h, top); q.box(x0, x1, y - .015, y + .015, z + .08, z + .11, bars); n = max(1, round((x1 - x0) / gap))
    for i in range(n): u = x0 + (i + .5) * (x1 - x0) / n; q.box(u - .009, u + .009, y - .009, y + .009, z + .08, z + h, bars)
def cool(q, x, z, rusty=False, y=-.02): # a cooler on brackets, its pipe goes into the wall, water has run down below it
    scan('exterior_aircon_unit', x, y - .20, z, 0, .92, 'exterior_aircon_unit_rusted' if rusty else 'exterior_aircon_unit'); q.line([(x + .42, y - .1, z + .42), (x + .55, y - .02, z + .46), (x + .56, y - .02, z + .85), (x + .50, .02, z + .9)], .022, 'rubber')
def wire(q, a, b, r=.011, sag=.02, m='rubber'): n = 7; q.line([(a[0] + (b[0] - a[0]) * i / n, -.012, a[1] + (b[1] - a[1]) * i / n - sag * math.sin(math.pi * i / n)) for i in range(n + 1)], r, m)
def spout(q, x, z0, z1, m='steel'): q.drum(x, -.07, z0, z1, .048, m, 14); [q.box(x - .065, x + .065, -.10, 0, z, z + .035, m) for z in np.arange(z0 + .4, z1, 1.65)]
def lamp(q, x, z): scan('industrial_wall_lamp', x, -.07, z, 0, .9)
def grille(q, x, z, w=.34, h=.24): q.box(x, x + w, -.02, 0, z, z + h, 'alu'); [q.box(x + .02, x + w - .02, -.026, -.018, z + .03 + i * .035, z + .045 + i * .035, 'dark') for i in range(int((h - .04) / .035))]

def word(t, x, z, size, m, y=-.03, wide=None):
    c = bpy.data.curves.new(t, 'FONT'); c.body = t; c.size = size; c.extrude = .006; c.align_x = 'CENTER'; c.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', check_existing=True); c.materials.append(MATS[m][0]); o = bpy.data.objects.new(t, c); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, 0); S.collection.objects.link(o); bpy.context.view_layer.update()
    if wide and o.dimensions.x > wide: o.scale.x = wide / o.dimensions.x
def plantpot(x, y, z, kind=0, size=1., turn=None): scan(('potted_plant_01', 'potted_plant_02', 'potted_plant_04')[kind], x, y, z, R.uniform(0, 360) if turn is None else turn, size)
def ledge(q, x0, x1, z, out=.45, m='clean', edge='white', h=.12): q.box(x0, x1, -out, 0, z, z + h, m).box(x0 - .02, x1 + .02, -out - .02, -out + .02, z - .01, z + h - .02, edge).box(x0, x1, -out, -.01, z + h, z + h + .008, 'stone')

# ---- upper floors: two floors high and two rooms wide, or more, so that no window has to look like its neighbour
def deco():
    begin(12, 6.6, 11); base(); q = Made(); at = [(x, z, 1.7, 1.45) for z in (.95, 4.25) for x in (.75, 3.55, 6.75, 9.55)]; hole(q, 'wall', at)
    for i, a in enumerate(at): window(q, *a, frame='alu' if i % 5 else 'white', bars=R.choice(((2, 0), (1, 0), (1, 1), (2, 2))), dress=None if i != 5 else 'pair')
    for z in (0, 3.3):
        for x in (0, 6): ledge(q, x + .30, x + 5.70, z + 2.56, .50)
        for d in (.20, .35, .50): q.box(0, 12, -.045, 0, z + d, z + d + .07, 'white')
    for x in (0, 6): q.box(x + 2.90, x + 3.10, -.13, 0, 0, 6.6, 'clean')
    cool(q, 1.95, 3.62, True); spout(q, 5.98, 0, 6.6, 'white'); wire(q, (6.1, 2.95), (6.12, 6.6)); grille(q, 11.45, 5.2); grille(q, 5.35, 1.9); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.55)
def fins():
    begin(12, 6.6, 12); base('blue_plaster_weathered', 3); q = Made(); at = []; block = []
    for z in (0, 3.3):
        for x in (0, 6): at += [(x + .45, z + .75, 1.35, 1.75), (x + 4.2, z + .75, 1.35, 1.75)]; block += [(x + 2.36, z + .3, .36, 2.7), (x + 3.30, z + .3, .36, 2.7)]
    hole(q, 'wall', at + block); [window(q, *a, frame='white', bars=R.choice(((1, 3), (1, 2), (0, 3)))) for a in at]; mat('block', (.30, .37, .37), mask=.36, rough=.15, dirt=.4)
    for x, z, w, h in block: # glass bricks
        q.box(x, x + w, .10, .14, z, z + h, 'white'); [q.box(x + .015 + i * .178, x + .165 + i * .178, .085 + R.uniform(0, .008), .11, z + .015 + k * .18, z + .165 + k * .18, 'block') for i in range(2) for k in range(int(h / .18))]
    for x in (0, 6):
        for u in (2.1, 2.84, 3.0, 3.16, 3.74): q.box(x + u, x + u + .13, -.36, 0, 0, 6.6, 'clean')
        for z in (0, 3.3):
            for u in (.3, 4.05): ledge(q, x + u, x + u + 1.65, z + 2.62, .34, h=.10)
            q.box(x, x + 2.1, -.03, 0, z + .13, z + .24, 'teal').box(x + 3.87, x + 6, -.03, 0, z + .13, z + .24, 'teal')
    cool(q, 10.9, .30); wire(q, (5.95, 0), (5.93, 6.6)); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.5)
def arch(q, x, z, w, h, r, wall, top, deep=.3, trim='cream', n=18): # what is left of an opening beside a half circle, and a band around it
    for i in range(n):
        a, b = math.pi * i / n, math.pi * (i + 1) / n; xa, za, xb, zb = x + w / 2 - math.cos(a) * r, z + h + math.sin(a) * r, x + w / 2 - math.cos(b) * r, z + h + math.sin(b) * r; q.quad((xa, 0, za), (xb, 0, zb), (xb, 0, top), (xa, 0, top), wall); q.quad((xa, 0, za), (xa, deep, za), (xb, deep, zb), (xb, 0, zb), wall)
        if trim: k = (r + .13) / r; xc, zc, xd, zd = x + w / 2 - math.cos(a) * r * k, z + h + math.sin(a) * r * k, x + w / 2 - math.cos(b) * r * k, z + h + math.sin(b) * r * k; q.quad((xa, -.04, za), (xb, -.04, zb), (xd, -.04, zd), (xc, -.04, zc), trim); q.quad((xc, -.04, zc), (xd, -.04, zd), (xd, 0, zd), (xc, 0, zc), trim)
def shutter(q, x, z, w, h, m, y=-.06, turn=0): q.box(x, x + w, y - .02, y + .02, z, z + .07, m).box(x, x + w, y - .02, y + .02, z + h - .07, z + h, m).box(x, x + .06, y - .02, y + .02, z, z + h, m).box(x + w - .06, x + w, y - .02, y + .02, z, z + h, m); [q.quad((x + .05, y - .014, z + .08 + i * .058), (x + w - .05, y - .014, z + .08 + i * .058), (x + w - .05, y + .012, z + .125 + i * .058), (x + .05, y + .012, z + .125 + i * .058), m) for i in range(int((h - .16) / .058))]
def casa():
    begin(10, 6.8, 13); base('yellow_plaster', 2.8, .8); mat('iron', (.018, .017, .016), rough=.6, dirt=.2); q = Made(); at = [(x + 1.85, z + .12, 1.3, 1.9) for z in (0, 3.4) for x in (0, 5)]; hole(q, 'wall', [(x, z, w, h + w / 2) for x, z, w, h in at], .3)
    for i, (x, z, w, h) in enumerate(at):
        arch(q, x, z, w, h, w / 2, 'wall', z + h + w / 2); window(q, x, z, w, h + w / 2, 'wood', (1, 3), .28, .085, sill=None, dress=('pair', 'none', 'blind', 'left')[i]); m = ('green', 'green', 'teal', 'green')[i]
        for s in (x - .64, x + w + .04): shutter(q, s, z, .6, h, 'green')
        q.box(x - .75, x + w + .75, -.95, 0, z - .14, z, 'stone'); [q.box(u, u + .13, -.7, 0, z - .42, z - .14, 'stone') for u in (x - .55, x + w + .42)]; rail(q, x - .73, x + w + .73, -.92, z, .95, 'iron', .115, 'iron'); [q.box(u - .012, u + .012, -.92, 0, z + .91, z + .95, 'iron') for u in (x - .72, x + w + .72)]
        for u in np.arange(x - .6, x + w + .7, .46): c = [(u + math.cos(t) * .10, -.925, z + .5 + math.sin(t) * .16) for t in np.linspace(0, math.tau, 13)]; q.line(c, .008, 'iron', 4)
        plantpot(x - .42, -.55, z, 0 if i % 2 else 1, .8); plantpot(x + w + .45, -.6, z, 1, .75) if i != 2 else plantpot(x + w + .4, -.6, z, 0, .6)
        lamp(q, x - 1.05, z + 1.75)
    spout(q, 9.96, 0, 6.8, 'bronze'); cool(q, 4.55, 4.0, True); wire(q, (0, 3.18), (10, 3.2)); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.6)
def condo():
    begin(12, 6.2, 14); base('PaintedPlaster017', 2.4, .9); q = Made(); mat('pane', (.30, .40, .41), mask=.42, rough=.1, dirt=.3); hole(q, 'clean', [(x + u, z + .24, 2.35, 2.45) for z in (0, 3.1) for x in (0, 6) for u in (.5, 3.1)], .3)
    for z in (0, 3.1):
        q.box(0, 12, -1.6, 0, z, z + .20, 'white').box(0, 12, -1.63, -1.6, z - .02, z + .2, 'clean').box(0, 12, -1.6, -.02, z + .2, z + .21, 'stone')
        for x in (0, 6):
            q.box(x - .08, x + .08, -1.6, 0, z + .2, z + 3.1, 'clean')
            for u in (.5, 3.1): window(q, x + u, z + .24, 2.35, 2.45, 'alu', (1, 0), .14, .055, sill=None, dress=R.choice(('none', 'none', 'pair', 'left', 'right', 'sheer', 'blind')))
            for i in range(4): u = x + .10 + i * 1.47; q.box(u + .03, u + 1.44, -1.56, -1.54, z + .30, z + 1.18, 'pane'); q.box(u - .02, u + .02, -1.58, -1.52, z + .2, z + 1.22, 'alu')
            q.box(x + .08, x + 5.92, -1.59, -1.51, z + 1.2, z + 1.25, 'alu')
    scan('outdoor_table_chair_set_01', 3.4, -.95, .21, 90, 1); plantpot(.55, -1.1, .21, 0, 1.); scan('plastic_monobloc_chair_01', 9.2, -.9, .21, 160); scan('plastic_monobloc_chair_01', 10.1, -.9, .21, 205); plantpot(11.4, -1.1, .21, 1, 1.1); plantpot(6.6, -1.2, 3.31, 0, 1.05); plantpot(7.3, -1.2, 3.31, 1, .9); scan('modern_arm' if False else 'plastic_monobloc_chair_01', 2.2, -.9, 3.31, 190); plantpot(5.3, -1.1, 3.31, 0, 1.); folds(q, 4.0, 4.9, -1.50, 3.62, 4.52, 'drape2', .12); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.4)
def curtain():
    begin(12, 7.4, 15); base(); q = Made(); [mat(f'pan{i}', c, mask=.22, rough=.2, dirt=.3) for i, c in enumerate(((.07, .12, .15), (.085, .14, .17), (.06, .105, .135)))]
    for z in (0, 3.7):
        q.box(0, 12, 0, .02, z + .95, z + 3.7, 'glass')
        for i in range(8): x = i * 1.5; q.box(x, x + 1.5, 0, .02, z, z + .95, f'pan{R.randrange(3)}'); d = R.random(); (d < .42) and [q.quad((x + .04, -.006, z + 2.92 - k * .06 - .045), (x + 1.46, -.006, z + 2.92 - k * .06 - .045), (x + 1.46, -.002, z + 2.92 - k * .06), (x + .04, -.002, z + 2.92 - k * .06), 'slat') for k in range(int(R.uniform(6, 30)))]
        for i in range(8): x = i * 1.5; q.box(x - .032, x + .032, -.15, 0, z, z + 3.7, 'alu')
        for u in (0, .95, 2.95): q.box(0, 12, -.055, 0, z + u - .03, z + u + .03, 'alu')
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.35)
def grid():
    begin(12, 6.8, 16); base('concrete_wall_008', 3.2, 1.); q = Made(); at = [(i * 2 + .28, z + .55, 1.44, 2.3) for z in (0, 3.4) for i in range(6)]; hole(q, 'wall', at, .7); [window(q, *a, 'bronze', (1, 1) if i % 4 else (0, 1), .52, .055, sill='stone', dress=R.choice(('none', 'none', 'blind', 'blind', 'shade'))) for i, a in enumerate(at)]
    for i in range(7): q.box(i * 2 - .16, i * 2 + .16, -.26, 0, 0, 6.8, 'wall')
    for z in (0, 3.4): q.box(0, 12, -.14, 0, z + 3.05, z + 3.4, 'wall')
    scan('exterior_aircon_unit', 5.0, .25, .57, 0, .9, 'exterior_aircon_unit'); scan('exterior_aircon_unit', 9.0, .25, 3.97, 0, .9, 'exterior_aircon_unit_rusted'); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.7)
def brick():
    begin(10, 6.6, 17); base(); mat('brick', (.215, .115, .088), 'red_brick_03', 1.55, mask=1, sat=1.05, dirt=.5, bump=.6); mat('brown', (.045, .036, .030), rough=.5, dirt=.3); q = Made(); at = [(x, z + .85, 1.05, 1.8) for z in (0, 3.3) for x in (.75, 3.2, 5.75, 8.2)]; hole(q, 'brick', at, .3)
    for i, a in enumerate(at): window(q, *a, 'white' if i % 3 else 'green', (1, 1) if i % 4 else (0, 1), .20, .055, sill='stone'); q.box(a[0] - .12, a[0] + a[2] + .12, -.05, 0, a[1] + 1.80, a[1] + 2.05, 'stone').box(a[0] + .42, a[0] + .63, -.09, 0, a[1] + 1.78, a[1] + 2.09, 'stone')
    for i in (1, 6): x, z = at[i][0], at[i][1]; q.box(x + .14, x + .92, -.36, .15, z + .06, z + .50, 'alu').box(x + .19, x + .87, -.372, -.355, z + .12, z + .44, 'dark'); [q.box(x + .20, x + .86, -.38, -.37, z + .13 + k * .04, z + .145 + k * .04, 'alu') for k in range(8)]
    q.box(0, 10, -.05, 0, .05, .17, 'stone').box(0, 10, -.07, 0, 3.32, 3.44, 'stone'); spout(q, 2.46, 0, 6.6, 'brown'); wire(q, (2.62, 0), (2.60, 6.6)); wire(q, (2.6, 3.1), (10, 3.12), sag=.05)
    X0, X1 = 5.35, 9.65 # an escape: a platform for each floor and a ladder between them
    for z in (.62, 3.92):
        q.box(X0, X1, -1.0, -.02, z, z + .05, 'black'); rail(q, X0, X1, -.98, z + .05, .92, 'black', .14, 'black'); [q.box(x - .018, x + .018, -1.0, -.96, z, z + .97, 'black').box(x - .018, x + .018, -.98, 0, z + .93, z + .97, 'black') for x in (X0, X1)]; [q.rod((x, -.9, z), (x, -.02, z - .55), .016, 'black') for x in (X0 + .3, X1 - .3)]
    for dz in (0,): a, b = (X0 + .55, -.72, 4.0), (X1 - 1.2, -.72, .7); [q.rod((a[0] + o, -.72 + y, a[2]), (b[0] + o, -.72 + y, b[2]), .022, 'black') for o in (0,) for y in (0, .42)]; [q.box(a[0] + (b[0] - a[0]) * t - .10, a[0] + (b[0] - a[0]) * t + .10, -.72, -.30, a[2] + (b[2] - a[2]) * t, a[2] + (b[2] - a[2]) * t + .025, 'black') for t in np.linspace(.04, .96, 14)]
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.6)
def motel():
    begin(9, 5.9, 18); base('PaintedPlaster017', 2.4, 1.); q = Made(); n = 0
    for z in (0, 2.95):
        q.box(0, 9, -1.45, 0, z, z + .15, 'white').box(0, 9, -1.48, -1.45, z + .01, z + .15, 'pink').box(0, 9, -1.45, -.02, z + .15, z + .16, 'stone'); at = [(x + u, z + a, w, h) for x in (0, 4.5) for u, a, w, h in ((.5, .16, .95, 2.1), (1.95, .85, 1.95, 1.35))]; hole(q, 'clean', at, .2, z0=z + .15, z1=z + 2.95)
        for x in (0, 4.5):
            n += 1; m = ('teal', 'pink', 'teal', 'yellow')[n - 1]; q.box(x + .5, x + 1.45, .08, .13, z + .16, z + 2.26, m).box(x + .58, x + 1.37, .06, .08, z + .4, z + 1.05, m).box(x + .58, x + 1.37, .06, .08, z + 1.2, z + 2.1, m).box(x + 1.30, x + 1.35, .0, .06, z + 1.08, z + 1.2, 'alu').drum(x + .975, .055, z + 1.62, z + 1.64, .02, 'alu', 8); word(f'{n + (0 if z == 0 else 98)}', x + .975, z + 1.78, .17, 'white', .055); window(q, x + 1.95, z + .85, 1.95, 1.35, 'alu', (1, 0), .10, .05, dress=('pair', 'left', 'blind', 'pair')[n - 1])
            q.box(x + 2.35, x + 3.45, -.12, .05, z + .30, z + .72, 'cream'); [q.box(x + 2.40, x + 3.40, -.128, -.118, z + .34 + i * .035, z + .352 + i * .035, 'dark') for i in range(10)]; lamp(q, x + 1.68, z + 1.95)
            if n in (1, 4): scan('plastic_monobloc_chair_01', x + 3.7, -.6, z + .16, 170 + 25 * n)
            if n == 2: plantpot(x + .25, -.5, z + .16, 0, .9)
        rail(q, 0, 9, -1.4, z + .15, 1.0, 'white', .13, 'white'); [q.box(x - .05, x + .05, -1.46, -1.36, z, z + 2.95, 'white') for x in (0, 4.5)]; wire(q, (0, z + 2.8), (9, z + 2.8))
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.5)
def side(): # the walls between two houses: small windows, pipes, coolers, meters
    begin(12, 6.6, 19); base('PaintedPlaster015', 3.2, .9); q = Made(); mat('milk', (.36, .39, .38), mask=.30, dirt=.4); at = [(1.2, 1.35, .75, 1.05), (4.1, 1.35, .75, 1.05), (7.4, .95, 1.1, 1.45), (10.2, 1.6, .6, .6), (1.2, 4.65, .75, 1.05), (5.2, 4.25, 1.1, 1.45), (10.0, 4.65, .75, 1.05)]; hole(q, 'wall', at, .25); [window(q, *a, 'white', (0, 1), .15, .05, dress=('paper', 'blind', 'none', 'paper', 'blind', 'pair', 'paper')[i]) for i, a in enumerate(at)]
    cool(q, 2.9, 3.55, True); cool(q, 6.3, 3.35); cool(q, 9.2, .25, True); spout(q, 6.9, 0, 6.6); q.drum(3.45, -.07, 0, 6.6, .06, 'white', 14); q.drum(3.62, -.05, 0, 6.6, .035, 'white', 10); [q.line([(3.45, -.07, z), (3.9 if z < 3 else 2.4, -.07, z + .05)], .04, 'white') for z in (1.1, 4.4)]
    for i, x in enumerate((11.1, 11.5)): q.box(x, x + .32, -.16, 0, 1.2, 1.75, 'steel').drum(x + .16, -.17, 1.42, 1.60, .10, 'glass', 12)
    wire(q, (11.3, 1.75), (11.3, 6.6)); wire(q, (0, 2.9), (11.3, 3.0), sag=.06); wire(q, (0, 2.82), (6.9, 2.86), sag=.09); grille(q, 8.9, 5.3, .5, .35); grille(q, .3, 2.4); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.8)
def stream(): # a second kind of hotel: bands of windows, round ones, two colours
    begin(12, 6.6, 20); base('Plaster006', 3, .9); mat('band', (.60, .60, .60), 'red_plaster_weathered', 2.6, mask=.6 + .12, much=.5, grey=True); q = Made(); at = [(x + u, z + 1.0, 1.55, 1.4) for z in (0, 3.3) for x in (0, 6) for u in (.35, 1.98)]; hole(q, 'wall', at + [(x + 4.35, z + 1.05, 1.1, 1.1) for z in (0, 3.3) for x in (0, 6)], .3)
    for a in at: window(q, *a, 'alu', R.choice(((1, 0), (0, 2), (1, 2))), .16, .05)
    for z in (0, 3.3):
        for x in (0, 6):
            cx, cz, r = x + 4.9, z + 1.6, .5; n = 28; q.box(cx - r, cx + r, .16, .18, cz - r, cz + r, 'glass')
            for i in range(n): a, b = math.tau * i / n, math.tau * (i + 1) / n; p = lambda t, k: (cx + math.cos(t) * k, cz + math.sin(t) * k); e = lambda t: max(abs(math.cos(t)), abs(math.sin(t))); (xa, za), (xb, zb), (xc, zc), (xd, zd) = p(a, r), p(b, r), p(b, .56 / e(b)), p(a, .56 / e(a)); q.quad((xa, 0, za), (xb, 0, zb), (xc, 0, zc), (xd, 0, zd), 'wall'); q.quad((xa, 0, za), (xb, 0, zb), (xb, .2, zb), (xa, .2, za), 'white'); (x1, z1), (x2, z2) = p(a, r + .10), p(b, r + .10); q.quad((xa, -.05, za), (xb, -.05, zb), (x2, -.05, z2), (x1, -.05, z1), 'white'); q.quad((x1, -.05, z1), (x2, -.05, z2), (x2, 0, z2), (x1, 0, z1), 'white')
            q.box(cx - r, cx + r, .10, .15, cz - .02, cz + .02, 'alu').box(cx - .02, cx + .02, .10, .15, cz - r, cz + r, 'alu')
        q.box(0, 12, -.42, 0, z + 2.55, z + 2.75, 'clean').box(0, 12, -.44, -.42, z + 2.56, z + 2.73, 'white').box(0, 12, -.42, -.02, z + 2.75, z + 2.76, 'stone'); [q.box(0, 12, -.05, 0, z + d, z + d + .05, 'white') for d in (.42, .54, .66)]
    spout(q, 11.95, 0, 6.6, 'white'); cool(q, 5.5, 3.5); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.5)
def loft(): # painted bricks, steel windows
    begin(10, 6.8, 21); base(); mat('brick', (.50, .48, .45), 'whitewashed_brick', 2.2, mask=1, dirt=.6, bump=.6); q = Made(); at = [(x, z + .8, 1.9, 2.05) for z in (0, 3.4) for x in (.55, 3.85, 7.1)]; hole(q, 'brick', at, .3)
    for i, a in enumerate(at): window(q, *a, 'black', (3, 3), .20, .045, sill='stone', dress=('none', 'shade', 'none', 'pair', 'none', 'blind')[i]); q.box(a[0] - .10, a[0] + a[2] + .10, -.05, 0, a[1] + 2.05, a[1] + 2.26, 'steel')
    q.box(0, 10, -.10, 0, 3.10, 3.22, 'stone'); spout(q, 3.05, 0, 6.8); wire(q, (6.4, 0), (6.4, 6.8)); wire(q, (6.4, 3.3), (10, 3.35), sag=.05); lamp(q, 6.05, 2.6); grille(q, 9.3, 3.55, .45, .3); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.75)
def coral(): # a bank, a town hall: blocks of coral stone, tall windows
    begin(12, 7.2, 22); base('concrete_wall_009', 2.6, 1.); mat('block', (.50, .455, .37), 'PaintedPlaster015', 2.2, mask=1, much=1.1, sat=.6, dirt=.6, bump=.8); q = Made(); at = [(x + 1.0, .7, 1.5, 5.4) for x in (0, 4, 8)] + [(x + 2.95, .9, .0, .0) for x in ()]; hole(q, 'block', at, .6)
    for i, a in enumerate(at): window(q, a[0], a[1], a[2], 2.45, 'bronze', (1, 2), .5, .06, sill='stone'); window(q, a[0], a[1] + 2.95, a[2], 2.45, 'bronze', (1, 2), .5, .06, sill=None); q.box(a[0], a[0] + a[2], .42, .52, a[1] + 2.45, a[1] + 2.95, 'bronze'); [q.box(a[0] + .15 + k * .42, a[0] + .42 + k * .42, .39, .43, a[1] + 2.53, a[1] + 2.87, 'teal') for k in range(3)]
    for x in (0, 4, 8):
        for u in (3.05, 3.38, 3.71): q.box(x + u, x + u + .22, -.12, 0, .55, 6.35, 'block')
        q.box(x + .8, x + 2.7, -.06, 0, 6.15, 6.35, 'block')
    for z in np.arange(0, 7.2, .6): q.box(0, 12, -.001, .002, z - .006, z + .006, 'dark')
    for k, z in enumerate(np.arange(0, 7.2, .6)): [q.box(x - .005, x + .005, -.001, .002, z, z + .6, 'dark') for x in np.arange(.6 if k % 2 else 0, 12, 1.2)]
    q.box(0, 12, -.22, 0, 6.75, 7.05, 'block'); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.6)
def garage(): # decks for cars
    begin(12, 6.0, 23); base(); mat('deck', (.36, .35, .33), 'dirty_concrete', 3.4, mask=1, dirt=.8); mat('tube', (.95, 1., .92), mask=.6, glow=3.2, dirt=0); q = Made()
    for z in (0, 3): q.box(0, 12, -.12, .1, z, z + 1.15, 'deck').box(0, 12, 5, 5.1, z, z + 3, 'concrete').box(0, 12, .1, 5, z - .05, z, 'concrete').box(0, 12, 0, 5, z + 2.72, z + 3, 'deck'); [q.box(x - .22, x + .22, .05, .5, z + 1.15, z + 2.75, 'deck') for x in (0, 6)]; [q.box(x, x + 1.3, 1.2, 1.28, z + 2.62, z + 2.68, 'tube') for x in (2.1, 8.4)]; [q.box(0, 12, -.02, .0, z + u, z + u + .03, 'steel') for u in (1.35, 1.55)]
    scan('covered_car', 3.0, 2.6, .0, 8, 1, zero=True); scan('covered_car', 9.2, 2.8, 3.0, 185, 1); word('LEVEL 2', 1.55, .42, .30, 'yellow', -.13); word('LEVEL 3', 7.55, 3.42, .30, 'yellow', -.13); spout(q, 11.6, 0, 6); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.9)
def plain(): # nothing but plaster: towers, gables, parapets
    begin(8, 8, 24); base('PaintedPlaster017', 2.7, 1.); mat('patch', (.56, .56, .56), 'Plaster005', 2, mask=1, grey=True); q = Made(); hole(q, 'clean', []); [q.box(x, x + .006, -.0015, 0, 0, 8, 'dark') for x in (2.0, 6.0)]; q.box(0, 8, -.0015, 0, 3.99, 4.0, 'dark'); q.box(4.4, 5.5, -.003, 0, 1.1, 2.5, 'patch'); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.55)

# ---- ground floors: 12 m wide, 4.2 m high
def ground(tile='square_concrete_pavers', col=(.40, .39, .36), wall='red_plaster_weathered', seed=30, **k): begin(12, 4.2, seed); base(wall, **k); mat('tile', col, tile, 2.4, dirt=0); q = Made(); q.box(0, 12, -6, .3, -.05, 0, 'tile'); return q
def door(q, x, w, frame='bronze', deep=.55, two=False, h=2.35, top=.55, dress='none', m='glass'):
    window(q, x, .04, w, h + top, frame, (0, 0), deep, .06, sill=None, dress=dress); q.box(x, x + w, deep - .055, deep, h, h + .07, frame); n = 2 if two else 1
    for i in range(n): a, b = x + .06 + i * (w - .12) / n, x + .06 + (i + 1) * (w - .12) / n; q.box(a, a + .07, deep - .07, deep, .05, h, frame).box(b - .07, b, deep - .07, deep, .05, h, frame).box(a, b, deep - .07, deep, .05, .25, frame); u = b - .16 if i == 0 and two else a + .13 if two else b - .16; q.box(u, u + .03, deep - .15, deep - .11, .85, 1.35, 'alu').box(u, u + .03, deep - .12, deep - .06, .88, .92, 'alu').box(u, u + .03, deep - .12, deep - .06, 1.28, 1.32, 'alu')
    q.box(x, x + w, 0, deep, 0, .035, 'stone')
def notes(q, x, z, n=4): # papers at a window
    for i in range(n): a, b = x + (i % 2) * .34 + R.uniform(0, .05), z + (i // 2) * .36 + R.uniform(0, .04); q.box(a, a + R.uniform(.2, .3), .068, .072, b, b + R.uniform(.24, .32), R.choice(('paper', 'paper', 'yellow', 'pink', 'teal')))
def band(q, x0, x1, m, z0=3.12, z1=3.86, box='white'): q.box(x0, x1, -.16, 0, z0, z1, m).box(x0 - .05, x1 + .05, -.23, 0, z1, z1 + .09, box).box(x0, x1, -.18, -.15, z0, z0 + .04, box)
def spots(q, xs, z=3.98): [q.line([(x, 0, z + .08), (x, -.35, z + .12), (x, -.5, z - .02)], .014, 'black').drum(x, -.52, z - .16, z - .02, .075, 'black', 12, .03) for x in xs]
def shops():
    q = ground(seed=31); w = [(.55, .5, 3.4, 2.45), (4.1, .04, 1.15, 2.9), (6.75, .04, 1.15, 2.9), (8.05, .5, 3.4, 2.45)]; hole(q, 'wall', w, .6); window(q, *w[0], 'black', (1, 0), .10, .055, sill=None, dress='none'); window(q, *w[3], 'white', (2, 0), .10, .055, sill=None, dress='none'); door(q, 4.1, 1.15, 'black'); door(q, 6.75, 1.15, 'white'); mat('tiles1', (.10, .22, .21), 'rectangular_facade_tiles', 1.4, dirt=.6); mat('tiles2', (.42, .10, .075), 'red_brick_03', 1.4, dirt=.6); q.box(.55, 3.95, -.05, .02, .04, .48, 'tiles1').box(8.05, 11.45, -.05, .02, .04, .48, 'tiles2')
    band(q, .45, 5.4, 'teal'); band(q, 6.6, 11.6, 'red'); word('SURF & SKATE', 2.9, 3.33, .42, 'white', -.18, 4.2); word('PHARMACY', 9.1, 3.33, .42, 'white', -.18, 4.2); spots(q, (1.4, 3.0, 4.6, 7.6, 9.2, 10.8)); notes(q, .75, .75, 4); notes(q, 10.6, 1.9, 3); word('OPEN', 4.68, 1.62, .15, 'red', .46); word('OPEN', 7.33, 1.62, .15, 'teal', .46); [q.box(x - .16, x + .20, -.10, 0, 0, 4.2, 'clean') for x in (0, 5.85)]; q.box(0, 12, -.20, 0, 4.06, 4.2, 'clean'); scan('standing_chalkboard_01', 5.75, -.75, 0, 8, .8); plantpot(6.35, -.35, 0, 0, .95); scan('security_camera_01', 5.85, -.28, 3.0, 20, 1); wire(q, (5.95, 3.1), (5.95, 4.2)); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.6)
def cafe():
    q = ground('interior_tiles', (.42, .34, .26), 'yellow_plaster', 32); w = [(.4, .04, 5.0, 2.9), (6.6, .04, 5.0, 2.9)]; hole(q, 'wall', w, .4)
    for k, a in enumerate(w): window(q, *a, 'wood', (4, 0), .16, .085, sill=None, dress='none'); q.box(a[0], a[0] + a[2], .09, .16, 2.25, 2.33, 'wood').box(a[0], a[0] + a[2], .09, .16, .04, .42, 'wood'); [q.box(a[0] + .12 + i * 1.0, a[0] + .88 + i * 1.0, .075, .10, .10, .36, 'wood') for i in range(5)]
    band(q, .2, 11.8, 'cream', 3.12, 3.78); spots(q, (1.2, 3.2, 5.2, 6.8, 8.8, 10.8)); word('CAFE & BAKERY', 3.0, 3.30, .36, 'bronze', -.18, 4.4); word('BREAKFAST ALL DAY', 9.0, 3.31, .30, 'bronze', -.18, 4.6); q.box(5.5, 6.5, -.06, 0, 0, 3.1, 'clean')
    for x, t in ((2.0, 0), (4.4, 90), (8.1, 0), (10.4, 90)): scan('outdoor_table_chair_set_01', x, -1.25, 0, t + R.uniform(-12, 12), 1)
    scan('standing_chalkboard_01', 6.0, -.8, 0, -6, .85); [plantpot(x, -.42, 0, k, z) for x, k, z in ((.18, 0, 1.05), (5.5, 1, 1.2), (6.62, 0, 1.), (11.8, 1, 1.1))]; [lamp(q, x, 2.5) for x in (5.72, 6.28)]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.45)
def lobby():
    q = ground('terrazzo_tiles', (.45, .40, .34), 'Plaster006', 33); w = [(.8, .7, 2.6, 2.2), (8.6, .7, 2.6, 2.2)]; hole(q, 'wall', w + [(4.45, .22, 3.1, 2.8)], .6); [window(q, *a, 'white', (2, 1), .18, .06, dress=('sheer', 'pair')[i]) for i, a in enumerate(w)]
    for i in range(2): q.box(3.7 - i * .3, 8.3 + i * .3, -1.0 - i * .35, .5, 0, .22 - i * .11, 'stone')
    window(q, 4.45, .22, 3.1, 2.8, 'alu', (0, 0), .5, .06, sill=None, dress='none'); [q.box(x - .03, x + .03, .43, .5, .22, 3.0, 'alu') for x in (5.2, 6.0, 6.8)]; q.box(4.45, 7.55, .43, .5, 2.52, 2.6, 'alu'); [q.box(x, x + .035, .33, .38, 1.0, 1.75, 'alu') for x in (5.88, 6.09)]
    q.box(3.4, 8.6, -1.9, 0, 3.25, 3.50, 'clean').box(3.38, 8.62, -1.94, -1.9, 3.27, 3.48, 'pink').box(3.35, 8.65, -1.92, 0, 3.50, 3.55, 'white'); [q.drum(x, -1.6, .11, 3.25, .12, 'white', 22) for x in (3.8, 8.2)]; [q.drum(x, -1.6, .11, .2, .17, 'stone', 22) for x in (3.8, 8.2)]; [q.drum(6 + x, -1.0, 3.235, 3.25, .10, 'paper', 12) for x in (-1.4, 0, 1.4)]
    for z in (.16, .32, .48): q.box(0, 3.7, -.045, 0, z, z + .07, 'teal').box(8.3, 12, -.045, 0, z, z + .07, 'teal')
    q.box(0, 12, -.42, 0, 3.74, 3.86, 'clean').box(0, 12, -.45, -.42, 3.75, 3.85, 'white'); [plantpot(x, -.7, .22 if 3 < x < 9 else 0, k, z) for x, k, z in ((3.95, 0, 1.25), (8.05, 0, 1.25), (.35, 1, 1.3), (11.7, 1, 1.3))]; [lamp(q, x, 2.35) for x in (3.95, 8.05)]; word('1284', 8.95, 3.15, .22, 'bronze', -.02); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.4)
def arcade():
    q = ground('interior_tiles', (.40, .31, .23), 'yellow_plaster', 34, size=2.8); r, xs, top = 1.45, (.55, 4.55, 8.55), 3.72; hole(q, 'wall', [(x, 0, 2.9, top) for x in xs], .5); [arch(q, x, 0, 2.9, 2.25, r, 'wall', top, .5, 'stone', 26) for x in xs]
    for k, x in enumerate(xs): q.box(x + .25, x + 2.65, 2.4, 2.42, .5, 2.7, 'glass').box(x + .15, x + 2.75, 2.34, 2.4, 2.7, 2.86, 'wood').box(x + .15, x + 2.75, 2.34, 2.40, .0, .5, 'wood'); [q.box(x + u - .035, x + u + .035, 2.34, 2.4, .5, 2.7, 'wood') for u in (.18, .95, 1.75, 2.72)]; q.line([(x + 1.45, 1.2, 3.8), (x + 1.45, 1.2, 3.15)], .012, 'black').drum(x + 1.45, 1.2, 2.88, 3.12, .13, 'paper', 8)
    q.box(0, 12, 2.42, 2.6, 0, 4.2, 'clean').box(0, 12, .5, 2.42, 3.8, 4.2, 'clean').box(0, 12, .3, 2.42, -.05, 0, 'tile').box(0, 12, -.14, 0, 3.92, 4.2, 'stone'); [q.box(x + 2.9 + .28, x + 2.9 + .82, -.10, 0, 2.15, 2.32, 'stone').box(x + 2.9 + .3, x + 2.9 + .8, -.05, 0, 0, .3, 'stone') for x in xs]; plantpot(4.0, -.45, 0, 0, 1.2); plantpot(7.98, -.45, 0, 1, 1.4); scan('outdoor_table_chair_set_01', 2.0, 1.1, 0, 10, 1); scan('standing_chalkboard_01', 9.0, .3, 0, 12, .85); lamp(q, 4.0, 2.75); lamp(q, 8.0, 2.75); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.6)
def service():
    q = ground('concrete_pavement', (.30, .29, .27), 'dirty_concrete', 35, size=3.2, much=1.); hole(q, 'wall', [(.6, 0, 3.0, 2.55), (5.4, 0, 1.0, 2.15), (7.6, 1.6, 3.0, 1.1)], .3); [scan('rollershutter_door', x, .16, 0, 0, 1.02, 'rollershutter_door_graffiti' if i else 'rollershutter_door') for i, x in enumerate((1.35, 2.85))]; q.box(.6, 3.6, .2, .3, 0, 2.6, 'steel'); q.box(5.4, 6.4, .08, .13, 0, 2.15, 'blue').box(5.5, 6.3, .065, .08, .2, .95, 'blue').box(6.22, 6.28, .02, .08, 1.0, 1.12, 'alu').box(5.35, 6.45, -.35, 0, 2.3, 2.36, 'steel'); lamp(q, 5.9, 2.62); window(q, 7.6, 1.6, 3.0, 1.1, 'steel', (5, 1), .15, .05, dress='paper'); [q.box(x - .012, x + .012, -.03, -.01, 1.55, 2.75, 'black') for x in np.arange(7.7, 10.6, .16)]
    g = [(k % 4 * .25, .75 - k // 4 * .25, k % 4 * .25 + .25, 1 - k // 4 * .25) for k in range(16)]; [decal(x, z, w, h, 'GraffitiSet001', 1., own=g[k], mask=.6, y=-.006 - i * .001) for i, (x, z, w, h, k) in enumerate(((3.75, .75, 1.5, .8, 4), (7.0, .35, 1.7, .95, 7), (9.0, .30, 1.6, .85, 12), (4.0, 1.6, 1.1, .6, 9), (10.9, .8, 1.0, .6, 2)))]
    q.drum(6.85, -.09, 0, 4.2, .07, 'steel', 14).drum(7.05, -.05, 0, 4.2, .03, 'steel', 10); [q.box(x, x + w, -.2, 0, z, z + h, 'steel') for x, w, z, h in ((11.05, .42, 1.1, .75), (11.52, .30, 1.25, .5))]; wire(q, (11.25, 1.85), (11.25, 4.2)); wire(q, (0, 3.6), (12, 3.62), sag=.08); grille(q, 3.9, 3.0, .7, .45); cool(q, 9.9, 3.2, True); scan('metal_trash_can', 6.95, -.55, 0, 10, 1.1, (lambda n: 'rust' not in n)); scan('trashbag', 7.85, -.5, 0, 40, 1.25); scan('trashbag', 8.45, -.45, 0, 200, 1.05); scan('cardboard_box_01', 9.0, -.5, 0, 30, 1.2); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=1.)
def office():
    q = ground('granite_tile', (.33, .32, .31), seed=36); mat('slab', (.30, .27, .235), 'granite_tile', 2.4, mask=1, sat=.4, dirt=.35); w = [(.5, .1, 5.0, 3.6), (6.5, .1, 5.0, 3.6)]; hole(q, 'slab', w, .4)
    for k, a in enumerate(w): window(q, *a, 'bronze', (3, 1), .30, .06, sill=None, dress='none')
    q.box(8.3, 9.7, -1.4, 0, 2.5, 2.60, 'bronze'); [q.box(x, x + .035, .16, .21, 1.0, 1.9, 'alu') for x in (8.88, 9.09)]; q.box(0, 12, -.1, 0, 3.95, 4.2, 'slab'); [q.box(x - .42, x + .42, -.75, -.15, 0, .5, 'slab') for x in (.02, 6, 11.98)]; [plantpot(x, -.45, .42, 0 if i % 2 else 1, 1.15) for i, x in enumerate((-.2, .25, 5.75, 6.25, 11.75))]; word('OCEAN TRUST', 3.0, 3.98, .20, 'alu', -.12, 3.2); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.4)
def shops2():
    q = ground('floor_tiles_06', (.36, .33, .31), 'blue_plaster_weathered', 37); w = [(.4, .62, 4.0, 2.3), (4.65, .04, 1.05, 2.88), (6.35, .04, 1.05, 2.88), (7.65, .62, 3.9, 2.3)]; hole(q, 'wall', w, .6); window(q, *w[0], 'alu', (2, 0), .09, .05, sill=None, dress='none'); window(q, *w[3], 'red', (1, 1), .09, .055, sill=None, dress='none'); door(q, 4.65, 1.05, 'alu'); door(q, 6.35, 1.05, 'red'); mat('tl', (.50, .49, .45), 'interior_tiles', .9, dirt=.8, grey=True); mat('t2', (.13, .16, .30), 'interior_tiles', .7, dirt=.7, grey=True); q.box(.3, 4.55, -.045, .02, 0, .6, 'tl').box(7.5, 11.7, -.045, .02, 0, .6, 't2')
    band(q, .2, 5.8, 'yellow'); band(q, 6.2, 11.8, 'blue'); word('COIN LAUNDRY', 3.0, 3.33, .42, 'black', -.18, 4.8); word('DELI  -  GROCERY', 9.0, 3.33, .40, 'white', -.18, 5.0); notes(q, .6, 1.7, 4); notes(q, 7.9, .9, 4); notes(q, 10.4, .9, 4); word('24 HRS', 3.4, 2.45, .22, 'red', .05); word('COLD DRINKS', 9.7, 2.5, .20, 'yellow', .05); word('ICE', 8.2, 2.42, .26, 'teal', .05); spots(q, (1.5, 3.0, 4.5)); [scan('plastic_crate_01', x, -.45, z, t) for x, z, t in ((8.0, 0, 5), (8.0, .29, -4), (8.45, 0, 12))] if (LIB / 'ph/plastic_crate_01').exists() else None; scan('metal_trash_can', 5.98, -.4, 0, 60, 1.05, (lambda n: 'rust' not in n)); q.box(0, 12, -.18, 0, 4.06, 4.2, 'clean'); wire(q, (6.0, 3.0), (6.0, 4.2)); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.8)
def shops3(): # shutters are down, only the bar is open
    q = ground('concrete_pavement', (.33, .32, .30), 'Plaster005', 38); hole(q, 'wall', [(.35, 0, 3.05, 1.95), (3.75, 0, 1.0, 2.42), (5.55, .04, 1.05, 2.7), (6.95, .9, 4.4, 1.75)], .5); scan('rollershutter_window_01', 1.88, .05, .02, 0, 1.0, 'rollershutter_window_01_graffiti') ; q.box(.35, 3.4, .1, .2, 0, 1.95, 'steel'); scan('rollershutter_door', 4.25, .05, 0, 0, 1.0, 'rollershutter_door'); door(q, 5.55, 1.05, 'wood', .4, h=2.15); window(q, 6.95, .9, 4.4, 1.75, 'wood', (3, 0), .16, .08, sill='wood', dress='none'); q.box(6.85, 11.45, -.05, .02, .04, .86, 'wood'); [q.box(6.95 + i * .9, 7.7 + i * .9, -.07, -.04, .14, .76, 'wood') for i in range(5)]
    band(q, 5.4, 11.6, 'black', 2.95, 3.6, 'wood'); word('THE LUCKY MARLIN', 8.5, 3.12, .36, 'yellow', -.18, 5.4); spots(q, (6.2, 8.5, 10.8), 3.72); word('LOCKSMITH', 2.0, 2.45, .34, 'red', -.02, 2.8); q.box(.4, 3.5, -.04, 0, 2.3, 2.95, 'paper'); notes(q, 7.2, 1.1, 3); g = [(k % 4 * .25, .75 - k // 4 * .25, k % 4 * .25 + .25, 1 - k // 4 * .25) for k in range(16)]; [decal(x, z, w, h, 'GraffitiSet001', .95, own=g[k], mask=.6, y=-.012) for x, z, w, h, k in ((4.8, 1.5, .7, .45, 5), (.1, 3.2, 1.6, .8, 13))]; scan('trashbag', 3.55, -.4, 0, 20, 1.1); lamp(q, 5.3, 2.3); cool(q, 4.6, 3.05); wire(q, (0, 3.95), (12, 3.97), sag=.05); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.85)
PIECES = dict(deco=deco, fins=fins, casa=casa, condo=condo, curtain=curtain, grid=grid, brick=brick, motel=motel, shops=shops, cafe=cafe, lobby=lobby, arcade=arcade, service=service, office=office, plain=plain, side=side, stream=stream, loft=loft, coral=coral, garage=garage, shops2=shops2, shops3=shops3)
if __name__ == '__main__':
    for name, f in PIECES.items():
        if ONLY and name not in ONLY: continue
        try: finish(name, **f())
        except Exception as e: import traceback; traceback.print_exc(); print(name, 'FAILED', e, flush=True)
