# puffs.py out.webp : sixteen clouds of dust and smoke, 4 x 4 of 128 x 128 points. Each is a heap of soft balls in a block of air, torn by noise and seen from one side.
# Red: how much one sees of it. Green: how much light from above reaches what one sees. Blue: the same for light from the left.
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
N, T = 96, 128
ax = ((np.arange(N) + .5) / N * 2 - 1).astype(np.float32); X, Y, Z = np.meshgrid(ax, ax, ax, indexing='ij')  # x to the right, y away from us, z up
def noise(r, beta, low=1.5):  # soft noise in three directions, the same everywhere
    f = np.fft.fftfreq(N)[:, None, None]; g = np.fft.fftfreq(N)[None, :, None]; h = np.fft.rfftfreq(N)[None, None, :]; k = np.sqrt(f * f + g * g + h * h); k[0, 0, 0] = 1
    q = np.fft.irfftn(np.fft.rfftn(r.standard_normal((N, N, N))) * k ** -beta * (k > low / N), (N, N, N), axes=(0, 1, 2)); return (q / q.std()).astype(np.float32)
def puff(i):
    r = np.random.default_rng(900 + i); balls = [(np.array([0, 0, -.04]), .74)]
    for n, a, b in ((8, .36, .56), (22, .22, .36)):
        old = list(balls)
        for _ in range(n):
            c, R = old[r.integers(len(old))]; v = r.normal(size=3); v /= np.linalg.norm(v); q = r.uniform(a, b); p = c + v * (R * .66)
            if np.linalg.norm(p) + q * .66 < .95: balls.append((p, q))
    wx, wy, wz = [noise(r, 2.3, 2.5) * .05 for _ in range(3)]; d = np.zeros((N, N, N), np.float32)
    for c, R in balls: d += np.exp(-2.6 * ((X + wx - c[0]) ** 2 + (Y + wy - c[1]) ** 2 + (Z + wz - c[2]) ** 2) / (R * R)) * .55
    d = 1 - np.exp(-d); d = np.clip(d * (1 + .46 * noise(r, 1.9, 3)) - .17, 0, 1) * np.clip((1 - np.sqrt(X * X + Y * Y + Z * Z)) * 3.2, 0, 1) ** 1.3; k = 2.9 / N * 2
    up = np.exp(-k * 1.5 * (np.cumsum(d[:, :, ::-1], 2)[:, :, ::-1] - d)); left = np.exp(-k * 1.5 * (np.cumsum(d, 0) - d)); w = np.exp(-k * (np.cumsum(d, 1) - d)) * (1 - np.exp(-k * d)); a = w.sum(1)
    return np.stack([np.clip(a * 1.04, 0, 1), (w * up).sum(1) / np.maximum(a, 1e-4), (w * left).sum(1) / np.maximum(a, 1e-4)], 2)[:, ::-1].transpose(1, 0, 2)
def spread(im):  # light goes on where there is nothing, so that the smaller sizes stay clean
    q = np.asarray(Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((T - 6, T - 6), Image.BICUBIC)).astype(np.float32) / 255; o = np.zeros((T, T, 3), np.float32); o[3:-3, 3:-3] = q; have = (o[..., 0] > .03).astype(np.float32)
    mean = (o[..., 1:] * have[..., None]).sum((0, 1)) / have.sum()
    for _ in range(60):
        s = sum(np.roll(o[..., 1:] * have[..., None], v, x) for v, x in ((1, 0), (-1, 0), (1, 1), (-1, 1))); n = sum(np.roll(have, v, x) for v, x in ((1, 0), (-1, 0), (1, 1), (-1, 1))); g = (have == 0) & (n > 0); o[..., 1:] = np.where(g[..., None], s / np.maximum(n, 1)[..., None], o[..., 1:]); have = np.maximum(have, g)
    o[..., 1:] = np.where(have[..., None] > 0, o[..., 1:], mean); return o
def both(i): return spread(puff(i))
if __name__ == '__main__':
    out = np.zeros((4 * T, 4 * T, 3), np.uint8)
    with ProcessPoolExecutor(4) as p:
        for i, im in enumerate(p.map(both, range(16))): out[i // 4 * T:i // 4 * T + T, i % 4 * T:i % 4 * T + T] = np.clip(im * 255 + .5, 0, 255).astype(np.uint8)
    Image.fromarray(out).save(sys.argv[1], quality=90, method=6); print(sys.argv[1], round(len(open(sys.argv[1], 'rb').read()) / 1024), 'kB')
