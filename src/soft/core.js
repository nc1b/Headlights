// Talks to one copy of the drawing engine (native/, WebAssembly). Used by the threads, and by the page itself where a browser allows no threads.
export class Core {
  constructor(x) { this.x = x; }
  /** Carries out a list of orders. size: bytes of the picture that comes back, 0 = none. back: an old buffer to put it in. */
  run(list, bytes, size, back) {
    const x = this.x, p = x.need(bytes) >>> 0; new Uint8Array(x.memory.buffer, p, bytes).set(new Uint8Array(list, 0, bytes)); x.run(bytes); if (!size) return null;
    const out = back && back.byteLength === size ? back : new ArrayBuffer(size); new Uint8Array(out).set(new Uint8Array(x.memory.buffer, x.strip() >>> 0, size)); return out;
  }
  wipe() { this.x.wipe(); }
}
