# Step 2: everything on one new picture. Crumbs get no place of their own there, they take the colour of the spot they touch.   ../venv/bin/python unwrap.py <size> <texels per metre> <out.json>
import json, sys, numpy as np, xatlas
W, K = int(sys.argv[1]), float(sys.argv[2]); parts = [p for p in json.load(open('raw/parts.json')) if p['level'] >= 0 and p['name'] != 'glass']; V = {s: np.fromfile(f'../cockpit/raw/{s}.v', np.float32).reshape(-1, 12) for s in ('exterior', 'cabin')}
D = {'wheel': (1.3, .8), 'inside': (.36, .2)}; LEAST = {'shell': (8, 45), 'wheel': (2, 5), 'inside': (30, 80)}
def lay(meshes):
    atlas = xatlas.Atlas()
    for v, t, n in meshes: atlas.add_mesh(v, t, n)
    co = xatlas.ChartOptions(); co.max_iterations = 2; co.max_cost = 6; co.normal_deviation_weight = .8; co.normal_seam_weight = 1.0; co.straightness_weight = 3.0; po = xatlas.PackOptions(); po.padding = 3; po.bilinear = True; po.resolution = W; po.bruteForce = False; po.texels_per_unit = K; atlas.generate(co, po); return atlas
def mesh(p, t): u, inv = np.unique(t, return_inverse=True); k = D.get(p['name'], (1., .30))[p['level']]; return u, ((V[p['set']][u, :3] * k).astype(np.float32), inv.reshape(-1, 3).astype(np.uint32), V[p['set']][u, 3:6].astype(np.float32))
def pieces(t, n):
    pa = np.arange(n)
    def find(x):
        while pa[x] != x: pa[x] = pa[pa[x]]; x = pa[x]
        return x
    for a, b, c in t: r = find(a); pa[find(b)] = r; pa[find(c)] = r
    return np.array([find(a) for a in t[:, 0]])
T = [np.array(p['tris']).reshape(-1, 3) for p in parts]; first = lay([mesh(p, t)[1] for p, t in zip(parts, T)]); keep = []
for i, (p, t) in enumerate(zip(parts, T)):
    vm, ix, uv = first[i]; u, _ = mesh(p, t); g = u[vm][ix]; q = V[p['set']][:, :3]; ar = np.linalg.norm(np.cross(q[g[:, 1]] - q[g[:, 0]], q[g[:, 2]] - q[g[:, 0]]), axis=1) / 2; _, c = np.unique(pieces(ix, len(vm)), return_inverse=True); A = np.bincount(c, ar)[c]; keep.append((g[A >= LEAST.get(p['name'], (1, 4))[p['level']] * 1e-4], g[A < LEAST.get(p['name'], (1, 4))[p['level']] * 1e-4]))
atlas = lay([mesh(p, k[0])[1] for p, k in zip(parts, keep)]); print('pieces', first.chart_count, '->', atlas.chart_count); out = {'W': W, 'H': W, 'parts': []}
# xatlas lays them out wastefully: once more, close together
import subprocess; tag = sys.argv[3].split('/')[-1]; job = []; laid = []
for i, p in enumerate(parts):
    vm, ix, uv = atlas[i]; xy = uv * [atlas.width, atlas.height]; _, c = np.unique(pieces(ix, len(vm)), return_inverse=True); laid.append((xy.copy(), c, ix)); o = np.argsort(c, kind='stable'); cut = np.flatnonzero(np.diff(c[o])) + 1
    for g in np.split(o, cut): job.append((i, g))
with open(f'raw/{tag}.fit', 'wb') as f:
    f.write(np.int32(len(job)).tobytes())
    for i, g in job: f.write(np.int32(len(g)).tobytes()); f.write(laid[i][0][laid[i][2][g]].astype(np.float32).tobytes())
print(subprocess.run(['./fit', f'raw/{tag}.fit', f'raw/{tag}.out', str(W), '2'], check=True, capture_output=True, text=True).stdout.strip()); res = np.fromfile(f'raw/{tag}.out', np.int32).reshape(-1, 3)
new = [np.zeros_like(l[0]) for l in laid]
for (i, g), (r, x, y) in zip(job, res):
    vs = np.unique(laid[i][2][g]); q = laid[i][0][vs]; X, Y = [(q[:, 0], q[:, 1]), (-q[:, 1], q[:, 0]), (-q[:, 0], -q[:, 1]), (q[:, 1], -q[:, 0])][r]; new[i][vs] = np.stack([X - X.min() + x + .5, Y - Y.min() + y + .5], 1)
for i, p in enumerate(parts):
    vm, ix, uv = atlas[i]; uv = new[i] / W; u, _ = mesh(p, keep[i][0]); fr = u[vm].tolist(); uvs = uv.astype(float).round(6).tolist(); tris = ix.ravel().tolist(); q = V[p['set']][:, :3]; crumbs = keep[i][1]
    if len(crumbs):
        own = q[np.array(fr)]; at = {}
        for t in crumbs: # the nearest corner that has a place in the picture
            m = q[t].mean(0); d = ((own - m) ** 2).sum(1); near = int(d.argmin())
            for v in t:
                k = (int(v), near)
                if k not in at: at[k] = len(fr); fr.append(int(v)); uvs.append(uvs[near])
                tris.append(at[k])
    out['parts'].append({'name': p['name'], 'set': p['set'], 'level': p['level'], 'from': fr, 'uv': uvs, 'tris': tris, 'laid': len(ix)})
json.dump(out, open(sys.argv[3], 'w')); print('corners', sum(len(q['from']) for q in out['parts']), 'triangles', sum(len(q['tris']) // 3 for q in out['parts']))
