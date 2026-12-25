"""What one sees behind the windows of the coast city -> <out>/rooms.png (eight homes, eight offices, 4 x 4) and <out>/stores.png (eight shops, 2 x 4), 1024 x 1024 each.      <python with bpy> tools/facades/rooms.py <folder with scans> <out> [threads=3] [samples=64] [only=3,17]
Boxes with scanned furniture in them (polyhaven.com, CC0), lit by their own lamps, seen from the street."""
import pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import make as M
from make import *
ONLY = [int(x) for x in M.ARG['only'].split(',')] if M.ARG.get('only') else None
def room(w, d, h, wall, floor, light, seed, wide): # a box, open towards us
    begin(w, h, seed, 0); S = M.S; S.render.resolution_x = wide; S.render.resolution_y = 256; S.render.image_settings.file_format = 'OPEN_EXR'; k = h / w * wide / 256; S.render.pixel_aspect_x, S.render.pixel_aspect_y = max(1, 1 / k), max(1, k); # the opening fills the picture
    base(); mat('w', *wall) if isinstance(wall, tuple) and isinstance(wall[0], tuple) else mat('w', wall, 'PaintedPlaster017', 2.4, dirt=0); mat('f', *floor); mat('c', (.62, .61, .57), 'PaintedPlaster017', 2.4, dirt=0); mat('lamp', light, glow=9); mat('dim', light, glow=4)
    c = S.camera; c.data.type = 'PERSP'; c.data.sensor_width = 36; c.data.sensor_fit = 'HORIZONTAL'; eye = 5.2 if w < 5 else 5.6; c.data.lens = 36 * eye / w; c.location = (w / 2, -eye, 1.5); c.data.shift_y = (h / 2 - 1.5) / w; q = Made(); q.box(-.1, w + .1, d, d + .1, 0, h, 'w').box(-.1, 0, 0, d, 0, h, 'w').box(w, w + .1, 0, d, 0, h, 'w').box(0, w, 0, d, -.1, 0, 'f').box(0, w, 0, d, h, h + .1, 'c'); q.box(0, w, d - .02, d, 0, .1, 'white'); S.view_layers[0].cycles.use_denoising = True; return q
def shot_(name, q): q.put((0,), (0,)); return shot(str(M.OUT / f'_{name}'))
def pic(q, x, z, w, h, d, m, frame='bronze'): q.box(x, x + w, d - .04, d - .01, z, z + h, frame).box(x + .05, x + w - .05, d - .05, d - .03, z + .05, z + h - .05, m)
WOOD, TILE, CARPET = ((.26, .16, .09), 'brown_planks_05', 2.2), ((.42, .38, .32), 'floor_tiles_06', 2), ((.13, .14, .16), 'rough_linen', 1.5)
def home(k):
    r = random.Random(100 + k); wall = [(.52, .42, .30), (.36, .46, .46), (.58, .53, .45), (.48, .29, .23), (.38, .42, .53), (.60, .58, .52), (.50, .48, .30), (.44, .34, .40)][k]; q = room(4, 4, 2.8, wall, WOOD if k % 3 else TILE, (1., .70, .40), 300 + k, 256); x = r.uniform(1.2, 2.6)
    if k == 2: scan('GothicBed_01', 2.0, 2.6, 0, 0, .95); scan('ClassicNightstand_01', 3.5, 3.4, 0); q.drum(3.5, 3.4, .72, .98, .13, 'lamp', 14, .09)
    elif k == 5: scan('round_wooden_table_01', 2.0, 2.2, 0); [scan('dining_chair_02', 2 + dx, 2.2 + dy, 0, t) for dx, dy, t in ((-.9, 0, 90), (.9, .1, -90), (0, .9, 180))]; scan('wine_bottles_01', 2.0, 2.2, .78, 0, .9)
    else: scan(('sofa_02', 'sofa_03', 'Sofa_01', 'sofa_03', 'sofa_02', '', 'Sofa_01', 'sofa_03')[k], x, 3.35, 0, 0, 1); scan(('modern_coffee_table_01', 'CoffeeTable_01')[k & 1], x, 2.1, 0, r.uniform(-15, 15)); scan(('ArmChair_01', 'mid_century_lounge_chair', 'GreenChair_01')[k % 3], 3.45 if x < 2 else .6, 2.0, 0, -60 if x < 2 else 60)
    if k in (0, 3, 6): scan('wooden_bookshelf_worn', .55, 3.7, 0)
    if k in (1, 4, 7): scan('painted_wooden_cabinet', 3.4, 3.7, 0); scan('Television_01', 3.4, 3.65, .92, 0, 1) if k != 4 else plantpot(3.4, 3.6, .92, 1, .8)
    pic(q, r.uniform(.8, 2.4), 1.45, r.uniform(.6, 1.2), .75, 4, r.choice(('blue', 'pink', 'yellow', 'teal', 'red'))); plantpot(.35 if k & 1 else 3.7, 1.0, 0, 0, 1.15)
    lx = .4 if k & 1 else 3.6; q.drum(lx, 3.5, 0, 1.45, .02, 'dark', 8).drum(lx, 3.5, 1.42, 1.78, .21, 'lamp', 18, .13); q.drum(2, 2, 2.42, 2.55, .24, 'lamp', 20)
    if k in (1, 6): px = r.uniform(1.3, 2.7); q.drum(px, 1.5, .80, 1.42, .19, 'blue' if k == 1 else 'red', 14, .16).drum(px, 1.5, 0, .82, .15, 'dark', 12).drum(px, 1.5, 1.50, 1.74, .10, 'terra', 14)
    return shot_('home', q)
