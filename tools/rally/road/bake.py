# The road of RallyBench as one picture: its road material (src/render/wgsl/road.wgsl, MIT; masks and textures CC BY 4.0, @matthewabides) worked out for many points per pixel.
#   python3 bake.py <s0> <length m> <pixels per m> <samples> <out.npy>       d = -4 .. 4 m.   Channels: colour when dry (light), water: 0..140 damp, above 160 = standing, 10 per mm
import os, sys, numpy as np
from multiprocessing import Pool
from PIL import Image
T = os.environ['RALLY'] + '/public/assets/stage/tex/'; s0, L, K, N = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); OVER = 3.0
f = np.float32
def pic(n, mode, srgb=False, layer=None):
    im = Image.open(T + n).convert(mode); a = np.asarray(im if layer is None else im.crop((0, layer * 1024, 1024, layer * 1024 + 1024))).astype(f) / 255
    if srgb: c = a[..., :3]; a[..., :3] = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return a
def init():
    global NR, NW, AC, AS, CK, MUD, GR, ND, GRH, Z
    NR, NW = pic('noise.avif', 'RGBA', layer=0), pic('noise.avif', 'RGBA', layer=1); AC, AS, CK = pic('road_agg_c.avif', 'RGB', True), pic('road_agg_n.avif', 'RGBA'), pic('road_crack.avif', 'RGBA'); MUD, GR, ND = (pic('tile_c.avif', 'RGBA', True, layer=k) for k in (3, 4, 5)); GRH = pic('tile_n.avif', 'RGB', layer=4)[..., 2]; Z = np.load('raw/masks.npz'); Z = {k: Z[k] for k in Z.files}
