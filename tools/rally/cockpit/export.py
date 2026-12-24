# Step 4: pictures and numbers for the game.   python3 export.py
import sys; sys.path.insert(0, '.'); from pack import *; from still import VIEWS
O = 'raw/game/'; os.makedirs(O, exist_ok=True); L = json.load(open('raw/laid.json')); size = {}
def save(name, data): open(O + name, 'wb').write(data); size[name] = len(data)
def shares(sh, cov): h2 = half(np.concatenate([sh * cov[..., None], cov[..., None]], -1)); return grow(h2[..., :6] / np.maximum(h2[..., 6:], 1e-4), h2[..., 6] > .02, 8)
# ---- moving parts
a = np.load('raw/moving.npy'); c, sh, cov = split(a); cov = np.minimum(cov, 1); c = grow(c, cov > .3, 10); save('cockpit.webp', webp(enc(c), 86)); save('cockpit-light.webp', webp(tiles(grow(shares(sh, (cov > .3).astype(np.float32)), np.ones((L['H'] // 2, L['W'] // 2)), 1)), 72))
# ---- the cabin that stands still; what is open below the windows is the dark under the seats
views = {}
for n, low in (('side', -.235), ('seat', -.31)):
    a = np.load(f'raw/still_{n}.npy'); H, W = a.shape[:2]; c, sh, cov = split(a); y = -((np.arange(H) + .5) - H / 2) / VIEWS[n]['px']; dark = (y < low)[:, None] & (cov < .999); lit = grow(c, cov > .02, 6); k = np.where(dark, cov, 1)[..., None]; c = lit * k; cov = np.where(dark, 1, cov); save(f'{n}.webp', webp(enc(c), 90, use_sharp_yuv=True)); save(f'{n}-light.webp', webp(tiles(shares(sh, np.maximum(cov, 1e-3))), 78)); save(f'{n}-edge.webp', webp((cov * 255 + .5).astype(np.uint8), 100, lossless=True)); views[n] = dict(eye=[round(float(x), 5) for x in VIEWS[n]['eye']], to=[round(float(x), 5) for x in VIEWS[n]['to']], w=W, h=H, px=VIEWS[n]['px']); print(n, W, H)
json.dump(views, open('raw/views.json', 'w')); print({k: f'{v // 1000} kB' for k, v in size.items()}, 'together', sum(size.values()) // 1000, 'kB')