def bureau(k):
    r = random.Random(200 + k); q = room(4, 5, 2.8, (.50, .52, .54), CARPET, (.92, .97, 1.), 400 + k, 256)
    for j in range(2):
        for x in (.95, 2.95): y = 1.9 + j * 1.9; scan('metal_office_desk', x, y, 0, 180 if j else 0, .95); q.box(x - .28, x + .28, y - .05, y - .02, .92, 1.26, 'black').box(x - .03, x + .03, y - .04, y, .74, .95, 'black').box(x - .26, x + .26, y - .056, y - .05, .94, 1.24, 'dim' if r.random() < .4 else 'dark'); scan('drawer_cabinet', x + .75, y + .2, 0, 0, .8) if r.random() < .5 else None
    [q.box(.6 + i * 1.6, 1.8 + i * 1.6, 1 + j * 1.8, 1.3 + j * 1.8, 2.74, 2.78, 'lamp') for i in range(2) for j in range(2)]; plantpot(.3, .8, 0, 0, 1.2) if k & 1 else None; scan('steel_frame_shelves_03', 3.5, 4.7, 0, 0, .9); pic(q, .7, 1.3, 1.5, .8, 5, r.choice(('paper', 'teal', 'blue')), 'alu'); n = r.randrange(0, 26)
    [q.quad((0, .06, 2.78 - i * .05 - .042), (4, .06, 2.78 - i * .05 - .042), (4, .075, 2.78 - i * .05), (0, .075, 2.78 - i * .05), 'slat') for i in range(n)]
    return shot_('bureau', q)
def goods(q, r, x0, x1, y, z, h=.34, deep=.3): # whatever stands on a shelf
    x = x0
    while x < x1 - .06: w = r.uniform(.06, .24); q.box(x, min(x + w, x1), y, y + deep * r.uniform(.6, 1), z, z + h * r.uniform(.35, 1), r.choice(('red', 'yellow', 'teal', 'blue', 'paper', 'pink', 'green', 'cream', 'white', 'wood'))); x += w + r.uniform(.005, .05)
