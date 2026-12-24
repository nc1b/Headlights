#!/usr/bin/env python3
"""Smaller pictures of ground and road for the drawing engine without WebGL (src/soft/):   python3 tools/convert/flat.py   (needs Pillow and numpy)

A page can only read the pixels of a picture safely where nothing is see-through. In ground.webp and road.webp the fourth channel is a height, though. So here it lies beside the colours, as a grey picture of its own:
left half red, green, blue; right half the fourth channel."""
import pathlib
import numpy as np
from PIL import Image

A = pathlib.Path(__file__).resolve().parents[2] / 'assets'


def lay(name, k, out, quality):
    a = np.asarray(Image.open(A / name).convert('RGBA')).astype(np.float64)
    h, w = a.shape[0] // k, a.shape[1] // k
    s = a.reshape(h, k, w, k, 4).mean((1, 3)).round().astype(np.uint8)  # plain averages: straight colours, nothing multiplied
    both = np.concatenate([s[..., :3], np.repeat(s[..., 3:], 3, 2)], 1)
    Image.fromarray(both).save(A / out, quality=quality, method=6)
    print(out, both.shape, (A / out).stat().st_size)


lay('ground.webp', 4, 'ground-flat.webp', 88)
lay('road.webp', 2, 'road-flat.webp', 88)
