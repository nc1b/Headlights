"""Stones, stumps and the trees of the desert out of scans (polyhaven.com, CC0): real shapes with few triangles and their own photographs on them -> assets/scans.bin (as green.py writes green.bin), four sheets of 1024 x 1024 for the album of the grounds (tools/convert/ground.py), and pictures of them for the distance (strip.py).
<python with bpy> tools/coast/scans.py <folder of leaves.py> assets/scans.bin hold=<folder> scans=<folder with polyhaven models> [only=boulder_b,...] [threads=2]"""
import math, pathlib, sys
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import green as G
SCANS = pathlib.Path(G.ARG['scans']); T = 1024
# name: scan, part of it, sheet, where on it (x, y, width in halves), its cell in the scan's own picture (of 3 x 3) or none, triangles near and far, how wide it is to be (mean radius in metres), how deep it sits in the ground, turned by, which picture of the scan
SHEETS = {'crag': 12, 'stumps': 13, 'granite': 12, 'quiver': 13}
KINDS = {
    'boulder_e': ('rock_moss_set_01', 'rock01', 'crag', (0, 0), 3, (900, 220), 1.40, .10, 0), 'boulder_d': ('rock_moss_set_01', 'rock05', 'crag', (1, 0), 3, (800, 200), .98, .10, 0), 'boulder_c': ('rock_moss_set_02', 'rock11', 'crag', (0, 1), 3, (700, 180), .70, .22, 0), 'boulder_b': ('rock_moss_set_02', 'rock09', 'crag', (1, 1), 3, (420, 120), .47, .20, 0),
    'granite_a': ('namaqualand_boulder_04', '', 'granite', (0, 0), 0, (1100, 260), 1.20, .08, 0), 'granite_b': ('namaqualand_boulder_03', '', 'granite', (1, 0), 0, (1000, 240), 1.30, .08, 0), 'granite_c': ('namaqualand_boulder_02', '', 'granite', (0, 1), 0, (800, 200), .85, .06, 0), 'granite_d': ('namaqualand_boulder_06', '', 'granite', (1, 1), 0, (500, 130), .48, .05, 0),
    'stump_a': ('tree_stump_01', '', 'stumps', (0, 0), 0, (900, 200), .50, .06, 0), 'stump_c': ('tree_stump_02', '', 'stumps', (1, 0), 0, (900, 200), .62, .06, 0), 'log_c': ('dead_tree_trunk_02', '', 'stumps', (0, 1), 0, (1100, 220), 1.55, .10, 0), 'root_plate_a': ('root_cluster_01', '', 'stumps', (1, 1), 0, (2600, 620), 1.45, .02, 0),
    'quiver_a': ('quiver_tree_01', '', 'quiver', None, 0, (5200, 1500), .74, .02, 0), 'quiver_b': ('quiver_tree_02', '', 'quiver', (1, 1), 0, (3000, 900), .62, .02, 0)}
def picture(scan, want=''): return next(p for p in sorted((SCANS / scan / 'textures').glob('*diff*')) if want in p.name)
def cell(im, at, w=T // 2, h=T // 2, grey=0., light=1.):
    if grey: a = np.asarray(im.convert('RGB')).astype(np.float32); l = (a @ np.array([.3, .59, .11], np.float32))[..., None] * np.array([1.03, 1., .95], np.float32); im = Image.fromarray(np.clip((a + (l - a) * grey) * light, 0, 255).astype(np.uint8)) # the stones of one wood are brown, those of the others grey
    SHEET[at[1] * (T // 2):at[1] * (T // 2) + h, at[0] * (T // 2):at[0] * (T // 2) + w] = np.asarray(im.convert('RGB').resize((w, h), Image.LANCZOS))
def scan(name):
    """The scan as one mesh: corners, triangles, places on its picture, which of its pictures."""
    f, part, *_ = KINDS[name]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(SCANS / f / f'{f}.gltf')); obs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and part in o.name]; o = obs[0]; bpy.context.view_layer.objects.active = o; [x.select_set(x is o) for x in bpy.context.scene.objects]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True) if o.parent is None else None; m = o.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_apply(modifier='t'); return o
def arrays(o):
    me = o.data; n = len(me.vertices); p = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', p); k = len(me.loops); v = np.empty(k, np.int32); me.loops.foreach_get('vertex_index', v); uv = np.empty(k * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); mat = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mat); M = np.array(o.matrix_world); p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; return p, v.reshape(-1, 3), uv.reshape(-1, 3, 2), mat
def reduced(o, want):
    q = o.copy(); q.data = o.data.copy(); bpy.context.scene.collection.objects.link(q); bpy.context.view_layer.objects.active = q; [x.select_set(x is q) for x in bpy.context.scene.objects]; m = q.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, want / len(q.data.polygons)); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); return q
def smooth_normals(p, f): # as on the fine scan, around every place
    a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; n = np.cross(b - a, c - a); out = np.zeros_like(p, dtype=np.float64); [np.add.at(out, f[:, k], n) for k in range(3)]; return out / (np.linalg.norm(out, axis=1)[:, None] + 1e-12)
