// Who is in the room, and how their computers talk. Knows nothing about cars or monsters.
// Every guest is connected to the host, who passes things on. Two lines each: one for words (everything arrives, in order), one for places (only the newest matters, nothing is ever sent twice).
import { Lookup, ICE, guestId, roomId, packInvite, unpackInvite } from './lookup.js';
import { clean6 } from '../world/code.js';
import { cleanCar, cleanPerson } from '../game/looks.js';
export const MOST = 20, VERSION = 4;
/** What guests may say to everybody; what they may ask of the host; what only the host says. */
const PASSED = new Set(['look', 'say', 'pin', 'fell', 'blow', 'whole', 'shot', 'foot', 'swap']), ASKED = new Set(['lead', 'can', 'line', 'hit', 'down', 'seat']), SAID = new Set(['rules', 'round', 'state', 'hurt', 'over', 'seats', 'mon']);
const dice = (n) => [...crypto.getRandomValues(new Uint32Array(n))].map((x) => x % 10).join('');

export class Rooms {
  constructor() { this.ears = new Map(); this.me = { id: 0, car: null, person: null }; this.players = new Map(); this.links = []; this.role = null; this.code = null; this.inside = false; this.locked = false; this.clock = null; this.visit = 0; this.look = null; addEventListener('pagehide', () => this.reset()); }
  on(t, f) { (this.ears.get(t) ?? this.ears.set(t, []).get(t)).push(f); } tell(t, ...a) { for (const f of this.ears.get(t) ?? []) f(...a); }
  get host() { return this.role !== 'guest'; }
  everybody() { return [this.me, ...this.players.values()].sort((a, b) => a.id - b.id); }

  // ---- one connection
  link(remote, local) {
    const pc = new RTCPeerConnection(ICE), l = { pc, id: null, remote, local, open: false, over: false, count: 0, since: 0, waiting: [], ready: false, slow: false }; this.links.push(l);
    l.words = pc.createDataChannel('words', { negotiated: true, id: 1 }); l.places = pc.createDataChannel('places', { negotiated: true, id: 2, ordered: false, maxRetransmits: 0 }); l.places.binaryType = 'arraybuffer'; l.say = (m) => { if (l.words.readyState === 'open') l.words.send(typeof m === 'string' ? m : JSON.stringify(m)); };
    l.words.onopen = () => { if (l.over || l.open) return; l.open = true; if (this.role === 'guest') l.say({ k: 'hello', v: VERSION, car: this.me.car, person: this.me.person }); else setTimeout(() => { if (l.id === null) this.drop(l); }, 10000); setTimeout(() => this.route(l), 3500); }; l.words.onmessage = (e) => this.heard(l, e.data); l.words.onclose = () => this.lost(l); l.places.onmessage = (e) => { if (e.data instanceof ArrayBuffer) this.moved(l, e.data); };
    pc.onicecandidate = (e) => { if (e.candidate && !l.byHand) this.lookup?.say(l.remote, 'way', e.candidate.toJSON(), l.local); }; pc.onconnectionstatechange = () => { const s = pc.connectionState; clearTimeout(l.away); if (s === 'failed' || s === 'closed') this.lost(l); else if (s === 'disconnected') l.away = setTimeout(() => this.lost(l), 8000); }; l.late = setTimeout(() => { if (!l.open && !l.byHand) this.lost(l); }, 22000); return l;
  }
  async route(l) { try { const all = [...(await l.pc.getStats()).values()], pair = all.find((s) => s.type === 'candidate-pair' && s.nominated && s.state === 'succeeded'); l.slow = [pair?.localCandidateId, pair?.remoteCandidateId].some((id) => all.find((s) => s.id === id)?.candidateType === 'relay'); } catch { /* gone meanwhile */ } }
  drop(l) { l.over = true; clearTimeout(l.late); clearTimeout(l.away); this.links = this.links.filter((x) => x !== l); try { l.pc.close(); } catch { /* closed already */ } }
  lost(l) { if (l.over) return; this.drop(l); if (this.role === 'guest') this.end(this.inside ? 'closed' : 'blocked'); else if (l.id !== null) { this.gone(l.id); this.tell('change'); } }
  async heardWord(from, kind, data, visit, local) {
    if (visit !== this.visit) return; try {
      if (kind === 'offer' && this.role === 'host') { if (this.links.length > MOST + 6 || typeof data?.sdp !== 'string') return; const l = this.link(from, local); await l.pc.setRemoteDescription({ type: 'offer', sdp: data.sdp }); await l.pc.setLocalDescription(await l.pc.createAnswer()); this.lookup.say(from, 'answer', { sdp: l.pc.localDescription.sdp }, local); this.ways(l); }
      else if (kind === 'answer') { const l = this.links.find((x) => x.remote === from); if (l && l.pc.signalingState === 'have-local-offer') { await l.pc.setRemoteDescription({ type: 'answer', sdp: data.sdp }); this.ways(l); } }
      else if (kind === 'way') { const l = this.links.find((x) => x.remote === from); if (l) { l.waiting.push(data); if (l.pc.remoteDescription) this.ways(l); } }
      else if (kind === 'nobody' && this.joining) this.end('nobody');
    } catch (e) { console.warn('room', e?.message); }
  }
  ways(l) { for (const c of l.waiting.splice(0, 40)) l.pc.addIceCandidate(c).catch(() => {}); }

