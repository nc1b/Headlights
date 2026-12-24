import sys, io, os; sys.path.insert(0, '.'); from view import *; from still import S0
Y = np.array([.2126, .7152, .0722], np.float32)
def split(a):  # -> colour (h, w, 3) not multiplied by the coverage, shares (h, w, 6), coverage
    cov = a[..., 18:19].astype(np.float32); K = [np.maximum(a[..., g * 3:g * 3 + 3].astype(np.float32), 0) * S0[g] for g in range(6)]; c = sum(K); l = np.maximum(c @ Y, 1e-7); sh = np.stack([np.clip(k @ Y / l, 0, 1) for k in K], -1); return c / np.maximum(cov, 1e-4), sh, cov[..., 0]
def grow(img, have, n):  # fills empty places from their neighbours, so that smaller sizes and soft filters don't get black edges
    img = img.copy(); have = have.astype(np.float32)
    for _ in range(n):
        s = np.zeros_like(img); w = np.zeros_like(have)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): s += np.roll(img * have[..., None], (dy, dx), (0, 1)); w += np.roll(have, (dy, dx), (0, 1))
        new = (have < .5) & (w > 0); img[new] = s[new] / w[new][:, None]; have[new] = 1
    return img
def half(x): return (x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]) / 4
def webp(arr, q, **k): b = io.BytesIO(); Image.fromarray(arr).save(b, 'WEBP', quality=q, method=6, **k); return b.getvalue()
WHITE = .4
def enc(c): return (np.clip(c / WHITE, 0, 1) ** (1 / 3) * 255 + .5).astype(np.uint8)
def dec(b): return (b.astype(np.float32) / 255) ** 3 * WHITE
def tiles(sh): z = np.zeros_like(sh[..., 0]); return (np.sqrt(np.clip(np.concatenate([np.concatenate([sh[..., 1], sh[..., 2], sh[..., 3]], 1), np.concatenate([sh[..., 4], sh[..., 5], z], 1)], 0), 0, 1)) * 255 + .5).astype(np.uint8)
if __name__ == '__main__':
    for n in sys.argv[1:]:
        a = np.load(f'raw/still_{n}.npy'); c, sh, cov = split(a); print(n, 'light', np.percentile(c[cov > .5] @ Y, [1, 10, 50, 90, 99, 99.9]).round(4)); c = grow(c, cov > .02, 6); h2 = half(np.concatenate([sh * cov[..., None], cov[..., None]], -1)); s2 = h2[..., :6] / np.maximum(h2[..., 6:], 1e-4); s2 = grow(s2, h2[..., 6] > .02, 6)
        e = enc(c); A = (cov * 255 + .5).astype(np.uint8); t = tiles(s2)
        for q in (70, 80, 88): print('  colour', q, len(webp(e, q)) // 1000, 'kB; shares', len(webp(t, q)) // 1000, 'kB')
        print('  coverage alone', len(webp(A, 100, lossless=True)) // 1000, 'kB'); open(f'raw/{n}_c.webp', 'wb').write(webp(e, 82)); open(f'raw/{n}_l.webp', 'wb').write(webp(t, 75)); open(f'raw/{n}_a.webp', 'wb').write(webp(A, 100, lossless=True))
