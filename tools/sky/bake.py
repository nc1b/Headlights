"""Photographed skies (polyhaven.com, CC0) -> assets/sky-*.webp and the numbers for src/world/lands.js.      python3 tools/sky/bake.py <folder with the 4k .hdr files> assets [--look folder]
A picture covers the whole circle, 0 = north, clockwise, and from the horizon (below) up to where the sine of the height is TOP. A point is the root of light / gain. The sun of each photograph is turned to where the sun of that sky stands in the game; the disc itself is drawn by the game."""
import pathlib, sys
import numpy as np
from PIL import Image
IN, OUT = map(pathlib.Path, sys.argv[1:3]); LOOK = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else None; W, H, TOP = 4096, 640, .9
# name: photograph, where the game's sun stands (compass, height in degrees), how much light comes from this sky (as in lands.js), how much brighter than the average anything may be, how much brighter the horizon gets (dark clouds there would not go with a white mist)
SKIES = {'fire': ('the_sky_is_on_fire', 285, 4.5, .088, 14., 0), 'day': ('kloofendal_48d_partly_cloudy_puresky', 230, 36, .195, 9., 0), 'grey': ('overcast_soil_puresky', 200, 50, .400, 4., 1.9), 'rain': ('mud_road_puresky', 200, 55, .275, 4., 1.)}

def load(f):
    """A .hdr file: three bytes and a common exponent for every point, each line packed channel by channel."""
    d = f.read_bytes(); at = d.index(b'\n\n') + 2; end = d.index(b'\n', at); h, w = [int(x) for x in d[at:end].split()[1::2]]; raw, d = d, np.frombuffer(d, np.uint8); p = end + 1; o = np.zeros((h, 4, w), np.uint8)
    for y in range(h):
        assert raw[p] == 2 and raw[p + 1] == 2 and raw[p + 2] * 256 + raw[p + 3] == w; p += 4
        for c in range(4):
            x = 0
            while x < w:
                n = raw[p]; p += 1
                if n > 128: o[y, c, x:x + n - 128] = raw[p]; p += 1; x += n - 128
                else: o[y, c, x:x + n] = d[p:p + n]; p += n; x += n
    o = o.transpose(0, 2, 1).astype(np.float32); return o[..., :3] * np.exp2(o[..., 3:] - 136)

def at(a, u, v):
    """Mixed between four points; around the circle, but not over the top."""
    h, w = a.shape[:2]; x = u * w - .5; y = np.clip(v * h - .5, 0, h - 1.001); i = np.floor(x).astype(int); j = np.floor(y).astype(int); f = (x - i)[..., None]; g = (y - j)[..., None]; k = (i + 1) % w; i %= w
    return (a[j, i] * (1 - f) + a[j, k] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, k] * f) * g

LUM = np.array([.2126, .7152, .0722], np.float32)

def soft(a, sx, sy):
    """Blurred, around the circle, by so many points to the sides and up and down."""
    for n, axis, mode in ((sx, 1, 'wrap'), (sy, 0, 'edge')):
        n = max(int(n), 1)
        for _ in range(3): b = np.concatenate([a.take(range(-n, 0), axis, mode='wrap'), a, a.take(range(0, n + 1), axis, mode='wrap')], axis) if mode == 'wrap' else np.concatenate([np.repeat(a[:1], n, 0), a, np.repeat(a[-1:], n + 1, 0)], 0); c = np.cumsum(b, axis, dtype=np.float64); m = 2 * n; a = ((c.take(range(m, c.shape[axis] - 1), axis) - c.take(range(0, c.shape[axis] - m - 1), axis)) / m).astype(np.float32); a = a[:, :up_w] if axis == 1 else a[:up_h]
    return a

