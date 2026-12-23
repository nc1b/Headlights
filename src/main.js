import { loadAll } from './core/load.js';
import { Scene } from './gl/scene.js';
import { Ground } from './world/ground.js';
import { makeRoads } from './world/roads.js';
import { LANDS, skyOf } from './world/lands.js';
import { readCode } from './world/code.js';
import { furnish } from './world/things.js';

import { stand, walk, gallop, crawl, sit } from './gl/bones.js';
import { cleanPerson, cleanCar } from './game/looks.js';
async function start() {
  const packs = await loadAll(), tier = +(new URLSearchParams(location.hash.slice(1)).get('tier') ?? 2), scene = new Scene(document.getElementById('view'), packs, tier);
  const openWorld = (code, extra = {}) => { const w = { ...readCode(code), ...extra }; w.wet ??= skyOf(w).wet; const land = LANDS[w.land], g = new Ground(w, land); g.setRoads(makeRoads(w, g.natural, packs.trollvei, !!land.city)); const things = furnish(g); scene.open(g, things); g.things = things; return g; };
  window.HL = { scene, openWorld, packs, ready: true, stand, walk, gallop, crawl, sit, cleanPerson, cleanCar };
}
start().catch((e) => { console.error(e); window.HL = { error: String(e) }; });
