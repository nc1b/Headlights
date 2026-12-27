"""The walls of Halogen City, the big one: brick houses with cornices, brownstones, towers of limestone, of glass and of bronze, and what is at their feet. Made exactly like those in make.py, with its tools.      <python with bpy> tools/facades/town.py <folder with scans> <out> [only=...] [threads=3] [samples=96]
Every name on a sign is invented."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make as M
from make import *

def bricks(name, col, scan_, size=1.5, **k): return mat(name, col, scan_, size, mask=1, dirt=k.pop('dirt', .6), bump=.6, **k)
def lintel(q, x, z, w, m='stone', out=.05, key=True, h=.22): # a stone over a window, higher in the middle
    q.box(x - .14, x + w + .14, -out, 0, z, z + h, m)
    if key: q.box(x + w / 2 - .12, x + w / 2 + .12, -out - .045, 0, z - .03, z + h + .07, m)
def cooler(q, x, z, w=.72): # stuck into a window
    q.box(x, x + w, -.36, .15, z + .06, z + .47, 'alu').box(x + .05, x + w - .05, -.372, -.355, z + .11, z + .42, 'dark'); [q.box(x + .06, x + w - .06, -.38, -.37, z + .12 + k * .04, z + .135 + k * .04, 'alu') for k in range(7)]

# ---- upper floors
def tenement(): # five floors of dark red brick, lintels of stone
    begin(10, 6.6, 51); base(); bricks('brick', (.165, .070, .048), 'red_bricks_04', 2.3, sat=.75); bricks('brick2', (.215, .105, .075), 'red_brick_03', 1.5); mat('brown', (.050, .034, .026), rough=.5, dirt=.3); mat('sand', (.30, .235, .165), 'concrete_wall_009', 2.0, dirt=.9); q = Made(); at = [(x, z + .82, 1.02, 1.92) for z in (0, 3.3) for x in (.72, 3.22, 5.76, 8.26)]; hole(q, 'brick', at, .30)
    for i, a in enumerate(at): window(q, *a, ('brown', 'green', 'white')[M.R.randrange(3)], (0, 1), .20, .058, sill='sand'); lintel(q, a[0], a[1] + 1.92, a[2], 'sand')
    for z in (0, 3.3): q.box(0, 10, -.035, 0, z + .62, z + .75, 'brick2').box(0, 10, -.035, 0, z + 3.12, z + 3.22, 'brick2')
    [q.box(x - .20, x + .20, -.07, 0, 0, 6.6, 'brick') for x in (0, 5.0)]; cooler(q, .87, .82); cooler(q, 8.40, 4.12); cooler(q, 5.9, .82); spout(q, 2.48, 0, 6.6, 'brown'); wire(q, (2.62, 0), (2.60, 6.6)); wire(q, (7.6, 0), (7.55, 6.6)); wire(q, (0, 3.02), (10, 3.04), sag=.07); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.8)
def walkup(): # yellow brick, windows in pairs, a band of patterned bricks
    begin(10, 6.6, 52); base(); bricks('brick', (.36, .27, .165), 'brick_wall_10', 1.7); bricks('brick2', (.20, .125, .085), 'red_brick_03', 1.4); q = Made(); at = [(x + u, z + .85, .92, 1.78) for z in (0, 3.3) for x in (.75, 6.0) for u in (0, 1.14)] + [(3.72, z + 1.05, .8, 1.35) for z in (0, 3.3)] + [(9.0, z + 1.05, .62, 1.35) for z in (0, 3.3)]; hole(q, 'brick', at, .28)
    for i, a in enumerate(at): window(q, *a, 'green' if a[2] > .9 else 'white', (0, 1), .18, .055, sill='stone')
    for z in (0, 3.3):
        for x in (.75, 6.0): q.box(x - .16, x + 2.22, -.05, 0, z + 2.63, z + 2.84, 'stone'); [q.box(x - .1 + i * .235, x + .02 + i * .235, -.07, -.045, z + 2.67, z + 2.80, 'brick2') for i in range(10)]; q.box(x - .1, x + 2.16, -.045, 0, z + .30, z + .62, 'brick2'); [q.box(x + i * .26, x + .13 + i * .26, -.06, -.04, z + .36, z + .56, 'brick') for i in range(9)]
        q.box(0, 10, -.06, 0, z + 3.18, z + 3.30, 'stone')
    cooler(q, .85, 4.15); cooler(q, 7.25, .85); spout(q, 5.15, 0, 6.6, 'green'); wire(q, (8.4, 0), (8.42, 6.6)); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.7)
def brownstone(): # one house, three windows wide, everything carved
    begin(6, 7.2, 53); base(); mat('wall', (.60, .60, .60), 'concrete_wall_009', 2.6, mask=1, much=.55, grey=True, bump=.3); mat('clean', (.66, .66, .66), 'concrete_wall_009', 2.2, mask=1, much=.6, grey=True, bump=.25); mat('brown', (.060, .040, .030), rough=.5, dirt=.3); q = Made(); at = [(x, z + .75, 1.06, 2.15) for z in (0, 3.6) for x in (.52, 2.47, 4.42)]; hole(q, 'wall', at, .32)
    for i, a in enumerate(at):
        x, z, w, h = a; window(q, *a, 'brown', (0, 1), .22, .065, sill=None, dress=('pair', 'sheer', 'none', 'blind', 'pair', 'left')[i]); q.box(x - .17, x, -.07, 0, z - .1, z + h, 'clean').box(x + w, x + w + .17, -.07, 0, z - .1, z + h, 'clean').box(x - .24, x + w + .24, -.13, 0, z + h, z + h + .20, 'clean').box(x - .32, x + w + .32, -.26, 0, z + h + .20, z + h + .30, 'clean').box(x - .2, x + w + .2, -.17, 0, z - .16, z - .05, 'clean')
        for u in (x - .13, x + w + .03): q.box(u, u + .10, -.20, 0, z + h - .06, z + h + .20, 'clean').box(u, u + .10, -.12, 0, z - .34, z - .16, 'clean')
        if i > 2: q.box(x + w / 2 - .16, x + w / 2 + .16, -.31, 0, z + h + .30, z + h + .47, 'clean')
    q.box(0, 6, -.10, 0, 3.42, 3.52, 'clean').box(0, 6, -.15, 0, 3.52, 3.58, 'clean').box(-.05, .06, -.05, 0, 0, 7.2, 'brown'); [q.box(0, 6, -.003, 0, z, z + .014, 'dark') for z in np.arange(.25, 7.2, .60)]; q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.8)
def pier(): # a tower of limestone from the thirties: piers that go up and up
    begin(6, 7.4, 54); base(); mat('lime', (.64, .64, .64), 'concrete_wall_008', 2.2, mask=1, much=.45, grey=True, bump=.2, dirt=.7); mat('metal', (.105, .100, .088), rough=.35, metal=.4, dirt=.5); q = Made(); xs = (.75, 2.25, 3.75, 5.25)
    for z in (0, 3.7):
        for x in xs:
            window(q, x - .50, z + 1.25, 1.0, 2.1, 'metal', (0, 1), .10, .05, sill=None); q.box(x - .5, x + .5, .02, .10, z - .35, z + 1.25, 'metal').box(x - .5, x + .5, -.01, .03, z + 1.17, z + 1.25, 'alu')
            for k in range(5): q.box(x - .40 + k * .19, x - .35 + k * .19, -.03, .03, z - .1, z + 1.05, 'metal')
            for k in range(3): u = z + .30 + k * .24; q.quad((x - .42, -.045, u), (x, -.045, u + .20), (x, -.045, u + .27), (x - .42, -.045, u + .07), 'alu').quad((x, -.045, u + .20), (x + .42, -.045, u), (x + .42, -.045, u + .07), (x, -.045, u + .27), 'alu')
    for x in (0, 3): q.box(x - .25, x + .25, -.36, .45, 0, 7.4, 'lime').box(x - .13, x - .09, -.375, -.35, 0, 7.4, 'dark').box(x + .09, x + .13, -.375, -.35, 0, 7.4, 'dark')
    for x in (1.5, 4.5): q.box(x - .25, x + .25, -.20, .45, 0, 7.4, 'lime').box(x - .02, x + .02, -.215, -.19, 0, 7.4, 'dark')
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.7)
def chicago(): # white glazed clay, windows in three parts, from the time of the first lifts
    begin(8, 7.6, 55); base(); mat('clay', (.66, .66, .66), 'rectangular_facade_tiles', 1.9, mask=1, much=.55, grey=True, bump=.35, dirt=.8, rough=.45); mat('orn', (.70, .70, .70), 'concrete_wall_006', 1.8, mask=1, much=.5, grey=True, bump=.5, dirt=.95); q = Made(); at = [(x + u, z + 1.0, w, 2.2) for z in (0, 3.8) for x in (0, 4) for u, w in ((.42, .56), (1.12, 1.76), (3.02, .56))]; hole(q, 'clay', at, .32)
    for i, a in enumerate(at): window(q, *a, 'bronze', (0, 1) if a[2] < 1 else (0, 0), .20, .055, sill=None)
    for z in (0, 3.8):
        for x in (0, 4):
            q.box(x + .30, x + 3.70, -.14, 0, z + .86, z + 1.0, 'orn').box(x + .30, x + 3.70, -.10, 0, z + 3.2, z + 3.32, 'orn'); [q.box(x + u, x + u + .14, -.07, 0, z + 1.0, z + 3.2, 'orn') for u in (.98, 2.88)]
            for k in range(7): cx = x + .62 + k * .46; [q.box(cx - s, cx + s, -.045 - .03 * j, 0, z + .43 - s, z + .43 + s, 'orn') for j, s in enumerate((.17, .115, .055))]
            q.box(x - .30, x + .30, -.17, 0, z, z + 3.8, 'clay').box(x - .20, x + .20, -.21, 0, z + 3.36, z + 3.62, 'orn')
        q.box(7.70, 8.30, -.17, 0, z, z + 3.8, 'clay').box(0, 8, -.20, 0, z + 3.66, z + 3.80, 'orn').box(0, 8, -.15, 0, z + .02, z + .10, 'orn')
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.7)
def ribbon(): # the sixties: bands of windows, bands of concrete
    begin(12, 7.4, 56); base(); mat('slab', (.62, .62, .62), 'concrete_wall_009', 3.0, mask=1, much=.8, grey=True, bump=.3, dirt=1.); q = Made()
    for z in (0, 3.7):
        q.box(0, 12, .22, .24, z + 1.25, z + 3.45, 'glass'); q.box(0, 12, -.02, .5, z, z + 1.25, 'slab').box(0, 12, -.02, .5, z + 3.45, z + 3.7, 'slab').box(0, 12, -.32, 0, z + 3.42, z + 3.52, 'slab').box(0, 12, -.06, .24, z + 1.22, z + 1.30, 'alu')
        for i in range(8):
            x = i * 1.5; q.box(x - .035, x + .035, .10, .24, z + 1.25, z + 3.45, 'alu').box(x + .72, x + .78, .16, .24, z + 1.25, z + 2.0, 'alu').box(x, x + 1.5, .16, .24, z + 1.98, z + 2.04, 'alu').box(x - .006, x + .006, -.024, 0, z, z + 1.22, 'dark'); d = M.R.random()
            if d < .55: n = int(M.R.uniform(5, 26)); [q.quad((x + .05, .205, z + 3.42 - k * .055 - .042), (x + 1.45, .205, z + 3.42 - k * .055 - .042), (x + 1.45, .212, z + 3.42 - k * .055), (x + .05, .212, z + 3.42 - k * .055), 'slat') for k in range(n)]
        cooler(q, .82, z + 1.24, .62) if z else cooler(q, 6.86, z + 1.24, .62)
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=1.)
def crystal(): # today: blue glass from floor to floor, thin fins
    begin(12, 8, 57); base(); q = Made(); [mat(f'pan{i}', c, mask=k, rough=.12, dirt=.08) for i, (c, k) in enumerate((((.045, .095, .130), .12), ((.060, .120, .155), .16), ((.035, .080, .115), .08), ((.080, .145, .175), .20)))]; mat('frit', (.20, .27, .30), mask=.42, rough=.3, dirt=.2)
    for z in (0, 4):
        for i in range(8): x = i * 1.5; q.box(x, x + 1.5, 0, .02, z + .55, z + 4, f'pan{M.R.choice((0, 0, 1, 2, 2, 3))}').box(x, x + 1.5, 0, .02, z, z + .55, 'frit'); (M.R.random() < .22) and q.box(x + .04, x + 1.46, -.004, 0, z + 4 - M.R.uniform(.5, 2.4), z + 3.96, 'slat')
        for i in range(8): x = i * 1.5; q.box(x - .018, x + .018, -.05 if i % 2 else -.30, 0, z, z + 4, 'alu')
        q.box(0, 12, -.045, 0, z - .025, z + .025, 'alu').box(0, 12, -.03, 0, z + .54, z + .57, 'alu').box(0, 12, -.02, 0, z + 2.98, z + 3.0, 'alu')
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.2)
def bronze(): # brown glass behind beams of bronze
    begin(12, 7.6, 58); base(); mat('beam', (.095, .066, .042), rough=.35, metal=.35, dirt=.45); mat('panel', (.070, .050, .034), 'brushed_concrete_03', 2.2, much=.4, bump=0, dirt=.4); mat('brownglass', (.036, .024, .016), mask=.03, rough=.1, dirt=0); q = Made()
    for z in (0, 3.8):
        q.box(0, 12, .06, .08, z + .85, z + 3.8, 'brownglass').box(0, 12, .02, .08, z, z + .85, 'panel')
        for i in range(12):
            x = i * 1.0; d = M.R.random()
            if d < .5: h = M.R.choice((.55, 1.45, 2.9)); q.box(x + .05, x + .95, .05, .06, z + 3.78 - h, z + 3.78, 'slat')
            q.box(x - .075, x + .075, -.20, -.175, z, z + 3.8, 'beam').box(x - .02, x + .02, -.18, .06, z, z + 3.8, 'beam')
        q.box(0, 12, -.03, .06, z + .81, z + .89, 'beam').box(0, 12, -.03, .06, z - .04, z + .04, 'beam')
    q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=.5)
def party(): # where the next house stood: plain brick, windows that have been walled up
    begin(12, 6.6, 59); base(); bricks('brick', (.20, .115, .082), 'brick_wall_12', 1.7, dirt=1.); bricks('patch', (.27, .20, .155), 'brick_wall_10', 1.3, dirt=.9); mat('milk', (.36, .39, .38), mask=.30, dirt=.4); q = Made(); at = [(1.3, 1.3, .8, 1.25), (7.6, 1.3, .8, 1.25), (4.4, 4.6, .8, 1.25), (10.2, 4.6, .8, 1.25)]; hole(q, 'brick', at, .22)
    for i, a in enumerate(at): window(q, *a, 'steel', (1, 2), .15, .045, dress=('paper', 'none', 'blind', 'paper')[i], sill='stone')
    for x, z in ((4.4, 1.3), (10.2, 1.3), (1.3, 4.6), (7.6, 4.6)): q.box(x, x + .8, .0, .2, z, z + 1.25, 'patch').box(x - .06, x + .86, -.05, 0, z - .08, z, 'stone'); q.quad((x, -.003, z), (x + .8, -.003, z), (x + .8, -.003, z + 1.25), (x, -.003, z + 1.25), 'patch')
    spout(q, 6.35, 0, 6.6, 'steel'); q.drum(6.75, -.09, 0, 6.6, .085, 'steel', 14); [q.box(6.62, 6.88, -.12, 0, z, z + .05, 'steel') for z in (.8, 3.0, 5.2)]; wire(q, (3.1, 0), (3.1, 6.6)); wire(q, (3.22, 0), (3.2, 6.6)); wire(q, (0, 3.3), (12, 3.35), sag=.12); grille(q, 9.1, 2.9, .5, .35); cool(q, 2.6, 3.4, True); q.put((-1, 0, 1), (-1, 0, 1)); return dict(much=1.)

# ---- ground floors, 12 m wide, 4.2 m high
def deli():
    q = ground('floor_tiles_06', (.34, .32, .30), 'painted_brick', 61); w = [(.4, .55, 4.1, 2.35), (4.75, .04, 1.05, 2.86), (6.45, .04, 1.05, 2.86), (7.75, .55, 3.85, 2.35)]; hole(q, 'wall', w, .6); window(q, *w[0], 'green', (2, 0), .09, .06, sill=None, dress='none'); window(q, *w[3], 'black', (1, 0), .09, .06, sill=None, dress='none'); door(q, 4.75, 1.05, 'green'); door(q, 6.45, 1.05, 'black'); mat('tl', (.09, .17, .10), 'interior_tiles', .8, dirt=.7, grey=True); mat('t2', (.24, .22, .20), 'granite_tile', 1.2, dirt=.6); q.box(.3, 4.6, -.045, .02, 0, .53, 'tl').box(7.6, 11.7, -.045, .02, 0, .53, 't2')
    band(q, .2, 5.85, 'green'); band(q, 6.15, 11.8, 'black'); word('GROCERY & FLOWERS', 3.02, 3.32, .40, 'white', -.18, 5.1); word('HARDWARE  KEYS  PAINT', 9.0, 3.34, .36, 'yellow', -.18, 5.1); notes(q, .6, 1.75, 4); notes(q, 10.0, .8, 6); word('OPEN 24 HOURS', 2.4, 2.52, .20, 'red', .05); word('LOTTO', 5.27, 1.7, .15, 'teal', .46); spots(q, (1.4, 3.0, 4.6, 7.6, 9.2, 10.8))
    mat('crate', (.25, .15, .075), 'weathered_planks', .9, dirt=.4); [mat(n, c, rough=.55, dirt=.1) for n, c in (('apple', (.42, .035, .025)), ('lime', (.16, .30, .045)), ('orange_', (.62, .22, .02)), ('leaf', (.05, .14, .03)))]
    for i in range(6): # fruit in crates, one row above the other
        x = .5 + i * .66; q.box(x, x + .60, -.62, -.22, .30, .50, 'crate').box(x, x + .60, -.30, .05, .55, .75, 'crate'); [q.drum(x + .07 + (k % 6) * .092, -.55 + (k // 6) * .10, .48, .545, .048, ('apple', 'lime', 'orange_', 'leaf')[(i + k // 12) % 4], 9, .02) for k in range(18)]; [q.drum(x + .07 + (k % 6) * .092, -.24 + (k // 6) * .10, .73, .795, .048, ('orange_', 'leaf', 'apple', 'lime')[(i + k // 12) % 4], 9, .02) for k in range(18)]
    [plantpot(x, -.42, 0, k, s) for x, k, s in ((5.98, 1, 1.1), (6.28, 2, .9))]; q.box(0, 12, -.20, 0, 4.06, 4.2, 'clean').box(5.88, 6.12, -.12, 0, 0, 4.06, 'clean'); scan('trashbag', 11.75, -.42, 0, 20, 1.1); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.8)
def pizza():
    q = ground('concrete_pavers', (.36, .35, .32), 'Plaster005', 62); w = [(.55, .85, 3.0, 2.0), (3.9, .04, 1.05, 2.8), (6.3, .04, 1.05, 2.8), (7.7, .5, 3.8, 2.35)]; hole(q, 'wall', w, .6); window(q, *w[0], 'red', (2, 0), .09, .06, sill='white', dress='none'); window(q, *w[3], 'wood', (3, 1), .12, .06, sill='wood', dress='none'); door(q, 3.9, 1.05, 'red'); door(q, 6.3, 1.05, 'wood'); mat('chk', (.50, .48, .44), 'interior_tiles', .7, dirt=.8, grey=True); q.box(.4, 3.7, -.045, .02, 0, .80, 'chk'); [q.box(.4 + i * .235, .4 + i * .235 + .1175, -.05, 0, .30 + .1175 * (j + i % 2 * 0), .30 + .1175 * (j + 1), 'red') for i in range(14) for j in (0, 2)]
    band(q, .2, 5.4, 'red'); band(q, 6.0, 11.8, 'wood'); word('PIZZA BY THE SLICE', 2.8, 3.32, .40, 'white', -.18, 4.8); word('OLD BOOKS  -  RECORDS', 8.9, 3.34, .34, 'cream', -.18, 5.2); word('HOT  CHEAP  FAST', 2.05, 2.5, .19, 'yellow', .05); notes(q, .75, 1.0, 3); notes(q, 10.4, 1.7, 3); word('OPEN', 4.42, 1.62, .15, 'red', .46)
    for i in range(46): x = 7.86 + (i % 23) * .152; z = .62 if i < 23 else 1.0; h = M.R.uniform(.20, .30); q.box(x, x + M.R.uniform(.09, .14), -.02, .08, z, z + h, M.R.choice(('red', 'blue', 'green', 'cream', 'terra', 'black', 'teal')))
    q.box(7.7, 11.5, -.06, .1, .94, .99, 'wood'); scan('standing_chalkboard_01', 5.75, -.70, 0, -8, .82); scan('metal_trash_can', 5.25, -.4, 0, 40, 1.05, (lambda n: 'rust' not in n)); spots(q, (1.2, 2.8, 4.4)); [lamp(q, x, 2.72) for x in (7.55, 11.65)]; q.box(0, 12, -.20, 0, 4.06, 4.2, 'clean').box(5.60, 5.86, -.12, 0, 0, 4.06, 'clean'); wire(q, (5.95, 3.0), (5.95, 4.2)); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.8)
def bank():
    q = ground('granite_tile', (.30, .30, .31), 'concrete_wall_008', 63, size=2.4, much=.5); mat('gold', (.36, .24, .075), rough=.3, metal=.5, dirt=.4); w = [(1.0, .8, 1.9, 2.3), (9.1, .8, 1.9, 2.3), (4.55, .24, 2.9, 2.95)]; hole(q, 'wall', w, .8); [window(q, *a, 'bronze', (2, 2), .30, .06, sill='clean', dress='none') for a in w[:2]]; [q.rod((a[0] + .19 * k + .1, .10, a[1]), (a[0] + .19 * k + .1, .10, a[1] + a[3]), .014, 'black') for a in w[:2] for k in range(10)]
    window(q, *w[2], 'bronze', (0, 0), .6, .08, sill=None, dress='none'); q.box(4.55, 7.45, .52, .60, 2.45, 2.57, 'bronze'); [q.box(x, x + 1.30, .50, .58, .24, 2.45, 'bronze').box(x + .14, x + 1.16, .485, .50, .45, 1.15, 'gold').box(x + .20, x + 1.10, .475, .49, .51, 1.09, 'bronze').box(x + .14, x + 1.16, .485, .50, 1.35, 2.30, 'gold').box(x + .20, x + 1.10, .47, .488, 1.41, 2.24, 'glass') for x in (4.65, 6.05)]; [q.box(x, x + .05, .40, .46, 1.1, 1.6, 'gold') for x in (5.84, 6.11)]
    for i in range(2): q.box(4.0 - i * .25, 8.0 + i * .25, -.75 - i * .30, .6, 0, .24 - i * .12, 'stone')
    for x in (0, 3.9, 8.1): q.drum(x, -.12, .42, 3.28, .33, 'clean', 26, .285).box(x - .42, x + .42, -.52, .1, 0, .30, 'clean').box(x - .38, x + .38, -.48, .1, .30, .42, 'clean').box(x - .40, x + .40, -.50, .1, 3.28, 3.44, 'clean'); [q.box(x + math.cos(a) * .335 - .014, x + math.cos(a) * .335 + .014, -.12 + math.sin(a) * .335 - .014, -.12 + math.sin(a) * .335 + .014, .5, 3.2, 'dark') for a in np.linspace(-2.9, -.24, 9)]
    q.box(0, 12, -.52, 0, 3.44, 3.86, 'clean').box(0, 12, -.66, 0, 3.86, 4.0, 'clean').box(0, 12, -.74, 0, 4.0, 4.2, 'clean'); [q.box(i * .30, i * .30 + .15, -.60, -.5, 3.78, 3.86, 'clean') for i in range(40)]; word('HARBOR SAVINGS BANK', 6, 3.53, .27, 'gold', -.535, 6.4); [lamp(q, x, 2.3) for x in (4.3, 7.7)]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.6)
def stoop(): # two brownstones side by side: the doors are up a stair, which the game puts in front of them
    q = ground('concrete_pavers', (.36, .35, .32), 'worn_plaster_wall', 64); mat('wall', (.60, .60, .60), 'concrete_wall_009', 2.6, mask=1, much=.55, grey=True, bump=.3); mat('clean', (.66, .66, .66), 'concrete_wall_009', 2.2, mask=1, much=.6, grey=True, bump=.25); mat('brown', (.060, .040, .030), rough=.5, dirt=.3); w = []
    for h in (0, 6): w += [(h + .55, 1.45, 1.1, 2.2), (h + 2.35, 1.45, 1.1, 2.2), (h + 4.25, 1.2, 1.15, 2.6), (h + .6, .18, 1.0, .72), (h + 2.4, .18, 1.0, .72)]
    hole(q, 'wall', w, .4)
    for i, a in enumerate(w):
        x, z, b, h = a; k = i % 5
        if k < 2: window(q, *a, 'brown', (0, 1), .22, .065, sill=None, dress=('pair', 'sheer', 0, 0, 0, 'left', 'blind')[i] or 'none')
        elif k == 2: q.box(x, x + b, .28, .34, z, z + 2.1, 'brown').box(x + .12, x + b - .12, .26, .28, z + .85, z + 1.95, 'glass').box(x + .15, x + b - .15, .255, .28, z + .15, z + .70, 'wood').box(x, x + b, .28, .34, z + 2.1, z + 2.17, 'white').box(x + .06, x + b - .06, .30, .31, z + 2.17, z + h - .06, 'glass').drum(x + .16, .24, z + 1.0, z + 1.05, .03, 'yellow', 8)
        else: window(q, *a, 'black', (1, 0), .20, .05, sill=None, dress='none'); [q.box(x + u, x + u + .02, -.02, .0, z, z + h, 'black') for u in np.arange(.05, b, .13)]
        if k < 3: q.box(x - .17, x, -.07, 0, z - (.1 if k < 2 else 0), z + h, 'clean').box(x + b, x + b + .17, -.07, 0, z - (.1 if k < 2 else 0), z + h, 'clean').box(x - .24, x + b + .24, -.14, 0, z + h, z + h + .18, 'clean').box(x - .30, x + b + .30, -.26 if k < 2 else -.40, 0, z + h + .18, z + h + .27, 'clean')
        if k < 2: q.box(x - .2, x + b + .2, -.17, 0, z - .16, z - .05, 'clean')
    q.box(0, 12, -.08, 0, 1.05, 1.17, 'clean').box(0, 12, -.12, 0, 4.06, 4.2, 'clean'); [q.box(x - .05, x + .06, -.05, 0, 0, 4.2, 'brown') for x in (0, 6)]; [q.box(0, 12, -.003, 0, z, z + .014, 'dark') for z in np.arange(1.62, 4.1, .60)]; [lamp(q, h + 4.02, 2.75) for h in (0, 6)]; [plantpot(h + 3.75, -.35, 0, k, .95) for h, k in ((0, 0), (6, 1))]; scan('metal_trash_can', 1.95, -.4, 0, 60, 1.0, (lambda n: 'rust' not in n)); scan('metal_trash_can', 8.05, -.4, 0, 10, 1.0, (lambda n: 'rust' not in n)); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.9)
def glasshall():
    q = ground('granite_tile', (.33, .33, .34), 'concrete_wall_008', 65, size=2.4, much=.4); mat('granite', (.045, .046, .050), 'granite_tile', 1.8, rough=.25, dirt=.35, bump=.1); q.box(0, 12, 0, .3, 3.75, 4.2, 'granite').box(0, 12, 0, .3, 0, .14, 'granite'); [q.box(x - .42, x + .42, -.30, .3, 0, 4.2, 'granite') for x in (0,)]; q.box(.42, 11.58, .16, .18, .14, 3.75, 'glass'); [q.box(x - .03, x + .03, .04, .18, .14, 3.75, 'alu') for x in (1.9, 3.4, 4.72, 7.28, 8.6, 10.1)]; q.box(.42, 11.58, .06, .18, 2.72, 2.79, 'alu')
    q.drum(6, .10, .02, 2.72, 1.18, 'glass', 30).drum(6, .10, 2.72, 2.95, 1.24, 'alu', 30).drum(6, .10, 0, .06, 1.22, 'alu', 30); [q.rod((6 + math.cos(a) * 1.18, .10 + math.sin(a) * 1.18, .05), (6 + math.cos(a) * 1.18, .10 + math.sin(a) * 1.18, 2.72), .03, 'alu') for a in (-2.6, -2.0, -1.14, -.54)]; [q.box(x, x + .05, -.02, .04, .9, 2.0, 'alu') for x in (3.0, 3.78, 8.2, 8.98)]
    word('ONE HALOGEN PLAZA', 6, 3.86, .24, 'alu', -.02, 6); [q.box(x - .5, x + .5, -.62, -.12, 0, .55, 'granite') for x in (1.9, 10.1)]; [plantpot(x, -.37, .5, 1, 1.35) for x in (1.9, 10.1)]; q.box(3.9, 8.1, -1.4, .1, 3.05, 3.20, 'alu').box(3.95, 8.05, -1.38, .05, 3.03, 3.05, 'paper'); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.35)
def playhouse(): # the doors of a theatre; what glows above them the game puts up
    q = ground('terrazzo_tiles', (.34, .24, .20), 'Plaster006', 66); mat('gold', (.42, .28, .08), rough=.3, metal=.5, dirt=.4); mat('velvet', (.20, .020, .022), dirt=.5); q.box(0, 12, 0, .3, 3.3, 4.2, 'velvet').box(0, 12, 0, .3, 0, .25, 'granite' if 'granite' in M.MATS else 'black'); [q.box(x, x + 1.0, .20, .26, .02, 2.55, 'gold').box(x + .10, x + .90, .185, .20, .30, 2.42, 'glass').box(x + .42, x + .58, .12, .18, 1.0, 1.08, 'gold') for x in (3.35, 4.42, 6.58, 7.65)]; q.box(3.2, 8.8, .24, .30, 2.55, 3.3, 'glass').box(3.2, 8.8, .16, .24, 2.52, 2.62, 'gold')
    q.drum(6, .1, 0, 1.05, .52, 'velvet', 24).drum(6, .1, 1.05, 1.12, .56, 'gold', 24).drum(6, .1, 1.12, 2.2, .48, 'glass', 24).drum(6, .1, 2.2, 2.42, .56, 'gold', 24); word('TICKETS', 6, 2.24, .13, 'black', -.47)
    for k, (x, t, u, c) in enumerate(((.5, 'THE LAST', 'EXIT', 'teal'), (1.85, 'RAIN ON', 'MONDAY', 'red'), (9.2, 'NIGHT', 'SHIFT', 'blue'), (10.55, 'LADY', 'NEON', 'pink'))): q.box(x - .08, x + 1.08, -.10, .1, .70, 2.58, 'gold').box(x, x + 1.0, -.115, -.10, .78, 2.50, c).box(x + .12, x + .88, -.125, -.115, 1.25, 2.0, 'cream').box(x + .30, x + .70, -.135, -.12, 1.30, 1.92, 'black' if k % 2 else 'terra'); word(t, x + .5, 2.22, .17, 'white', -.13, .86); word(u, x + .5, .95, .22, 'yellow', -.13, .86); [q.drum(x - .04 + i * .098, -.12, 2.60, 2.66, .024, 'paper', 8) for i in range(12)]
    q.box(0, 12, -.10, 0, 2.95, 3.05, 'gold').box(0, 12, -.16, 0, 4.05, 4.2, 'gold'); [q.box(i * .5 + .1, i * .5 + .4, -.05, 0, 3.15, 3.95, 'velvet') for i in range(24)]; q.put((-1, 0, 1), (0,)); return dict(floor=True, much=.5)
def dock(): # the back of everything
    q = ground('worn_asphalt', (.12, .12, .125), 'painted_brick', 67, size=2.2, much=1.); bricks('brick', (.17, .095, .070), 'brick_wall_12', 1.6, dirt=1.); hole(q, 'brick', [(.5, .0, 3.2, 3.1), (4.4, 0, 3.2, 3.1), (8.35, 0, 1.0, 2.15), (9.9, 1.7, 1.5, 1.0)], .35); mat('door1', (.12, .17, .15), 'corrugated_iron_02', 2.0, much=.7, dirt=.9); mat('door2', (.23, .20, .16), 'corrugated_iron_02', 2.0, much=.8, dirt=1.)
    for x, m in ((.5, 'door1'), (4.4, 'door2')): q.box(x, x + 3.2, .22, .26, 0, 3.1, m); [q.box(x, x + 3.2, .195, .225, k * .155, k * .155 + .10, m) for k in range(20)]; q.box(x - .10, x, -.05, .25, 0, 3.15, 'steel').box(x + 3.2, x + 3.3, -.05, .25, 0, 3.15, 'steel').box(x - .1, x + 3.3, -.28, .1, 3.1, 3.42, 'steel').box(x + .1, x + 1.5, .15, .20, .05, .20, 'yellow').box(x + 1.7, x + 3.1, .15, .20, .05, .20, 'yellow')
    q.box(8.35, 9.35, .08, .13, 0, 2.15, 'blue').box(9.17, 9.23, .02, .08, 1.0, 1.12, 'alu'); window(q, 9.9, 1.7, 1.5, 1.0, 'steel', (4, 1), .15, .05, dress='paper'); [q.box(x - .012, x + .012, -.03, -.01, 1.65, 2.75, 'black') for x in np.arange(10.0, 11.4, .15)]; g = [(k % 4 * .25, .75 - k // 4 * .25, k % 4 * .25 + .25, 1 - k // 4 * .25) for k in range(16)]; [decal(x, z, w, h, 'GraffitiSet001', 1., own=g[k], mask=.6, y=y) for x, z, w, h, k, y in ((.8, .55, 2.4, 1.35, 6, .19), (4.7, .7, 2.2, 1.2, 1, .19), (7.75, 2.35, 1.7, .9, 10, -.006), (9.7, .3, 1.9, 1.0, 14, -.006))]
    word('NO PARKING', 6.0, 2.3, .26, 'yellow', .18, 2.4); word('NO PARKING', 2.1, 2.45, .24, 'white', .18, 2.4); [lamp(q, x, 3.42) for x in (3.95, 8.85)]; q.drum(7.98, -.09, 0, 4.2, .08, 'steel', 14); wire(q, (0, 3.75), (12, 3.78), sag=.1); wire(q, (9.6, 2.9), (9.6, 4.2)); grille(q, 10.2, 3.2, .8, .5); [scan('trashbag', x, -.45, 0, t, s) for x, t, s in ((11.2, 10, 1.3), (11.75, 120, 1.15), (10.7, 230, 1.05))]; scan('wooden_crate_01', 7.9 + .05, -.55, 0, 14, .9); scan('metal_trash_can', 3.98, -.42, 0, 10, 1.1, (lambda n: 'rust' not in n)); q.put((-1, 0, 1), (0,)); return dict(floor=True, much=1.)
TOWN = dict(tenement=tenement, walkup=walkup, brownstone=brownstone, pier=pier, chicago=chicago, ribbon=ribbon, crystal=crystal, bronze=bronze, party=party, deli=deli, pizza=pizza, bank=bank, stoop=stoop, glasshall=glasshall, playhouse=playhouse, dock=dock)
if __name__ == '__main__':
    for name, f in TOWN.items():
        if ONLY and name not in ONLY: continue
        try: finish(name, **f())
        except Exception as e: import traceback; traceback.print_exc(); print(name, 'FAILED', e, flush=True)
