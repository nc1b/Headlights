// From the drive to the cockpit: where one sits, what the driver feels and does, how light it is in there, what the display says.
import { V, clamp } from '../core/math.js';
import { WHEEL } from '../cockpit/cockpit.js';
import { time } from './match.js';
import { underTrees } from '../world/lands.js';
const SEATS = { 3: 'seat', 6: 'side' };
/** Is this view one from a seat, with a cockpit around it? */
export const seatView = (kind) => SEATS[kind];
/** Bonnets: where they begin behind the windscreen (m ahead), how high they get, and how far they sink here so that the edge of the dashboard covers their rear end and no road shows through between the two (worked out with rays along that edge). Whatever is farther back or higher belongs to the car's own cabin and would stand in front of the cockpit; cars that are not listed have nothing one could see from their seat. */
const BONNET = { 'VARG R4': [.60, .99, 0], Brawler: [.62, 1.03, .14], 'Low Tide': [.70, .96, .057], Mulehide: [.80, 1.31, .047], Vesper: [1.0, .78, 0], Kaze: [.62, .92, 0], Granite: [.92, 1.21, .032], 'Last Ride': [1.2, 1.07, .05], Patrol: [.62, 1.05, .01], 'Fare Game': [.62, 1.12, .02], Sasquash: [.80, 2.19, .02], 'Red Carpet': [2.1, 1.03, .04], Photon: [.80, .82, .06] };
/** The camera for one of the two seats, in the space of the car: the wheel of the cockpit stands where that of the car is. bonnet: what of the car itself is drawn. */
export function cabinFor(C, ride, name, aspect) { const E = C.eye(name), w = ride.at.wheel, off = V.sub(w, WHEEL), B = BONNET[ride.look.car] ?? [99, 0, 0]; return { name, eye: V.add(E.eye, off), fwd: E.fwd, up: E.up, tv: C.lens(name, aspect), bonnet: [B[0], B[1], -B[2]] }; }
/** For the driver's body: degrees, revs as if every engine ended at 8200. */
export function feels(ride, own) {
  if (own) { const c = ride.car, d = c.drive, p = c.p, q = c.inp ?? {}, hand = ride.gearbox === 'real' || ride.gearbox === 'stick'; return { speed: c.speed, ax: c.acc[1], ay: c.acc[0], az: c.acc[2], steerWheel: clamp(ride.wheelTurn / 1.9, -1, 1) * 105, throttle: d.throttle, brake: q.brake ?? 0, handbrake: q.handbrake ?? 0, clutch: d.own ? q.clutch ?? 0 : 0, gear: d.gear, rpm: d.rpm * 8200 / p.topAt, top: Array.from(p.top), shifting: hand ? false : d.shifting, shifter: 0 }; }
  const v = ride.vel, was = ride.velWas ?? v, dt = 1 / 60, m = ride.m, a = V.mul(V.sub(v, was), 1 / dt), s = (ride.feltA ??= [0, 0, 0]); ride.velWas = v.slice(); for (let i = 0; i < 3; i++) s[i] += (clamp(a[0] * m[i * 4] + a[1] * m[i * 4 + 1] + a[2] * m[i * 4 + 2], -14, 14) - s[i]) * .12; return { speed: ride.speed, ax: s[1], ay: s[0], az: s[2], steerWheel: clamp(ride.wheelTurn / 1.9, -1, 1) * 105, throttle: ride.throttle ?? .4, brake: ride.lights.brake, handbrake: 0, clutch: 0, gear: ride.gear ?? 1, rpm: ride.rpm ?? 3000, top: null, shifting: false, shifter: 0 };
}
/** Light from ahead, left, right, behind, of the lamp inside, of everything that shines by itself; 1 = as bright as on the road in the wood on the film's grey day. */
export function cabinLight(scene, m, ride) {
  const S = m.air, L = m.ground.land, under = underTrees(L), flash = m.flash * 1.6, dark = !!S.dark, E = 2 ** (S.ev + (dark ? .25 : .45)) * .4 * (scene.gain ?? 1) * (m.ground.world.bright ?? 1), p = ride.place, y = ride.yaw, look = (a, d) => m.ground.dusk((m.ground.height(p[0] + Math.sin(y + a) * d, p[1] + Math.cos(y + a) * d), m.ground.hit.over)), T = (scene.cabinSky ??= [1, 1, 1, 1]), goal = [look(0, 16), look(-Math.PI / 2, 9), look(Math.PI / 2, 9), look(Math.PI, 14)];
  for (let i = 0; i < 4; i++) T[i] += (goal[i] - T[i]) * .12; const sun = S.sun[2], az = S.sun[1] * Math.PI / 180 - y, side = [Math.cos(az), -Math.sin(az), Math.sin(az), -Math.cos(az)], lamp = dark && ride.lights.head ? .045 : 0, out = [];
  for (let k = 0; k < 4; k++) out.push(S.up.map((x, i) => (x * under * T[k] / .29 + sun[i] * Math.max(0, side[k]) * .55 * T[k] ** 2 + flash * [.8, .9, 1.2][i] + (k === 0 ? lamp * [1, .9, .7][i] : 0)) * E)); const dash = S.up[1] < .1 ? .95 : 0, /* at night the instruments light it a little: one wants to see hands and wheel */ fill = Math.max(dash, S.up[1] * under / .29 * (.36 + .64 * T[0])); out.push([1, .97, dash ? .8 : .92].map((x) => x * fill * E)); out.push([1, 1, 1].map((x) => x * (S.up[1] < .1 ? 1.2 : 3))); return out;
}
/** What the display on the steering wheel says. */
export function tells(m, ride, own, { miles = false } = {}) {
  const d = own ? ride.car.drive : null, gear = d ? d.gear : ride.gear ?? 1, rpm = d ? d.rpm : ride.rpm ?? 0, lim = own ? ride.car.p.limiter : 7000, k = clamp((rpm / lim - .62) / .36, 0, 1), n = Math.round(k * 10), left = m.goals.length - m.state.cans.length, c = Math.max(0, m.clock), mode = m.rules.mode;
  return { gear: gear < 0 ? 'R' : gear === 0 ? 'N' : String(gear), big: String(Math.round(Math.abs(ride.speed) * (miles ? 2.237 : 3.6))), unit: miles ? 'mph' : 'km/h', line: mode === 'race' && m.loop ? `lap ${(m.state.p[m.seat.car]?.lap ?? 0) + 1}/${m.rules.laps}  ${time(c)}` : mode === 'hunt' || mode === 'crew' ? (m.state.gate ? `gate  ${time(c)}` : `${left} cans  ${time(c)}`) : time(c), leds: (1 << n) - 1, warn: d?.dead ?? false };
}
