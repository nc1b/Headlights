import json, struct, subprocess, sys, numpy as np
from PIL import Image
sys.path.insert(0, '../cockpit'); D = json.load(open('raw/veg.json')); T = D['table']; OUT = '../out/'
class Rnd:
    def __init__(s, n): s.r = np.random.default_rng(n)
    def __call__(s, a=0., b=1.): return float(s.r.uniform(a, b))
def one(name, x, y, z, turn, scale, rnd, lod=0, what='leaf', bright=1., lean=0., tint=None):
    t = T[name]; first, count = t['lods'][min(lod, len(t['lods']) - 1)][what]; v = t.get('vary') or dict(tint0=[1, 1, 1], tint1=[1, 1, 1], bright=[1, 1]); r = rnd(); c = [(a + (b - a) * r) * (v['bright'][0] + (v['bright'][1] - v['bright'][0]) * rnd()) * bright * (tint[k] if tint else 1) for k, (a, b) in enumerate(zip(v['tint0'], v['tint1']))]; return struct.pack('<ii9f', first, count, x, y, z, turn, scale, *c, lean) if count else b''
def run(jobs, tag='x'):  # jobs: dict(w, h, wide, high, low, elev, shade, vis, ss, ones)
    b = [struct.pack('<i', len(jobs))]
    for j in jobs: o = b''.join(j['ones']); b.append(struct.pack('<iiiifffffi', j['w'], j['h'], j.get('ss', 4), len(o) // 44, j['wide'], j['high'], j.get('low', 0.), j.get('elev', 0.), j.get('shade', .55), j.get('vis', 1)) + o)
    open(f'raw/{tag}.job', 'wb').write(b''.join(b)); subprocess.run(['./shoot', 'raw/veg.f32', 'raw/bark.rgb', f'raw/{tag}.job', f'raw/{tag}.out'], check=True); a = np.fromfile(f'raw/{tag}.out', np.float32); at = 0; res = []
    for j in jobs: n = j['w'] * j['h'] * 7; res.append(a[at:at + n].reshape(j['h'], j['w'], 7)); at += n
    return res