  // ---- coming and going
  reset() { this.visit++; clearTimeout(this.posting); this.posting = 0; for (const l of [...this.links]) this.drop(l); for (const id of [...this.players.keys()]) this.gone(id, true); this.lookup?.close(); this.lookup = null; clearInterval(this.asking); this.role = this.code = this.joining = this.clock = null; this.inside = this.locked = false; this.me.id = 0; }
  end(why) { const j = this.joining; this.reset(); if (j) j.no(new Error(why)); else this.tell('ended', why); this.tell('change'); }
  leave() { const j = this.joining; this.reset(); j?.no(new Error('left')); this.tell('change'); }
  /** Opens a room. Gives the code; `online` says whether others can look it up. */
  async open() {
    this.reset(); this.role = 'host'; this.inside = true; const v = this.visit; this.tell('change'); let how = 'unreachable';
    for (let i = 0; i < 5; i++) { const c = dice(6); this.lookup?.close(); this.lookup = new Lookup(roomId(c), (f, k, d) => this.word(f, k, d, v), () => this.again(v)); this.code = c; how = await this.lookup.open(); if (v !== this.visit) throw new Error('left'); if (how !== 'taken') break; } this.online = how === 'ok'; this.tell('change'); return this.code;
  }
  word(f, k, d, v) { this.heardWord(f, k, d, v, !!this.lookup?.bc && this.localOnes?.has(f) || k === 'offer' && d?.local === true); if (d?.local === true) (this.localOnes ??= new Set()).add(f); }
  again(v, wait = 2000) { this.online = false; this.tell('change'); setTimeout(async () => { if (v !== this.visit || this.role !== 'host' || !this.lookup) return; const how = await this.lookup.open(); if (v !== this.visit) return; if (how === 'ok') { this.online = true; this.tell('change'); } else this.again(v, Math.min(wait * 2, 40000)); }, wait); }
  /** Goes in. Fails with: digits, nobody, blocked, unreachable, left, or a sentence from the host. */
  async join(text) {
    const c = clean6(text); if (!c) throw new Error('digits'); this.reset(); this.role = 'guest'; this.code = c; const v = this.visit, j = this.joining = {}, done = new Promise((ok, no) => { j.ok = ok; j.no = no; }); done.catch(() => {}); this.tell('change'); const id = guestId(), to = roomId(c); this.lookup = new Lookup(id, (f, k, d) => this.heardWord(f, k, d, v, this.sameComputer), null); this.sameComputer = await this.lookup.near(to); if (v !== this.visit) return done;
    if (!this.sameComputer) { const how = await this.lookup.open(); if (v !== this.visit) return done; if (how !== 'ok') { this.end('unreachable'); return done; } } const l = this.link(to, this.sameComputer); try { await l.pc.setLocalDescription(await l.pc.createOffer()); if (v === this.visit) this.lookup.say(to, 'offer', { sdp: l.pc.localDescription.sdp, local: this.sameComputer }, this.sameComputer); } catch { this.end('blocked'); } return done;
  }
  // ---- by hand: the host gives a text, the guest gives one back
  async gather(pc) { if (pc.iceGatheringState === 'complete') return; await new Promise((ok) => { const t = setTimeout(ok, 3500); pc.addEventListener('icegatheringstatechange', () => { if (pc.iceGatheringState === 'complete') { clearTimeout(t); ok(); } }); }); }
  async invite() { if (this.role !== 'host') return null; this.hand && !this.hand.open && this.drop(this.hand); const l = this.hand = this.link('by hand', false); l.byHand = true; await l.pc.setLocalDescription(await l.pc.createOffer()); await this.gather(l.pc); return packInvite(l.pc.localDescription, { c: this.code }); }
  async accept(text) { const q = unpackInvite(text); if (!q || q.desc.type !== 'offer') throw new Error('text'); this.reset(); this.role = 'guest'; this.code = clean6(q.extra.c); const j = this.joining = {}; j.done = new Promise((ok, no) => { j.ok = ok; j.no = no; }); j.done.catch(() => {}); const l = this.link('by hand', false); l.byHand = true; clearTimeout(l.late); await l.pc.setRemoteDescription(q.desc); await l.pc.setLocalDescription(await l.pc.createAnswer()); await this.gather(l.pc); this.tell('change'); return { text: packInvite(l.pc.localDescription), done: j.done }; }
  async answer(text) { const q = unpackInvite(text), l = this.hand; if (!q || q.desc.type !== 'answer' || !l || l.over) throw new Error('text'); await l.pc.setRemoteDescription(q.desc); this.hand = null; }
  kick(id) { const l = this.links.find((x) => x.id === id); if (this.role !== 'host' || !l) return; l.say({ k: 'no', why: 'The host has taken you out of the room.' }); l.id = null; setTimeout(() => this.drop(l), 400); this.gone(id); this.tell('change'); }