def store(k):
    r = random.Random(500 + k); W_ = 6; wall = [(.42, .55, .55), (.60, .60, .57), (.50, .38, .24), (.20, .12, .09), (.55, .60, .62), (.58, .50, .36), (.62, .58, .54), (.36, .30, .42)][k]; q = room(W_, 6, 3.1, wall, [WOOD, TILE, WOOD, WOOD, TILE, TILE, TILE, CARPET][k], [(1., .84, .64), (.92, .97, 1.), (1., .72, .44), (1., .55, .28), (.90, .97, 1.), (1., .90, .74), (1., .86, .68), (1., .80, .60)][k], 600 + k, 512); strip = lambda: [q.box(.8 + i * 1.7, 2.0 + i * 1.7, 1.2 + j * 1.9, 1.32 + j * 1.9, 3.02, 3.07, 'lamp') for i in range(3) for j in range(3)]
    if k in (0, 7): # clothes: rails, shelves, boards against the wall
        for y, x in ((2.0, 1.4), (3.4, 4.3), (2.2, 4.5)): q.line([(x - .7, y, 0), (x - .7, y, 1.4), (x + .7, y, 1.4), (x + .7, y, 0)], .018, 'alu', 8); [folds(q, x - .64 + i * .115, x - .56 + i * .115, y, .55 + r.uniform(0, .15), 1.36, r.choice(('teal', 'pink', 'yellow', 'white', 'blue', 'red', 'cream')), .03, .02) or q.box(x - .635 + i * .115, x - .57 + i * .115, y - .22, y + .2, .6, 1.33, r.choice(('teal', 'pink', 'yellow', 'white', 'blue', 'red', 'cream'))) for i in range(11)]
        for z in (.5, 1.0, 1.5, 2.0): q.box(.2, 5.8, 5.5, 5.95, z, z + .03, 'wood'); goods(q, r, .3, 5.7, 5.6, z + .03, .30)
        if k == 0: [q.quad((x, 5.45, .1), (x + .42, 5.45, .1), (x + .36, 5.5, 2.3), (x + .06, 5.5, 2.3), m) for x, m in ((.5, 'red'), (1.05, 'yellow'), (4.6, 'teal'), (5.15, 'pink'))]
        [q.box(x - .35, x + .35, .8, 1.3, 0, .4, 'white').drum(x, 1.05, .45, 1.2, .16, m, 16, .19).drum(x, 1.05, 1.25, 1.5, .09, 'cream', 14).drum(x, 1.05, .4, .9, .12, 'dark', 12) for x, m in ((.9, 'pink'), (5.1, 'teal'))]; strip()
    elif k in (1, 5): # a pharmacy, a grocery: rows of shelves
        for y in (2.0, 3.6): [q.box(.4, 5.6, y, y + .5, z, z + .03, 'white') or goods(q, r, .45, 5.55, y + .03, z + .03, .32, .42) for z in (.1, .5, .9, 1.3)]
        [q.box(.1, 5.9, 5.5, 5.95, z, z + .03, 'white') or goods(q, r, .15, 5.85, 5.55, z + .03, .34) for z in (.2, .7, 1.2, 1.7, 2.2)]; q.box(3.9, 5.7, .9, 1.4, 0, 1.0, 'wood'); scan('CashRegister_01', 4.7, 1.15, 1.0, 180, 1); strip(); [scan('wicker_basket_01', x, 1.0, 0, 0, 1.1) for x in (.7, 1.4)] if k == 5 else None
    elif k in (2, 6): # a cafe, a bakery
        q.box(.6, 4.6, 3.6, 4.2, 0, 1.08, 'wood').box(.55, 4.65, 3.55, 4.25, 1.08, 1.13, 'stone').box(.8, 2.6, 3.65, 4.1, 1.13, 1.55, 'milk') if 'milk' in M.MATS else q.box(.6, 4.6, 3.6, 4.2, 0, 1.08, 'wood').box(.55, 4.65, 3.55, 4.25, 1.08, 1.13, 'stone'); [q.box(.3, 5.7, 5.6, 5.95, z, z + .03, 'wood') or goods(q, r, .4, 5.6, 5.62, z + .03, .30) for z in (1.3, 1.75, 2.2)]; pic(q, 1.2, 2.45, 3.4, .5, 5.6, 'dark', 'wood'); [scan('round_wooden_table_01', x, y, 0, 0, .8) or [scan('dining_chair_02', x + dx, y + dy, 0, t) for dx, dy, t in ((-.75, 0, 90), (.75, 0, -90))] for x, y in ((1.5, 1.5), (4.3, 1.7))]; [q.line([(x, 2.6, 3.1), (x, 2.6, 2.35)], .008, 'black').drum(x, 2.6, 2.12, 2.36, .15, 'lamp', 18, .06) for x in (1, 2.2, 3.4, 4.6)]; [q.line([(x, 1.2, 3.1), (x, 1.2, 2.45)], .008, 'black').drum(x, 1.2, 2.28, 2.46, .12, 'lamp', 18, .05) for x in (1.5, 4.3)]; plantpot(5.6, 1.0, 0, 0, 1.3); scan('CashRegister_01', 3.8, 3.9, 1.13, 180, .9)
    elif k == 3: # a bar
        q.box(.5, 5.5, 3.4, 4.0, 0, 1.1, 'wood').box(.4, 5.6, 3.3, 4.1, 1.1, 1.16, 'bronze'); [scan('bar_chair_round_01', x, 2.8, 0, 0, 1) for x in (1.0, 1.9, 2.8, 3.7, 4.6)]
        for z in (1.35, 1.75, 2.15): q.box(.5, 5.5, 5.6, 5.95, z, z + .03, 'wood').box(.5, 5.5, 5.93, 5.95, z + .03, z + .30, 'dim'); [q.drum(.6 + i * .105, 5.75, z + .03, z + r.uniform(.22, .33), .032, r.choice(('green', 'terra', 'teal', 'yellow', 'red', 'dark')), 8, .015) for i in range(46)]
        [q.line([(x, 3.4, 3.1), (x, 3.4, 2.4)], .008, 'black').drum(x, 3.4, 2.2, 2.42, .13, 'lamp', 16, .05) for x in (1.2, 2.4, 3.6, 4.8)]; [q.drum(x, 2.75, 1.0, 1.55, .19, m, 14, .15).drum(x, 2.75, 1.62, 1.86, .10, 'terra', 12) for x, m in ((1.9, 'blue'), (3.7, 'red'))]; q.box(.2, .3, 5.0, 5.05, 1.6, 2.2, 'dim')
    elif k == 4: # washing machines
        [q.box(.3 + i * .78, 1.0 + i * .78, 4.6, 5.3, z, z + .92, 'white').drum(.65 + i * .78, 4.95, z, z, .01, 'dark') or [q.line([(.65 + i * .78 + math.cos(t) * .23, 4.585, z + .48 + math.sin(t) * .23) for t in np.linspace(0, math.tau, 21)], .03, 'alu'), q.quad((.45 + i * .78, 4.59, z + .28), (.85 + i * .78, 4.59, z + .28), (.85 + i * .78, 4.59, z + .68), (.45 + i * .78, 4.59, z + .68), 'dark'), q.box(.34 + i * .78, .96 + i * .78, 4.585, 4.6, z + .78, z + .88, 'blue')] for i in range(7) for z in (0, .95)]; [q.box(x, x + 1.6, 2.2, 2.8, .42, .47, 'yellow').box(x + .1, x + .16, 2.3, 2.7, 0, .42, 'alu').box(x + 1.44, x + 1.5, 2.3, 2.7, 0, .42, 'alu') for x in (.8, 3.6)]; strip(); scan('wicker_basket_01', 2.7, 2.4, 0, 0, 1.3); pic(q, 2.0, 2.2, 2.0, .6, 6, 'paper', 'alu')
    return shot_('store', q)
