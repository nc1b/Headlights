# Step 5: the pictures of the car.   python3 pack.py <quality>     -> raw/varg.webp (root of the colour), raw/varg-light.webp (half size: light that arrives / 1.25, gloss, clear coat; for lamps instead of the coat their own light)
import io, json, sys, numpy as np
from PIL import Image
a = np.load('raw/baked.npy'); W = a.shape[0]; have = a[..., 8] > .5; m = np.maximum(a[..., 8:], 1e-6); q = np.where(have[..., None], a[..., :8] / m, 0).astype(np.float32); L = json.load(open('raw/laid.json')); lamp = np.zeros((W, W), bool)
for p in L['parts']:
    if p['name'] in ('shell', 'wheel', 'inside'): continue
    uv = np.array(p['uv']) * W; t = np.array(p['tris'][:p['laid'] * 3]).reshape(-1, 3)
    for A, B, C in uv[t]:
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(A, B), C)).astype(int) - 2, 0); x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(A, B), C)).astype(int) + 2, W); lamp[y0:y1, x0:x1] |= True
q[..., 5] = np.where(lamp, np.clip(q[..., 7], 0, 1) ** .5, q[..., 5])
def grow(x, have, n):
    x = x.copy(); have = have.copy()
    for _ in range(n):
        s = np.zeros_like(x); w = np.zeros(have.shape, np.float32)
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): h = np.roll(have, d, (0, 1)); s += np.roll(x, d, (0, 1)) * h[..., None]; w += h
        new = ~have & (w > 0); x[new] = s[new] / w[new][:, None]; have = have | new
        if have.all(): break
    return x
q = grow(q, have, 24); c = np.sqrt(np.clip(q[..., :3], 0, 1)); half = lambda x: (x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]) / 4; l = half(np.stack([np.clip(q[..., 3] / 1.25, 0, 1), np.clip(q[..., 4], 0, 1), np.clip(q[..., 5], 0, 1)], -1))
for name, im, ql in (('varg', c, int(sys.argv[1])), ('varg-light', l, 80)): b = io.BytesIO(); Image.fromarray((im * 255 + .5).astype(np.uint8)).save(b, 'WEBP', quality=ql, method=6); open(f'raw/{name}.webp', 'wb').write(b.getvalue()); print(name, im.shape, len(b.getvalue()) // 1000, 'kB')
P = have & ~lamp & (q[..., 5] > .9); col = q[..., :3][P]; print('clean paint: white', np.median(col[col.min(1) > .4], 0).round(3), 'blue', np.median(col[(col[:, 2] > col[:, 0] * 1.6) & (col.max(1) < .2)], 0).round(3), 'red', np.median(col[(col[:, 0] > col[:, 1] * 4)], 0).round(3))
