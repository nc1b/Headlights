# The cabin that stands still, seen from two places: colour under a normal light, and which share of it comes from where.  python3 still.py <seat|side> <spp side>
import sys; sys.path.insert(0, '.'); from view import *
S0 = [1, 1, 1, 1, .28, .1]
VIEWS = {'side': dict(eye=HERO[0], to=HERO[1], th=.90, tv=.56, px=1280), 'seat': dict(eye=[-.365, -.30, 1.155], to=[-.365, 1.0, .93], th=1.04, tv=.66, px=1120)}
def still(name, ss):
    v = VIEWS[name]; W = int(v['th'] * 2 * v['px'] / 16 + .5) * 16; H = int(v['tv'] * 2 * v['px'] / 16 + .5) * 16
    pick('cabin', lambda n, d: d.get('lod', 0) == 0 and d['kind'] == 'opaque' and not d['name'].endswith('_far') and n not in ('shifter', 'handbrake')); pick('wheel', lambda n, d: n == 'body' and d['kind'] == 'opaque' and not d['name'].endswith('_far')); a = run('still_' + name, v['eye'], v['to'], W / 2 / v['px'], H / 2 / v['px'], W, H, ss, sets=('cabin', 'wheel')); np.save(f'raw/still_{name}.npy', a.astype(np.float16)); print(name, W, H); return a
if __name__ == '__main__': still(sys.argv[1], int(sys.argv[2]))