  // ---- what is said
  came(r) { const id = r?.id; if (!Number.isInteger(id) || id < 0 || id >= MOST || id === this.me.id || this.players.has(id)) return; const p = { id, car: cleanCar(r.car), person: cleanPerson(r.person) }; this.players.set(id, p); this.tell('came', p); }
  gone(id, quiet) { const p = this.players.get(id); if (!p) return; this.players.delete(id); this.tell('gone', p, quiet); if (this.role === 'host') this.all({ k: 'bye', id }); }
  all(m, but) { const s = JSON.stringify(m); for (const l of this.links) if (l.open && l.id !== null && l !== but) l.say(s); }
  heard(l, data) {
    if (l.over || typeof data !== 'string' || data.length > (this.inside ? 12000 : 48000)) return; /* the welcome tells of up to 19 others */ const now = performance.now(); if (now - l.since > 1000) { l.since = now; l.count = 0; } if (++l.count > (this.role === 'host' ? 60 : 240)) return; let m; try { m = JSON.parse(data); } catch { return; } if (!m || typeof m !== 'object' || typeof m.k !== 'string') return;
    if (this.role === 'host') this.fromGuest(l, m); else if (this.role === 'guest') this.fromHost(l, m);
  }
  fromGuest(l, m) {
    if (l.id === null) {
      if (m.k !== 'hello' || l.refused) return; const no = (why) => { l.refused = true; l.say({ k: 'no', why }); setTimeout(() => this.drop(l), 400); }; if (m.v !== VERSION) return no('Your file is a different version from the host’s. Everybody needs the same one.'); if (this.locked) return no('The host has locked this room.'); let id = 1; while (this.players.has(id)) id++; if (id >= MOST) return no(`That room is full: ${MOST} is the most.`);
      const show = ({ id: i, car, person }) => ({ id: i, car, person }); l.say({ k: 'welcome', id, players: [show(this.me), ...[...this.players.values()].map(show)] }); l.id = id; this.came({ id, car: m.car, person: m.person }); this.all({ k: 'join', ...show(this.players.get(id)) }, l); this.tell('change');
    } else if (m.k === 'ping') { if (Number.isFinite(m.a)) l.say({ k: 'pong', a: m.a, b: performance.now() }); } else if (ASKED.has(m.k)) this.tell('message', m, l.id); else if (PASSED.has(m.k)) { m.from = l.id; if (m.k === 'look') { const p = this.players.get(l.id); if (m.car) p.car = m.car = cleanCar(m.car); if (m.person) p.person = m.person = cleanPerson(m.person); } this.tell('message', m, l.id); this.all(m, l); }
  }
  fromHost(l, m) {
    if (m.k === 'no') return this.end(typeof m.why === 'string' ? m.why.replace(/[<>&]/g, '').slice(0, 120) : 'closed');
    if (m.k === 'welcome' && !this.inside) { if (!Number.isInteger(m.id) || m.id < 1 || m.id >= MOST) return; this.me.id = l.id = m.id; l.id = 0; this.inside = true; for (const r of (Array.isArray(m.players) ? m.players : []).slice(0, MOST)) this.came(r); this.lookup?.close(); this.lookup = null; const j = this.joining; this.joining = null; j?.ok(); this.ask(); this.tell('in'); this.tell('change'); }
    else if (!this.inside) return; else if (m.k === 'pong') { const now = performance.now(), took = now - m.a; if (Number.isFinite(m.b) && took >= 0 && took < 4000 && (!this.clock || took < this.clock.took)) this.clock = { ahead: m.b - (m.a + took / 2), took }; } else if (m.k === 'join') { this.came(m); this.tell('change'); } else if (m.k === 'bye') { this.gone(m.id); this.tell('change'); } else if (SAID.has(m.k)) this.tell('message', m, 0); else if (PASSED.has(m.k) && this.players.has(m.from)) { if (m.k === 'look') { const p = this.players.get(m.from); if (m.car) p.car = m.car = cleanCar(m.car); if (m.person) p.person = m.person = cleanPerson(m.person); } this.tell('message', m, m.from); }
  }
  /** One clock for everybody, so that "Go!" is the same moment for all. */
  ask() { let n = 0; const one = () => { if (this.clock) this.clock.took += 2; this.links[0]?.say({ k: 'ping', a: performance.now() }); }; clearInterval(this.asking); one(); this.asking = setInterval(() => { if (++n < 6 || n % 20 === 0) one(); }, 600); }
  /** The host's time in seconds. */
  get now() { return (performance.now() + (this.role === 'guest' ? this.clock?.ahead ?? 0 : 0)) / 1000; }
  send(m) { if (this.role === 'host') this.all({ ...m, from: 0 }); else if (this.inside) this.links[0]?.say(m); }
  /** Places: a few bytes, many times a second. The first byte says what they are, the second whose. */
  move(buf, as = this.me.id) { const u = new Uint8Array(buf); u[1] = this.role === 'host' ? as : this.me.id; if (this.role === 'host') { for (const l of this.links) this.pass(l, buf); } else if (this.inside) this.pass(this.links[0], buf); }
  pass(l, buf) { if (!l?.open || l.id === null) return; if (this.role !== 'host') { this.put(l, buf); return; } (l.pack ??= []).push(buf); if (l.pack.length > 40) l.pack.shift(); if (!this.posting) this.posting = setTimeout(() => this.post(), 18); }
  /** The host collects for a moment what goes to each guest: with 20 people one parcel instead of thirty letters. 9, how many; then of each its length and itself. */
  post() { this.posting = 0; for (const l of this.links) { const p = l.pack; if (!p?.length) continue; l.pack = []; if (l.slow && (l.odd = !l.odd)) continue; if (p.length === 1) { this.put(l, p[0]); continue; } for (let i = 0; i < p.length;) { let n = 2, j = i; while (j < p.length && n + 2 + p[j].byteLength < 1150) n += 2 + p[j++].byteLength; if (j === i) { i++; continue; } const b = new Uint8Array(n), d = new DataView(b.buffer); b[0] = 9; b[1] = j - i; let o = 2; for (; i < j; i++) { d.setUint16(o, p[i].byteLength); b.set(new Uint8Array(p[i]), o + 2); o += 2 + p[i].byteLength; } this.put(l, b.buffer); } } }
  put(l, buf) { if (l.places.readyState !== 'open' || l.places.bufferedAmount > 30000) return; try { l.places.send(buf); } catch { /* full */ } }
  moved(l, buf) { if (l.over || buf.byteLength < 8 || buf.byteLength > 1200) return; const u = new Uint8Array(buf); if (u[0] === 9) { if (this.role === 'host') return; const d = new DataView(buf); for (let i = 0, o = 2; i < u[1] && o + 2 < buf.byteLength; i++) { const n = d.getUint16(o); if (n < 8 || o + 2 + n > buf.byteLength || u[o + 2] === 9) return; this.moved(l, buf.slice(o + 2, o + 2 + n)); o += 2 + n; } return; } if (this.role === 'host') { if (l.id === null || u[0] === 2) return; u[1] = l.id; for (const o of this.links) if (o !== l) this.pass(o, buf); } if (u[1] !== this.me.id || u[0] === 2) this.tell('places', new DataView(buf), u[1]); }

