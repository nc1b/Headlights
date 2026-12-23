"""Rims, as formulas: the rim has the radius 1, its outer side looks to +x. Tyres are made in the game (src/gl/wheels.js), so that every car can have its own.    <blender python> tools/cars/wheels.py"""
import numpy as np
from solid import *
PI = np.pi


def polar(f): return lambda x, y, z: f(x, np.sqrt(y * y + z * z), np.arctan2(z, y)) # f(depth, radius, angle)
def folded(n, f, off=0): # the same piece n times around
    s = 2 * PI / n
    def g(x, r, a): b = (a + off + s / 2) % s - s / 2; return f(x, r * np.cos(b), r * np.sin(b), r)
    return polar(g)
def lathe(pts): F = poly(pts); return polar(lambda x, r, a: F(x, r))
def barrel(face=.30, wide=.62, lip=.045): # the bed that the tyre sits on, open to the front
    return lathe([(face, 1.0), (face + .012, .985, .006), (face + .004, 1 - lip, .01), (face - .06, .925, .02), (-wide + face, .90, .02), (-wide + face, .97), (-wide + face - .03, .985), (-wide + face - .02, 1.0), (-wide + face + .05, .955, .02), (face - .05, .955, .02)])
def cap(r, x0, x1, edge=.02): return rod('x', 0, 0, x0, x1, r, edge)
def nuts(n, at, x0, x1, r=.028): return folded(n, lambda x, u, v, R: smax(np.sqrt((u - at) ** 2 + v * v) - r, np.maximum(x0 - x, x - x1), .01), PI / n)


def torque(): # five tapered spokes, the classic of the muscle years
    spoke = folded(5, lambda x, u, v, r: smax(smax(np.abs(v) - (.135 - .052 * np.clip((u - .2) / .7, 0, 1)), np.abs(x - (.255 - .16 * np.clip((r - .2) / .75, 0, 1) ** 1.5)) - .045, .035), np.maximum(r - .95, .1 - r)))
    return either(spoke, cap(.235, .08, .285, .05), k=.05), either(cap(.115, .2, .325, .03), nuts(5, .175, .2, .312))
def rally(): # eight fat round spokes
    disc = both(lathe([(.14, 0), (.20, .30, .05), (.23, .95, .02), (.15, .95, .02), (.10, .30, .05), (.05, 0)])); holes = folded(8, lambda x, u, v, r: np.sqrt(((u - .66) / 1.35) ** 2 + v * v) - .118); return either(less(disc, holes, k=.04), cap(.21, .04, .24, .04), k=.03), either(cap(.12, .2, .27, .02), nuts(5, .165, .15, .262))
def steel(): # what the car came with
    disc = lathe([(.02, 0), (.05, .32, .05), (.16, .46, .06), (.17, .62, .06), (.06, .82, .05), (.10, .95, .02), (.05, .95, .02), (.0, .82, .05), (.09, .60, .05), (.08, .48, .05), (-.02, .32, .04), (-.02, 0)]); holes = folded(12, lambda x, u, v, r: np.sqrt(((u - .755) / .8) ** 2 + (v / 1.4) ** 2) - .05); return less(disc, holes, k=.02), cap(.27, .02, .17, .05)
def blade(): # ten thin spokes in pairs
    s = folded(5, lambda x, u, v, r: smax(smax(np.abs(np.abs(v) - (.045 + .13 * np.clip((r - .2) / .75, 0, 1))) - (.036 - .010 * r), np.abs(x - (.235 - .055 * (r - .2))) - .042, .02), np.maximum(r - .96, .1 - r))); return either(s, cap(.20, .12, .265, .04), k=.04), either(cap(.095, .2, .285, .02), nuts(5, .145, .2, .275, .02))
def mesh_(): # crossed spokes and a deep dish
    def one(sg): return folded(16, lambda x, u, v, r: smax(smax(np.abs(v + sg * (.30 * (r - .56))) - .021, np.abs(x - (.07 + .05 * (1 - r))) - .032, .015), np.maximum(r - .93, .22 - r)))
    return either(one(1), one(-1), cap(.27, .02, .125, .04), k=.02), either(cap(.13, .1, .175, .03), nuts(10, .20, .08, .145, .016))
def fan(): # a turbine: made for one side only, the other wheel is its mirror image
    s = folded(18, lambda x, u, v, r: smax(smax(np.abs(v - .34 * (r - .55) - (x - .15) * .55) - .024, np.abs(x - .165) - (.065 + .02 * r), .02), np.maximum(r - .94, .2 - r))); return either(s, cap(.27, .06, .25, .04), k=.02), cap(.16, .2, .275, .04)
def moon(): # a smooth lid
    return lathe([(.14, 0), (.155, .25, .3), (.12, .62, .3), (.05, .90, .05), (.02, .95), (-.02, .95), (-.02, 0)]), either(cap(.10, .1, .175, .03), polar(lambda x, r, a: np.sqrt((r - .72) ** 2 + (x - .095) ** 2) - .013))
def wires(): # sixty thin wires
    def one(n, tw, x0, x1, off): return folded(n, lambda x, u, v, r: np.sqrt((v - tw * (r - .2) * (1 - r) * 1.2) ** 2 + (x - (x0 + (x1 - x0) * np.clip((r - .14) / .78, 0, 1))) ** 2) * .95 - .0135 + np.maximum(np.maximum(r - .94, .12 - r), 0), off)
    return either(one(15, .55, .30, .02, 0), one(15, -.55, .30, .02, PI / 15), one(15, .55, .12, -.12, PI / 30), one(15, -.55, .12, -.12, PI / 10)), either(cap(.155, .02, .33, .04), rod('x', 0, 0, .3, .40, .075, .03), folded(3, lambda x, u, v, r: smax(np.abs(v) - .035, np.maximum(np.abs(x - .37) - .02, r - .20), .01)))
def spikes(): # for those who come from behind
    s = folded(6, lambda x, u, v, r: smax(smax(np.abs(v) - (.05 + .10 * np.clip((r - .2) / .75, 0, 1)), np.abs(x - .16) - .05, .03), np.maximum(r - .95, .1 - r))); return either(s, cap(.22, .08, .23, .04), k=.03), either(polar(lambda x, r, a: (r - .11 * np.clip((.62 - x) / .42, 0, 1)) * .96 + np.maximum(.18 - x, 0) * 2), folded(6, lambda x, u, v, r: (np.sqrt((u - .60) ** 2 + v * v) - .045 * np.clip((.42 - x) / .22, 0, 1)) * .97 + np.maximum(.18 - x, 0) * 2))


RIMS = [('Torque', torque), ('Rally', rally), ('Steel', steel), ('Blade', blade), ('Mesh', mesh_), ('Turbine', fan), ('Moon', moon), ('Wire', wires), ('Spikes', spikes)]
