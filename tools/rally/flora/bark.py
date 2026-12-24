# avif -> plain bytes: bark, and the pictures of whole trees from eight sides.   python3 -I bark.py <assets> raw
import sys, numpy as np
from PIL import Image
A, O = sys.argv[1:3]; np.asarray(Image.open(f'{A}/veg/bark_base.avif').convert('RGB')).tofile(f'{O}/bark.rgb')
for k in ('base', 'nrm', 'ao'): np.asarray(Image.open(f'{A}/veg/imp_{k}.avif').convert('RGBA')).tofile(f'{O}/imp_{k}.rgba')
