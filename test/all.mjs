// node test/all.mjs      builds the file and runs every test, side by side; about a minute
import { spawn, spawnSync } from 'node:child_process'; import path from 'node:path'; import url from 'node:url';
const here = path.dirname(url.fileURLToPath(import.meta.url)), b = spawnSync('python3', [path.join(here, '..', 'build.py')], { encoding: 'utf8' }); process.stdout.write(b.stdout + b.stderr); if (b.status) process.exit(1);
const run = ([f, ...more]) => new Promise((ok) => { const p = spawn(process.execPath, [path.join(here, f), ...more]); let out = ''; p.stdout.on('data', (d) => { out += d; }); p.stderr.on('data', (d) => { out += d; }); p.on('close', (c) => { console.log(`\n--- ${f}\n${out.trim()}`); ok(c); }); });
const first = await run(['sound.mjs']); // measures time, so nothing else may run beside it
const codes = [first, ...await Promise.all([['world.mjs'], ['rules.mjs'], ['cars.mjs'], ['people.mjs', 'check=1', 'n=2', 'cars=Brawler,Kaze,Route 13,VARG R4'], ['browser.cjs']].map(run))]; console.log(codes.some(Boolean) ? '\nSOMETHING FAILED' : '\nEverything is fine.'); process.exit(codes.some(Boolean) ? 1 : 0);