def fire(up):
    """The sunset stands over the sea, but behind the photographer are houses, a hill and lamps. There the colours of the sky above them go on down to the horizon, with the shapes of the clouds over the sea."""
    global up_w, up_h
    up_h, up_w = h, w = up.shape[:2]; az = (np.arange(w) + .5) / w * 360; e = 90 - (np.arange(h) + .5) / h * 90; top = np.zeros(w)
    for a, b, t in ((294, 337, 7), (333, 342, 13), (339, 360, 11.5), (0, 42, 17.5), (40, 90, 18.5), (85, 133, 15), (130, 151, 12.5), (148, 190, 8)): top[(az >= a) & (az <= b)] = np.maximum(top[(az >= a) & (az <= b)], t)
    top = np.convolve(np.r_[top[-60:], top, top[:60]], np.ones(121) / 121, 'valid'); top = np.where(top > .05, np.maximum(top, 5), 0)
    q = (az > 80.4) & (az < 87.4); i0, i1 = np.flatnonzero(q)[[0, -1]]; t = ((np.arange(i0, i1 + 1) - i0) / (i1 - i0))[None, :, None]; rows = (e > 12) & (e < 33); L_, R_ = up[rows][:, i0 - 14:i0 - 4].mean(1, keepdims=True), up[rows][:, i1 + 4:i1 + 14].mean(1, keepdims=True); up = up.copy(); block = up[rows]; block[:, i0:i1 + 1] = L_ * (1 - t) + R_ * t; up[rows] = block # the tall lamp
    far = np.where(az < 240, az + 360, az); one = np.clip(616 - far, 197, 306); two = np.clip((1064 - far - 532) * .62 + 532, 533, 660); mix = np.clip((far - 400) / 40, 0, 1); mix = mix * mix * (3 - 2 * mix); idx = lambda d: np.clip(((d % 360) / 360 * w).astype(int), 0, w - 1); base = soft(up, w // 45, h // 11); shape = np.clip((up @ LUM) / np.maximum(base @ LUM, 1e-5), .5, 1.9)[..., None]; look = (1 + (shape[:, idx(one)] - 1) * .75) * (1 - mix)[None, :, None] + (1 + (np.roll(shape, h // 40, 0)[:, idx(two)] - 1) * .55) * mix[None, :, None] # clouds from the other side
    row = np.clip(((90 - (top + 2.5)) / 90 * h).astype(int), 0, h - 1); above = soft(up, w // 60, h // 60)[row, np.arange(w)]; above = soft(np.repeat(above[None], 4, 0), w // 30, 1)[0]; low = 1 - np.clip(e[:, None] / np.maximum(top[None], 1), 0, 1); new = above[None] * (1 - low[..., None] * np.array([.06, .16, .14], np.float32)) * look; k = np.clip((top[None] + 2.5 - e[:, None]) / 4, 0, 1) * (top[None] > 0); k = k * k * (3 - 2 * k); inside = ((az > 303) | (az < 178)).astype(np.float32); n = w * 5 // 360; inside = np.convolve(np.r_[inside[-n:], inside, inside[:n]], np.ones(2 * n + 1) / (2 * n + 1), 'valid'); k = k * inside[None]; return (up * (1 - k[..., None]) + new * k[..., None]).astype(np.float32)
CLEAN = {'fire': fire}
for name, (file, az, el, light, most, lift) in SKIES.items():
    a = load(IN / f'{file}.hdr'); h, w = a.shape[:2]; up = a[:h // 2]; up = CLEAN[name](up) if name in CLEAN else up; a = np.concatenate([up, up[-1:]]); L = up @ LUM; k = 16; small = L[:h // 2 // k * k, :w // k * k].reshape(h // 2 // k, k, w // k, k).mean((1, 3)); j, i = np.unravel_index(small[:-1].argmax(), small.shape); sun = (i + .5) * k / w; print(f'{name}: {w} x {h}, the sun at {sun * 360:.0f} degrees, {90 - (j + .5) * k / h * 180:.0f} high')
    u = (np.arange(W) + .5) / W - az / 360 + sun; s = (np.arange(H)[::-1] + .5) / H * TOP; e = np.degrees(np.arcsin(s)); U, E = np.meshgrid(u, e)
    p = at(a, U % 1, (90 - E) / 90 * (len(a) - 1) / len(a)).astype(np.float32)
    if lift: p *= (1 + lift * np.clip(1 - s / .62, 0, 1) ** 1.6)[:, None, None].astype(np.float32)
    # the light that falls on something flat: how bright this sky has to be
    c = np.sin(np.arccos(np.clip(s, 0, 1))); flat = s / s.sum(); mean = (np.minimum(p, np.percentile(p @ LUM, 99.7)) * flat[:, None, None]).sum(0).mean(0); k = light / (mean @ LUM); p *= k; mean = mean * k; top = light * most; l = p @ LUM; p *= np.where(l > top * .5, (top * .5 + (1 - np.exp(-(l - top * .5) / (top * .5))) * top * .5) / np.maximum(l, 1e-6), 1)[..., None] # soft end, instead of a hole where the sun was
    gain = float(p.max()); q = np.sqrt(np.clip(p / gain, 0, 1)); rng = np.random.default_rng(1); Image.fromarray((q * 255 + rng.random(q.shape)).clip(0, 255).astype(np.uint8)).save(OUT / f'sky-{name}.webp', quality=90, method=6)
    low = p[(s > .03) & (s < .10)].mean(0); col = lambda deg: low[(np.arange(-60, 60) + int(deg / 360 * W)) % W].mean(0); away, near = col(az + 180), col(az); side = (col(az + 90) + col(az - 90)) / 2; zen = p[s > .7].mean((0, 1)); f = lambda v: '[' + ', '.join(f'{x:.3f}' for x in v) + ']'
    print(f'  up {f(mean)}, zenith {f(zen)}, horizon away from the sun {f(away)}, beside it {f(side)}, below it {f(near)}, gain {gain:.3f}, {(OUT / f"sky-{name}.webp").stat().st_size // 1024} kB')
    if LOOK: Image.fromarray((np.clip(p / light * .32, 0, None) ** (1 / 2.2) * 255).clip(0, 255).astype(np.uint8)).save(LOOK / f'sky_{name}.jpg', quality=90)
