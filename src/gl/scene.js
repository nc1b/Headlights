// One picture: collects what there is to see and draws it in an order that spares weak graphics cards. Decides how much detail this computer can take.
import { letGo } from '../core/pack.js';
import { M, V, Dice, axesOf } from '../core/math.js';
import { Gfx } from './gl.js';
import { Frame } from './frame.js';
import { LandView } from './land.js';
import { PlantField, lodSteps } from './plantfield.js';
import { Sky } from './sky.js';
import { Env, drawSide } from './env.js';
import { SoftGfx, SoftEnv } from '../soft/gfx.js';
import { Shades } from '../soft/shade.js';
import { CarView } from './cars.js';
import { ThingView } from './things.js';
import { BodyView } from './bodies.js';
import { BitView } from './bits.js';
import { Iris } from './iris.js';
import { Shade } from '../world/shade.js';
import { G, landOf, skyOf, underTrees } from '../world/lands.js';
import { cubeOf, LOOKS, TOP } from '../core/film.js';

/** Four levels of detail. small: how far grass and ferns reach, m; share: how many of them; see: share of the distance of the sky; ground: pixels of a ground picture; px: most pixels that are drawn, in millions. */
export const TIERS = [
  { name: 'Low', small: 26, share: .6, see: .72, ground: 256, px: .42, edges: false, defs: '#define AIRSTEPS 1\n#define MINLAYER 16\n' },
  { name: 'Medium', small: 42, share: .85, see: .85, ground: 512, px: .95, edges: false, defs: '#define AIRSTEPS 2\n#define MINLAYER 6\n#define AIRPIX\n' },
  { name: 'High', small: 60, share: 1, see: 1, ground: 1024, px: 2.1, edges: true, shadow: 1024, defs: '#define AIRSTEPS 3\n#define MINLAYER 3\n#define AIRPIX\n#define BUMP\n#define FINE\n' },
  { name: 'Ultra', small: 80, share: 1, see: 1.15, ground: 1024, px: 4.2, edges: true, shadow: 2048, defs: '#define AIRSTEPS 4\n#define MINLAYER 2\n#define AIRPIX\n#define BUMP\n#define FINE\n#define SOFT\n' },
];

/** What is different for our own engine: every pixel and every leaf costs time that the game itself needs too. steps: distances at which trees change; cars: at which cars do. */
const OWN = [{ small: 24, share: .55, see: .62, px: .42, steps: [16, 7, 22, 14], cars: [6.2, 18], lamps: 5 }, { small: 40, share: .8, see: .75, px: .62, steps: [34, 12, 30, 30], cars: [8, 24], lamps: 6 }, { small: 56, share: 1, see: .9, px: .95, steps: [44, 18, 40, 46], cars: [12, 32], lamps: 6 }, { small: 72, share: 1, see: 1, px: 1.6, steps: [60, 28, 56, 70], cars: [16, 42], lamps: 6 }].map((t, i) => ({ ...t, ground: i ? 1024 : 512, shadow: 0 }));

