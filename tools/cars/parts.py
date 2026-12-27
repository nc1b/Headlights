"""What the shapes of all cars are put together from: wheels, panes, panels, lamps, bars, seats and dashboard. Lists of (y, z, radius) are seen from the side, (x, z, radius) from the front."""
import numpy as np
from solid import *


def wheels(front, rear, r, w, x, rr=None, rw=None, rx=None): return [dict(y=front, r=r, w=w, x=x), dict(y=rear, r=rr or r, w=rw or w, x=rx or x)]
def glass_side(pts, x=.35): return both(side(pts), outside(x))
def glass_front(pts, y): return both(front([(-a, *b) for a, *b in pts[::-1]] + list(pts)), ahead(y))
def glass_back(pts, y): return both(front([(-a, *b) for a, *b in pts[::-1]] + list(pts)), behind(y))
def panel(x0, x1, z0, z1, y, r=.02, back=False): return both(twin(front([(x0, z0, r), (x1, z0, r), (x1, z1, r), (x0, z1, r)])), behind(y) if back else ahead(y))
def middle(x1, z0, z1, y, r=.02, back=False): return both(front([(-x1, z0, r), (x1, z0, r), (x1, z1, r), (-x1, z1, r)]), behind(y) if back else ahead(y))
def disc(x, z, r, y, back=False): return twin(rod('y', x, z, -9 if back else y, y if back else 9, r))
def band(z0, z1, y, back=False): return both(above(z0), below(z1), behind(y) if back else ahead(y))
def strip(z0, z1, y0, y1): return both(above(z0), below(z1), ahead(y0), behind(y1), outside(.4))
def inside(seat_y, seat_z, dash_y, dash_z, half, rows=(0,), wheel_z=None, tall=.62, bench=False):
    """Seats, dashboard and steering wheel; the driver sits on the left. Gives parts and the places that the game needs."""
    x = half * .5; wz = wheel_z or dash_z + .02; out = []; seats = []
    for r in rows:
        y = seat_y + r; w = half * .86 if not bench else half * 1.7; f = either(box(0 if bench else x, y, seat_z, w, .50, .15, .06), turn_x(box(0 if bench else x, y - .27, seat_z + tall / 2, w * .96, .14, tall, .06), .22, y - .27, seat_z), k=.05); seats.append(f if bench else twin(f))
    for f in seats: out.append(('seat', f, None, 420, dict(step=.018)))
    out.append(('inside', both(box(0, dash_y, dash_z - .06, half * 2 - .06, .34, .24, .09)), None, 220, dict(step=.02)))
    sy, sz = dash_y - .27, wz; col = pipe((-x, dash_y - .05, sz - .10), (-x, sy + .02, sz), .028); rim = turn_x(either(ring('y', -x, sz, sy, .178, .015), rod('y', -x, sz, sy - .012, sy + .012, .05), both(box(-x, sy, sz, .34, .014, .03, .004)), both(box(-x, sy, sz - .08, .03, .014, .16, .004))), -.42, sy, sz); out.append(('black', either(rim, col), ([-x - .26, sy - .2, sz - .3], [-x + .26, dash_y + .1, sz + .3]), 420, dict(step=.009, mirror=False))); return out, dict(seat=[-x, seat_y, seat_z + .08], wheel=[-x, sy, sz])


def beyond(x, z, slope): return lambda X, Y, Z: (x - (Z - z) * slope - np.abs(X)) * .85 # outside of a plane that leans in like a pillar
def frame_of(reg, w=.014): return less(grow(reg, w), grow(reg, .001)) # the edge around a window
