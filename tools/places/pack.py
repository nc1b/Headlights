"""Photos of all lands for the menu -> assets/places.webp: four in a row, 480 x 240 each, in the order of src/world/lands.js. They are taken in the game itself (960 x 540, highest quality), at the places below.      python3 tools/places/pack.py <folder with the photos, 00.jpg ... 15.jpg> assets"""
import pathlib, sys
from PIL import Image
SRC, OUT = map(pathlib.Path, sys.argv[1:3])
# land: code, where one stands (road @ metres, or x, y and heading in degrees)
SHOTS = ['071184 e0@260', '181184 e0@200', '281184 e0@240', '361184 e0@230', '481184 e0@260', '571184 e0@240', '671184 e0@240', '781184 e0@420', '801184 e0@240', '956184 e2@60', '907784 hub+0,60 looking south', '857584 e1@60', '007587 242,237,85', '257587 277,241,79', '457587 -400,-24,72', '704587 48 m before the line']
s = Image.new('RGB', (1920, 240 * -(-len(SHOTS) // 4)))
for i in range(len(SHOTS)): im = Image.open(SRC / f'{i:02d}.jpg').convert('RGB'); w, h = im.size; k = w // 2; top = round((h - k) * .45); s.paste(im.crop((0, top, w, top + k)).resize((480, 240), Image.LANCZOS), (i % 4 * 480, i // 4 * 240))
s.save(OUT / 'places.webp', quality=82, method=6); print('places.webp', (OUT / 'places.webp').stat().st_size // 1024, 'kB')