/** More points than this the fine picture of our own engine never has: a full window of 1920 x 1080. */
const FULL = 2.08e6;
export class Scene {
  /** crew: the threads of the engine in src/soft/ that draws without WebGL, or nothing. */
  constructor(canvas, packs, tier, crew = null) {
    this.packs = packs; this.tier = tier; this.T = TIERS[tier]; const g = this.gfx = crew ? new SoftGfx(canvas, crew) : new Gfx(canvas, this.T.edges), gl = g.gl; this.canvas = g.sheet ?? canvas; if (g.own) this.T = { ...this.T, ...OWN[tier] }; this.lite = tier === 0 && g.soft && !g.own; if (this.lite) this.T = { ...this.T, small: 14, share: .4, see: .55, defs: this.T.defs + '#define LITE\n' }; this.frame = new Frame(g); this.pictures = this.paint(); this.land = new LandView(g, this.pictures); this.plants = new PlantField(g, packs.plants, this.pictures, packs.flora); this.sky = new Sky(g, this.pictures); this.cars = new CarView(g, packs.cars, this.pictures, packs.varg); this.env = g.own ? new SoftEnv(g, (scene, i, eye, light) => drawSide(scene, i, eye, light, () => {})) : new Env(g, [32, 64, 128, 256][tier]); this.things = new ThingView(g, this.pictures, packs.walls, tier > 0, packs.props); this.bodies = new BodyView(g, packs.people, packs.monsters, packs, this.pictures, tier > 1 && !g.own); this.bits = new BitView(g, packs.puffs); this.extras = [this.things, this.bodies, this.cars, this.bits]; this.shades = g.own ? new Shades(g) : null;
    this.noShadow = g.texture(4, 4, { depth: true }); if (this.T.shadow) { const n = this.T.shadow; this.shadowTex = g.texture(n, n, { depth: true }); this.shadowFbo = g.target([], this.shadowTex); } this.shadowM = M.make(); this.scale = 1; this.lost = false; for (const x of [this.land, this.plants, this.sky, ...this.extras]) x.compile(this.T.defs);
    gl.clearColor(0, 0, 0, 1); this.stats = {};
  }
  paint() {
    const g = this.gfx;
    const m = 256, noise = g.texture(m, m, { mips: true, repeat: true }); g.fill(noise, clouds(m), m, m); g.shrink(noise); return { ground: g.texture(4, 4, { layers: 1 }), slots: [], noise, road: null };
  }
  /** The kinds of ground that this land needs (assets/ground.bin), the four barks first. The new ones take over when all of them are there. */
  soil(L) {
    const g = this.gfx, A = this.packs.ground, want = [...(L.barks ?? [G.barkSpruce, G.barkBirch, G.barkRock, G.barkWood].map((x) => (L.scans ? -1 : x)).concat(L.scans ?? [G.crag, G.stumps])), ...new Set([...L.layers, L.road.layer])], key = want.join(); if (key === this.soilKey) return this.soiled; this.soilKey = key; const n = this.T.ground, t = g.texture(n, n, { srgb: true, mips: true, repeat: true, layers: want.length, aniso: [1, 2, 4, 8][this.tier], squeeze: true }), c = Object.assign(document.createElement('canvas'), { width: n * 2, height: n }), q = c.getContext('2d', { willReadFrequently: true });
    this.laid = 0; if (g.own) { g.gl.deleteTexture(this.pictures.ground); this.pictures.ground = g.texture(4, 4, { layers: 1 }); } /* two at a time would be too much for a small computer */ const work = async () => { const all = want.map((k) => (k < 0 ? null : () => A.get(A.names[k]))), soon = []; for (const [l, k] of want.entries()) { for (let i = l; i < Math.min(want.length, l + 4); i++) if (all[i]) (soon[i] ??= all[i]()).catch(() => {}); /* the next ones are unpacked meanwhile */ this.laid = (l + .5) / want.length; if (k < 0) continue; const im = await soon[l]; soon[l] = null; if (this.soilKey !== key || this.lost) { im.close?.(); g.gl.deleteTexture(t); return; } q.imageSmoothingQuality = 'high'; q.drawImage(im, 0, 0, n * 2, n); im.close?.(); const s = q.getImageData(0, 0, n * 2, n).data, d = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0, i = y * n * 8, o = y * n * 4; x < n; x++, i += 4, o += 4) { d[o] = s[i]; d[o + 1] = s[i + 1]; d[o + 2] = s[i + 2]; d[o + 3] = s[i + n * 4]; } g.fill(t, d, n, n, l); letGo(s, d); } g.shrink(t); g.gl.deleteTexture(this.pictures.ground); this.pictures.ground = t; this.pictures.slots = want; this.laid = 1; }; return (this.soiled = work().catch((e) => { console.error('ground', e); }));
  }
  /** What the ground of this land looks like from afar: its two main kinds, and what grows on them. */
  tone() { const L = this.look, M = this.packs.ground.meta?.means, N = this.packs.ground.names, of = (i) => (M?.[N[L.layers[i]]] ?? [.1, .1, .08]).map((c, k) => c * L.tints[i][k]), a = of(0), b = of(1), f = L.far ?? [0, 0, 0, 0]; return a.map((c, k) => (c * .55 + b[k] * .45) * (1 - f[3] * .7) + f[k] * f[3] * .7); }
  /** Settled as soon as this world has all its pictures. */
  get ready() { return this.coming ?? Promise.resolve(); }
  /** The picture of the roads: the country road, or the street of the city. */
  pave(street) {
    if (this.paved === street) return this.paving; this.paved = street; const g = this.gfx, lay = (p) => { const less = this.tier === 0 ? (street ? 4 : 2) : street && !g.own && this.tier === 1 ? 2 : 1, w = p.width / less, h = p.height / less; if (this.pictures.road) g.gl.deleteTexture(this.pictures.road); const t = this.pictures.road = g.texture(w, h, { mips: true, repeat: true, aniso: [1, 4, 8, 16][this.tier], squeeze: true }); g.fill(t, less > 1 && !g.own ? resized(p, w, h) : p, w, h); g.shrink(t); };
    this.pictures.road ??= g.texture(4, 4, {}); return (this.paving = street ? this.packs.street.open().then((p) => { if (this.paved === street && !this.lost) lay(p); p.close?.(); }) : Promise.resolve(lay(this.packs.road)));
  }
  /** Which film is in the camera: one for each kind of light, a harder one from inside the car, as in the original. */
  film(name, inside) { const key = inside && name === 'day' ? 'seat' : name; if (key === this.filmKey) return; this.filmKey = key; const look = LOOKS[key], c = (this.films ??= {})[key] ??= cubeOf(this.packs.film, look, 32); this.gfx.film(c, 32, TOP, look.fit); }
  /** Another world. */
  open(ground, things) { this.settled = false; const me = this.opening = {}; this.ground = ground; this.gfx.seaLast = !!ground.shore; this.world = ground.world; this.look = landOf(this.world); this.air = skyOf(this.world); this.pave(!!this.look.road.street); this.soil(this.look); ground.shade = things.boxes.length ? new Shade(things, this.air) : null; this.things.open(things, ground.shade); this.land.open(ground); this.sky.open(this.world, this.look, this.air, this.tone()); this.plants.open(ground, this.tier); this.parkedBoxes = things.boxes.filter((b) => b.parked); const corn = this.look.corn; this.land.small = this.small = this.T.small * (corn ? 1.6 : 1); this.share = Math.min(1, this.T.share * (corn ? 2.4 : 1)); this.see = Math.min(this.air.see * this.T.see * (this.world.see ?? 1), 420); /* nothing is drawn before all its pictures are there: until then they would be those of the last world */ this.coming = Promise.all([this.soiled, this.paving, this.things.coming, this.plants.sown]).catch((e) => { console.error('pictures', e); }).then(() => { if (this.opening !== me) return; this.shades?.open(this); this.settled = true; }); }
  /** Pixels of the canvas for its size on the page; returns true if it changed. */
  fit() {
    const c = this.canvas, dpr = Math.min(window.devicePixelRatio || 1, 2), w0 = Math.max(1, c.clientWidth), h0 = Math.max(1, c.clientHeight), own = this.gfx.own, full = Math.min(dpr, Math.sqrt((own ? FULL : this.T.px * 1e6) / (w0 * h0))); let k = full * this.scale, w = Math.max(160, Math.round(w0 * k)), h = Math.max(90, Math.round(h0 * k));
    if (own) { /* few points are drawn, many are made of them in the course of time (native/fine.h). fine: how many of those the window has */ const q = full * Math.sqrt(this.fine ?? 1); c.wide = Math.max(160, Math.round(w0 * q)); c.high = Math.max(90, Math.round(h0 * q)); this.full = c.wide * c.high; w = Math.max(160, Math.round(c.wide * this.scale / 8) * 8); h = Math.max(90, Math.round(c.high * this.scale)); }
    if (c.width === w && c.height === h) return false; c.width = w; c.height = h; return true;
  }
  /** Has the eye jumped? Then nothing of the last picture is of any use for this one. */
  jump(cam) { const e = this.eye, d = e ? V.dist(cam.eye, e) : 99, f = this.front; if (d > Math.max(2.5, (this.went ?? 0) * 2.2 + .8) || (f && V.dot(f, cam.fwd) < .6)) this.gfx.cut = true; this.went = Math.min(d, 6); this.eye = [...cam.eye]; this.front = [...cam.fwd]; }

  /** mirror: the place whose surroundings the paint shows, sides: how many of its six sides are taken anew. cam: eye, fwd, up, fov, near. lamps: [{ p, fwd, right, col, reach, high, bulb, shadow }]. flash: 0..1 lightning. */
  render(cam, lamps, time, dt, { flash = 0, bolt = null, move = [0, 0, 0], budget = 5, clear = 1, hush = 0, mirror = null, sides = 1, inside = false } = {}) {
    const g = this.gfx, gl = g.gl, F = this.frame, S = this.air, L = this.look, W = this.world; if (gl.isContextLost() || !this.settled) return; g.draws = g.tris = 0; this.fit(); this.things.props.gather(cam.eye, cam.fwd, this.tier, g.own); const w = this.canvas.width, h = this.canvas.height, see = this.see, shape = g.own ? this.canvas.wide / this.canvas.high : w / h; if (g.own) this.jump(cam);
    const [el, az, sun] = S.sun, a = el * Math.PI / 180, b = az * Math.PI / 180, sd = [Math.sin(b) * Math.cos(a), Math.cos(b) * Math.cos(a), Math.sin(a)], murk = (L.murk ?? 1) * (W.fog ?? 1), white = L.snow ? 1.2 : 1, f = flash, under = underTrees(L), haze = 1 - .78 * Math.min(1, L.wood ?? 0); this.exposure = 2 ** (S.ev - (S.up[1] > .12 ? L.snow ? .62 : L.coast ? .22 : 0 : 0) /* or snow and white houses by day would be nothing but white */ + (inside ? S.dark ? .25 : .45 : 0) + (this.iris ??= new Iris()).step(this, cam, dt, sd, [sun[1], S.up[1]])) * (W.bright ?? 1) * (this.gain ?? 1); this.film(S.look, inside);
    const own = lamps.filter((l) => l.shadow), byLamp = !!S.dark && own.length > 0 && S.sun[2][0] < .5, shadows = !this.T.shadow ? 0 : byLamp ? 2 : S.sun[2][0] > .3 ? 1 : 0;
    const light = (sh) => (Fr) => { Fr.light({ up: S.up.map((x, i) => (x * white * under + f * [.30, .36, .54][i])), down: S.up.map((x, i) => x * [.075, .066, .050][i] * (L.snow ? 6 : L.wood ? 1 : 1.8) + f * [.03, .036, .05][i]), exposure: this.exposure, wet: W.wet ?? 0, sunDir: sd, sunCol: sun, snow: L.snow ?? (W.snowing ? .5 : 0), fogCol: S.fog[1].map((x, i) => x * white * haze + f * [.10, .12, .19][i]), fogSun: S.fog[2], fog: S.fog[0] * murk, low: S.low ?? 0, air: (S.dark ? 1 : .15) * Math.min(.0024, S.fog[0] * murk * .062 + .00012) * (1 - hush), wind: S.wind ?? .3, see, water: L.water ?? Fr.eye[2] - 3, shadows: sh }); for (const l of lamps) Fr.lamp(l.p, l.fwd, l.right, l.col, l.reach, l); };
    if (mirror) this.env.take(this, mirror, { time, set: light(0) }, sides); F.look(cam.eye, cam.fwd, cam.up, cam.fov, shape, cam.near ?? .1, see * 1.6 + 40, time); light(shadows)(F);
    const tiles = this.land.plan(F, see, this.tier, budget); this.plants.step(dt); this.growing = this.plants.grow(tiles, F.eye, this.small, this.share, budget); const steps = this.T.steps ?? (this.lite ? [0, 0, 15] : lodSteps(this.tier)); this.plants.sort(F, tiles, steps, this.small, see); this.shades?.plan(this, cam);
    if (shadows) this.cast(shadows, own, sd); else g.bind('uShadowMap', this.noShadow); F.upload(this.tier); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); g.state(0, '', true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); if (shadows) g.bind('uShadowMap', this.shadowTex);
    for (const x of [this.cars, this.bodies, this.things]) x.solid(F, this); /* what is near comes first: what it hides costs nothing */ this.plants.draw(F, this.small, see); this.land.draw(F, tiles, clear); this.sky.draw(F, S, bolt, L.snow && S.dark ? .8 : L.glow && S.dark ? .5 : S.dark ? L.aurora ?? 0 : 0); this.land.drawRoads(F, see, clear, !g.own && this.tier > 0 && (W.wet ?? 0) > .05 ? g.copy(w, h) : null); for (const x of this.extras) x.glass?.(F, this); const snow = !!(L.snow || W.snowing), petals = L.petals && !S.rain && !snow; this.sky.fall(petals ? L.petals : L.char && !S.rain ? .35 : S.rain ?? (L.snow && W.snowing !== 0 ? .55 : 0), petals ? 2 : snow || (L.char && !S.rain) ? 1 : 0, move, this.tier); for (const x of this.extras) x.light?.(F, this); g.state(0, '', true); gl.bindVertexArray(null); this.stats = { draws: g.draws, tris: Math.round(g.tris), tiles: tiles.length, plants: this.plants.count, left: this.land.left + this.growing }; g.done?.();
  }
  cast(kind, own, sun) { // what the lamps, or the sun, can't reach
    const g = this.gfx, gl = g.gl, F = this.frame, e = F.eye, m = this.shadowM, v = M.make(), p = M.make(), n = this.T.shadow; let at;
    if (kind === 2) { const l = own[0], q = own[1] ?? own[0], mid = V.mul(V.add(l.p, q.p), .5), [x, y, z] = axesOf(l.fwd, [0, 0, 1]); at = V.sub(mid, e); M.view(v, x, y, z); M.lens(p, 1.25, 1.35, .9, 95); }
    else { const R = 46, ahead = [F.axes[1][0], F.axes[1][1], 0], k = Math.hypot(ahead[0], ahead[1]) || 1, c = [ahead[0] / k * R * .62, ahead[1] / k * R * .62, -1], t = R * 2 / n; const [x, y, z] = axesOf(V.mul(sun, -1), [0, 0, 1]); const w = V.add(c, e), sx = Math.round(V.dot(w, x) / t) * t - V.dot(w, x), sz = Math.round(V.dot(w, z) / t) * t - V.dot(w, z); at = V.add(V.add(c, V.add(V.mul(x, sx), V.mul(z, sz))), V.mul(sun, 70)); M.view(v, x, y, z); M.flat(p, R, R, 1, 160); }
    M.mul(m, p, v); const o = V.mul(at, -1), t = M.make(); t[12] = o[0]; t[13] = o[1]; t[14] = o[2]; M.mul(m, m, t); F.shadow(m); F.upload(this.tier); gl.bindFramebuffer(gl.FRAMEBUFFER, this.shadowFbo); gl.viewport(0, 0, n, n); g.state(0, '', true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(2, 4); g.bind('uShadowMap', this.noShadow); this.plants.cast(kind === 2 ? own[0].fwd : V.mul(sun, -1)); for (const x of this.extras) x.cast?.(F, this, kind); gl.disable(gl.POLYGON_OFFSET_FILL);
  }
}
/** Four kinds of smooth noise that fit together at the edges. */
function clouds(m) {
  const out = new Uint8Array(m * m * 4), d = new Dice(5, 5); for (let q = 0; q < 4; q++) { const sum = new Float32Array(m * m); let amp = 1; for (let o = 0; o < 5; o++) { const c = (4 + q) << o, g = new Float32Array(c * c); for (let i = 0; i < g.length; i++) g[i] = d.next(); for (let y = 0; y < m; y++) for (let x = 0; x < m; x++) { const a = x * c / m, b = y * c / m, i = Math.floor(a), j = Math.floor(b), u = a - i, v = b - j, s = u * u * (3 - 2 * u), t = v * v * (3 - 2 * v), G = (p, r) => g[((j + r) % c) * c + (i + p) % c]; sum[y * m + x] += amp * ((G(0, 0) * (1 - s) + G(1, 0) * s) * (1 - t) + (G(0, 1) * (1 - s) + G(1, 1) * s) * t); } amp *= .55; }
    let lo = 1e9, hi = -1e9; for (const v of sum) { lo = Math.min(lo, v); hi = Math.max(hi, v); } for (let i = 0; i < m * m; i++) out[i * 4 + q] = (sum[i] - lo) / (hi - lo) * 255; } return out;
}
/** A picture at another size, its fourth channel untouched as far as a canvas can. */
const resized = (p, w, h) => { const c = Object.assign(document.createElement('canvas'), { width: w, height: h }), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(p, 0, 0, w, h); return new Uint8Array(g.getImageData(0, 0, w, h).data.buffer); };
