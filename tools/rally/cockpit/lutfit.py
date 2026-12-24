import sys; sys.path.insert(0, '.'); import numpy as np, film
from film import *
rng = np.random.default_rng(1)
# a smaller basic table
def small(n):
    q = np.linspace(0, 63, n); i = np.minimum(q.astype(int), 62); f = q - i; t = LUT
    for ax in range(3): t = np.moveaxis(np.moveaxis(t, ax, 0)[i] * (1 - f)[:, None, None, None] + np.moveaxis(t, ax, 0)[i + 1] * f[:, None, None, None], 0, ax)
    return t
def look3(t, u): # trilinear, table[b][g][r]
    n = t.shape[0]; p = np.clip(u, 0, 1) * (n - 1); i = np.minimum(p.astype(int), n - 2); f = p - i; o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + t[i[:, 2] + c, i[:, 1] + b, i[:, 0] + a] * ((f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2]))[:, None]
    return o
# colours as they occur: grey to fairly strong, seven stops down to four stops up
l = 2 ** rng.uniform(-9, 5, 60000) * .18; ch = 2 ** (rng.normal(0, .55, (60000, 3))); x = (l[:, None] * ch / ch.mean(1, keepdims=True)).astype(np.float32)
def zof(x, look): 
    e = layers(x, {**look, 'ev': 0}); w = np.array(T['weights']); w = np.array([w[0], w[1], 1 - w[0] - w[1]]); l = (e @ w)[:, None]; k = 1 + (look['contrast'] - 1) * T['contrast']; cp = T['couple'][0] + T['couple'][1] * (look['sat'] - 1); z = k * (e + cp * np.clip((T['fade'][0] - l) / T['fade'][1], 0, 1) * (e - l)); up = z > 0; q = z * np.where(up, 1 / T['b'], 1 / T['a']); return T['zero'] + np.where(up, T['above'], T['below']) * q / np.sqrt(1 + q * q)
u = zof(x, HERO); true = np.clip(look3(LUT, u), 0, 1)
for n in (16, 24, 32): t = np.round(np.clip(small(n), 0, 1) * 255) / 255; d = np.abs(look3(t, u) - true) * 255; print('basic table', n, 'mean', d.mean().round(2), '99 %', np.percentile(d, 99).round(2), 'worst', d.max().round(1), n ** 3 * 3 // 1000, 'kB')
TM = 1.6
for n in (32, 48, 64):
    g = (np.arange(n) / (n - 1) * TM) ** 4; b_, g_, r_ = np.meshgrid(g, g, g, indexing='ij'); cube = np.clip(look3(LUT, zof(np.stack([r_, g_, b_], -1).reshape(-1, 3).astype(np.float32), HERO)), 0, 1).reshape(n, n, n, 3); t = np.clip(x, 0, None) ** .25 / TM; d = (look3(cube, t) - true) * 255; idx = np.clip(np.round(np.clip(t, 0, 1) * (n - 1) + rng.uniform(-.5, .5, t.shape)), 0, n - 1).astype(int); nn = (cube[idx[:, 2], idx[:, 1], idx[:, 0]] - true) * 255; print('table for the picture', n, 'mixed: mean', np.abs(d).mean().round(2), '99 %', np.percentile(np.abs(d), 99).round(2), '| nearest with noise: grain', nn.std().round(2), 'offset', nn.mean().round(2), n ** 3 * 4 // 1000, 'kB')
np.round(np.clip(small(24), 0, 1) * 255).astype(np.uint8).tofile('raw/game/film24.u8')
