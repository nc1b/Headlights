# Step 2: throws away what is never seen, lays the rest out on one new picture.   ../venv/bin/python unwrap.py W H
import json, subprocess, sys, numpy as np, xatlas
W, H = int(sys.argv[1]), int(sys.argv[2]); parts = json.load(open('raw/parts.json')); V = {s: np.fromfile(f'raw/{s}.v', np.float32).reshape(-1, 12) for s in ('driver', 'wheel', 'cabin')}
seat = np.concatenate([np.full(len(p['tris']) // 3, p['seat'], np.uint8) for p in parts]); seat.tofile('raw/seats.u8'); cab = json.load(open('raw/cabin.json')); wh = json.load(open('raw/wheel.json')); soup = []
for s, m, ok in (('cabin', cab, lambda n: n not in ('shifter', 'handbrake')), ('wheel', wh, lambda n: n == 'body')):
    ix = np.fromfile(f'raw/{s}.i', np.uint32)
    for n in m['nodes']:
        if ok(n['name']): soup += [V[s][ix[d['first']:d['first'] + d['count']], :3] for d in n['draws'] if d.get('lod', 0) == 0 and d['kind'] in ('opaque', 'screen', 'led')]
np.concatenate(soup).astype(np.float32).tofile('raw/cabin.soup'); subprocess.run(['./vis', 'raw/poses.bin', 'raw/seats.u8', 'raw/cabin.soup', 'raw/vis.i32'], check=True)
cnt = np.fromfile('raw/vis.i32', np.int32).reshape(2, -1); at = 0; atlas = xatlas.Atlas(); keep = []
# how fine each part has to be: pixels it covers on the screen against its real size
for p in parts:
    n = len(p['tris']) // 3; c = cnt[:, at:at + n]; t = np.array(p['tris']).reshape(-1, 3); see = c.max(0) > 0; near = np.zeros(t.max() + 1, bool); near[t[see].ravel()] = True; ok = see | (near[t].all(1)); q = V[p['set']][:, :3]; e1, e2 = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]; area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2; big = c.max(0) >= 6; dens = np.sqrt(np.percentile(c.max(0)[big] / np.maximum(area[big], 1e-9), 60)) if big.any() else 500; at += n; keep.append((p, t[ok], c[:, ok], dens)); print(p['set'], p['node'], n, '->', ok.sum(), 'seen from the side', (c[0] > 0).sum(), 'from the seat', (c[1] > 0).sum(), 'pixels per m', round(float(dens)))
WANT = {'gloves': 1.0, 'cloth': .85, 'body': .6, 'head': 1.05, 'lead': .6, 'hands': .95, 'paddle_l': .8, 'paddle_r': .8, 'shifter': .8, 'handbrake': .7}
for p, t, c, dens in keep:
    k = min(dens, 2600) * WANT[p['node']]; u, inv = np.unique(t, return_inverse=True); atlas.add_mesh((V[p['set']][u, :3] * k).astype(np.float32), inv.reshape(-1, 3).astype(np.uint32), V[p['set']][u, 3:6].astype(np.float32))
co = xatlas.ChartOptions(); co.max_iterations = 2; co.max_cost = 3.5; co.normal_deviation_weight = 1.2; po = xatlas.PackOptions(); po.padding = 3; po.bilinear = True; po.resolution = W; po.bruteForce = False; po.texels_per_unit = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0; atlas.generate(co, po); print('picture', atlas.width, atlas.height, 'pieces', atlas.chart_count, 'used', round(atlas.utilization, 3))
out = {'W': int(atlas.width), 'H': int(atlas.height), 'parts': []}
for i, (p, t, c, dens) in enumerate(keep):
    vm, ix, uv = atlas[i]; u = np.unique(t); side, own = c[0] > 0, c[1] > 0; out['parts'].append({'set': p['set'], 'node': p['node'], 'tag': p['tag'], 'seat': p['seat'], 'visor': p['visor'], 'from': u[vm].tolist(), 'uv': uv.astype(float).round(6).tolist(), 'tris': ix.ravel().tolist(), 'own': (c[1] > 0).astype(int).tolist(), 'side': (c[0] > 0).astype(int).tolist()})
json.dump(out, open('raw/laid.json', 'w')); print('corners', sum(len(q['from']) for q in out['parts']), 'triangles', sum(len(q['tris']) // 3 for q in out['parts']))
