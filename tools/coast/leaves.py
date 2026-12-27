"""Leaves for everything that grows in the coast city, put together from scans of single blades and twigs (ambientCG, Poly Haven, CC0) -> <out>/{fronds,fans,twigs,blooms,palmbark,palmring}.png, 1024 x 1024, clear where nothing is; tools/convert/ground.py packs them.      <python with bpy> tools/coast/leaves.py <folder with scans: ph/, acg/> <out> [only=fans]"""
import math, pathlib, random, sys
import bpy
import numpy as np
from PIL import Image
from scipy import ndimage
LIB, OUT = map(pathlib.Path, sys.argv[1:3]); OUT.mkdir(exist_ok=True); ONLY = next((a[5:].split(',') for a in sys.argv if a.startswith('only=')), None); N = 1024
def scan(n, what='Color'): return LIB / 'acg' / n / f'{n}_2K-JPG_{what}.jpg'
def pieces(n, least=9000):
    """Every single leaf of a picture: its outline line by line, from the stalk (0) to the tip (1): [(x0, x1, y), ...] in parts of the picture."""
    a = np.asarray(Image.open(scan(n, 'Opacity')).convert('L')) > 110; lab, k = ndimage.label(a); out = []
    for i, s in enumerate(ndimage.find_objects(lab)):
        m = lab[s] == i + 1
        if m.sum() < least: continue
        h, w = m.shape; tall = h >= w; m = m if tall else m.T; o = (s[0].start, s[1].start) if tall else (s[1].start, s[0].start); rows = []
        for y in np.linspace(h - 1 if tall else w - 1, 0, 24).astype(int): x = np.flatnonzero(m[y]); rows.append((x[0] + o[1], x[-1] + 1 + o[1], y + o[0])) if len(x) else None
        if len(rows) > 12: H = a.shape[0]; out.append(([(p / H, q / H, y / H) for p, q, y in rows], tall))
    return out
