# The sheets as files for the game: colour (with the fine light in it) + coverage, and the coarse light at half the size.   python3 pack.py [quality] [alpha quality]
import io, json, sys, numpy as np
from PIL import Image
S = np.load('raw/flora.npy').astype(np.float32); C = S[..., 6]; m = json.load(open('raw/flora.json')); H, W = C.shape; H = H // 32 * 32 + (32 if H % 32 else 0); S = np.concatenate([S, np.zeros((H - S.shape[0], W, 7), np.float32)], 0); C = S[..., 6]; m['size'] = [W, H]
# whatever grows below the trees stands on uneven ground, one plant nearer than the next: without this every clump would end in a straight line
R = np.random.RandomState(5)
for K in m['kinds'].values():
    if K['tree']: continue
    for page, x, y, w, h in K['at']:
        t = np.arange(w) / w; low = sum(R.rand() * np.sin(2 * np.pi * (n * t + R.rand())) for n in (2, 3, 5, 7)); low = (low - low.min()) / np.ptp(low); fine = np.convolve(R.rand(w + 8), np.ones(5) / 5, 'same')[4:-4]; cut = h * (.015 + .125 * low + .055 * fine); rows = np.arange(h)[:, None]; S[page * 2048 + y:page * 2048 + y + h, x:x + w] *= np.clip((h - cut[None] - rows) / 2, 0, 1)[..., None].astype(np.float32)
C = S[..., 6]
def half(x): return (x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]) / 4
def up(x): return np.repeat(np.repeat(x, 2, 0), 2, 1)
h = half(S); hc = np.maximum(h[..., 6:], 1e-4); L = np.where(h[..., 6:] > .004, h[..., 3:6] / hc, 0)
def grow(x, have, n):
    x = x.copy(); have = have.astype(np.float32)
    for _ in range(n):
        s = np.zeros_like(x); w = np.zeros_like(have)
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): s += np.roll(x * have[..., None], d, (0, 1)); w += np.roll(have, d, (0, 1))
        new = (have < .5) & (w > 0); x[new] = s[new] / w[new][:, None]; have[new] = 1
    return x
L = grow(L, h[..., 6] > .004, 6); c = S[..., :3] / np.maximum(C, 1e-3)[..., None]; u = S[..., 3] / np.maximum(C, 1e-3); fine = np.clip((u + .03) / (up(L[..., 0]) + .03), .35, 2.2)[..., None]; c = np.where(C[..., None] > .02, c * fine, 0); c = grow(c, C > .02, 6)
enc = lambda x: (np.clip(x / m['white'], 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8); rgba = np.concatenate([enc(c), (np.clip(C, 0, 1) * 255 + .5).astype(np.uint8)[..., None]], -1); light = np.concatenate([np.clip(np.sqrt(L[..., 0] / .7), 0, 1), np.clip(np.sqrt(L[..., 1] / 1.), 0, 1), L[..., 2]], 1); light = (light * 255 + .5).astype(np.uint8); m['up'], m['front'] = .7, 1.
q, aq = int(sys.argv[1]), int(sys.argv[2]); b = io.BytesIO(); Image.fromarray(rgba, 'RGBA').save(b, 'WEBP', quality=q, alpha_quality=aq, method=6); d = io.BytesIO(); Image.fromarray(light).save(d, 'WEBP', quality=70, method=6); open('raw/flora.webp', 'wb').write(b.getvalue()); open('raw/flora-light.webp', 'wb').write(d.getvalue()); json.dump(m, open('raw/flora-meta.json', 'w')); print(q, aq, rgba.shape, 'colour', len(b.getvalue()) // 1000, 'kB, light', len(d.getvalue()) // 1000, 'kB')
