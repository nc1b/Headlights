# The masks of RallyBench's road on an even grid: d -4..4 m, s every 8 cm.   python3 masks.py
import json, numpy as np
R = 'raw/'; v = np.fromfile(R + 'road_vb.bin', np.uint8).reshape(-1, 36); ch = np.fromfile(R + 'road_chunks.bin', np.float32).reshape(-1, 8); m = json.load(open(R + 'road.json')); rows, cols = m['rows'], m['cols']; per = rows * cols; n = len(ch); v = v[:n * per]
ds = v[:, 12:20].copy().view(np.float32).reshape(n, rows, cols, 2); q = v[:, 20:28].copy().view(np.int16).reshape(n, rows, cols, 4) / 32767.; u = v[:, 28:33].reshape(n, rows, cols, 5) / 255.
M = np.concatenate([q * [m['waterMax'], 4, 4, 4], u], -1).astype(np.float32); print('chunks', n, 'd', ds[..., 0].min(), ds[..., 0].max(), 's', ds[..., 1].min(), ds[..., 1].max()); print('row s spread', np.ptp(ds[0, 5, :, 1]), 'ds', np.diff(ds[0, :4, 0, 1]))
D = np.arange(-4, 4.0001, .02); out = np.zeros((n * (rows - 1) + 1, len(D), 9), np.float32); S = np.zeros(n * (rows - 1) + 1)
for c in range(n):
    for r in range(rows if c == n - 1 else rows - 1):
        d = ds[c, r, :, 0]; o = np.argsort(d); i = c * (rows - 1) + r; S[i] = ds[c, r, cols // 2, 1]
        for k in range(9): out[i, :, k] = np.interp(D, d[o], M[c, r, o, k])
np.savez('raw/masks.npz', D=D.astype(np.float32), S=S.astype(np.float32), M=out); print(out.shape, 'names water over patch line dirt cracks needles moss fat')
for k, nm in enumerate('water over patch line dirt cracks needles moss fat'.split()): print(nm, np.percentile(out[..., k], [1, 25, 50, 75, 99]).round(3))
on = out[..., 1] < 0; w = (out[..., 0] > 0) & on; L = int(64 / .12); c = np.convolve(w.sum(1), np.ones(L), 'valid') / np.convolve(on.sum(1), np.ones(L), 'valid'); print('share of puddles over 64 m from s:', [(round(float(S[i])), round(float(c[i]), 3)) for i in range(0, len(c), 400)])