class Sheet:
    """Thin strips lying on each other, each with a leaf from a scan on it; photographed from above in even light."""
    def __init__(self): self.v, self.f, self.uv, self.mat, self.tint = [], [], [], [], []
    def leaf(self, src, piece, p, d, long, wide, bend=0., z=0., tint=(1, 1, 1), curl=0., steps=10):
        rows, tall = piece; p = np.array(p, float); a = math.atan2(d[1], d[0]); last = None; most = max(q - r for r, q, _ in rows)
        for i in range(steps + 1):
            t = i / steps; r0, r1, y = rows[min(int(t * (len(rows) - 1) + .5), len(rows) - 1)]; w = wide * .5 * max((r1 - r0) / most, .05); s = np.array([-math.sin(a), math.cos(a)]); now = len(self.v); self.v += [(*(p + s * w), z + curl * t * t), (*(p - s * w), z + curl * t * t)]; uv = [(r0, 1 - y), (r1, 1 - y)] if tall else [(y, 1 - r0), (y, 1 - r1)]
            if last is not None: self.f.append((last[0], last[0] + 1, now + 1, now)); self.uv += [*last[1], uv[1], uv[0]]; self.mat.append(src); self.tint.append(tint)
            last = (now, uv); a += bend / steps; p = p + np.array([math.cos(a), math.sin(a)]) * long / steps
    def bar(self, a, b, w0, w1, z, tint): # a stalk without a picture
        a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.array([-d[1], d[0]]); n = len(self.v); self.v += [(*(a + s * w0), z), (*(a - s * w0), z), (*(b - s * w1), z), (*(b + s * w1), z)]; self.f.append((n, n + 1, n + 2, n + 3)); self.uv += [(0, 0)] * 4; self.mat.append(None); self.tint.append(tint)
    def shoot(self, x0, x1, y0, y1, w, h, own=1.):
        bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 48; S.cycles.use_denoising = False; S.cycles.transparent_max_bounces = 40; S.cycles.max_bounces = 2; S.render.resolution_x, S.render.resolution_y = w, h; S.render.film_transparent = True; S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_mode = 'RGBA'
        names = sorted({m for m in self.mat if m}); me = bpy.data.meshes.new('s'); me.from_pydata(self.v, [], self.f); me.uv_layers.new(name='u').data.foreach_set('uv', np.array(self.uv, np.float32).ravel()); c = me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER'); c.data.foreach_set('color', np.c_[np.repeat(np.array(self.tint, np.float32), 4, 0), np.ones(len(self.f) * 4, np.float32)].ravel())
        for n in [None, *names]:
            m = bpy.data.materials.new(n or 'bar'); m.use_nodes = True; t = m.node_tree; L, A = t.links.new, t.nodes.new; end = t.nodes['Material Output'].inputs['Surface']; tint = A('ShaderNodeVertexColor'); tint.layer_name = 'c'; di = A('ShaderNodeBsdfDiffuse')
            if n: im = A('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(scan(n))); al = A('ShaderNodeTexImage'); al.image = bpy.data.images.load(str(scan(n, 'Opacity'))); al.image.colorspace_settings.name = 'Non-Color'; mx = A('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L(im.outputs[0], mx.inputs[6]); L(tint.outputs[0], mx.inputs[7]); L(mx.outputs[2], di.inputs[0]); cut = A('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = .5; L(al.outputs[0], cut.inputs[0]); tr = A('ShaderNodeBsdfTransparent'); pick = A('ShaderNodeMixShader'); L(cut.outputs[0], pick.inputs[0]); L(tr.outputs[0], pick.inputs[1]); L(di.outputs[0], pick.inputs[2]); L(pick.outputs[0], end)
            else: L(tint.outputs[0], di.inputs[0]); L(di.outputs[0], end)
            me.materials.append(m)
        me.polygons.foreach_set('material_index', np.array([names.index(m) + 1 if m else 0 for m in self.mat], np.int32)); me.update(); S.collection.objects.link(bpy.data.objects.new('s', me)); wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1); k = bpy.data.cameras.new('c'); k.type = 'ORTHO'; o = bpy.data.objects.new('c', k); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, 20); S.collection.objects.link(o); S.camera = o; q = ((x1 - x0) / w) / ((y1 - y0) / h); S.render.pixel_aspect_x, S.render.pixel_aspect_y = (q, 1) if q > 1 else (1, 1 / q); k.sensor_fit = 'HORIZONTAL'; k.ortho_scale = x1 - x0
        f = str(OUT / '_leaf.exr'); S.render.filepath = f; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f); a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); pathlib.Path(f).unlink(); a = a.reshape(h, w, 4)[::-1].copy(); a[..., :3] /= np.maximum(a[..., 3:], 1e-3); return a
