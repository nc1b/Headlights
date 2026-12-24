"""The picture of the helmet: how much of the wearer's first colour and of the second one there is in every point, so that it can have any colours.    python3 pack.py <quality>
Only the side towards the camera of the film is sharp in the original: the other one is its mirror image, with the lettering turned the right way round."""
import sys
import numpy as np
from PIL import Image
N = 512; a = np.fromfile('raw/disc.f32', np.float32).reshape(N, N, 3).astype(float); hit = a[..., 0] >= 0
for _ in range(24): # colours run on over the edge
    if hit.all(): break
    q = np.where(hit[..., None], a, 0); s = sum(np.roll(q, d, x) for x in (0, 1) for d in (1, -1)); n = sum(np.roll(hit.astype(float), d, x) for x in (0, 1) for d in (1, -1)); new = ~hit & (n > 0); a[new] = s[new] / n[new][:, None]; hit |= new
a[~hit] = 0
CREAM, RED = np.array([.661, .622, .520]), np.array([.242, .0186, .0119])
G = np.array([[CREAM @ CREAM, CREAM @ RED], [CREAM @ RED, RED @ RED]]); I = np.linalg.inv(G); b = np.stack([a @ CREAM, a @ RED], -1); w = b @ I; w[..., 0] = np.where(w[..., 1] < 0, b[..., 0] / G[0, 0], w[..., 0]); w[..., 1] = np.where(w[..., 0] < 0, b[..., 1] / G[1, 1], w[..., 1]); w = np.clip(w, 0, 1.55)


def at(w, x, y): # between four points
    x, y = np.clip(x - .5, 0, N - 1.001), np.clip(y - .5, 0, N - 1.001); i, j = x.astype(int), y.astype(int); u, v = (x - i)[..., None], (y - j)[..., None]
    return (w[j, i] * (1 - u) + w[j, i + 1] * u) * (1 - v) + (w[j + 1, i] * (1 - u) + w[j + 1, i + 1] * u) * v


def middle(m, k): # the middle value of what is around, by counting: m is 0 or 1
    q = np.pad(m.astype(float), k, mode='edge').cumsum(0).cumsum(1); q = np.pad(q, ((1, 0), (1, 0))); n = 2 * k + 1; return (q[n:, n:] - q[:-n, n:] - q[n:, :-n] + q[:-n, :-n]) > n * n / 2


Y, X = np.mgrid[0:N, 0:N] + .5; dx, dy = X - N / 2, N / 2 - Y; r, az = np.hypot(dx, dy), np.degrees(np.arctan2(dx, dy)); az[az < -180] += 360 # 0 = to the front, 90 = to the right
clean = w.copy(); cream = np.median(w[405:440, 225:285].reshape(-1, 2), 0)
for x0, y0, x1, y1 in ((172, 402, 224, 440), (288, 402, 342, 440), (205, 462, 307, 478)): # somebody's name and blood group; the type of the helmet
    q = clean[y0:y1, x0:x1]; q[(q[..., 0] < cream[0] * .92) & (q[..., 1] < .35) | (q[..., 1] > .12) & (y0 < 450)] = cream
halden = (r > 190) & (r < 222) & (az > 36) & (az < 62) & middle(w[..., 0] > .5, 7); once = clean.copy(); once[halden & (w[..., 0] < cream[0] * .9)] = cream # stays on the right side
band = middle(w[..., 1] > .45, 10); inner = band.copy()
for _ in range(5): inner &= np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)
text = band & (r > 170) & (r < 232) & (az > 84) & (az < 121); small = band & (r > 96) & (r < 150) & (az > 112) & (az < 136) # VARG RALLY TEAM; NORDLYS
red = np.median(w[band & (w[..., 1] > .5) & (az > 84)], 0); once[text | small] = red
out = at(once, N / 2 + np.abs(dx), Y); out[dx > 0] = clean[dx > 0]; peak = (np.abs(az) < 62) & (r > 78) & (r < 152); out[peak] = clean[peak]
for m, lo, hi, a0, a1 in ((text, 170, 232, 84, 121), (small, 96, 150, 112, 136)): # the same letters, turned round the crown instead of mirrored
    mid = (a0 + a1) / 2; d = az + mid; z = (r > lo) & (r < hi) & (np.abs(d) < (a1 - a0) / 2); t = np.radians(d + mid); px, py = N / 2 + r * np.sin(t), N / 2 - r * np.cos(t); k = np.where(m & inner, np.clip((w[..., 0] - .12) / .5, 0, 1), 0); k = at(np.dstack([k, k]), px, py)[..., 0] * z; out = out * (1 - k[..., None]) + cream * k[..., None]
rgb = np.sqrt(np.clip(np.dstack([out, np.zeros((N, N))]) / 1.6, 0, 1)) * 255 # as in clothes.webp: own colour, trim, white
im = Image.fromarray((rgb + .5).astype(np.uint8)); im.save('raw/helmet.webp', quality=int(sys.argv[1]), method=6, use_sharp_yuv=True); import os; print('helmet.webp', os.path.getsize('raw/helmet.webp'), 'bytes')
if len(sys.argv) > 2: v = (np.asarray(Image.open('raw/helmet.webp').convert('RGB')) / 255.) ** 2 * 1.6; c = v[..., :1] * CREAM + v[..., 1:2] * RED; Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(sys.argv[2], quality=90)
