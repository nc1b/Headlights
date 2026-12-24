import sys; sys.path.insert(0, '.')
src = open('export.py').read().split('# ---- the cabin that stands still')[0]; exec(src)
for n in ('cockpit', 'cockpit-light'): im = Image.open(O + n + '.webp').convert('RGBA'); open(O + n + '.rgba', 'wb').write(im.tobytes())
print(size)
