# avif -> plain bytes (height, width, 3).   python3 -I tex.py <assets> <out> <what...>
import sys, numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
A, O = sys.argv[1:3]
def one(n):
    im = np.asarray(Image.open(f'{A}/car/{n}.avif').convert('RGB')); im.tofile(f'{O}/{n}.rgb'); return n, im.shape
if __name__ == '__main__':
    names = [f'{s}_{k}' for s in ('cabin', 'driver', 'wheel') for k in ('base', 'nrm', 'orm', 'fill', *[f'prt{i}' for i in range(8)])] + ['cabin_emit'] + [f'exterior_{k}' for k in ('base', 'nrm', 'orm', 'emit', *[f'prt{i}' for i in range(8)])] + ['under_base', 'under_nrm', 'under_orm']
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, names): print(*r)
