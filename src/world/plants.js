// What grows and lies where: for each square of the world, always the same from the same seed.
import { Dice, hash, noise } from '../core/math.js';
export const TILE = 32;
/** What one bumps into, everything taller than a knee: radius of the trunk or stone for a scale of 1. TRUNK stops a car, YOUNG bends and snaps, a BUSH drags at it (radius of what is dense in it). */
export const TRUNK = { spruce_edge_a: .17, spruce_edge_b: .12, spruce_edge_c: .2, spruce_deep_a: .17, spruce_deep_b: .2, spruce_deep_c: .15, bare_spruce: .17, bare_pine: .19, bare_birch: .11, pine_a: .19, pine_b: .16, birch_a: .13, birch_b: .09, birch_c: .11, quiver_a: .13, quiver_b: .24, palm_tall: .22, palm_royal: .25, palm_coco: .18, cherry_a: .24, cherry_b: .17, cherry_c: .22, cherry_d: .20, maple_a: .16, bamboo_a: .55 }, YOUNG = { birch_d: .065, rowan_a: .06, bare_young: .06, young_spruce_c: .05, small_birch_a: .04, young_spruce_b: .035, sapling_b: .02 }, BUSH = { shrub_a: .8, shrub_b: .6, shrub_c: .95 }, STONE = { granite_a: 1.0, granite_b: 1.1, granite_c: .72, granite_d: .4, boulder_b: .42, boulder_c: .62, boulder_d: .85, boulder_e: 1.25, log_a: .3, log_c: .3, stump_a: .36, stump_c: .45, root_plate_a: 1.1 };

/** Numbers per solid: x, y, radius, top, how (see car/chassis.js), kind of plant, its place in the list of that kind. */
export const SOLID = 7;
/** plants: name -> number (its place in the renderer's list). Trees and stones once and for all; the small stuff only for squares nearby. planted: what stands exactly somewhere: square -> [name, x, y, z, turn, size, tint] */
export class Scatter {
  constructor(ground, names) { this.ground = ground; this.land = ground.land; this.names = names; this.seed = ground.world.seed * 31 + ground.world.land * 7 + 11; this.dense = ground.world.plants ?? 1; }
  /** How far the road is from each 4 m of a square, roughly: spares most questions about single plants. */
  over(tx, ty) { const o = new Float32Array(64), g = this.ground; for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) { g.height(tx * TILE + i * 4 + 2, ty * TILE + j * 4 + 2); o[j * 8 + i] = g.hit.over; } return o; }
  group(list, tx, ty, salt, share, solids) {
    const out = new Map(), g = this.ground, x0 = tx * TILE, y0 = ty * TILE; for (const [name, x, y, z, turn, scale, tint] of this.planted?.get(tileKey(tx, ty)) ?? []) { const id = this.names.get(name), tall = name in TRUNK; if (id === undefined || tall !== !!solids || (!tall && tint > share + .2)) continue; let l = out.get(id); if (!l) out.set(id, l = []); l.push(x, y, z - .03, turn, scale, Math.floor(tint * 15.99) << 4 | Math.round(7 + 4 * (g.shade?.at(x, y, z + (tall ? 8 : .8)) ?? 1))); if (tall) solids.push(x, y, TRUNK[name] * scale + .05, z + 6, 0, id, l.length / 6 - 1); }
    if (list.every((q) => !q[1])) return out; const over = this.over(tx, ty);
    list.forEach((q, gi) => {
      const [kinds, many, near, far, clump, empty, s0, s1, way] = q, d = new Dice(this.seed + salt, tx, ty, gi), all = many * this.dense * TILE * TILE / 1000, n = Math.floor(all) + (d.next() < all % 1 ? 1 : 0), ids = kinds.map((k) => this.names.get(k)).filter((x) => x !== undefined); if (!ids.length) return; const cells = Math.max(1, Math.round(Math.sqrt(n))), step = TILE / cells;
      for (let i = 0; i < n; i++) { // one per cell of a grid, anywhere in it: even without looking planted
        const cx = i % cells, cy = Math.floor(i / cells) % cells, x = x0 + (cx + d.next()) * step, y = y0 + (cy + d.next()) * step, kind = d.int(ids.length), scale = d.range(s0, s1), turn = d.next(), tint = d.next(), keep = d.next(); if (keep > share) continue;
        if (clump) { const c = noise(x / clump, y / clump, this.seed + gi * 13 + salt) * .5 + .5; if (c < empty) continue; } const about = over[Math.floor((y - y0) / 4) * 8 + Math.floor((x - x0) / 4)]; if (about < near - 3 || (far < 100 && about - 3 > far && about < 1e8) || (far < 60 && about > 1e8)) continue; const z = g.height(x, y), h = g.hit, r = near + (scale - 1) * .8; if (h.over < r || (far < 100 && h.over > far && h.over < 1e8)) continue; if (h.over > 1e8 && far < 60) continue; if (this.land.water !== undefined && z < this.land.water - .5) continue; if (this.blocked?.(x, y)) continue; if (solids && far > 100 && h.over > 34 && h.over < 1e8 && d.next() < Math.min(.72, (h.over - 34) / 50)) continue; /* deep in the wood nobody sees them */
        const id = ids[kind]; let l = out.get(id); if (!l) out.set(id, l = []); l.push(x, y, z - .03, turn, scale, Math.floor(tint * 15.99) << 4 | Math.round(Math.min(1.4, g.dusk(h.over)) * 15 / 1.4));
        if (solids) { const name = kinds[kind % kinds.length], t = TRUNK[name], s = STONE[name], q = YOUNG[name], b = BUSH[name], put = (r, top, how) => solids.push(x, y, r, top, how, id, l.length / 6 - 1); if (t) put(t * scale + .05, z + 6, 0); else if (q) put(q * scale + .05, z + 3, 5); else if (b) put(b * scale, z + 1.2, 3); else if (s) put(s * scale * .85, z + s * scale * .8, /^[bg]/.test(name) ? 1 : 0); }
      }
    }); return out;
  }
  /** Rows of 16 bytes for the graphics card: place, then turn, scale / 6.4, tint and shade (4 bits each), kind. */
  static rows(groups) { const out = []; for (const [id, l] of groups) { const n = l.length / 6, f = new Float32Array(n * 4), u = new Uint8Array(f.buffer); for (let i = 0; i < n; i++) { f[i * 4] = l[i * 6]; f[i * 4 + 1] = l[i * 6 + 1]; f[i * 4 + 2] = l[i * 6 + 2]; u[i * 16 + 12] = Math.floor(l[i * 6 + 3] * 256); u[i * 16 + 13] = Math.min(255, Math.round(l[i * 6 + 4] * 40)); u[i * 16 + 14] = l[i * 6 + 5]; u[i * 16 + 15] = id; } out.push({ id, n, data: new Uint32Array(f.buffer) }); } return out; }
  trees(tx, ty) { const solids = []; return { plants: Scatter.rows(this.group(this.land.trees, tx, ty, 1, 1, solids)), solids: Float32Array.from(solids) }; }
  small(tx, ty, share) { return Scatter.rows(this.group(this.land.small, tx, ty, 2, share, null)); }
}
export const tileKey = (tx, ty) => (tx + 4096) * 8192 + ty + 4096;
export const seedOf = (...a) => hash(...a);
