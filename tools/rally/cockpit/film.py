# The film curve of RallyBench (src/render/post, MIT) in numpy: linear light in film units -> what a screen shows, 0..1
import json, numpy as np
D = '../cockpit/raw/'
M = json.load(open(D + 'film.json')); T = M['lut']; LUT = np.fromfile(D + 'lut.f16', np.float16).astype(np.float32).reshape(64, 64, 64, 4)[..., :3]
HERO = dict(ev=2.93, contrast=1.9, sat=1.18, temp=.07, tint=-.12, vignette=.24); OUTSIDE = dict(ev=2.48, contrast=1.6, sat=1.12, temp=.06, tint=0, vignette=.32); FINAL = dict(ev=-.1, contrast=1.45, sat=1.12, temp=.08, tint=.03, vignette=.32)
def balance(temp, tint):
    m = np.array([[.4002, .7076, -.0808], [-.2263, 1.1653, .0457], [0, 0, .9182]]) @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]); k = np.array([1 + .045 * temp - .02 * tint, 1 + .02 * tint, 1 - .17 * temp - .04 * tint]); q = np.linalg.inv(m) @ (m * k[:, None]); return q / (np.array([.2126, .7152, .0722]) @ q.sum(1))
def table(u):
    p = np.clip(u, 0, 1) * 63; i = np.minimum(p.astype(int), 62); f = (p - i).astype(np.float32); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + LUT[i[..., 2] + c, i[..., 1] + b, i[..., 0] + a] * ((f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2]))[..., None]
    return o
def layers(c, look, gain=1.0):
    c = np.maximum(c, 0) @ balance(look['temp'], look['tint']).T.astype(np.float32); return np.log2(np.maximum(c @ np.array(T['layers'], np.float32).T, 1e-6)) + 2.473931188 + look['ev'] + np.log2(gain)
def develop(e, look):
    w = np.array(T['weights']); w = np.array([w[0], w[1], 1 - w[0] - w[1]], np.float32); l = (e @ w)[..., None]; k = 1 + (look['contrast'] - 1) * T['contrast']; cp = T['couple'][0] + T['couple'][1] * (look['sat'] - 1); z = k * (e + cp * np.clip((T['fade'][0] - l) / T['fade'][1], 0, 1) * (e - l)); up = z > 0; q = z * np.where(up, 1 / T['b'], 1 / T['a']); return table(T['zero'] + np.where(up, T['above'], T['below']) * q / np.sqrt(1 + q * q))
def film(c, look=HERO, gain=1.0, vig=True):
    e = layers(c, look, gain)
    if vig and c.ndim == 3: h, w = c.shape[:2]; y, x = np.mgrid[0:h, 0:w]; p = (((x + .5) / w * 2 - 1) * w) ** 2 + (((y + .5) / h * 2 - 1) * h) ** 2; r = (p / (w * w + h * h))[..., None]; e = e - look['vignette'] * r * (1.25 - .25 * r)
    return np.clip(develop(e.astype(np.float32), look), 0, 1)
def simple(c, look=HERO, gain=1.0): return film(c, look, gain, False)
