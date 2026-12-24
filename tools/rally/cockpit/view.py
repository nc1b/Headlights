import json, subprocess, sys, numpy as np
from PIL import Image
sys.path.insert(0, '../cockpit'); import film
OUT = '../out/'
SETS = {k: json.load(open(f'raw/{k}.json')) for k in ('cabin', 'wheel', 'driver')}
# groups of the 24 lobes (0 ahead, clockwise; low, middle, high): 0 ahead, 1 left, 2 right, 3 behind and below; weight = how bright the wood around the road is there compared with its group
GROUP = [3] * 8 + [0, 0, 2, 2, 3, 1, 1, 0] * 2
WEIGHT = [.055, .040, .018, .030, .055, .030, .018, .040,  .20, .085, .055, .080, .20, .080, .055, .085,  .37, .27, .17, .24, .37, .24, .17, .27]
def pick(name, want):  # triangles of the draws that want(node, draw) says
    ix = np.fromfile(f'raw/{name}.i', np.uint32); out = []
    for n in SETS[name]['nodes']:
        for d in n['draws']:
            if want(n['name'], d): out.append(ix[d['first']:d['first'] + d['count']])
    (np.concatenate(out) if out else np.zeros(0, np.uint32)).tofile(f'raw/{name}.use'); return sum(len(o) for o in out) // 3
def run(tag, eye, to, th, tv, W, H, ss=2, sets=('cabin', 'wheel', 'driver'), mode=0):
    t = [f'{W} {H} {ss} {eye[0]} {eye[1]} {eye[2]} {to[0]} {to[1]} {to[2]} {th} {tv} {mode}'] + [f'{g} {w}' for g, w in zip(GROUP, WEIGHT)] + [str(len(sets))]
    for s in sets: m = SETS[s]; t.append(f"{s} {m['atlas']} {m['atlas'] // 2} {m['fillScale']} {m.get('emitScale', 0)} " + ' '.join(str(x) for x in m['prtScale']))
    open(f'raw/{tag}.cfg', 'w').write('\n'.join(t)); subprocess.run(['./cockpit', f'raw/{tag}.cfg', f'raw/{tag}.raw'], check=True); return np.fromfile(f'raw/{tag}.raw', np.float32).reshape(H, W, 20)
SKY = np.array([.93, .97, 1.09])
def light(a, front=1, left=1, right=1, back=1, fill=.28, emit=1): return sum(a[..., k * 3:k * 3 + 3] * (np.array(c) * (SKY if k < 4 else 1)) for k, c in enumerate((front, left, right, back, fill, emit)))
HERO = ([.250, -1.000, 1.240], [-.170, .685, .972])
