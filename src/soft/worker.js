// One thread of the drawing engine: gets the engine once, then list after list, and sends back its columns of the picture.
import { Core } from './core.js';
let core = null, plan = null, ill = false; const begin = () => { core = new Core(new WebAssembly.Instance(plan, {}).exports); ill = false; };
self.onmessage = ({ data: m }) => {
  try {
    if (m.wasm) { plan = new WebAssembly.Module(m.wasm); begin(); self.postMessage({ ready: true }); }
    else if (m.wipe) { if (ill) begin(); else core.wipe(); }
    else if (m.mem) self.postMessage({ mem: core.x.memory.buffer.byteLength }); // for the tests
    else if (!ill) { const t = performance.now(), px = core.run(m.list, m.bytes, m.size, m.back); if (px) self.postMessage({ n: m.n, px, ms: performance.now() - t }, [px]); }
  } catch (e) { ill = true; self.postMessage({ bad: String(e?.message ?? e) }); }
};
