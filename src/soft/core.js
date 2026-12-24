// Talks to one copy of the drawing engine (native/, WebAssembly). Used by the threads, and by the page itself where a browser allows no threads.
export class Core {
  constructor(x) { this.x = x; }
  /** Carries out a list of orders. size: bytes of the picture that comes back, 0 = none. back: an old buffer to put it in. */
  run(list, bytes, size, back) {
    const x = this.x, p = x.need(bytes) >>> 0; new Uint8Array(x.memory.buffer, p, bytes).set(new Uint8Array(list, 0, bytes)); x.run(bytes); if (!size) return null; const t = performance.now(); x.fine(); this.more = performance.now() - t;
    const out = back && back.byteLength === size ? back : new ArrayBuffer(size); new Uint8Array(out).set(new Uint8Array(x.memory.buffer, x.strip() >>> 0, size)); return out;
  }
  /** The columns at one end of our picture, for the neighbour: 0 = left, 1 = right. back: an old buffer to put them in. */
  edge(side, back) { const x = this.x, p = x.edge(side) >>> 0; if (!p) return null; const h = new Uint32Array(x.memory.buffer, p, 8), n = (h[2] * h[3] + 8) * 4, out = back && back.byteLength === n ? back : new ArrayBuffer(n); new Uint8Array(out).set(new Uint8Array(x.memory.buffer, p, n)); return out; }
  /** The neighbour's columns have come. */
  beside(side, b) { const x = this.x, n = new Uint32Array(b, 0, 1)[0], p = x.beside(side, n, b.byteLength) >>> 0; new Uint8Array(x.memory.buffer, p, b.byteLength).set(new Uint8Array(b)); x.arrived(side, n); }
  wipe() { this.x.wipe(); }
}