  /** Would rooms work here? good: yes; near: perhaps only within this network; unreachable: the lookup is blocked. */
  async test() { if (this.role) return 'good'; const l = new Lookup(guestId(), () => {}, null), how = await l.open(8000); l.close(); if (how !== 'ok') return 'unreachable'; if (typeof RTCPeerConnection !== 'function') return 'unreachable'; const pc = new RTCPeerConnection(ICE), out = await new Promise((ok) => { const t = setTimeout(() => ok(false), 6000); pc.onicecandidate = (e) => { if (!e.candidate) { clearTimeout(t); ok(false); } else if (/ typ (srflx|relay)/.test(e.candidate.candidate)) { clearTimeout(t); ok(true); } }; pc.createDataChannel('x'); pc.createOffer().then((o) => pc.setLocalDescription(o)).catch(() => ok(false)); }); pc.close(); return out ? 'good' : 'near'; }
}
// ---- a car's place as 44 bytes
const i16 = (x, k) => Math.max(-32767, Math.min(32767, Math.round(x * k)));
export function packCar(t, p, yaw, pitch, roll, v, w, steer, rpm, gear, gas, bits, way) { const b = new ArrayBuffer(48), d = new DataView(b); d.setUint8(0, 1); d.setUint8(2, bits); d.setInt8(3, gear); d.setFloat64(4, t); d.setFloat32(12, p[0]); d.setFloat32(16, p[1]); d.setFloat32(20, p[2]); d.setInt16(24, i16(yaw, 10000)); d.setInt16(26, i16(pitch, 10000)); d.setInt16(28, i16(roll, 10000)); for (let i = 0; i < 3; i++) d.setInt16(30 + i * 2, i16(v[i], 250)); d.setInt16(36, i16(w, 3000)); d.setInt8(38, Math.round(Math.max(-1, Math.min(1, steer)) * 127)); d.setUint8(39, Math.min(255, rpm / 40)); d.setUint8(40, gas * 255); d.setFloat32(42, way); return b; }
export function readCar(d) { if (d.byteLength < 46) return null; const s = { bits: d.getUint8(2), gear: Math.max(-1, Math.min(8, d.getInt8(3))), t: d.getFloat64(4), p: [d.getFloat32(12), d.getFloat32(16), d.getFloat32(20)], yaw: d.getInt16(24) / 10000, pitch: d.getInt16(26) / 10000, roll: d.getInt16(28) / 10000, v: [d.getInt16(30) / 250, d.getInt16(32) / 250, d.getInt16(34) / 250], w: d.getInt16(36) / 3000, steer: d.getInt8(38) / 127 * .7, rpm: d.getUint8(39) * 40, gas: d.getUint8(40) / 255, way: d.getFloat32(42) }; return [s.t, ...s.p, s.way].every(Number.isFinite) && Math.abs(s.p[0]) < 2e4 && Math.abs(s.p[1]) < 2e4 && Math.abs(s.p[2]) < 2e3 ? s : null; }
