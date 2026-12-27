// The threads that draw: each has the whole world in its own memory and works on its own columns of the picture. (Threads that share memory would be simpler, but a page that is opened as a file may not have them.)
import { bytes, text, unzip, letGo } from '../core/pack.js';
import { Core } from './core.js';
const VECTORS = new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253, 15, 253, 98, 11]); // the smallest program that adds four numbers at once: does this computer know how?
/** Does this browser have the vector unit? */
export function quick() { try { return WebAssembly.validate(VECTORS); } catch { return false; } }
/** The whole window in so many squares, see native/sky.h. */
export const GW = 80, GH = 45, BOTH = GW * GH * 2; /* colours, then how near things are */
/** Bytes that come back: our piece of the picture, behind it the squares, and how many points there were to draw. */
const room = (v) => (((v[7] - v[6] + 3) & ~3) * v[5] + BOTH + 1) * 4;
const after = (p, ms) => Promise.race([p, new Promise((ok) => setTimeout(ok, ms))]);

export class Crew {
  constructor() { this.workers = []; this.core = null; this.dead = false; this.onstrip = null; }
  /** Gets ready; false if this browser can't run it at all. most: how many threads at most. */
  async start(most) {
    if (typeof WebAssembly !== 'object') return false; const wasm = await unzip(await bytes(quick() ? 'engine.bin' : 'engine-old.bin')); this.quick = quick();
    const n = Math.max(1, Math.min(most, (navigator.hardwareConcurrency || 2) <= 2 ? 2 : (navigator.hardwareConcurrency || 2) - 1, (navigator.deviceMemory ?? 8) <= 2 ? 2 : (navigator.deviceMemory ?? 8) <= 4 ? 3 : 6)); /* every thread needs 120 to 200 MB */ let url = null;
    if (typeof Worker === 'function' && most > 0) try { url = URL.createObjectURL(new Blob([text('softworker')], { type: 'text/javascript' })); const all = [], ready = []; let late = false; for (let i = 0; i < n; i++) all.push(this.hire(url, wasm).then((w) => { if (w) { if (late) w.terminate(); else ready.push(w); } })); await after(Promise.all(all), 5000); if (!ready.length) await after(Promise.all(all), 9000); late = true; this.workers = ready; } catch { this.workers = []; } /* whoever is ready in time takes part */ if (url) setTimeout(() => URL.revokeObjectURL(url), 1000);
    this.old = this.workers.map(() => []); this.workers.forEach((w, i) => { w.onmessage = ({ data: m }) => { if (m.list) { if (this.old[i].length < 4 && m.list.byteLength < 3e6) this.old[i].push(m.list); else letGo(m.list); } if (m.bad) this.fail(m.bad); else if (m.px) this.onstrip?.(i, m.n, m.px, m.ms, m.more); }; if (i) { /* neighbours show each other what lies along their border, without troubling the page */ const c = new MessageChannel(); this.workers[i - 1].postMessage({ side: 1, port: c.port1 }, [c.port1]); w.postMessage({ side: 0, port: c.port2 }, [c.port2]); } }); if (!this.workers.length) { try { this.core = new Core((await WebAssembly.instantiate(wasm, {})).instance.exports); } catch (e) { this.why = String(e?.message ?? e); return false; } } return true;
  }
  hire(url, wasm) { return new Promise((ok) => { let w; try { w = new Worker(url); } catch { ok(null); return; } w.onerror = () => { w.terminate(); ok(null); }; w.onmessage = ({ data: m }) => { if (m.ready) ok(w); else { w.terminate(); ok(null); } }; w.postMessage({ wasm }); }); }
  get count() { return this.workers.length || 1; }
  fail(why) { if (!this.dead) { this.dead = true; this.why = why; this.onfail?.(why); } }
  /** The same list for everybody; at `spot` each finds its own piece of the picture: views, see SoftGfx.plan(). */
  send(list, bytes_, n, spot, views, backs) {
    if (this.core) { if (views) new Uint32Array(list).set(views[0], spot); const t = performance.now(); try { const px = this.core.run(list, bytes_, views ? room(views[0]) : 0, backs?.[0]); if (px) this.onstrip?.(0, n, px, performance.now() - t, this.core.more); } catch (e) { this.fail(String(e?.message ?? e)); } return; }
    this.workers.forEach((w, i) => { const copy = this.buffer(i, bytes_); new Uint8Array(copy).set(new Uint8Array(list, 0, bytes_)); let size = 0; if (views) { new Uint32Array(copy).set(views[i], spot); size = room(views[i]); } const back = backs?.[i], move = [copy]; if (back) move.push(back); w.postMessage({ list: copy, bytes: bytes_, n, size, back }, move); });
  }
  /** Room for so many bytes: a list that this thread has sent back, if one is large enough. New ones for every picture were 16 MB of rubbish a second. */
  buffer(i, n) { const l = this.old[i], k = l.findIndex((b) => b.byteLength >= n); return k < 0 ? new ArrayBuffer(Math.max((n + (n >> 2) + 3) & ~3, 1 << 18)) : l.splice(k, 1)[0]; }
  wipe() { this.dead = false; if (this.core) this.core.wipe(); else for (const w of this.workers) w.postMessage({ wipe: true }); }
  stop() { for (const w of this.workers) w.terminate(); this.workers = []; this.core = null; }
}
