"""tools/facades/pack.py <folder with what make.py, rooms.py and tools/coast/props.py have made> assets : all pictures of walls and of street furniture -> assets/walls.bin
"HPP1", length of the head, the head as JSON { meta, files: [[name, begins at, bytes] ...] }, then the files: one WebP of 1024 x 1024 for each picture, its mask as the fourth channel, and one with all reliefs, 256 x 256 each, eight in a row."""
import io, json, pathlib, struct, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
SRC, OUT = map(pathlib.Path, sys.argv[1:3]); Q = int(sys.argv[3]) if len(sys.argv) > 3 else 84
# name: metres wide and high, windows side by side and one above the other, what lies behind them (0 homes, 1 offices, 2 shops), how many are lit at night
WALLS = dict(deco=(12, 6.6, 4, 2, 0, .42), fins=(12, 6.6, 4, 2, 0, .42), casa=(10, 6.8, 2, 2, 0, .45), condo=(12, 6.2, 4, 2, 0, .45), curtain=(12, 7.4, 8, 2, 1, .34), grid=(12, 6.8, 6, 2, 1, .30), brick=(10, 6.6, 4, 2, 0, .42), motel=(9, 5.9, 2, 2, 0, .45), shops=(12, 4.2, 2, 1, 2, .92), cafe=(12, 4.2, 2, 1, 2, .95), lobby=(12, 4.2, 2, 1, 2, .95), arcade=(12, 4.2, 3, 1, 2, .85), service=(12, 4.2, 1, 1, 1, .2), office=(12, 4.2, 2, 1, 2, .7), plain=(8, 8, 1, 1, 0, 0), side=(12, 6.6, 4, 2, 0, .3), stream=(12, 6.6, 6, 2, 0, .42), loft=(10, 6.8, 3, 2, 0, .45), coral=(12, 7.2, 3, 1, 1, .3), garage=(12, 6.0, 1, 1, 1, 0), shops2=(12, 4.2, 2, 1, 2, .92), shops3=(12, 4.2, 2, 1, 2, .85))
names = [n for n in WALLS if (SRC / f'{n}.color.png').exists()]; props = [f'props{i}' for i in range(1, 9) if (SRC / f'props{i}.png').exists()]; relief = np.zeros((256 * -(-len(names) // 8), 2048), np.uint8)
def webp(a, **k): f = io.BytesIO(); Image.fromarray(a).save(f, 'WEBP', method=6, **k); return f.getvalue()
def wall(n): c = np.asarray(Image.open(SRC / f'{n}.color.png').convert('RGB')); m = np.asarray(Image.open(SRC / f'{n}.mask.png').convert('L')); return n, webp(np.dstack([c, m]), quality=Q, alpha_quality=100, exact=False)
def flat(n): return n, webp(np.asarray(Image.open(SRC / f'{n}.png').convert('RGB').resize((1024, 1024), Image.LANCZOS)), quality=Q)
for i, n in enumerate(names): r = np.asarray(Image.open(SRC / f'{n}.relief.png').convert('L').resize((256, 256), Image.BOX)).astype(int); r = (r + 1) // 2 * 2; relief[i // 8 * 256:i // 8 * 256 + 256, i % 8 * 256:i % 8 * 256 + 256] = np.clip(r, 0, 255)
with ThreadPoolExecutor(4) as ex: jobs = [ex.submit(wall, n) for n in names] + [ex.submit(flat, n) for n in ('rooms', 'stores', *props)] + [ex.submit(lambda: ('relief', webp(relief, lossless=True, quality=100)))]; blobs = [j.result() for j in jobs]
plain = np.asarray(Image.open(SRC / 'plain.color.png').convert('RGB') if (SRC / 'plain.color.png').exists() else Image.new('RGB', (8, 8), (180, 180, 180))).astype(np.float32) / 255; bright = float((plain ** 2).sum(2).mean()); at = 0; files = []
for n, b in blobs: files.append([n, at, len(b)]); at += len(b)
meta = dict(props=props, names=names, sizes=[list(WALLS[n]) for n in names], plain=1 / bright); head = json.dumps(dict(meta=meta, files=files), separators=(',', ':')).encode(); (OUT / 'walls.bin').write_bytes(b'HPP1' + struct.pack('<I', len(head)) + head + b''.join(b for _, b in blobs)); print('walls.bin', (OUT / 'walls.bin').stat().st_size // 1024, 'kB;', ', '.join(f'{n} {len(b) // 1024}' for n, b in blobs))