def at(t, u, v): h, w = t.shape[:2]; return t[(np.floor(v * h).astype(np.int64)) % h, (np.floor(u * w).astype(np.int64)) % w]
def ss(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mx(a, b, t): return a + (b - a) * (t[..., None] if np.ndim(a) > np.ndim(t) or np.ndim(b) > np.ndim(t) else t)
c3 = lambda *c: np.array(c, f)
def sat(c, k): m = c.max(-1, keepdims=True); return np.maximum(m - (m - c) * k, 0)
def masks(d, s):
    D, S, M = Z['D'], Z['S'], Z['M']; i = np.clip(np.searchsorted(S, s) - 1, 0, len(S) - 2); t = ((s - S[i]) / (S[i + 1] - S[i])).clip(0, 1)[..., None]; x = np.clip((d - D[0]) / (D[1] - D[0]), 0, len(D) - 1.001); j = x.astype(int); u = (x - j)[..., None]
    return (M[i, j] * (1 - u) + M[i, j + 1] * u) * (1 - t) + (M[i + 1, j] * (1 - u) + M[i + 1, j + 1] * u) * t
def loose(t, u, v, dens, rest):
    c = at(t, u, v); all_ = ss(dens, .985, 1.); there = 1 - ss(c[..., 3], .980, .996); cover = mx(ss(dens - c[..., 3], -.004, .004), 1., all_); return cover, mx(c[..., :3], np.full(3, rest, f), all_ * (1 - there))
def look(d, s):
    q = masks(d, s); water, over, patch, line, dirt, sev, ndl, moss, fat = (q[..., k] for k in range(9))
    n1, n2, n3, wv = at(NR, d / 7.3 + .13, s / 7.3 + .41), at(NR, d / 1.13 + .57, s / 1.13 + .29), at(NR, np.full_like(d, .37), s / 29), at(NW, d / 11.3 + .31, s / 11.3 + .77); r1, g1, b1, a1 = (n1[..., k] for k in range(4)); r2, g2, b2, a2 = (n2[..., k] for k in range(4)); film = wv[..., 2]; n3x, n3y, n3z = (n3[..., k] for k in range(3)); on = ss(over, .02, -.02)
    x = d - line; lat = np.abs(np.abs(x) - .78); t1 = ss(lat, .128, .086); t2 = ss(np.abs(np.abs(x - (n3x - .5) * .62) - .77), .17, .05); trk = np.maximum(t1, t2 * .55) * on; ridge = ss(np.abs(lat - (.155 + (r2 - .5) * .04)), .05, 0) * on
    pe = patch + (b2 - .5) * .016; pm = ss(pe, .0012, -.0012); k = np.where(pm > .5, 1 / 1.04, 1 / 1.5); Rx, Ry = .93232729, .36161543; u, v = (Rx * d - Ry * s) * k, (Ry * d + Rx * s) * k; cs = at(AC, u, v); an = at(AS, u, v); hs = an[..., 3] * 4 - 3; idn = an[..., 2]
    ck = at(CK, d / 5.6 + .5, s / 22.4 + .03); cD = ck[..., 0] * 80; hw = ck[..., 1] * 14 * sev * (1 - pm); seal = (ck[..., 3] - .5) * 120 + (b2 - .5) * 9 + ss(b1 + (r2 - .5) * .5, .55, .30) * 17; cw = cD - hw * (.72 + b2 * .30 + r2 * .35); cm = ss(cw, .55, -.55) * ss(hw, .4, 1.); prox = np.exp(-.115 * np.maximum(cD - hw, 0)) * ss(hw, .6, 2.6)
    sb = ss(seal, .7, -.7) * ss(sev, .22, .30) * (1 - pm); seam = ss(np.abs(pe + .003), .017, .012) * ss(b1 + (r2 - .5) * .3, .30, .36); bit = mx(-1.5 + fat * .95 + trk * .22 + (r2 - .5) * .55, -.42 + (g1 - .5) * 1.15 + (r2 - .5) * .45, pm) + np.maximum(seam * .8, sb) * (1.55 + (g2 - .5) * 1.6)
    ex = ss(hs - bit, -.05, .13); col = mx(mx(c3(.013, .0128, .0128) * np.ones(d.shape + (1,), f), c3(.027, .0262, .0255), g2), cs, ex); h = np.maximum(hs, bit); lx = prox * .72 + ss(over, -.17, -.01) * .75 + .012 + ss(b1, .80, .97) * .10; lost = ss(lx - idn, -.004, .004) * ex; col = mx(col, c3(.020, .0185, .017), lost * .88); h = mx(h, -2., lost)
    col = mx(col, c3(.0045, .0045, .0045), cm); h = h - cm * 4; old = mx(mx(1.12, .80, ss(r1 + (g2 - .5) * .3, .35, .75)) * mx(1., .72, ss(wv[..., 3], .55, .95)), mx(.58, .80, ss(g1, .2, .8)), pm); col = col * (old * mx(1., .84, trk))[..., None]
    lev = -3.4 + dirt * 4.9 + (g2 - .5) * 1.5 + (b2 - .5) * .5 - 1.3 * trk + (g1 - .5) * .9; sm = ss(lev - h, -.10, .22); sand = mx(c3(.060, .046, .032) * np.ones(d.shape + (1,), f), c3(.132, .104, .073), b2 * .55 + r2 * .45); col = mx(col, c3(.082, .064, .045), ss(dirt + (r2 - .5) * .5, .10, .9) * .42); col = mx(col, sand, sm * .94); h = mx(h, np.maximum(lev, h), sm)
    ml = -3.3 + moss * 4 + (g2 - .5) * 1.7 + (b2 - .5) * 1.1; mm = ss(ml - h, -.05, .35) * (1 - trk); mcol = mx(c3(.016, .026, .0055) * np.ones(d.shape + (1,), f), c3(.060, .078, .0170), b2); col = mx(col, mcol, mm); h = mx(h, ml + .5, mm)
    away = 1 - trk * .93; gd = (dirt * dirt * .62 + ss(over, -.34, .06) * ss(over, 1, .25) * mx(.12, .62, ss(a1 + (r2 - .5) * .5, .30, .72)) + ridge * .07 + .008) * away; gm, gc = loose(GR, d + .21, s + .37, gd, .0977); gh = at(GRH[..., None], d + .21, s + .37)[..., 0]; lines = ss(a1 + (a2 - .5) * .35, .56, .86); nd = ndl * (lines * .85 + .10) * away * (1 + ridge * .5); lm, lc = loose(ND, d * 1.25 + .43, s * 1.25 + .11, nd, .0499)
    col = mx(mx(col, gc, gm), lc, lm); top = h + gm * gh * 9 + lm * 1.1
    wc = np.maximum(water * 1000, water * 360); w = wc + (r2 - .5) * 1.9 + (b2 - .5) * .8 + (film - .5) * 1.7 - 1.5 * trk + .9 * ridge; re = ss(np.abs(over + .33 + (n3y - .5) * .34), .030 + n3z * .055, .012) * ss(r1 + (n3x - .5) * .5, .42, .55); rc = ss(np.abs(d - .04 + (n3z - .5) * .85), .018 + n3x * .035, .006) * ss(g1 + (n3y - .5) * .4, .50, .62); w = np.maximum(w, -9 + np.maximum(re, rc * .92) * (9.4 + (r2 - .5) * 1.6)); dep = w - top; wm = ss(dep, -.05, .09) * on
    damp = ss(np.maximum(w, wc) + (idn - .5) * 1.3 + (r2 - .5) * 1.2 + (film - .5) * 6.5 + prox * 3, -4.5, -2.9); gloss = (mx(.2, 1., damp) * (1 - np.maximum(sm * .6, mm) * .85)) * (1 - cm * .8); col = np.maximum(sat(col, 1.10), 0) ** 1.05 * .95
    # beyond the broken edge
    off = ss(over + (b2 - .5) * .030 + (r2 - .5) * .040, -.0025, .0025); mk = ss(g1 + (r2 - .5) * .3, .46, .54); ka, kb, rx, ry = 1 / 1.3, 1 / (1.3 * 1.23), -.32328957, .94630009; c = mx(at(MUD, d * ka, s * ka)[..., :3], at(MUD, (rx * d - ry * s) * kb + .37, (ry * d + rx * s) * kb + .61)[..., :3], mk); sc = mx(sat(c, .70) * 1.35, c3(.128, .092, .056), np.full(d.shape, .30, f)); sc = mx(sc, c3(.022, .018, .013), ss(over + (r2 - .5) * .07, .075, 0) * .75); mo = ss(moss + (g2 - .5) * .7 + (b2 - .5) * .35, .52, .66) * .92; sc = mx(mx(mx(sc, mcol, mo), gc, gm), lc, lm); sc = np.maximum(sat(sc, 1.12) * .74, 0) ** 1.05
    col = mx(col, sc, off); A = np.where(wm > .5, 160 + np.minimum(dep, 9.5) * 10, gloss * 140) * (1 - off); return np.concatenate([col, A[..., None]], -1), over
def strip(job):
    y0, y1 = job; rng = np.random.default_rng(1000 + y0); W = 8 * K; acc = np.zeros((y1 - y0, W, 5)); X, Y = np.meshgrid(np.arange(W), np.arange(y0, y1)); g = int(np.sqrt(N))
    for a in range(g):
        for b in range(g): j = rng.random((2,) + X.shape); c, over = look(((X + (a + j[0]) / g) / K - 4).astype(np.float64), (s0 + (Y + (b + j[1]) / g) / K).astype(np.float64)); acc[..., :4] += c; acc[..., 4] += over
    return acc / (g * g)
if __name__ == '__main__':
    H = int((L + OVER) * K); step = 64; jobs = [(y, min(y + step, H)) for y in range(0, H, step)]
    with Pool(4, init) as p: a = np.concatenate(p.map(strip, jobs, 1), 0)
    n = int(L * K); m = int(OVER * K); t = (np.arange(m) + .5) / m; t = (t * t * (3 - 2 * t))[:, None, None]; o = a[:n].copy(); o[:m] = a[n:n + m] * (1 - t) + a[:m] * t; np.save(sys.argv[5], o.astype(np.float32)); print(o.shape, 'mean colour on the tarmac', o[o[..., 4] < -.3][:, :3].mean(0).round(4), 'standing', (o[o[..., 4] < 0][:, 3] > 150).mean().round(3), 'mean damp', np.minimum(o[o[..., 4] < 0][:, 3], 140).mean().round(1))
