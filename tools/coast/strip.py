"""Puts pictures of the shapes from scans.py on the sheet with the plants of the wood, where there is room between them, so that stones, stumps and desert trees can be seen in the distance.      python3 tools/coast/strip.py <hold of scans.py> assets"""
import json, pathlib, re, sys
import numpy as np
from PIL import Image
HOLD, OUT = map(pathlib.Path, sys.argv[1:3]); meta = json.loads((OUT / 'flora.bin').read_text()); W, H = meta['size']; K = meta['kinds']
im = np.asarray(Image.open(OUT / 'flora.webp').convert('RGBA')).copy(); light = np.asarray(Image.open(OUT / 'flora-light.webp').convert('RGB')).copy(); shots = {}
for f in sorted(HOLD.glob('*.npz')): n, i, s = re.fullmatch(r'(\w+)-(\d+)-(\d+x\d+)', f.stem).groups(); shots.setdefault(n, []).append(f)
for n in shots:
    for p, x, y, w, h in K.pop(n, {'at': []})['at']: y += p * 2048; im[y:y + h, x:x + w] = 0; [light.__setitem__((slice(y // 2, (y + h) // 2), slice(x // 2 + c * W // 2, (x + w) // 2 + c * W // 2)), 0) for c in range(3)]
used = np.zeros((H // 2, W // 2), bool)
for k in K.values():
    for p, x, y, w, h in k['at']: y += p * 2048; used[max(0, y // 2 - 1):(y + h + 1) // 2 + 1, max(0, x // 2 - 1):(x + w + 1) // 2 + 1] = True
def room(w, h): # the first free place, from above; in halves
    s = np.zeros((H // 2 + 1, W // 2 + 1), np.int32); s[1:, 1:] = used.cumsum(0).cumsum(1); a, b = h // 2 + 2, w // 2 + 2; q = s[a:, b:] - s[:-a, b:] - s[a:, :-b] + s[:-a, :-b]; q[1024 - a:1024] = 1; at = np.argwhere(q == 0); y, x = at[0]; used[y:y + a, x:x + b] = True; return (x + 1) * 2, (y + 1) * 2
for n, fs in sorted(shots.items(), key=lambda t: -int(t[1][0].stem.split('x')[-1])):
    k = K[n] = {'wide': 0, 'high': 0, 'low': 0, 'tree': 1, 'leaf': 'none', 'at': []}
    for f in fs:
        q = np.load(f); own, above, front = q['own'], q['above'], q['front']; h, w = above.shape; x, y = room(w, h); al = own[..., 3]; rgb = own[..., :3] / np.maximum(al, 1e-4)[..., None]; im[y:y + h, x:x + w, :3] = np.clip(np.clip(rgb / .7, 0, 1) ** (1 / 2.2) * 255 + .5, 0, 255); im[y:y + h, x:x + w, 3] = np.clip(al * 255 + .5, 0, 255)
        for c, v in enumerate((above, front, np.zeros_like(above))): v = np.sqrt(np.clip(v / np.maximum(al, 1e-4), 0, 1)) * (al > .03); light[y // 2:(y + h) // 2, x // 2 + c * W // 2:(x + w) // 2 + c * W // 2] = (v.reshape(h // 2, 2, w // 2, 2).max((1, 3)) * 255)[..., None]
        k['at'].append([int(y // 2048), int(x), int(y % 2048), w, h]); k['wide'], k['high'] = round(float(q['wide']), 3), round(float(q['high']), 3)
Image.fromarray(im, 'RGBA').save(OUT / 'flora.webp', quality=90, method=6, exact=True, alpha_quality=95); Image.fromarray(light).save(OUT / 'flora-light.webp', quality=84, method=6); (OUT / 'flora.bin').write_text(json.dumps(meta, separators=(',', ':'))); print({f: (OUT / f).stat().st_size // 1024 for f in ('flora.webp', 'flora-light.webp', 'flora.bin')}, len(shots), 'new kinds, last at', y)