def make(name):
    f, part, sheet, at, grid, wants, wide, sink, turn = KINDS[name]; o = scan(name); P, F, UV, MAT = arrays(o); mid = (P.min(0) + P.max(0)) / 2; low = P[:, 2].min(); rr = np.hypot(*(P - mid)[:, :2].T); k = wide / (np.percentile(rr, 90) if 'quiver' not in name else rr.max()); high = (P[:, 2].max() - low) * k; to = lambda p: (p - np.array([mid[0], mid[1], low + sink * (P[:, 2].max() - low)])) * k
    fine = to(P); N = smooth_normals(fine, F); tree = BVHTree.FromPolygons([tuple(x) for x in fine], F.tolist()); box = (np.floor(UV.reshape(-1, 2).mean(0) * grid) / grid, 1 / grid) if grid else (np.zeros(2), 1.); d = {}
    for l, want in enumerate(wants):
        q = reduced(o, want); p, t, uv, mat = arrays(q); p = to(p); S = G.Shape(0); seen = {}; layer = SHEETS[sheet]
        nn = np.zeros_like(p); reach = (.05 if l == 0 else .10) * wide
        for i, x in enumerate(p):
            near = tree.find_nearest_range(Vector(x), reach) or [tree.find_nearest(Vector(x))]; s = np.zeros(3); base = np.array(near[0][1])
            for h in near[:160]: s += np.array(h[1]) if h[1] @ Vector(base) > -.2 else 0
            nn[i] = s / (np.linalg.norm(s) + 1e-9)
        for j, tri in enumerate(t):
            row = []
            for c in range(3):
                u = (uv[j, c] - box[0]) / box[1]; key = (int(tri[c]), round(float(u[0]), 3), round(float(u[1]), 3))
                if key not in seen:
                    e = np.clip(u, .004, .996); w = place(name, mat[j], e, at); seen[key] = S.dot(p[tri[c]], nn[tri[c]], w, (1.05,) * 3, layer, 0, .0)
                row.append(seen[key])
            S.f.append(tuple(row))
        ao = np.array(G.shade(S)); z = np.array(S.p)[:, 2]; ao = ao * (.62 + .38 * np.clip((z + .02) / (.30 * high), 0, 1)); d.update({f'p{l}': S.p, f'n{l}': S.n, f'uv{l}': S.uv, f'c{l}': S.c, f'lay{l}': S.lay, f'flex{l}': S.flex, f'thin{l}': S.thin, f'f{l}': S.f, f'ao{l}': ao}); bpy.data.objects.remove(q); S0 = S if l == 0 else S0
    return S0, d, high * (1 - sink)
def place(name, mat, u, at):
    if name == 'quiver_a': return (u[0] * .5, .5 + u[1] * .5) if mat == 0 else (.5 + u[0] * .5, .5 + u[1] * .5) # its trunk above left, its leaves above right
    return ((at[0] + u[0]) * .5, 1 - (at[1] + 1 - u[1]) * .5)
if __name__ == '__main__':
    SIDE = {'boulder': 2, 'granite': 2, 'stump_a': 2, 'stump_c': 2, 'log_c': 2, 'root_plate': 2, 'quiver': 3}; G.SHAPES = G.HOLD / 'shapes'; G.SHAPES.mkdir(exist_ok=True); names = list(KINDS)
    for sheet in SHEETS:
        f = G.LEAF / f'{sheet}.png'; SHEET = np.zeros((T, T, 3), np.uint8)
        for n, (s, part, sh, at, grid, *_r) in KINDS.items():
            if sh != sheet: continue
            if n == 'quiver_a': cell(Image.open(picture(s, 'trunk')), (0, 0)); cell(Image.open(picture(s, 'leaf')), (1, 0)); continue
            im = Image.open(picture(s))
            if grid: G.ONLY = G.ONLY; o = scan(n); uv = arrays(o)[2].reshape(-1, 2).mean(0); c = np.floor(uv * grid); w, h = im.size; im = im.crop((round(c[0] * w / grid), round((grid - 1 - c[1]) * h / grid), round((c[0] + 1) * w / grid), round((grid - c[1]) * h / grid)))
            cell(im, at, grey=.72 if s == 'rock_moss_set_01' else .25 if sh in ('crag', 'granite') else 0., light=1.16 if s == 'rock_moss_set_01' else 1.)
        if sheet == 'quiver': cell(Image.open(picture('quiver_tree_02')), (1, 1)); cell(Image.open(picture('quiver_tree_01', 'trunk')), (0, 1))
        a = SHEET.astype(np.float32); Image.fromarray(np.dstack([SHEET, np.full((T, T), 255, np.uint8)])).save(f)
    G.FILES.update({12: 'crag', 13: 'stumps'})
    for name in names:
        f = G.SHAPES / f'{name}.npz'
        if f.exists() and not (G.ONLY and name in G.ONLY): continue
        if G.ONLY and name not in G.ONLY: continue
        G.FILES[SHEETS[KINDS[name][2]]] = KINDS[name][2]; S, d, high = make(name); wide = 2 * max(np.abs(np.array(S.p)[:, :2]).max() * 1.02, .3) if 'quiver' not in name else 2 * np.hypot(*np.array(S.p)[:, :2].T).max() * 1.02; top = float(np.array(S.p)[:, 2].max()) * 1.03; np.savez_compressed(f, wide=wide, high=top, **{k: np.array(v) for k, v in d.items()}); views = next(v for k, v in SIDE.items() if name.startswith(k)); px = 78 if 'quiver' in name else 62; w, h = [2 * max(12, round(x * px / 2)) for x in (wide, top)]
        for i in range(views): own, above, front = G.pictures(G.turned(S, i / views * math.tau + .4), wide, top, w, h, name); np.savez_compressed(G.HOLD / f'{name}-{i}-{w}x{h}.npz', own=own, above=above, front=front, wide=wide, high=top)
        print(name, len(d['f0']), len(d['f1']), 'triangles, ao', round(float(np.mean(d['ao0'])), 2), 'wide', round(float(wide), 2), 'high', round(top, 2), (w, h), flush=True)
    if not G.ONLY or 'write' in G.ARG: G.write({n: ({'trunk': 0} if 1 else {}) for n in names}, lambda lay: lay)
