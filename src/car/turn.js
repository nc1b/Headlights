// The quick way round: out of full speed or on the spot, on a road that is hardly wider than the car is long. Brakes if it has to (steering stays with the driver), swings the tail round with the handbrake and helps along, so that the car ends up exactly the other way.
import { DT } from './tune.js';
import { clamp, wrap } from '../core/math.js';
export class UTurn {
  /** aim(): asked once the car is slow enough: { yaw: which way to look afterwards, off: metres right of the middle of the road }. */
  constructor(car, aim) { this.car = car; this.aim = aim; this.t = 0; this.still = 0; this.done = false; this.goal = 0; this.side = 0; this.wide = null; const long = car.p.nose - car.p.tail; this.slow = clamp(15 - long * .55 - Math.max(0, long - 7.6) * 5 /* a limousine */, 8, 13); }
  /** How far it still has to turn. */
  get left() { let r = wrap(this.goal - this.car.yaw) * this.side; if (r < -.9) r += Math.PI * 2; return r; }
  /** o: what hands or pilot would do now; gets changed. */
  step(o) {
    const c = this.car, v = Math.hypot(c.vel[0], c.vel[1]), turning = -c.rot[2]; this.t += DT; o.throttle = o.brake = o.handbrake = 0; o.clutch = 1; o.rear = 1; c.aidFront = c.aidRear = 1;
    if (this.wide === null) { if (v > this.slow && this.t < 6) { o.brake = 1; o.rear = .8; return o; } const a = this.aim(); this.wide = v; this.goal = a.yaw; this.side = (a.off > 0) === (v > 4) ? 1 : -1; this.t0 = this.t; } // sliding one drifts to the outside, from standing still to the inside: so always towards the middle of the road
    o.steer = 0; if (c.air > .3) return o; const s = this.side, r = this.left, most = clamp(1.9 + this.wide * .09, 1.9, 3.1), want = s * Math.sign(r) * Math.min(most, Math.sqrt(2 * 7 * Math.abs(r))), pull = clamp((want - turning) / .10, -13, 13); c.rot[2] -= pull * DT;
    if (r > .5) { o.steer = s; o.handbrake = 1; o.brake = v > 4 ? .9 : 0; c.aidRear = .62; c.aidFront = .92; if (v < 3 && this.wide < 5) { o.throttle = .75; o.clutch = o.handbrake = 0; c.aidRear = .30; c.aidFront = .75; } } else o.brake = c.speed < -.7 ? 1 : 0; // rolling backwards now: that has to end first
    this.still = Math.abs(r) < .05 && Math.abs(turning) < .35 && c.speed > -.9 ? this.still + DT : 0; if (this.still > .06 || this.t - this.t0 > 5) { this.done = true; c.aidFront = c.aidRear = 1; } return o;
  }
}
