// The centre line of RallyBench's stage (CC BY 4.0, @matthewabides), every 2 m -> assets/trollvei.bin        node tools/convert/trollvei.mjs <rallybench>/public/assets assets/trollvei.bin
import { load } from './vpk.mjs'; import { write } from './hpk.mjs';
const p = load(process.argv[2] + '/stage/track.pack'), step = 8, take = (k) => p.get(k).filter((_, i) => i % step === 0);
console.log(write(process.argv[3], { by: '@matthewabides, CC BY 4.0', length: p.meta.length }, { x: { data: take('x') }, y: { data: take('y') }, z: { data: take('z') }, bank: { data: take('bank') } }), 'bytes', take('x').length, 'points', p.meta.halfWidth);
