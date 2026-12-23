import { Synth } from './synth.js';
registerProcessor('headlights', class extends AudioWorkletProcessor { constructor() { super(); this.s = new Synth(sampleRate); this.port.onmessage = (e) => this.s.message(e.data); } process(_, out) { const o = out[0]; this.s.run(o[0], o[1] ?? new Float32Array(o[0].length)); return true; } });
