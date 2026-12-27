// One thread of the drawing engine: gets the engine once, then list after list, and sends back its columns of the picture.
import { Core } from './core.js';
let core = null, plan = null, ill = false; const ports = [null, null], spare = [null, null]; const begin = () => { core = new Core(new WebAssembly.Instance(plan, {}).exports); ill = false; };
self.onmessage = ({ data: m }) => {
  try {
    if (m.wasm) { plan = new WebAssembly.Module(m.wasm); begin(); self.postMessage({ ready: true }); }
    else if (m.wipe) { if (ill) begin(); else core.wipe(); }
    else if (m.mem) self.postMessage({ mem: core.x.memory.buffer.byteLength, used: core.x.inUse() >>> 0 }); // for the tests
    else if (m.port) { ports[m.side] = m.port; m.port.onmessage = ({ data: b }) => { try { if (!ill) core.beside(m.side, b); } catch { /* then without it */ } spare[m.side] = b; }; }
    else if (!ill) { const t = performance.now(), px = core.run(m.list, m.bytes, m.size, m.back); if (!px) { self.postMessage({ list: m.list }, [m.list]); return; } for (const k of [0, 1]) if (ports[k]) { const b = core.edge(k, spare[k]); spare[k] = null; if (b) ports[k].postMessage(b, [b]); } self.postMessage({ n: m.n, px, ms: performance.now() - t, more: core.more, list: m.list }, [px, m.list]); /* the list goes back as well: it is used again */ }
  } catch (e) { ill = true; self.postMessage({ bad: String(e?.message ?? e) }); }
};
