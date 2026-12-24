"""What the monsters sound like, and the pistol -> assets/voices.bin.   python3 tools/monsters/voices.py <folder with the recordings> assets/voices.bin       needs ffmpeg, numpy, scipy
All recordings are CC0, from opengameart.org: 80 CC0 creature SFX (rubberduck), Horror Scream (Vinrax), High pitch scream sounds (pauliuw), Female Scream 1 (Nocturnal_Vanguard), Insect or Alien Scream, Ghost Breath, Ghost Monster Voice (qubodup), Peacock scream (popthebubbles4), Gunshot sounds (Tabasco: a CZ-52), Handgun reload (zer0_sol).
Each voice is several of them on top of each other, slowed down, driven hard, and heard through a wood."""
import pathlib, subprocess, sys
import numpy as np
from scipy import signal
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / 'rally/sounds')); from adpcm import store
SRC, OUT = pathlib.Path(sys.argv[1]), sys.argv[2]; SR = 48000; rnd = np.random.default_rng(3); raw = {}


def get(name, rate=1., a=0., b=None): # a piece of a recording, slower and deeper when rate < 1
    if name not in raw: f = next(SRC.rglob(name + '.*')); raw[name] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 'f32le', '-ac', '1', '-ar', str(SR), 'pipe:1'], capture_output=True, check=True).stdout, np.float32).astype(float); x = raw[name]; on = np.flatnonzero(np.abs(x) > .015 * np.abs(x).max()); raw[name] = x[on[0]:on[-1] + 1] / (np.abs(x).max() + 1e-9)
    x = raw[name][int(a * SR):None if b is None else int(b * SR)]; n = int(len(x) / rate); x = np.interp(np.arange(n) * rate, np.arange(len(x)), x); k = min(480, n // 4); x[:k] *= np.linspace(0, 1, k); x[-k * 4:] *= np.linspace(1, 0, len(x[-k * 4:])); return x
def low(x, f): return signal.sosfilt(signal.butter(2, f, 'low', fs=SR, output='sos'), x)
def high(x, f): return signal.sosfilt(signal.butter(2, f, 'high', fs=SR, output='sos'), x)
def drive(x, k): return np.tanh(x * k) / np.tanh(k)
def mix(*l): # (sound, from second, how loud)
    n = max(int(t * SR) + len(x) for x, t, _ in l); o = np.zeros(n)
    for x, t, g in l: i = int(t * SR); o[i:i + len(x)] += x * g
    return o
def wood(x, long=1.8, wet=.35, dark=2600.): # far trunks throw it back, late and dull
    n = int(long * SR); t = np.arange(n) / SR; h = rnd.normal(0, 1, n) * np.exp(-t * 6.9 / long) * np.minimum(1, t / .02); h = low(h, dark); h /= np.sqrt((h * h).sum()); y = signal.fftconvolve(x, h); y[:len(x)] += 0; o = np.zeros(len(x) + n - 1); o[:len(x)] += x * (1 - wet * .4); return o + y * wet
def end(x, loud, long): x = x[:int(long * SR)].copy(); k = int(.35 * SR); x[-k:] *= np.linspace(1, 0, min(k, len(x))) ** 2; x -= x.mean(); x = high(x, 45); return signal.resample_poly(x / (np.abs(x).max() + 1e-9) * loud, 1, 2)
def swell(x, up=.06, hold=.6): t = np.arange(len(x)) / SR; return x * np.minimum(1, t / up) * np.where(t < hold, 1, np.exp(-(t - hold) * 2.2))
def boom(f0, f1, long, fall): t = np.arange(int(long * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 18); return np.sin(np.cumsum(f) / SR * 2 * np.pi) * np.exp(-t * fall)


bugle = lambda r: get('high_pitch_scream', r, 1.15, 2.35) # its long clear tone: a stag calls like that
V = {}
V['cry_stag'] = [end(wood(drive(mix((get('scream_02', .46), .10, .9), (get('roar_02', .56), 0, .9), (swell(bugle(.52), .15, 1.0), .05, .42), (low(get('scream_horror1_0', .62, 1.0, 2.4), 3000), .12, .55)), 2.2), 2.2, .42), .95, 3.0), end(wood(drive(mix((get('scream_01', .42), 0, .9), (get('monster_04', .80), 0, .8), (swell(bugle(.44), .3, 1.4), .10, .5), (low(get('peacockscream', .40), 2600), .25, .5)), 2.0), 2.2, .42), .95, 3.2)]
V['cry_man'] = [end(wood(drive(mix((get('female_scream_1', .60), 0, .8), (get('high_pitch_scream', .66, 0, 1.25), .05, .7), (get('scream_horror1_0', .80, 4.0, 5.9), .1, .6)), 2.4), 1.7, .36), .95, 2.8), end(wood(drive(mix((get('high_pitch_scream', .56, .5, 1.6), 0, .8), (get('scream_horror1_0', .72, 6.0, 7.6), 0, .8), (get('troll_02', .50), 0, .5)), 2.6), 1.7, .36), .95, 2.8)]
V['cry_legs'] = [end(wood(mix((drive(high(get('insectoralien', .52), 250), 2.4), 0, .8), (get('alien_03', .46), .2, .8), (get('alien_02', .38), .7, .6), (low(get('female_scream_1', .46), 1500), .1, .5)), 1.5, .34), .92, 2.8), end(wood(mix((drive(high(get('insectoralienshort_0', .40), 250), 2.4), 0, .8), (get('alien_02', .50), .25, .8), (get('burble_01', .62), .3, .5), (low(get('scream_horror1_0', .60, 2.0, 3.2), 1600), 0, .5)), 1.5, .34), .92, 2.6)]
V['cry_pack'] = [end(wood(drive(mix((get('scream_01', .86), 0, .9), (get('hurt_02', .66), .03, .7)), 2.0), 1.1, .30), .85, 1.7), end(wood(drive(mix((get('scream_02', .98), 0, .8), (get('hurt_05', .62), 0, .8)), 2.0), 1.1, .30), .85, 1.6), end(wood(drive(mix((get('hurt_01', .52), 0, .9), (get('scream_01', 1.12), .12, .6)), 2.0), 1.1, .30), .85, 1.6)]
V['near'] = [end(mix((low(get('ghostbreath', .72, .1, 1.3), 3200), 0, .55), (drive(get('monster_07', .62), 2.2), .15, .7)), .55, 1.8), end(mix((low(get('ghostbreath', .62, 1.2, 2.3), 2600), 0, .6), (drive(get('monster_06', .50), 2.0), .2, .6)), .55, 1.9), end(mix((low(get('ghostbreath', .80, 1.8, 3.1), 3600), 0, .6), (drive(get('grunt_01', .52), 2.0), .3, .6)), .55, 1.9), end(mix((low(get('breath', .42), 3000), 0, .6), (drive(get('troll_01', .50), 2.2), .1, .7)), .55, 1.5)]
V['moan'] = [end(wood(mix((drive(get('qubodup-GhostMoan02', 1.55), 3.2), 0, .8), (low(get('ghostbreath', .8), 1800), .3, .22), (low(swell(bugle(.33), .9, 2.0), 1500), .2, .22)), 3.0, .55, 1900), .6, 5.0), end(wood(mix((drive(get('qubodup-GhostMoan03', 1.75), 3.2), 0, .8), (low(get('howl', .30), 1500), .4, .30)), 3.0, .55, 1900), .6, 5.0)]
V['hurt_monster'] = [end(wood(drive(mix((get('hurt_05', .42), 0, .9), (get('scream_01', .58), 0, .7)), 2.4), 1.2, .30), .9, 1.6), end(wood(drive(mix((get('hurt_02', .46), 0, .9), (get('scream_02', .62), .02, .7)), 2.4), 1.2, .30), .9, 1.6), end(wood(drive(mix((get('hurt_03', .40), 0, .9), (get('roar_03', .48), 0, .8), (get('scream_01', .72), .05, .5)), 2.4), 1.2, .30), .9, 1.6)]
V['scare'] = [end(mix((drive(get('scream_horror1_0', 1.0, .22, 2.5), 3.4), 0, .85), (drive(get('scream_02', .74), 2.5), .02, .6), (get('female_scream_1', .82), .05, .5), (boom(70, 38, .9, 5), 0, .9)), 1, 2.5), end(mix((drive(get('scream_horror1_0', .90, 5.0, 7.2), 3.4), 0, .85), (drive(get('scream_01', .66), 2.5), .01, .7), (get('high_pitch_scream', .9, 1.2, 2.4), .04, .45), (boom(70, 38, .9, 5), 0, .9)), 1, 2.5)]
g = get('cz'); e = np.abs(g); w = int(.05 * SR); lev = np.maximum.reduceat(e, np.arange(0, len(e), w)); hits, last = [], -99
for i in np.flatnonzero(lev > .5):
    if i - last > 14: hits.append(i * w)
    last = i
shots = []
for h in hits[:3]: a = g[max(0, h - int(.03 * SR)):h + int(1.05 * SR)]; f = int(np.argmax(np.abs(a) > .3)); a = a[max(0, f - 60):]; a = a * np.exp(-np.arange(len(a)) / SR * 2.6); shots.append(end(wood(mix((drive(a, 1.8), 0, .9), (boom(120, 46, .35, 13), 0, .75), (high(rnd.normal(0, .5, int(.05 * SR)) * np.exp(-np.arange(int(.05 * SR)) / SR * 90), 1200), 0, .5)), 1.6, .30, 3400), 1, 1.7))
V['shot'] = shots; r = get('reload'); V['reload'] = [end(r, .7, len(r) / SR)]; V['dry'] = [end(get('reload', 1.25, 0, .16), .5, .16)]
store(OUT, V); print({k: [round(len(x) / 24000, 2) for x in v] for k, v in V.items()})
