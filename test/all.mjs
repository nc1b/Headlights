// node test/all.mjs      builds the file and runs every test, side by side; about six minutes
import { spawn, spawnSync } from 'node:child_process'; import path from 'node:path'; import url from 'node:url';
const here = path.dirname(url.fileURLToPath(import.meta.url)), b = spawnSync('python3', [path.join(here, '..', 'build.py')], { encoding: 'utf8' }); process.stdout.write(b.stdout + b.stderr); if (b.status) process.exit(1);
const run = ([f, ...more]) => new Promise((ok) => { const p = spawn(process.execPath, [path.join(here, f), ...more]); let out = ''; p.stdout.on('data', (d) => { out += d; }); p.stderr.on('data', (d) => { out += d; }); p.on('close', (c) => { console.log(`\n--- ${f}\n${out.trim()}`); ok(c); }); });
const codes = [await run(['sound.mjs'])]; // measures time, so nothing else may run beside it
const jobs = [['people.mjs', 'check=1', 'n=2', 'cars=Brawler,Kaze,Route 13,VARG R4'], ['cars.mjs'], ['world.mjs'], ['driving.mjs', '0/3'], ['driving.mjs', '1/3'], ['driving.mjs', '2/3'], ['forest.mjs'], ['city.mjs'], ['damage.mjs'], ['monsters.mjs'], ['gunner.mjs'], ['ways.mjs'], ['rules.mjs'], ['engine.mjs'], ['foot.mjs'], ['models.mjs'], ['lands.mjs', '1/2'], ['lands.mjs', '2/2']]; await Promise.all([0, 1, 2, 3].map(async () => { while (jobs.length) codes.push(await run(jobs.shift())); }));
codes.push(await run(['browser.cjs'])); // several copies of the game at once: that takes the whole computer
console.log(codes.some(Boolean) ? '\nSOMETHING FAILED' : '\nEverything is fine.'); process.exit(codes.some(Boolean) ? 1 : 0);
