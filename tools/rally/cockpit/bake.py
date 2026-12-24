import sys; sys.path.insert(0, '.'); from view import *; from pack import *
L = json.load(open('raw/laid.json')); W, H = L['W'], L['H']; V = {s: np.fromfile(f'raw/{s}.v', np.float32).reshape(-1, 12) for s in SETS}; order = ('cabin', 'wheel', 'driver'); buf = [np.int32(len(L['parts'])).tobytes()]
for p in L['parts']:
    s = p['set']; fr = np.array(p['from']); vv = np.concatenate([V[s][fr, :6], np.array(p['uv'], np.float32).reshape(-1, 2)], 1).astype(np.float32); t = np.array(p['tris'], np.uint32); ix = np.fromfile(f'raw/{s}.i', np.uint32); node = next(n for n in SETS[s]['nodes'] if n['name'] == p['node'])
    want = (lambda d: d['kind'] == 'visor') if p['visor'] else (lambda d: d['kind'] == 'opaque' and ('free' in d['name']) == (p['tag'] == 2) and ('held' in d['name']) == (p['tag'] == 1)); src = np.concatenate([ix[d['first']:d['first'] + d['count']] for d in node['draws'] if d.get('lod', 0) == 0 and want(d)]); nt = len(t) // 3
    buf += [np.array([order.index(s), len(vv), nt, len(src) // 3, p['visor'], 0], np.int32).tobytes(), vv.tobytes(), t.tobytes(), np.array(p['own'], np.uint8).tobytes(), src.astype(np.uint32).tobytes(), b'\0' * ((4 - nt % 4) % 4)]
for n in SETS: pick(n, lambda _, d: d.get('lod', 0) == 0 and d['kind'] == 'opaque')
run('t1', HERO[0], HERO[1], .9, .56, 64, 40, 1) # only for its .cfg: which sets there are, and the light
open('raw/job.bin', 'wb').write(b''.join(buf)); subprocess.run(['./rebake', 'raw/job.bin', str(W), str(H), sys.argv[1], 'raw/moving.raw', 'raw/t1.cfg'], check=True); a = np.fromfile('raw/moving.raw', np.float32).reshape(H, W, 20); np.save('raw/moving.npy', a.astype(np.float16)); print(W, H, 'covered', (a[..., 18] > 0).mean())