def tone(r, dry=0.): k = r.uniform(.80, 1.18); q = r.uniform(-.06, .16) + dry * .9; return (k * (1 + q * 1.5), k * (1 + q * .12), k * (1 - q * .5))
BROWN = (1.75, 1.0, .85) # turns a green blade into a dead one
def frond(r, dry): # like a feather, 1 long, from the left to the right; .22 to each side
    S = Sheet(); B = [('Foliage001', p) for p in pieces('Foliage001')[:8]] + [('Foliage008', p) for p in pieces('Foliage008')]; n = 62; line = lambda t: np.array([.01 + t * .97, .006 * math.sin(t * 5)])
    for k in range(n * 2):
        t = .045 + .945 * (k // 2) / (n - 1); side = 1 if k & 1 else -1
        if r.random() < .03 + .10 * dry: continue
        size = .235 * math.sin(math.pi * min(1, .20 + .80 * t)) ** .62 * (1 if t > .12 else .75) * r.uniform(.90, 1.08); a = side * (1.22 - .78 * t + r.uniform(-.07, .07)); src, p = B[r.randrange(len(B))]; c = tone(r, dry * r.random()); c = tuple(x * y for x, y in zip(c, BROWN)) if r.random() < dry * .22 else c; S.leaf(src, p, line(t), (math.cos(a), math.sin(a)), size, r.uniform(.0165, .0215) * (1 - .35 * t), -side * r.uniform(.10, .50), .0004 * (k % 7) + r.uniform(0, .002), c, r.uniform(-.004, .010))
    for i in range(24): S.bar(line(i / 24), line((i + 1.05) / 24), .0085 * (1 - i / 26), .0085 * (1 - (i + 1) / 26), .012, (.30, .34, .10) if not dry else (.40, .34, .13))
    return S.shoot(0, 1, -.225, .225, N, N // 2)
def fan(r, dry, torn): # like a hand; the stalk comes from below
    S = Sheet(); B = [('Foliage001', p) for p in pieces('Foliage001')[:8]]; n = 40; o = np.array([0, -.10])
    for k in range(n):
        t = k / (n - 1) - .5; a = math.pi / 2 + t * 4.35
        if r.random() < torn: continue
        src, p = B[r.randrange(len(B))]; c = tone(r, dry * .5 * r.random()); c = tuple(x * y * .9 for x, y in zip(c, BROWN)) if dry >= 1 or r.random() < dry * .4 else c; S.leaf(src, p, o, (math.cos(a), math.sin(a)), (.50 - .16 * abs(t) * 2) * r.uniform(.92, 1.05), r.uniform(.062, .078), r.uniform(-.25, .25) - t * .5, .0006 * ((k * 7) % 11) + r.uniform(0, .002), c, r.uniform(-.02, .03))
    S.bar((0, -.5), (0, -.09), .013, .017, .03, (.36, .34, .12) if dry < 1 else (.42, .28, .14)); return S.shoot(-.5, .5, -.5, .5, N // 2, N // 2)
def twigs(r, src, n, wide, long, tints, spread=.9, flowers=None): # a cluster that grows up from the middle of the lower edge
    S = Sheet(); B = pieces(src, 6000)
    for k in range(n): a = math.pi / 2 + r.uniform(-1, 1) * spread * 1.35; t = r.random() ** .7; b = np.array([0, -.40]) + np.array([math.cos(a) * .72, math.sin(a)]) * t * .60; e = a + r.uniform(-.7, .7); S.leaf(src, B[r.randrange(len(B))], b, (math.cos(e), math.sin(e)), long * r.uniform(.75, 1.15), wide * r.uniform(.8, 1.15), r.uniform(-.5, .5), .003 * k / n * 20 + r.uniform(0, .01), tuple(x * y for x, y in zip(tone(r), tints)), r.uniform(-.03, .05))
    if flowers:
        F = pieces('FlowerSet001', 12000); m, size, cols = flowers
        for k in range(m): a = r.uniform(0, math.tau); t = r.random() ** .5; b = (math.cos(a) * t * .38, math.sin(a) * t * .36 + .04); e = r.uniform(0, 6.3); q = size * r.uniform(.7, 1.1); S.leaf('FlowerSet001', F[r.randrange(len(F))], (b[0] - math.cos(e) * q / 2, b[1] - math.sin(e) * q / 2), (math.cos(e), math.sin(e)), q, q, 0, .09 + r.uniform(0, .02), tuple(x * r.uniform(.8, 1.1) for x in cols[r.randrange(len(cols))]), 0)
    return S.shoot(-.5, .5, -.5, .5, N // 2, N // 2)
def agave(r): # four thick leaves, upright
    y, x = np.mgrid[0:N // 2, 0:N // 2].astype(np.float32); a = np.zeros((N // 2, N // 2, 4), np.float32)
    for k in range(4):
        u = (x / (N // 8) - k) * 2 - 1; v = 1 - y / (N // 2); w = np.clip(np.minimum(.55 + v * 1.1, 1.0) * (1 - np.clip((v - .35) / .65, 0, 1) ** 2.4), 0, 1) * .94; m = (np.abs(u) < w) & (v < .985); e = np.clip((w - np.abs(u)) / .10, 0, 1); n = ndimage.gaussian_filter(np.random.default_rng(k).normal(0, 1, u.shape), (60, 1.6)); n = n / n.std(); g = .82 + .10 * n + .16 * u * (k % 2 * 2 - 1); c = np.stack([.155 * g, .235 * g, .165 * g], -1); c = c * e[..., None] + np.array([.46, .42, .20]) * (1 - e[..., None]); c = np.where((v > .93)[..., None], np.array([.09, .05, .035]), c); a[m, :3] = c[m]; a[m, 3] = 1
    return a
def spread(a, n=24): # colour runs on into what is clear, so that no dark rim comes from between
    c, m = a[..., :3].copy(), a[..., 3] > .35; i = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True); c[~m] = c[i[0][~m], i[1][~m]]; c[~m] = ndimage.gaussian_filter(c, (2, 2, 0))[~m]; return np.dstack([c, a[..., 3]])
def save(name, a): a = spread(a); Image.fromarray(np.dstack([np.clip(a[..., :3], 0, 1) ** (1 / 2.2) * 255, np.clip(a[..., 3], 0, 1) * 255]).astype(np.uint8), 'RGBA').save(OUT / f'{name}.png'); print(name, flush=True)
def dead(a): l = a[..., :3] @ np.array([.35, .55, .10]); q = a.copy(); q[..., :3] = np.clip(l * 1.55, 0, .5)[..., None] * np.array([1.22, .92, .58]); return q
def four(*q): return np.concatenate([np.concatenate(q[:2], 1), np.concatenate(q[2:], 1)])
MAKE = {
    'fronds': lambda r: np.concatenate([frond(r, 0), frond(r, 1)]), 'fans': lambda r: four(fan(r, 0, .0), fan(r, .25, .04), dead(fan(r, 1, .06)), dead(fan(r, 1.2, .22))),
    'twigs': lambda r: four(twigs(r, 'LeafSet002', 62, .110, .25, (.72, .86, .70)), twigs(r, 'LeafSet002', 46, .130, .30, (.90, 1.0, .80)), twigs(r, 'LeafSet022', 120, .075, .17, (.62, .70, .58)), twigs(r, 'LeafSet024', 190, .070, .105, (.60, .74, .55))),
    'blooms': lambda r: four(twigs(r, 'LeafSet024', 150, .068, .10, (.55, .70, .5), .9, (120, .080, [(.80, .05, .30), (.90, .12, .42), (.62, .03, .28)])), twigs(r, 'LeafSet022', 95, .07, .16, (.6, .7, .55), .9, (54, .120, [(1.0, .34, .03), (1.0, .52, .05), (.90, .20, .03)])), twigs(r, 'LeafSet002', 46, .11, .25, (.75, .85, .7), .9, (54, .100, [(1, 1, 1), (.95, .92, .85)])), agave(r)),
    'palmbark': None, 'palmring': None}
if __name__ == '__main__':
    for name, make in MAKE.items():
        if ONLY and name not in ONLY: continue
        if make: save(name, make(random.Random(name)))
        else: # as they are; the one from the scan with the light rings loses its dark hole
            im = Image.open(LIB / 'ph' / {'palmbark': 'palm_bark', 'palmring': 'palm_tree_bark'}[name] / 'diff.jpg').convert('RGB'); w, h = im.size; im = im.crop((0, h // 2, w, h)) if h > w else im; a = np.asarray(im.resize((N, N), Image.LANCZOS)).astype(np.float32); H = Image.open(LIB / 'ph' / {'palmbark': 'palm_bark', 'palmring': 'palm_tree_bark'}[name] / 'disp.jpg').convert('L'); H = H.crop((0, h // 2, w, h)) if h > w else H; d = np.asarray(H.resize((N, N), Image.LANCZOS)).astype(np.float32); low = ndimage.gaussian_filter(a.mean(2), 90, mode='wrap'); a = a * (low.mean() / low)[..., None] ** .7; hole = ndimage.gaussian_filter((ndimage.gaussian_filter(a.mean(2), 5, mode='wrap') < 78).astype(np.float32) if name == 'palmring' else np.zeros((N, N), np.float32), 7, mode='wrap')[..., None]; hole = np.clip(hole * 4, 0, 1); a = a * (1 - hole) + np.roll(a, (0, 430), (0, 1)) * hole; # a scar would come back every metre and a half
            Image.fromarray(np.dstack([a.clip(0, 255), np.clip(d, 1, 255)]).astype(np.uint8), 'RGBA').save(OUT / f'{name}.png'); print(name, flush=True)