if __name__ == '__main__':
    M.SPP = int(M.ARG.get('samples', 64)); R1, R2 = np.zeros((1024, 1024, 3), np.float32), np.zeros((1024, 1024, 3), np.float32); T = M.OUT / 'cells'; T.mkdir(exist_ok=True)
    for k in range(24):
        f = T / f'{k}.npy'
        if (ONLY and k in ONLY) or not f.exists(): a = home(k) if k < 8 else bureau(k - 8) if k < 16 else store(k - 16); np.save(f, a); print('room', k, flush=True)
        a = np.load(f); a = a / max(np.percentile(a.mean(2), 55), 1e-4) * (.13 if k != 19 else .08); a = a / (a + .55) * 1.35; (R1.__setitem__((slice(k // 4 * 256, k // 4 * 256 + 256), slice(k % 4 * 256, k % 4 * 256 + 256)), a[:256, :256]) if k < 16 else R2.__setitem__((slice((k - 16) // 2 * 256, (k - 16) // 2 * 256 + 256), slice((k - 16) % 2 * 512, (k - 16) % 2 * 512 + 512)), a[:256, :512]))
    for a, n in ((R1, 'rooms'), (R2, 'stores')): Image.fromarray((np.sqrt(np.clip(a, 0, 1)) * 255 + .5).astype(np.uint8)).save(M.OUT / f'{n}.png')
    print('ROOMS DONE', flush=True)
