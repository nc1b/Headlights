"""Walls for the lands outside the towns: a village on a mountain pass, a fairground, a highway town, a village in the snow, a race track; and the tiles of their roofs. Made exactly like those in make.py, with its tools.      <python with bpy> tools/facades/country.py <folder with scans> <out> [only=...] [threads=3] [samples=96]
Every name on a sign is invented. A roof is seen from straight above its slope."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make as M
from make import *

def timber(name='beam', col=(.052, .034, .024), scan_='weathered_planks', size=1.6, **k): return mat(name, col, scan_, size, rough=.6, dirt=.45, sat=.6, **k)
def stroke(q, x, z, s, lines, m, y): # a character out of brush strokes: (x0, z0, x1, z1, how thick) in a square of 1 x 1
    for i, (x0, z0, x1, z1, w) in enumerate(lines):
        d = np.array([x1 - x0, z1 - z0]); d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]]) * w / 2; a, b = np.array([x0, z0]) - d * w * .3, np.array([x1, z1]) + d * w * .3; P = lambda p: (x + (p[0] - .5) * s, y - i * .0012, z + p[1] * s); q.quad(P(a - n * 1.1), P(b - n * .8), P(b + n * .8), P(a + n * 1.1), m)
YAMA = [(.5, .92, .5, .12, .11), (.12, .60, .12, .12, .10), (.88, .60, .88, .10, .10), (.12, .13, .88, .13, .10)]; KAWA = [(.18, .90, .10, .08, .10), (.5, .84, .5, .16, .10), (.86, .92, .86, .05, .11)]; KI = [(.06, .68, .94, .68, .085), (.5, .96, .5, .02, .10), (.46, .62, .08, .18, .075), (.54, .62, .94, .18, .085)]; OO = [(.06, .64, .94, .64, .085), (.5, .96, .47, .62, .10), (.47, .62, .36, .32, .09), (.36, .32, .10, .06, .075), (.52, .58, .66, .28, .09), (.66, .28, .94, .05, .085)]
def blossom(q, x, z, r, m, core, y): # the crest with five petals
    for k in range(5):
        a = math.pi / 2 + k * math.tau / 5; f = lambda t, s: (x + (math.cos(a) * t - math.sin(a) * s) * r, y, z + (math.sin(a) * t + math.cos(a) * s) * r); q.quad(f(.06, 0), f(.55, -.33), f(.92, -.22), f(.80, 0), m).quad(f(.06, 0), f(.80, 0), f(.92, .22), f(.55, .33), m)
    q.box(x - r * .10, x + r * .10, y - .003, y, z - r * .10, z + r * .10, core)
def noren(q, x0, x1, z0, z1, m, n, y=-.16): # a curtain in n parts at a shop's door
    q.rod((x0 - .08, y, z1), (x1 + .08, y, z1), .016, 'pole'); w = (x1 - x0) / n
    for i in range(n): folds(q, x0 + i * w + .012, x0 + (i + 1) * w - .012, y + M.R.uniform(-.02, .02), z0 + M.R.uniform(-.02, .02), z1, m, .30, .022)
def lattice(q, x0, x1, z0, z1, y, m, gap=.078, w=.030, bars=(.5,)): # thin upright laths before a window
    n = max(1, round((x1 - x0) / gap)); [q.box(x0 + (i + .5) * (x1 - x0) / n - w / 2, x0 + (i + .5) * (x1 - x0) / n + w / 2, y - .035, y, z0, z1, m) for i in range(n)]; [q.box(x0, x1, y - .012, y + .01, z0 + (z1 - z0) * b - .018, z0 + (z1 - z0) * b + .018, m) for b in bars]
def lantern(q, x, z, y, r=.17, h=.42, m='redpaper', rim='black'): # of paper, with ribs
    n = 9; R_ = lambda t: r * (.62 + .38 * math.sin(math.pi * t) ** .55)
    for i in range(n): q.drum(x, y, z + h * i / n, z + h * (i + 1) / n, R_(i / n), m, 16, R_((i + 1) / n))
    q.drum(x, y, z - .035, z + .005, r * .62, rim, 16).drum(x, y, z + h - .005, z + h + .035, r * .62, rim, 16)
def japan(w, h, seed):
    begin(w, h, seed); base('white_plaster_rough_01', 2.6, .5); timber(); timber('pole', (.17, .115, .066)); mat('deep', (.030, .021, .016), 'weathered_planks', 1.4, rough=.6, dirt=.3, sat=.4); mat('daub', (.50, .40, .27), 'white_plaster_rough_02', 2.4, much=.55, dirt=.7, sat=.4); mat('lime', (.72, .70, .64), 'white_plaster_rough_01', 2.6, much=.40, dirt=.7, sat=.3); mat('stones', (.27, .265, .25), 'coral_stone_wall', 2.2, bump=.8, dirt=.8, sat=.2); mat('shoji', (.70, .67, .58), mask=.33, dirt=.15); mat('indigo', (.028, .050, .125), 'rough_linen', .8, dirt=.2); mat('rust', (.36, .075, .035), 'rough_linen', .8, dirt=.2); mat('linen', (.62, .58, .48), 'rough_linen', .8, dirt=.2); mat('redpaper', (.58, .055, .035), rough=.6, dirt=.1, glow=.12); mat('gold', (.45, .29, .07), rough=.35, metal=.5, dirt=.3); return Made()
def machiya(): # two wooden town houses: one hides behind its lattice, the other sells tea and sweets
    q = japan(12, 3.0, 71); q.box(0, 12, -.55, .0, -.05, .02, 'stones'); hole(q, 'daub', [(.35, .30, 2.95, 2.0), (3.72, .04, 1.75, 2.26), (6.45, .04, 5.1, 2.45)], .6)
    q.box(.35, 3.30, .18, .20, .30, 2.30, 'glass').box(.35, 3.30, .150, .165, .30, 2.30, 'shoji'); lattice(q, .30, 3.35, .28, 2.32, -.10, 'deep', .074, .030, (.34, .72)); q.box(.22, 3.43, -.17, .02, .16, .29, 'beam').box(.22, 3.43, -.17, .02, 2.31, 2.43, 'beam').box(.22, .33, -.15, .02, .16, 2.43, 'beam').box(3.32, 3.43, -.15, .02, .16, 2.43, 'beam')
    q.box(3.72, 5.47, .33, .35, .04, 2.3, 'shoji'); [lattice(q, 3.74 + i * .87, 4.58 + i * .87, .62, 2.16, .30, 'beam', .105, .022, (.33, .66)) or q.box(3.74 + i * .87, 4.58 + i * .87, .25 + .03 * i, .32, .06, .62, 'beam').box(3.74 + i * .87, 3.80 + i * .87, .24 + .03 * i, .33, .04, 2.2, 'beam').box(4.52 + i * .87, 4.58 + i * .87, .24 + .03 * i, .33, .04, 2.2, 'beam').box(3.74 + i * .87, 4.58 + i * .87, .24 + .03 * i, .33, 2.12, 2.24, 'beam') for i in range(2)]; noren(q, 3.80, 5.40, 1.62, 2.24, 'indigo', 3); blossom(q, 4.60, 1.92, .20, 'lime', 'indigo', -.215)
    q.box(6.45, 11.55, 1.9, 1.95, 0, 2.6, 'wood').box(6.45, 11.55, .1, 1.95, 2.42, 2.5, 'beam'); q.box(6.6, 9.1, .10, .60, .04, .80, 'pole').box(6.55, 9.15, .05, .65, .80, .85, 'wood'); [q.box(6.68 + i * .31, 6.94 + i * .31, .12, .34, .86, .86 + M.R.uniform(.08, .20), M.R.choice(('linen', 'rust', 'green', 'pink', 'cream'))) for i in range(8)]
    for k, z in enumerate((.9, 1.28, 1.66)): q.box(9.6, 11.4, 1.45, 1.9, z - .03, z, 'pole'); [q.drum(9.75 + i * .22, 1.62, z, z + M.R.uniform(.14, .24), .075, M.R.choice(('indigo', 'terra', 'cream', 'green', 'teal')), 12, .06) for i in range(8)]
    noren(q, 6.6, 11.4, 1.86, 2.40, 'rust', 6, -.12); [stroke(q, 7.0 + i * .8, 1.94, .40, c, 'lime', -.178) for i, c in ((0, YAMA), (1, KAWA), (4, KI), (5, OO))]; blossom(q, 9.0, 2.13, .19, 'lime', 'rust', -.178); [q.box(x, x + 1.35, -.62, -.24, .36, .41, 'pole').box(x + .1, x + .16, -.6, -.26, 0, .36, 'pole').box(x + 1.19, x + 1.25, -.6, -.26, 0, .36, 'pole').box(x + .12, x + 1.23, -.60, -.26, .41, .425, 'redpaper') for x in (9.75,)]
    for x in (.06, 3.56, 5.62, 6.30, 11.66, 11.94): q.box(x - .075, x + .075, -.06, .1, 0, 3.0, 'beam')
    q.box(0, 12, -.07, .1, 2.60, 2.74, 'beam').box(0, 12, -.045, .1, .02, .16, 'stones').box(0, 6, -.05, 0, 2.90, 3.0, 'beam').box(6, 12, -.05, 0, 2.90, 3.0, 'beam'); [lantern(q, x, 2.02, -.34) for x in (5.78, 11.8)]; plantpot(5.95, -.30, 0, 1, .8); plantpot(3.62, -.30, 0, 0, .75); spout(q, 6.02, 0, 3.0, 'bronze'); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.6)
def machiya_up(): # above it: plaster between dark posts, slits like the bars of a cage, sliding windows with a rail
    q = japan(12, 2.7, 72); hole(q, 'lime', [(.55, .85, 2.1, 1.05), (3.35, .85, 2.1, 1.05), (6.6, .55, 4.8, 1.5)], .3)
    for x in (.55, 3.35): q.box(x, x + 2.1, .12, .14, .85, 1.90, 'glass').box(x, x + 2.1, .10, .115, .85, 1.90, 'shoji'); n = 13; [q.box(x + (i + .5) * 2.1 / n - .045, x + (i + .5) * 2.1 / n + .045, -.02, .07, .85, 1.90, 'lime') for i in range(n)]; q.box(x - .05, x + 2.15, -.04, .02, .78, .85, 'lime').box(x - .05, x + 2.15, -.04, .02, 1.90, 1.97, 'lime')
    q.box(6.6, 11.4, .16, .18, .55, 2.05, 'glass')
    for i in range(4): a = 6.6 + i * 1.2; q.box(a, a + 1.2, .135, .15, .55, 2.05, 'shoji') if i != 2 else None; q.box(a, a + .05, .08, .15, .55, 2.05, 'beam').box(a + 1.15, a + 1.2, .08, .15, .55, 2.05, 'beam').box(a, a + 1.2, .08, .15, .55, .62, 'beam').box(a, a + 1.2, .08, .15, 1.98, 2.05, 'beam'); lattice(q, a + .05, a + 1.15, .62, 1.98, .13, 'beam', .28, .016, (.25, .5, .75))
    rail(q, 6.55, 11.45, -.22, .42, .55, 'beam', .30, 'beam'); q.box(6.5, 11.5, -.26, .05, .36, .44, 'beam')
    for x in (0, 3.0, 6.0): q.box(x - .07, x + .07, -.045, .05, 0, 2.7, 'beam')
    q.box(0, 12, -.055, .05, 0, .13, 'beam').box(0, 12, -.055, .05, 2.46, 2.60, 'beam').box(0, 12, -.045, .05, 2.60, 2.7, 'lime').box(0, 6, -.04, .05, .56, .66, 'beam'); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.7)
def temple(): # round pillars, white between them, green bars, a door with fittings of gold
    q = japan(12, 3.9, 73); mat('shu', (.44, .062, .028), 'PaintedPlaster017', 2.4, much=.7, dirt=.55, rough=.45); mat('roku', (.030, .115, .070), rough=.5, dirt=.4); q.box(0, 12, .05, .07, 0, 3.9, 'lime')
    for x in (0, 3, 6, 9): q.drum(x, 0, .0, 3.9, .19, 'shu', 24); q.drum(x, 0, 0, .14, .24, 'stones', 24); q.drum(x, 0, 3.05, 3.12, .197, 'gold', 24)
    for z, h, d in ((.18, .20, .14), (1.02, .16, .11), (2.86, .20, .15), (3.52, .20, .13)): q.box(0, 12, -d, .06, z, z + h, 'shu')
    for x in (0, 3): q.box(x + .45, x + 2.55, .0, .05, 1.18, 2.86, 'dark'); lattice(q, x + .45, x + 2.55, 1.18, 2.86, .0, 'roku', .098, .052, (.5,)); q.box(x + .37, x + .46, -.05, .05, 1.18, 2.86, 'shu').box(x + 2.54, x + 2.63, -.05, .05, 1.18, 2.86, 'shu')
    for k, x in enumerate((6, 9)):
        q.box(x + .30, x + 2.70, .02, .05, .38, 2.86, 'glass').box(x + .30, x + 2.70, .005, .018, 1.10, 2.80, 'shoji')
        for i in range(4): a = x + .30 + i * .6; q.box(a, a + .6, -.02 - .001 * (i % 2), .02, .38, 1.14, 'shu').box(a + .08, a + .52, -.03, -.018, .48, 1.0, 'deep').box(a + .001, a + .045, -.035, .02, .38, 2.74, 'shu').box(a + .555, a + .599, -.035, .02, .38, 2.74, 'shu').box(a + .001, a + .599, -.036, .02, 2.74, 2.855, 'shu'); lattice(q, a + .045, a + .555, 1.14, 2.74, .0, 'shu', .125, .020, (.16, .33, .5, .66, .83)); [q.box(a + u, a + u + .10, -.045 - .003 * (i % 2), -.034, z, z + .10, 'gold') for u in (.0, .50) for z in (.42, 1.06, 2.70)]
    for x in np.arange(.75, 12, 1.5): q.box(x - .10, x + .10, -.12, .06, 3.12, 3.24, 'shu').box(x - .20, x + .20, -.16, .06, 3.24, 3.36, 'lime').box(x - .30, x + .30, -.18, .06, 3.36, 3.50, 'shu')
    q.box(0, 12, -.24, .06, 0, .10, 'stones'); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.4)
def shoji(): # paper that glows in the evening, a floor of boards before it, sliding shutters at one side
    q = japan(9, 2.9, 74); q.box(0, 9, .20, .22, .45, 2.9, 'lime'); q.box(0, 9, .20, .5, 0, .45, 'dark'); q.box(0, 9, -1.0, .2, .38, .45, 'pole'); [q.box(i * .1125, i * .1125 + .006, -1.0, .2, .449, .452, 'deep') for i in range(80)]; [q.drum(x, -.9, 0, .38, .07, 'stones', 12) for x in (1.5, 4.5, 7.5)]
    for i in range(8):
        a = .10 + i * 1.10; b = a + 1.08; q.box(a, b, .14 + .03 * (i % 2), .155 + .03 * (i % 2), .50, 2.26, 'shoji'); y = .13 + .03 * (i % 2); q.box(a, a + .042, y - .03, y + .01, .46, 2.30, 'beam').box(b - .042, b, y - .03, y + .01, .46, 2.30, 'beam').box(a, b, y - .03, y + .01, .46, .54, 'beam').box(a, b, y - .03, y + .01, 2.24, 2.30, 'beam'); lattice(q, a + .04, b - .04, .54, 2.24, y + .01, 'beam', .25, .012, (.143, .286, .43, .57, .715, .857)); i in (0, 5) and q.box(a + .04, b - .04, y - .012, y + .012, .54, .98, 'deep')
    q.box(0, 9, -.02, .2, 2.30, 2.40, 'beam').box(0, 9, -.02, .2, .44, .50, 'beam'); [q.box(x - .07, x + .07, -.03, .2, .45, 2.9, 'beam') for x in (0, 3, 6)]; q.box(0, 9, -.03, .2, 2.72, 2.9, 'beam'); [lantern(q, x, 1.86, -.45, .13, .34, 'linen') for x in (1.5, 7.5)]; [q.line([(x, -.45, 2.2), (x, -.45, 2.9)], .006, 'black') for x in (1.5, 7.5)]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.35)
def kawara(): # a roof of clay: rows of round tiles over flat ones, each course lies on the next
    begin(4, 4, 75); base(); mat('clay', (.56, .56, .56), 'brushed_concrete_03', 1.7, mask=1, much=.8, grey=True, bump=.2, dirt=.6, rough=.4); mat('clay2', (.47, .47, .47), 'dirty_concrete', 1.4, mask=1, much=.8, grey=True, bump=.2, dirt=.6, rough=.4); q = Made(); n, c = 14, 14; w, h = 4 / n, 4 / c
    for i in range(n):
        for k in range(c):
            x, z = i * w, k * h; t = M.R.uniform(-.004, .004); m = 'clay2' if M.R.random() < .22 else 'clay'; f = [(x + w * u, .035 - .030 * abs(math.cos(math.pi * u)) ** 1.5) for u in np.linspace(.16, .84, 6)]
            for (a, y0), (b, y1) in zip(f, f[1:]): q.quad((a, y0 - .030 + t, z), (b, y1 - .030 + t, z), (b, y1 + t, z + h), (a, y0 + t, z + h), m).quad((a, y0 + .0, z - .004), (b, y1 + .0, z - .004), (b, y1 - .030 + t, z), (a, y0 - .030 + t, z), m)
            m = 'clay2' if M.R.random() < .22 else 'clay'; r = [(x + w * .205 * math.cos(a), -.050 * math.sin(a) - .012) for a in np.linspace(math.pi, 0, 9)]
            for (a, y0), (b, y1) in zip(r, r[1:]): q.quad((a, y0 * 1.28 - .008, z), (b, y1 * 1.28 - .008, z), (b, y1, z + h), (a, y0, z + h), m).quad((a, y0, z - .004), (b, y1, z - .004), (b, y1 * 1.28 - .008, z), (a, y0 * 1.28 - .008, z), m)
    q.box(0, 4, .06, .07, 0, 4, 'dark'); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.8)
# ---- the fairground: nobody has painted it for years
def ball(q, x, y, z, r, m, n=12, flat=1.): # flat: how deep it is
    k = max(4, n // 2); at = lambda i, j: (x + r * math.sin(math.pi * i / k) * math.cos(j / n * math.tau), y + flat * r * math.sin(math.pi * i / k) * math.sin(j / n * math.tau), z - r * math.cos(math.pi * i / k)); [q.quad(at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j), m) for i in range(k) for j in range(n)]
def bear(q, x, y, z, s, m, belly='cream'): # a toy to be won
    ball(q, x, y, z + .20 * s, .17 * s, m); ball(q, x, y - .10 * s, z + .19 * s, .105 * s, belly); ball(q, x, y - .02 * s, z + .46 * s, .135 * s, m); [ball(q, x + k * .105 * s, y, z + .575 * s, .05 * s, m, 10) for k in (-1, 1)]; [ball(q, x + k * .17 * s, y - .05 * s, z + .27 * s, .062 * s, m, 10) for k in (-1, 1)]; [ball(q, x + k * .115 * s, y - .13 * s, z + .055 * s, .072 * s, m, 10) for k in (-1, 1)]; ball(q, x, y - .125 * s, z + .43 * s, .055 * s, belly, 10); ball(q, x, y - .175 * s, z + .45 * s, .02 * s, 'black', 8); [ball(q, x + k * .05 * s, y - .13 * s, z + .50 * s, .017 * s, 'black', 8) for k in (-1, 1)]
def fair(w, h, seed): begin(w, h, seed); base('peeling_painted_wall', 2.2, .9, 'peeling_painted_wall'); [mat(n, c, 'peeling_painted_wall', 1.6, much=.75, sat=.15, dirt=.9, rough=.55) for n, c in (('fred', (.40, .045, .035)), ('fcream', (.60, .53, .40)), ('fblue', (.045, .12, .30)), ('fyellow', (.58, .37, .05)), ('fgreen', (.05, .22, .13)), ('fpurple', (.115, .055, .19)))]; timber(); mat('board', (.16, .125, .095), 'weathered_planks', 1.8, dirt=.7, sat=.7); mat('bulb', (.95, .78, .48), mask=.6, glow=.5, dirt=0); mat('deadbulb', (.20, .19, .17), dirt=.2); mat('plush1', (.55, .20, .28), 'rough_linen', .5, dirt=.3); mat('plush2', (.10, .24, .42), 'rough_linen', .5, dirt=.3); mat('plush3', (.42, .27, .12), 'rough_linen', .5, dirt=.3); mat('plush4', (.50, .46, .38), 'rough_linen', .5, dirt=.3); mat('duck', (.72, .48, .05), rough=.45, dirt=.3); return Made()
def bulbs(q, a, b, n, y=-.10): [ball(q, a[0] + (b[0] - a[0]) * (i + .5) / n, y, a[1] + (b[1] - a[1]) * (i + .5) / n, .038, 'deadbulb' if M.R.random() < .3 else 'bulb', 8) for i in range(n)]
def booth(): # ducks to shoot at, rings to throw, popcorn
    q = fair(12, 3.2, 81); q.box(0, 12, 1.7, 1.75, 0, 3.2, 'board').box(0, 12, -.1, 1.75, 2.62, 2.66, 'board').box(0, 12, -.4, 1.75, -.05, 0, 'board'); T = (('fred', 'SHOOTING GALLERY'), ('fblue', 'RING TOSS'), ('fyellow', 'POPCORN'))
    for k, (c, t) in enumerate(T):
        x = k * 4.0; [q.box(x + u - .07, x + u + .07, -.07, .07, 0, 3.2, 'fcream') for u in (.07, 3.93)]; q.box(x, x + .03, 0, 1.75, 0, 3.2, 'board'); n = 14
        for i in range(n): a = x + .14 + i * 3.72 / n; q.box(a, a + 3.72 / n, -.02, .02, 0, .93, c if i % 2 else 'fcream')
        q.box(x + .05, x + 3.95, -.12, .42, .93, .985, 'board'); q.box(x + .02, x + 3.98, -.10, -.04, 2.62, 3.2, c).box(x + .02, x + 3.98, -.13, -.04, 2.58, 2.64, 'fcream').box(x + .02, x + 3.98, -.13, -.04, 3.14, 3.2, 'fcream'); word(t, x + 2.0, 2.78, .28, 'fcream' if c != 'fyellow' else 'fred', -.115, 3.3); bulbs(q, (x + .1, 3.17), (x + 3.9, 3.17), 13, -.15); bulbs(q, (x + .1, 2.61), (x + 3.9, 2.61), 13, -.15)
        for i in range(9): a = x + .1 + i * .422; q.quad((a, -.06, 2.60), (a + .42, -.06, 2.60), (a + .33, -.07, 2.40), (a + .09, -.07, 2.40), c if i % 2 else 'fcream')
    for z in (1.18, 1.55, 1.92): # tin ducks on rails
        q.box(.2, 3.8, 1.25, 1.29, z - .03, z, 'steel')
        for i in range(9):
            if M.R.random() < .22: continue
            a = .4 + i * .40; ball(q, a, 1.2, z + .085, .085, 'duck', 10, .4); ball(q, a - .075, 1.2, z + .185, .05, 'duck', 10, .5); q.box(a - .155, a - .115, 1.18, 1.21, z + .172, z + .195, 'fred')
    [q.drum(.9 + i * 1.05, .15, .985, 1.02, .05, 'dark', 10).rod((.9 + i * 1.05, .15, 1.0), (.95 + i * 1.05, .75, 1.16), .022, 'dark') for i in range(3)]
    for i in range(7): bear(q, .5 + i * .5, 1.45, 2.02, .82, ('plush1', 'plush2', 'plush3', 'plush4')[(i * 3) % 4])
    for r in range(4): # bottles
        for i in range(9): a = 4.75 + i * .31 + (r % 2) * .15; q.drum(a, .75 + r * .24, .75 + r * .10, .99 + r * .10, .042, ('green', 'terra', 'fgreen')[(i + r) % 3], 10).drum(a, .75 + r * .24, .99 + r * .10, 1.10 + r * .10, .042, ('green', 'terra', 'fgreen')[(i + r) % 3], 10, .014)
    q.box(4.5, 7.6, .6, 1.6, .55, .75, 'board'); [bear(q, 4.45 + (i % 6) * .62, 1.45, 1.30 + (i // 6) * .62, .98, ('plush2', 'plush4', 'plush1', 'plush3', 'plush1')[(i * 2) % 5]) for i in range(12)]; [q.line([(4.9 + i * .5 + math.cos(k / 10 * math.tau) * .09, -.0 + .10 * math.sin(k / 10 * math.tau) + .12, 1.0) for k in range(11)], .009, 'fred') for i in range(5)]
    q.box(8.5, 10.4, .10, .62, .985, 1.06, 'fred').box(8.5, 10.4, .10, .62, 1.92, 2.05, 'fred').box(8.52, 10.38, .12, .13, 1.06, 1.92, 'glass'); [q.box(a, a + .05, .09, .14, 1.06, 1.92, 'fcream') for a in (8.5, 10.35)]; [ball(q, M.R.uniform(8.6, 10.3), .105, 1.06 + M.R.random() ** 1.6 * .42, M.R.uniform(.022, .034), 'cream' if M.R.random() < .7 else 'fyellow', 7) for _ in range(420)]; word('FRESH  -  HOT', 9.45, 1.945, .085, 'fcream', .085)
    for i in range(4): a = 10.75 + i * .27; q.box(a, a + .17, .10, .26, .985, 1.22, 'fcream').box(a + .05, a + .12, .095, .10, .985, 1.22, 'fred')
    [q.box(8.4 + i * .5, 8.75 + i * .5, 1.55, 1.69, z, z + .02, 'steel') for i in range(6) for z in (1.4, 1.8)]; [q.drum(8.55 + i * .33, 1.6, z, z + .16, .05, M.R.choice(('fred', 'fblue', 'cream', 'fgreen')), 10, .06) for i in range(9) for z in (1.42, 1.82)]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=1.)
def ghost(): # the ghost train: in at one door, out at the other
    q = fair(12, 6.4, 82); mat('night', (.055, .035, .085), 'wood_planks_grey', 2.2, much=.9, sat=.1, dirt=.9); mat('bone', (.55, .52, .42), 'peeling_painted_wall', 1.4, much=.6, sat=.1, dirt=.9); mat('slime', (.10, .30, .06), rough=.35, dirt=.5); mat('moon', (.62, .52, .24), 'peeling_painted_wall', 1.2, much=.5, sat=.2, dirt=.6); mat('eye', (.95, .16, .03), mask=.6, glow=.9, dirt=0); hole(q, 'night', [(1.0, 0, 2.6, 2.7), (8.4, 0, 2.6, 2.7), (5.35, 3.9, 1.3, 1.5)], .5)
    for x in (1.0, 8.4): # doors that swing, a face on them
        q.box(x, x + 2.6, .35, .42, 0, 2.7, 'fred').box(x + 1.27, x + 1.33, .32, .36, 0, 2.7, 'dark'); ball(q, x + 1.3, .33, 1.62, .62, 'bone', 24, .22); [ball(q, x + 1.3 + s * .25, .20, 1.68, .17, 'dark', 14, .3) for s in (-1, 1)]; [ball(q, x + 1.3 + s * .25, .15, 1.68, .045, 'eye', 10, .5) for s in (-1, 1)]; q.quad((x + 1.22, .17, 1.38), (x + 1.38, .17, 1.38), (x + 1.30, .17, 1.52), (x + 1.30, .17, 1.52), 'dark'); [q.box(x + 1.0 + i * .10, x + 1.08 + i * .10, .16, .22, 1.02, 1.22, 'bone') for i in range(6)]
        q.box(x - .22, x, -.14, .1, 0, 2.95, 'fpurple').box(x + 2.6, x + 2.82, -.14, .1, 0, 2.95, 'fpurple').box(x - .22, x + 2.82, -.16, .1, 2.7, 3.05, 'fpurple'); bulbs(q, (x - .11, .3), (x - .11, 2.8), 9, -.17); bulbs(q, (x + 2.71, .3), (x + 2.71, 2.8), 9, -.17); bulbs(q, (x - .1, 2.88), (x + 2.7, 2.88), 10, -.19); [q.box(x + u - .04, x + u + .04, -1.5, .5, 0, .05, 'steel') for u in (.75, 1.85)]
    q.box(3.9, 8.1, -.12, .02, 1.1, 2.6, 'fcream').box(4.0, 8.0, -.14, -.11, 1.2, 2.5, 'fpurple'); word('ENTER', 6, 1.98, .34, 'fyellow', -.155); word('IF YOU DARE', 6, 1.48, .27, 'fcream', -.155, 3.6)
    ball(q, 2.3, -.02, 5.0, .85, 'moon', 28, .10); [ball(q, 2.3 + a, -.09, 5.0 + b, r, 'fcream', 12, .15) for a, b, r in ((-.3, .2, .16), (.25, -.25, .22), (.1, .45, .10))]
    for x, z, s in ((3.6, 5.5, .55), (8.3, 5.6, .7), (9.8, 4.9, .5), (1.3, 3.8, .45), (10.9, 5.7, .4)): [q.quad((x, -.05, z), (x + k * .35 * s, -.05, z + .30 * s), (x + k * 1.0 * s, -.05, z + .12 * s), (x + k * .5 * s, -.05, z - .12 * s), 'dark') for k in (-1, 1)]; ball(q, x, -.05, z + .02, .10 * s, 'dark', 10)
    q.box(3.4, 8.6, -.22, .0, 3.1, 3.82, 'fred').box(3.35, 8.65, -.24, .0, 3.06, 3.14, 'fcream').box(3.35, 8.65, -.24, .0, 3.78, 3.86, 'fcream'); word('GHOST TRAIN', 6, 3.27, .46, 'fcream', -.24, 4.8); bulbs(q, (3.4, 3.82), (8.6, 3.82), 18, -.26); bulbs(q, (3.4, 3.10), (8.6, 3.10), 18, -.26)
    q.box(5.35, 6.65, .3, .32, 3.9, 5.4, 'glass'); [q.box(5.35 + i * .62, 5.41 + i * .62, .22, .30, 3.9, 5.4, 'bone') for i in range(3)]; q.box(5.35, 6.65, .22, .3, 4.62, 4.68, 'bone'); [q.box(x, x + .7, -.06, -.02, 3.9, 5.4, 'fgreen') for x in (4.55, 6.75)]; [q.quad((5.2, -.09, z), (6.85, -.09, z + .25), (6.85, -.09, z + .45), (5.2, -.09, z + .2), 'board') for z in (4.1, 4.75)]
    for i in range(34): x = i * .354 + M.R.uniform(-.05, .05); l = M.R.uniform(.12, .75); w = M.R.uniform(.09, .17); q.box(x, x + w, -.05, .0, 6.4 - l, 6.4, 'slime'); ball(q, x + w / 2, -.03, 6.4 - l, w * .56, 'slime', 8, .6)
    q.put((-1, 0, 1), (0,)); return dict(floor=True, much=1.)
def boards(): # upright boards, painted once
    begin(4, 4, 83); base(); mat('p1', (.56, .56, .56), 'wood_planks_grey', 1.9, mask=1, much=1., grey=True, bump=.5, dirt=.8); mat('p2', (.48, .48, .48), 'weathered_planks', 1.7, mask=1, much=.9, grey=True, bump=.5, dirt=.9); mat('p3', (.66, .66, .66), 'peeling_painted_wall', 1.8, mask=1, much=.8, grey=True, bump=.4, dirt=.8); q = Made(); n = 22; w = 4 / n
    for i in range(n): x = i * w; y = M.R.uniform(-.012, .012); q.box(x + .004, x + w - .004, y - .02, .05, 0, 4, M.R.choice(('p1', 'p1', 'p2', 'p3'))); [q.box(x + w * u - .008, x + w * u + .008, y - .024, y - .018, z, z + .016, 'dark') for u in (.3, .7) for z in (.42, 2.42)]
    q.box(0, 4, .04, .06, 0, 4, 'dark'); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.8)
# ---- the village in the snow
def alpine(w, h, seed): begin(w, h, seed); base('white_plaster_rough_02', 2.4, .6); mat('wall2', (.60, .60, .60), 'white_plaster_rough_02', 2.2, mask=1, much=.5, grey=True, bump=.4, dirt=.6); timber('beam', (.070, .040, .024), size=1.3); timber('plank', (.20, .115, .060), size=1.5); mat('sandstone', (.42, .33, .22), 'coral_stone_wall', 2.0, dirt=.7, sat=.7, bump=.6); [mat(n, c, 'PaintedPlaster017', 1.4, dirt=.5, rough=.5) for n, c in (('sgreen', (.045, .13, .075)), ('sred', (.33, .045, .035)), ('sblue', (.07, .15, .26)))]; mat('fir', (.030, .085, .035), 'rough_linen', .25, dirt=.2, bump=1.); mat('bow', (.52, .035, .03), rough=.5, dirt=.1); mat('snow', (.82, .85, .90), mask=.6, dirt=0); mat('light', (1., .80, .45), mask=.6, glow=.9, dirt=0); mat('ggold', (.62, .42, .10), rough=.3, metal=.6, dirt=.1); return Made()
def diagonal(q, a, b, w, m='beam', y=-.05): d = np.subtract(b, a); d = d / np.linalg.norm(d); n = np.array([-d[1], d[0]]) * w / 2; P = lambda p, k, yy: (p[0] + n[0] * k, yy, p[1] + n[1] * k); a, b = np.array(a, float), np.array(b, float); q.quad(P(a, -1, y), P(b, -1, y), P(b, 1, y), P(a, 1, y), m).quad(P(a, 1, y), P(b, 1, y), P(b, 1, .02), P(a, 1, .02), m).quad(P(b, -1, y), P(a, -1, y), P(a, -1, .02), P(b, -1, .02), m)
def garland(q, x0, x1, z, sag=.16, n=9, y=-.10): # fir with lights in it
    P = [(x0 + (x1 - x0) * i / n, z - sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    for (a, b), (c, d) in zip(P, P[1:]):
        for k in range(5): u = k / 5; ball(q, a + (c - a) * u + M.R.uniform(-.02, .02), y, b + (d - b) * u + M.R.uniform(-.02, .02), M.R.uniform(.045, .07), 'fir', 7)
        ball(q, (a + c) / 2, y - .055, (b + d) / 2 - .02, .024, 'light', 7)
def fach(): # two floors of timber frame, small windows with shutters, boxes with fir and snow in them
    q = alpine(10, 5.8, 91); w = [(x, z + .95, .95, 1.25) for z in (0, 2.9) for x in (.80, 3.28, 5.78, 8.26)]; hole(q, 'wall2', w, .22); C = ('sgreen', 'sred', 'sblue', 'sgreen')
    for i, a in enumerate(w):
        x, z, b, h = a; window(q, *a, 'white', (1, 2), .14, .05, sill=None, dress=('pair', 'none', 'sheer', 'none', 'left', 'pair', 'none', 'sheer')[i]); [shutter(q, x + (-.47 if s < 0 else b + .02), z - .02, .45, h + .04, C[i % 4], -.05) for s in (-1, 1)]; q.box(x - .10, x + b + .10, -.09, 0, z - .11, z, 'beam').box(x - .06, x + b + .06, -.06, 0, z + h, z + h + .09, 'beam')
        if i % 3 != 1: q.box(x - .02, x + b + .02, -.26, -.07, z - .16, z - .0, 'plank'); [ball(q, x + .04 + k * .087, -.18, z + .03, .075, 'fir', 7) for k in range(11)]; [ball(q, x + .1 + k * .25, -.23, z + .07, .032, 'bow', 7) for k in range(4)]; q.box(x + .02, x + b - .02, -.22, -.12, z + .075, z + .10, 'snow')
    for z in (0, 2.9):
        q.box(0, 10, -.07, 0, z - .09, z + .11, 'beam').box(0, 10, -.066, 0, z + 2.62, z + 2.76, 'beam').box(0, 10, -.052, 0, z + .74, z + .86, 'beam')
        for x in (0, 2.5, 5.0, 7.5): q.box(x - .09, x + .09, -.06, 0, z, z + 2.9, 'beam')
        for x in (.18, 2.68, 5.18, 7.66): diagonal(q, (x + .06, z + .12), (x + .74, z + .74), .10); diagonal(q, (x + 2.08, z + .12), (x + 1.40, z + .74), .10)
        for x in (2.5, 7.5): diagonal(q, (x + .10, z + 1.6), (x + .32, z + 2.62), .11); diagonal(q, (x - .10, z + 1.6), (x - .32, z + 2.62), .11)
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.5)
def fachshop(): # toys and a bakery behind small panes, light everywhere
    q = alpine(12, 3.3, 92); w = [(.55, .62, 3.0, 1.75), (4.15, .05, 1.10, 2.35), (6.75, .05, 1.10, 2.35), (8.45, .62, 3.0, 1.75)]; hole(q, 'wall2', w, .55); q.box(0, 12, -.12, 0, 0, .52, 'sandstone')
    for k, x in enumerate((.55, 8.45)):
        f = ('sred', 'sgreen')[k]; q.box(x, x + 3.0, .12, .13, .62, 2.37, 'glass'); [q.box(x + i * .6 - .022, x + i * .6 + .022, .06, .12, .62, 2.37, f) for i in range(6)]; [q.box(x, x + 3.0, .07, .12, z - .02, z + .02, f) for z in (.64, 1.20, 1.78, 2.35)]; q.box(x - .12, x + 3.12, -.16, .02, .50, .62, f).box(x - .10, x, -.08, .05, .62, 2.40, f).box(x + 3.0, x + 3.10, -.08, .05, .62, 2.40, f).box(x - .16, x + 3.16, -.14, .05, 2.37, 2.52, f); q.box(x - .10, x + 3.10, -.20, -.02, .62, .66, 'snow')
    mat('gift1', (.50, .05, .05), rough=.4, dirt=0); mat('gift2', (.06, .22, .12), rough=.4, dirt=0); mat('gift3', (.08, .16, .42), rough=.4, dirt=0); mat('bread', (.42, .22, .07), rough=.6, dirt=.1); mat('ginger', (.26, .11, .035), rough=.7, dirt=.1)
    for i in range(7): x = .72 + i * .40; h = M.R.uniform(.16, .30); c = ('gift1', 'gift2', 'gift3', 'cream')[i % 4]; q.box(x, x + .28, -.0, .09, .66, .66 + h, c).box(x + .12, x + .16, -.006, .09, .66, .66 + h, 'ggold').box(x, x + .28, -.006, .09, .66 + h * .45, .66 + h * .45 + .035, 'ggold')
    for i in range(5): x = .85 + i * .60; ball(q, x, .04, 1.36, .10, ('gift1', 'ggold', 'gift3', 'gift2', 'ggold')[i], 12); bear(q, x + .28, .04, 1.79, .52, ('ginger', 'cream', 'ginger', 'terra', 'cream')[i])
    [ball(q, 8.62 + i * .34, .04, .76 + .02 * (i % 2), .13, 'bread', 12, .6) for i in range(9)]; [q.box(8.6 + i * .42, 8.9 + i * .42, .02, .08, 1.24, 1.32, 'bread') for i in range(7)]; [ball(q, 8.7 + i * .36, .05, 1.93, .10, 'ginger', 9, .3) for i in range(8)]
    for k, (x, f) in enumerate(((4.15, 'sred'), (6.75, 'sgreen'))): q.box(x, x + 1.1, .30, .36, .05, 2.4, f); [q.box(x + u, x + u + .36, .285, .30, z, z + h, 'plank') for u in (.14, .60) for z, h in ((.2, .62), (.95, .30))]; q.box(x + .14, x + .96, .28, .30, 1.42, 2.2, 'glass'); [q.box(x + u - .015, x + u + .015, .27, .30, 1.42, 2.2, f) for u in (.14, .55, .96)]; [q.drum(x + .55 + math.cos(t) * .24, .24, 1.75 + math.sin(t) * .24 - .05, 1.75 + math.sin(t) * .24 + .05, .062, 'fir', 8) for t in np.linspace(0, 6.28, 18)[:-1]]; ball(q, x + .55, .17, 1.50, .06, 'bow', 9); [ball(q, x + .55 + math.cos(t) * .24, .17, 1.75 + math.sin(t) * .24, .022, 'light', 7) for t in np.linspace(0, 6.28, 9)[:-1]]; q.box(x - .10, x + 1.2, -.35, .0, 0, .08, 'sandstone')
    for x, t, f in ((2.6, 'TOYS & TRAINS', 'sred'), (9.4, 'THE GINGERBREAD MAN', 'sgreen')): q.box(x - 2.1, x + 2.1, -.13, 0, 2.66, 3.06, f).box(x - 2.14, x + 2.14, -.15, 0, 2.62, 2.67, 'ggold').box(x - 2.14, x + 2.14, -.20, 0, 3.05, 3.13, 'snow'); word(t, x, 2.77, .25, 'ggold', -.145, 3.9)
    for x in (.06, 5.75, 6.25, 11.94): q.box(x - .09, x + .09, -.08, .05, .5, 3.3, 'beam')
    q.box(0, 12, -.09, .05, 3.14, 3.3, 'beam'); [garland(q, a, b, 2.60, .20) for a, b in ((.1, 2.9), (2.9, 5.7), (6.3, 9.1), (9.1, 11.9))]; [scan('potted_plant_04', x, -.32, 0, 40, .9) for x in (5.55, 6.45)]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.4)
def church(): # rough walls, tall pointed windows of coloured glass
    q = alpine(6, 8, 93); mat('rub', (.62, .62, .62), 'white_plaster_rough_01', 3.0, mask=1, much=.8, grey=True, bump=.6, dirt=1.); x, z, w, h = 2.2, 1.8, 1.6, 3.4; hole(q, 'rub', [(x, z, w, h + 1.5)], .5); n = 14
    for s in (-1, 1): # the pointed arch: what is left beside it
        P = [(x + w / 2 + s * (w / 2 - w * (1 - math.cos(t))), z + h + w * .92 * math.sin(t)) for t in np.linspace(0, math.pi / 3, n)]; top = z + h + 1.5
        for (a, b), (c, d) in zip(P, P[1:]): e = x + (w if s > 0 else 0); q.quad(*(((a, 0, b), (e, 0, b), (e, 0, d), (c, 0, d)) if s > 0 else ((e, 0, b), (a, 0, b), (c, 0, d), (e, 0, d))), 'rub'); q.quad((a, 0, b), (a, .5, b), (c, .5, d), (c, 0, d), 'rub')
        l = P[-1]; q.quad((min(l[0], x + w / 2 + s * w / 2), 0, l[1]), (max(l[0], x + w / 2 + s * w / 2), 0, l[1]), (max(l[0], x + w / 2 + s * w / 2), 0, top), (min(l[0], x + w / 2 + s * w / 2), 0, top), 'rub')
        cx = x + w / 2 - s * w / 2; A = [((cx + s * w * math.cos(t), z + h + w * .92 * math.sin(t)), (cx + s * (w + .17) * math.cos(t), z + h + (w * .92 + .17) * math.sin(t))) for t in np.linspace(0, math.pi / 3 * 1.03, n)]
        for (i0, o0), (i1, o1) in zip(A, A[1:]): V = [(i0[0], -.07, i0[1]), (o0[0], -.07, o0[1]), (o1[0], -.07, o1[1]), (i1[0], -.07, i1[1])]; q.quad(*(V if s > 0 else V[::-1]), 'sandstone'); O = [(o0[0], -.07, o0[1]), (o0[0], .02, o0[1]), (o1[0], .02, o1[1]), (o1[0], -.07, o1[1])]; q.quad(*(O if s > 0 else O[::-1]), 'sandstone')
        q.box(x + w / 2 + s * w / 2 - (.0 if s > 0 else .16), x + w / 2 + s * w / 2 + (.16 if s > 0 else 0), -.06, .0, z - .1, z + h, 'sandstone')
    q.box(x - .2, x + w + .2, -.14, 0, z - .22, z - .08, 'sandstone').box(x - .16, x + w + .16, -.12, 0, z - .08, z - .04, 'snow'); G = [mat(f'gl{i}', c, mask=.30, rough=.2, dirt=0) for i, c in enumerate(((.42, .05, .04), (.05, .13, .42), (.45, .30, .04), (.05, .26, .10), (.30, .08, .30)))]; k = 0
    for i in range(4):
        for j in range(12): a, b = x + i * .4, z + j * .42; q.box(a, a + .4, .30, .32, b, b + .42, G[(i * 3 + j * 2 + (i ^ j)) % 5])
    [q.box(x + i * .4 - .018, x + i * .4 + .018, .26, .30, z, z + h + 1.5, 'dark') for i in range(5)]; [q.box(x, x + w, .27, .30, z + j * .42 - .012, z + j * .42 + .012, 'dark') for j in range(12)]; q.box(-.45, .45, -.42, 0, 0, 6.2, 'rub').quad((-.45, -.42, 6.2), (.45, -.42, 6.2), (.45, 0, 7.0), (-.45, 0, 7.0), 'snow'); q.box(0, 6, -.10, 0, 0, .5, 'sandstone').box(0, 6, -.12, 0, 7.7, 8, 'sandstone'); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.7)
# ---- the town at the highway
def desert(w, h, seed): begin(w, h, seed); base('peeling_painted_wall', 2.2, .7, 'peeling_painted_wall'); mat('clap', (.60, .60, .60), 'wood_planks_grey', 2.0, mask=1, much=.7, grey=True, bump=.3, dirt=.9); mat('oldwood', (.24, .165, .105), 'weathered_planks', 1.7, dirt=.8, sat=.8); mat('chrome', (.62, .64, .66), rough=.16, metal=.85, dirt=.35); mat('dred', (.46, .030, .028), rough=.25, dirt=.4); mat('dwhite', (.70, .69, .64), 'PaintedPlaster017', 1.6, much=.5, dirt=.6, rough=.4); mat('dteal', (.05, .30, .31), rough=.3, dirt=.5); mat('neon', (1., .10, .22), mask=.6, glow=1.0, dirt=0); mat('neon2', (.10, .75, 1.), mask=.6, glow=.9, dirt=0); mat('sand2', (.42, .30, .19), 'concrete_wall_009', 2.2, dirt=.8, sat=.6); return Made()
def clapboards(q, x0, x1, z0, z1, m='clap', h=.16, holes=()): # boards that lie on each other
    z = z0
    while z < z1 - .01:
        t = min(z + h, z1); xs = sorted({x0, x1, *[a for b in holes for a in (b[0], b[0] + b[2])]})
        for a, b in zip(xs, xs[1:]):
            if any(k[0] <= a + 1e-6 and b <= k[0] + k[2] + 1e-6 and k[1] < (z + t) / 2 < k[1] + k[3] for k in holes): continue
            q.quad((a, -.030, z), (b, -.030, z), (b, -.004, t), (a, -.004, t), m).quad((a, 0, z), (b, 0, z), (b, -.030, z), (a, -.030, z), m)
        z += h
def diner(): # chrome, red stripes, a counter behind long windows
    q = desert(12, 3.8, 95); q.box(0, 5.4, -.04, .1, 0, .22, 'concrete').box(6.6, 12, -.04, .1, 0, .22, 'concrete').box(0, 5.4, -.02, .1, .22, 1.10, 'dwhite').box(6.6, 12, -.02, .1, .22, 1.10, 'dwhite'); hole(q, 'dwhite', [(.35, 1.10, 4.55, 1.35), (5.45, .10, 1.10, 2.35), (7.10, 1.10, 4.55, 1.35)], .4)
    for z in (.30, .44, .58): q.box(0, 5.4, -.035, 0, z, z + .055, 'dred').box(6.6, 12, -.035, 0, z, z + .055, 'dred')
    for a, b in ((0, 5.4), (6.6, 12)): n = round((b - a) / .10); [q.drum(a + (i + .5) * (b - a) / n, -.02, .72, 1.04, .036, 'chrome', 8) for i in range(n)]
    for x in (.35, 7.10):
        q.box(x, x + 4.55, .10, .12, 1.10, 2.45, 'glass'); [q.box(x + i * 1.1375 - .03, x + i * 1.1375 + .03, .02, .10, 1.10, 2.45, 'chrome') for i in range(5)]; q.box(x - .06, x + 4.61, -.05, .1, 1.04, 1.12, 'chrome').box(x - .06, x + 4.61, -.05, .1, 2.43, 2.52, 'chrome')
        for i in range(4): a = x + .14 + i * 1.1375; q.box(a, a + .86, .22, .30, 1.10, 1.62, 'dred').box(a, a + .86, .21, .31, 1.60, 1.66, 'chrome'); q.box(a + .18, a + .70, .06, .09, 2.12, 2.42, 'slat') if i % 2 else None; i in (1, 2) and [q.box(a + .1, a + .76, .085, .092, 2.36 - k * .05, 2.392 - k * .05, 'slat') for k in range(5)]
    q.box(5.45, 6.55, .30, .33, .1, 2.45, 'glass'); [q.box(u, u + .07, .22, .32, .1, 2.45, 'chrome') for u in (5.45, 5.965, 6.48)]; q.box(5.45, 6.55, .225, .32, .1, .42, 'chrome').box(5.45, 6.55, .225, .32, 2.32, 2.45, 'chrome').box(5.58, 5.94, .19, .22, 1.1, 1.2, 'chrome').box(5.3, 6.7, -.7, 0, 0, .10, 'concrete'); word('OPEN', 6.26, 1.75, .14, 'neon', .20)
    q.box(0, 12, -.10, .05, 2.62, 3.34, 'dred').box(0, 12, -.13, .05, 2.56, 2.64, 'chrome').box(0, 12, -.13, .05, 3.32, 3.40, 'chrome').box(0, 12, -.30, .05, 3.40, 3.62, 'chrome').box(0, 12, -.32, -.29, 3.46, 3.50, 'neon2').box(0, 12, -.32, -.29, 3.54, 3.57, 'neon').box(0, 12, -.24, .05, 3.62, 3.8, 'dwhite'); word("ROSIE'S DINER", 6, 2.80, .42, 'dwhite', -.13, 5.6); [word(t, x, 2.88, .25, 'yellow', -.12) for t, x in (('PIE', 1.9), ('COFFEE', 10.1))]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.6)
def western(): # false fronts from the time of the horses: a trading post and a saloon
    q = desert(12, 4.6, 96); w = [(.55, .95, 1.35, 1.55), (2.55, .10, .95, 2.45), (4.05, .95, 1.35, 1.55), (6.75, .85, 1.55, 1.75), (8.60, .10, 1.30, 2.35), (10.20, .85, 1.45, 1.75)]; q.quad((0, .7, 0), (12, .7, 0), (12, .7, 4.6), (0, .7, 4.6), 'dark'); hole(q, 'dark', w, .5, z0=.01, z1=4.59) if 0 else None; clapboards(q, 0, 5.94, 0, 4.6, 'clap', .17, w[:3])
    for i in range(38): # the saloon: upright boards
        x = 6.06 + i * .1564; zs = [(0, 4.6)]
        for h in w[3:]:
            if h[0] - .001 < x + .078 < h[0] + h[2]: zs = [(0, h[1]), (h[1] + h[3], 4.6)]
        [q.box(x + .004, x + .152, -.02 + M.R.uniform(-.008, .008), .03, a, b, 'oldwood') for a, b in zs if b - a > .02]
    for k, a in enumerate(w):
        x, z, b, h = a; f = 'dwhite' if k < 3 else 'green'
        if k == 4: q.box(x, x + b, .5, .52, z, z + h, 'dark'); [(q.box(x + s * .66 + .02, x + s * .66 + .62, -.03 + .05 * s, .02 + .05 * s, .62, 1.72, 'wood'), [q.box(x + s * .66 + .08, x + s * .66 + .56, -.05 + .05 * s, -.03 + .05 * s, .70 + i * .09, .76 + i * .09, 'oldwood') for i in range(11)]) for s in (0, 1)]
        elif k == 1: door(q, x, b, 'oldwood', .22, h=2.05, top=.40)
        else: window(q, x, z, b, h, f, (1, 1), .14, .06, sill=f, dress='none')
        q.box(x - .11, x, -.06, .1, z - .05, z + h + .1, f).box(x + b, x + b + .11, -.06, .1, z - .05, z + h + .1, f).box(x - .15, x + b + .15, -.07, .1, z + h, z + h + .14, f)
    [q.drum(x, -.20, z, z + .30, .085, m, 12, .07) for x, z, m in ((.8, .95, 'terra'), (1.15, .95, 'dteal'), (4.3, .95, 'cream'), (4.65, .95, 'terra'))] if 0 else None
    q.box(.3, 5.6, -.12, .02, 3.05, 3.85, 'dwhite').box(.25, 5.65, -.15, .02, 3.0, 3.07, 'dred').box(.25, 5.65, -.15, .02, 3.83, 3.90, 'dred'); word('TRADING POST', 2.95, 3.27, .43, 'dred', -.135, 4.9); word('ROCKS  -  SNAKES  -  POSTCARDS', 2.95, 4.05, .20, 'dred', -.07, 5.0); q.box(6.5, 11.6, -.10, .02, 3.05, 3.95, 'black').box(6.45, 11.65, -.13, .02, 3.0, 3.07, 'yellow').box(6.45, 11.65, -.13, .02, 3.93, 4.0, 'yellow'); word('THE DRY WELL', 9.05, 3.30, .46, 'yellow', -.115, 4.7); word('SALOON', 9.05, 4.10, .25, 'dwhite', -.07)
    q.box(5.94, 6.06, -.09, .03, 0, 4.6, 'oldwood').box(-.06, .06, -.09, .03, 0, 4.6, 'dwhite').box(0, 12, -.22, .03, 4.44, 4.6, 'oldwood'); [q.box(x, x + .10, -.20, .03, 4.18, 4.44, 'oldwood') for x in np.arange(.3, 12, .75)]; q.box(7.2, 8.35, -.75, -.40, .42, .48, 'oldwood'); [q.box(x, x + .07, -.72, -.44, 0, .42, 'oldwood') for x in (7.3, 8.2)]; [q.drum(x, -.45, 0, .82, .27, 'oldwood', 16, .27) or [q.drum(x, -.45, z, z + .04, .278, 'steel', 16) for z in (.12, .62)] for x in (5.35,)]; notes(q, 4.25, 1.3, 3); word('ICE', 1.22, 2.05, .2, 'neon2', .10); word('BEER', 10.92, 2.05, .24, 'neon', .10); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=1.)
def garagefront(): # somebody mends cars here
    q = desert(12, 4.2, 97); mat('block', (.56, .56, .56), 'whitewashed_brick', 2.6, mask=1, much=.8, grey=True, bump=.6, dirt=1.); hole(q, 'block', [(.6, 0, 3.1, 3.0), (4.4, 0, 3.1, 3.0), (8.35, .95, 2.0, 1.45), (10.65, .05, 1.0, 2.3)], .4)
    for k, x in enumerate((.6, 4.4)): # one door shut, one half open
        up = 0 if k == 0 else 1.65; n = 5
        for i in range(n): z = up + i * .6; z < 3.0 and (q.box(x, x + 3.1, .10, .14, z + .012, min(z + .588, 3), 'dteal'), [q.box(x + .10 + j * .74, x + .72 + j * .74, .085, .10, z + .12, min(z + .48, 3), 'glass' if i == 2 else 'dteal') for j in range(4)])
        q.box(x, x + 3.1, 1.9, 1.95, 0, 3, 'dark'); k and (q.box(x + .3, x + 2.8, 1.5, 1.85, .82, .88, 'oldwood'), [scan('old_tyre', x + .55 + j * .62, 1.3, .0 + .22 * i, 20 * i, .95) for j in range(2) for i in range(3)], q.box(x + 1.9, x + 2.8, 1.35, 1.8, 0, .95, 'red'), [q.box(x + 1.95, x + 2.75, 1.33, 1.36, .12 + i * .2, .27 + i * .2, 'steel') for i in range(4)])
    window(q, 8.35, .95, 2.0, 1.45, 'dwhite', (1, 1), .16, .06, dress='blind'); door(q, 10.65, 1.0, 'dwhite', .2, h=2.0, top=.35); q.box(0, 12, -.05, .0, 3.14, 3.86, 'dwhite').box(0, 12, -.07, .0, 3.10, 3.16, 'dred').box(0, 12, -.07, .0, 3.84, 3.90, 'dred'); word('MACS GARAGE', 4.0, 3.32, .44, 'dred', -.065, 6.4); word('TYRES  TOWING  PRAYERS', 9.7, 3.40, .23, 'black', -.065, 4.2); [scan('old_tyre', 7.92, -.35, .21 * i, 35 * i, .95) for i in range(4)]; [lamp(q, x, 3.0) for x in (4.05, 8.0)]; scan('barrel_03', 11.80, -.42, 0, 30, .95) if (LIB / 'ph/barrel_03').exists() else None; decal(1.2, 0, 2.2, .5, 'Leaking003', .5) if 0 else None; q.box(0, 12, -.09, .0, 3.98, 4.2, 'steel'); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=1.)

# ---- the race track
def pits(): # two boxes, open: tyres, tools, a wall with the colours of the team
    q = desert(12, 4.2, 98); mat('pwhite', (.72, .73, .74), rough=.35, dirt=.35); mat('pgrey', (.16, .17, .18), rough=.5, dirt=.3); mat('floor', (.30, .31, .32), rough=.25, dirt=.1); T = (('dred', 'dwhite', 'KRONE RACING'), ('blue', 'yellow', 'TEAM NORDLYS')); q.box(0, 12, -1, 4.6, -.05, 0, 'floor').box(0, 12, 4.5, 4.6, 0, 4.2, 'pwhite').box(0, 12, 0, 4.6, 3.06, 3.1, 'pwhite'); [q.box(1.2 + i * 2.4, 2.4 + i * 2.4, .9, 3.6, 3.03, 3.06, 'light2') for i in range(5)] if mat('light2', (1, 1, 1), mask=.6, glow=1.6, dirt=0) else None
    for k, (a, b, t) in enumerate(T):
        x = k * 6.0; q.box(x - .22, x + .22, -.12, 4.5, 0, 4.2, 'pwhite').box(x - .23, x + .23, -.14, -.11, 0, 3.05, a); q.box(x + .25, x + 5.75, 4.40, 4.5, 0, 2.7, a).box(x + .25, x + 5.75, 4.38, 4.41, 1.6, 1.95, b); word(t, x + 3, 2.05, .42, b, 4.37, 4.6); q.box(x + .22, x + 5.78, -.02, .10, 2.74, 3.06, 'steel'); [q.box(x + .22, x + 5.78, -.03, -.01, 2.76 + i * .06, 2.79 + i * .06, 'alu') for i in range(5)]
        for i in range(3): # tyres on a rack, tools
            [(q.drum(x + .85 + j * .62, 3.9, .02 + i * .30, .30 + i * .30, .29, 'black', 20), q.drum(x + .85 + j * .62, 3.9, .22 + i * .30, .25 + i * .30, .296, 'yellow' if i % 2 else 'dred', 20)) for j in range(3)]
        q.box(x + 3.3, x + 4.5, 3.5, 4.1, 0, 1.0, b).box(x + 3.25, x + 4.55, 3.45, 4.15, 1.0, 1.05, 'steel'); [q.box(x + 3.35, x + 4.45, 3.46, 3.50, .10 + i * .22, .27 + i * .22, 'alu') for i in range(4)]; q.box(x + 4.8, x + 5.6, 3.6, 4.2, 0, 1.5, 'pgrey').box(x + 4.88, x + 5.52, 3.57, 3.6, .85, 1.38, 'neon2'); q.box(x + 1.2, x + 4.8, 1.2, 1.24, .004, .012, b).box(x + 1.2, x + 1.24, 1.2, 4.0, .004, .012, b).box(x + 4.76, x + 4.8, 1.2, 4.0, .004, .012, b)
    q.box(0, 12, -.20, .02, 3.1, 3.18, 'pgrey').box(0, 12, -.16, .02, 3.18, 4.02, 'pwhite').box(0, 6, -.17, .02, 3.86, 3.92, 'dred').box(6, 12, -.17, .02, 3.86, 3.92, 'blue').box(0, 12, -.20, .02, 4.02, 4.2, 'pgrey'); word('1', .75, 3.32, .5, 'dred', -.17); word('KRONE', 3.3, 3.36, .42, 'dred', -.17); word('2', 6.75, 3.32, .5, 'blue', -.17); word('NORDLYS', 9.4, 3.36, .42, 'blue', -.17); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.2)
def crowd(): # whoever has come to watch: put together from the people of tools/coast/plants.py (folk=<their pictures>), six rows on blue seats
    G = pathlib.Path(ARG['folk']); g = np.random.default_rng(5); n = 1024; W_, H_ = 12., 4.8; out = np.zeros((n, n, 3), np.float32); y, x = np.mgrid[0:n, 0:n].astype(np.float32); X, Z = x / n * W_, (1 - y / n) * H_; row = Z / .8; f = row % 1; out[:] = np.array([.16, .165, .17]); seat = (np.abs((X / .5) % 1 - .5) < .43) & (f > .02) & (f < .62); out[seat] = np.array([.035, .085, .22]); out *= (.35 + .65 * np.clip(f * 1.6, 0, 1))[..., None]; pics = []
    for kind in ('sit_a', 'sit_b', 'folk_a', 'folk_b', 'folk_c', 'folk_d', 'folk_e'):
        for v in (0, 1, 7) if kind[0] == 'f' else (0, 1, 5):
            for q in G.glob(f'{kind}-{v}-*.npz'): z = np.load(q); al = z['own'][..., 3]; pics.append((np.clip(z['own'][..., :3], 0, 1) * (z['above'] * .75 + z['front'] * .45)[..., None] / np.maximum(al, 1e-3)[..., None], al, float(z['wide']), float(z['high']), kind[0] == 'f'))
    for r in range(5, -1, -1):
        for k in range(24):
            if g.random() < .13: continue
            c, al, w, h, up = pics[g.integers(len(pics))]
            if up and g.random() < .72: c, al, w, h, up = pics[g.integers(6)]
            pw, ph = max(8, round(w / W_ * n)), max(8, round(h / H_ * n)); im = np.dstack([c, al]); im = np.stack([np.asarray(Image.fromarray(im[..., j].astype(np.float32), 'F').resize((pw, ph), Image.LANCZOS)) for j in range(4)], -1); im = np.clip(im, 0, 1); im = im[:, ::-1] if g.random() < .5 else im; R_, G_, B_ = im[..., 0], im[..., 1], im[..., 2]; cloth = np.clip(np.maximum((B_ - R_ * .80) / (R_ * .2 + .01), (G_ - R_ * 1.0) / (R_ * .2 + .01)), 0, 1)[..., None]; lum = im[..., :3].max(-1, keepdims=True); shirt = np.array(((.75, .08, .06), (.78, .76, .72), (.80, .50, .04), (.05, .05, .06), (.06, .22, .62), (.80, .28, .04), (.10, .42, .16), (.40, .42, .44), (.55, .08, .30))[g.integers(9)]); im[..., :3] = im[..., :3] * (1 - cloth) + lum / max(.05, float((lum * cloth).sum() / (cloth.sum() + 1e-6))) * shirt * .42 * cloth; # other shirts for everybody
            cx = round((.25 + k * .5 + g.uniform(-.08, .08)) / W_ * n) - pw // 2; foot = round((1 - (r * .8 + (.02 if up else -.18)) / H_) * n); t = foot - ph
            for ox in (-n, 0, n):
                a, b, c0, d = max(cx + ox, 0), min(cx + ox + pw, n), max(t, 0), min(foot, n)
                if a < b and c0 < d: p = im[c0 - t:d - t, a - cx - ox:b - cx - ox]; k_ = p[..., 3:]; k_ = np.clip(k_ * 1.3 - .15, 0, 1); q = out[c0:d, a:b]; out[c0:d, a:b] = q * (1 - k_) + np.clip(p[..., :3], 0, 1) * k_
    Image.fromarray((np.sqrt(np.clip(out / 1.09, 0, 1)) * 255).astype(np.uint8)).save(OUT / 'crowd.color.png'); Image.fromarray(np.full((n, n), 150, np.uint8)).save(OUT / 'crowd.mask.png'); Image.fromarray(np.full((n, n), 85, np.uint8)).save(OUT / 'crowd.relief.png'); print('crowd: done', flush=True)
WALLS = dict(machiya=machiya, machiya_up=machiya_up, temple=temple, shoji=shoji, kawara=kawara, booth=booth, ghost=ghost, boards=boards, fach=fach, fachshop=fachshop, church=church, diner=diner, western=western, garagefront=garagefront, pits=pits)
if 'folk' in ARG: WALLS['crowd'] = crowd
if __name__ == '__main__':
    for name, f in WALLS.items():
        if ONLY and name not in ONLY: continue
        if name == 'crowd': crowd(); continue
        try: finish(name, **f())
        except Exception as e: import traceback; traceback.print_exc(); print(name, 'FAILED', e, flush=True)
